# app/services/training_service.py
from __future__ import annotations

import json
import os
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
from typing import Dict, Any, List, Iterable, Optional

from app.extensions import db
from app.models.training import (
    TrainingRequest,
    RequestModel,
    RequestHyperparameter,
    TrainingResult,
)
from app.models.model_defs import Model, Hyperparameter
from app.models.dataset import Dataset, Preprocessing
from app.services.analysis_service import estimate_training_analysis_for_request_model
from app.services.defaults_service import load_db_defaults
from app.services.defaults_service import get_defaults_from_db

from app.models.notifications import Notification
from app.dl.pipelines.classification.SLPmodelC import SLPClassificationPipeline
from app.dl.pipelines.classification.MLPmodelC import MLPClassificationPipeline
from app.dl.pipelines.classification.CNNmodelC import CNNClassificationPipeline
from app.dl.pipelines.regression.SLPmodelR import SLPRegressionPipeline
from app.dl.pipelines.regression.MLPmodelR import MLPRegressionPipeline
from app.dl.pipelines.regression.CNNmodelR import CNNRegressionPipeline

# -----------------
# Helpers généraux
# -----------------

def resolve_optimization_method(user_choice: str) -> str:
    """
    Normalise le choix d'optimisation :
    - none -> none
    - grid -> grid
    - random -> grid
    - bayes -> grid
    """
    choice = (user_choice or "none").lower()
    if choice in {"random", "bayes"}:
        return "grid"
    return choice


def _try_import_pipeline(name: str, task_type: str):
    """
    Cherche une classe pipeline dans app.dl.registry via (name, task_type).
    Interface attendue :
       pipeline = PipelineClass()
       metrics, model_path = pipeline.train(
           df, param_config, search_type, use_cv, cv, n_iter_random, db_defaults=None
       )
    """
    try:
        from app.dl.registry import get_pipeline_class
        cls = get_pipeline_class(name=name, task_type=task_type)
        print(f"Pipeline trouvé: {cls}")  # Ajoute cette ligne
        return cls
    except Exception as e:
        print(f"Erreur import pipeline: {e}")  # Ajoute cette ligne
        return None


def _parse_selected_value(val: str):
    """
    Convertit la valeur stockée côté RequestHyperparameter.selected_value :
    - "32" -> 32 ; "0.1" -> 0.1 ; "relu" -> "relu"
    - "32,64" -> [32,64]
    - tolère aussi des listes JSON : "[32,64]" ou "[[64,32],[128,64]]"
    """
    if val is None:
        return None
    s = str(val).strip()

    # 🔑 Supprimer guillemets autour des strings simples
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        s = s[1:-1].strip()

    # JSON d'abord si possible
    if (s.startswith("[") and s.endswith("]")) or (s.startswith("{") and s.endswith("}")):
        try:
            return json.loads(s)
        except Exception:
            pass

    if "," in s:
        parts = [p.strip() for p in s.split(",") if p.strip() != ""]
        parsed = []
        for p in parts:
            pl = p.lower()
            if pl in {"true", "false"}:
                parsed.append(pl == "true")
                continue
            try:
                if "." in p:
                    parsed.append(float(p))
                else:
                    parsed.append(int(p))
            except ValueError:
                parsed.append(p)
        return parsed

    # scalaire
    sl = s.lower()
    if sl in {"true", "false"}:
        return sl == "true"
    try:
        if "." in s:
            return float(s)
        return int(s)
    except ValueError:
        return s


def _load_dataframe_for_request(tr: TrainingRequest) -> pd.DataFrame:
    ds = db.session.get(Dataset, tr.dataset_id)
    if not ds:
        raise ValueError("Dataset introuvable")

    pp = db.session.query(Preprocessing).filter_by(dataset_id=ds.dataset_id).first()
    path = pp.output_file_path if (pp and pp.output_file_path and os.path.exists(pp.output_file_path)) else ds.file_path
    return pd.read_csv(path)


# --------------------------------------------------------------------
# Catalogue hyperparameters (pour valider les saisies utilisateur)
# --------------------------------------------------------------------
def _parse_catalog_values(text: str) -> List[Any]:
    """
    Parse la colonne TEXT 'hyperparameters.value' :
    - si JSON valide => json.loads (autorise listes & listes de listes)
    - sinon split par virgules : "4,8,16" -> [4,8,16] (cast int/float/bool/str)
    - vide -> []
    """
    if not text:
        return []
    t = text.strip()
    # JSON ?
    if (t.startswith("[") and t.endswith("]")) or (t.startswith("{") and t.endswith("}")):
        try:
            val = json.loads(t)
            return val if isinstance(val, list) else [val]
        except Exception:
            pass
    # CSV
    parts = [p.strip() for p in t.split(",") if p.strip()]
    out: List[Any] = []
    for p in parts:
        pl = p.lower()
        if pl in {"true", "false"}:
            out.append(pl == "true")
            continue
        try:
            if "." in p:
                out.append(float(p))
            else:
                out.append(int(p))
        except ValueError:
            out.append(p)
    return out


def load_hyperparams_catalog(model_id: int) -> Dict[str, List[Any]]:
    """
    Retourne {name: [valeurs_autorisées]} pour le modèle.
    Si la liste est vide => aucune contrainte pour ce HP.
    """
    rows: Iterable[Hyperparameter] = db.session.query(Hyperparameter).filter_by(model_id=model_id).all()
    catalog: Dict[str, List[Any]] = {}
    for r in rows:
        catalog[r.name] = _parse_catalog_values(r.value or "")
    return catalog


def _is_list_of_lists(x: Any) -> bool:
    return isinstance(x, list) and any(isinstance(it, list) for it in x)


def _validate_against_catalog(final_cfg: Dict[str, Any],
                              catalog: Dict[str, List[Any]],
                              search_type: str) -> None:
    """
    Valide final_cfg contre le catalogue.
    Règles :
      - Si catalogue[name] == [], pas de contrainte.
      - search_type == 'none':
          * si v est scalaire : v ∈ allowed (allowed doit être une liste de scalaires)
          * si v est liste (ex. [64,32]) et allowed est une liste de listes :
                v doit être membre exact de allowed
      - search_type in {'grid','random'}:
          * si v est liste de scalaires : chaque elt ∈ allowed (scalaires)
          * si v est liste de listes : chaque sous-liste ∈ allowed (listes)
    """
    st = (search_type or "none").lower()

    for k, allowed in catalog.items():
        if not allowed:
            continue  # aucune contrainte pour ce HP

        if k not in final_cfg:
            continue  # pas saisi/pas utilisé, on ignore

        v = final_cfg[k]

        # Cas sans optimisation
        if st == "none":
            if isinstance(v, list) and not _is_list_of_lists(v):
                v0 = v[0] if v else None
                if v0 not in allowed:
                    raise ValueError(f"'{k}'={v0} non autorisé. Choisis parmi {allowed}")
            elif _is_list_of_lists(allowed) and isinstance(v, list) and not _is_list_of_lists(v):
                if v not in allowed:
                    raise ValueError(f"'{k}'={v} non autorisé. Choisis parmi {allowed}")
            elif _is_list_of_lists(allowed) and _is_list_of_lists(v):
                raise ValueError(f"'{k}' ne doit pas contenir plusieurs options avec search_type='none'")
            else:
                if not isinstance(v, list):
                    if v not in allowed:
                        raise ValueError(f"'{k}'={v} non autorisé. Choisis parmi {allowed}")
                else:
                    v0 = v[0] if v else None
                    if v0 not in allowed:
                        raise ValueError(f"'{k}'={v0} non autorisé. Choisis parmi {allowed}")

        # Cas optimisation
        else:
            if _is_list_of_lists(v):
                if not _is_list_of_lists(allowed):
                    raise ValueError(f"'{k}' attend des valeurs scalaires, pas des listes")
                for sub in v:
                    if sub not in allowed:
                        raise ValueError(f"'{k}' contient {sub} non autorisé. Choisis parmi {allowed}")
            else:
                vv = v if isinstance(v, list) else [v]
                for elt in vv:
                    if elt not in allowed:
                        raise ValueError(f"'{k}' contient {elt} non autorisé. Choisis parmi {allowed}")


# --- helpers pour defaults -----------------------------------------------

def _first_choice(x):
    """Pour search_type == 'none': prend la 1ère valeur d'une liste."""
    if isinstance(x, list) and x:
        v0 = x[0]
        return v0
    return x


def _squeeze_for_no_search(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Transforme un espace de recherche en un set unique pour un seul fit()."""
    out = {}
    for k, v in cfg.items():
        out[k] = _first_choice(v)
    return out


def _loss_for_classif(classification_type: str) -> List[str]:
    # on retourne toujours une LISTE pour cohérence
    return ["binary_crossentropy"] if classification_type == "binary" else ["sparse_categorical_crossentropy"]


# --- defaults par modèle ---------------------------------------------------

def build_default_params_for(model_name: str,
                             task_type: str,
                             classification_type: Optional[str],
                             search_type: str) -> Dict[str, Any]:
    """
    Construit les default_params dynamiques (tes règles).
    On retourne des LISTES partout ; si search_type == 'none', on compresse ensuite.
    """
    name = (model_name or "").lower()
    task = (task_type or "").lower()
    st = (search_type or "none").lower()

    # ----- Classification ---------------------------------------------------
    if task == "classification":
        loss_list = _loss_for_classif(classification_type or "binary")

        if "slp" in name:
            if st == "none":
                cfg = {
                    "epochs": [50],
                    "batch_size": [32],
                    "neurons": [64],
                    "activation": ["relu"],
                    "optimizer": ["adam"],
                    "loss": loss_list,
                }
            else:
                cfg = {
                    "epochs": [50, 100],
                    "batch_size": [16, 32, 64],
                    "neurons": [32, 64, 128],
                    "activation": ["relu", "tanh", "leaky_relu"],
                    "optimizer": ["adam", "sgd", "rmsprop"],
                    "loss": loss_list,
                }

        elif "mlp" in name:
            if st == "none":
                if classification_type == "binary":
                    cfg = {
                        "epochs": [50],
                        "batch_size": [32],
                        "n_layers": [2],
                        "neurons_per_layer": [[64, 32]],
                        "activation": ["relu"],
                        "optimizer": ["adam"],
                        "loss": ["binary_crossentropy"],
                    }
                else:
                    cfg = {
                        "epochs": [50],
                        "batch_size": [32],
                        "n_layers": [2, 3],
                        "neurons_per_layer": [[64, 32], [128, 64], [64, 32, 16]],
                        "activation": ["relu"],
                        "optimizer": ["adam"],
                        "loss": ["sparse_categorical_crossentropy"],
                    }
            else:
                cfg = {
                    "epochs": [50, 100],
                    "batch_size": [16, 32, 64],
                    "n_layers": [2, 3],
                    "neurons_per_layer": [[64, 32], [128, 64], [64, 32, 16]],
                    "activation": ["relu", "tanh", "leaky_relu"],
                    "optimizer": ["adam", "sgd", "rmsprop"],
                    "loss": loss_list,
                }

        elif "cnn" in name:
            if st == "none":
                cfg = {
                    "epochs": [50],
                    "batch_size": [32],
                    "conv_layers": [2],
                    "filters": [[32, 64]],
                    "kernel_size": [3],
                    "pool_size": [2],
                    "dense_layers": [1],
                    "dense_neurons": [[128]],
                    "dropout": [0.2],
                    "batch_norm": [True],
                    "activation": ["relu"],
                    "optimizer": ["adam"],
                    "loss": loss_list,
                }
            else:
                cfg = {
                    "epochs": [50, 100],
                    "batch_size": [16, 32, 64],
                    "conv_layers": [2, 3],
                    "filters": [[32, 64], [32, 64, 128]],
                    "kernel_size": [3, 5],
                    "pool_size": [2, 3],
                    "dense_layers": [1, 2],
                    "dense_neurons": [[128], [128, 64]],
                    "dropout": [0.2, 0.3],
                    "batch_norm": [True, False],
                    "activation": ["relu", "tanh"],
                    "optimizer": ["adam", "sgd"],
                    "loss": loss_list,
                }
        else:
            cfg = {"epochs": [50], "batch_size": [32], "activation": ["relu"], "optimizer": ["adam"], "loss": loss_list}

    # ----- Régression -------------------------------------------------------
    elif task == "regression":
        loss_reg = ["mean_squared_error", "mean_absolute_error", "huber", "log_cosh"]
        if "slp" in name:
            if st == "none":
                cfg = {
                    "epochs": [50],
                    "batch_size": [32],
                    "neurons": [64],
                    "activation": ["relu"],
                    "optimizer": ["adam"],
                    "loss": ["mean_squared_error"],
                    "metric": ["mae"],
                }
            else:
                cfg = {
                    "epochs": [50, 100],
                    "batch_size": [16, 32, 64],
                    "neurons": [32, 64, 128],
                    "activation": ["relu", "tanh", "leaky_relu"],
                    "optimizer": ["adam", "sgd", "rmsprop"],
                    "loss": loss_reg,
                    "metric": ["mae"],
                }

        elif "mlp" in name:
            if st == "none":
                cfg = {
                    "epochs": [50],
                    "batch_size": [32],
                    "n_layers": [2],
                    "neurons_per_layer": [[64, 32]],
                    "activation": ["relu"],
                    "optimizer": ["adam"],
                    "loss": ["mean_squared_error"],
                    "metric": ["mae"],
                }
            else:
                cfg = {
                    "epochs": [50, 100],
                    "batch_size": [16, 32, 64],
                    "n_layers": [2, 3],
                    "neurons_per_layer": [[64, 32], [128, 64], [64, 32, 16]],
                    "activation": ["relu", "tanh", "leaky_relu"],
                    "optimizer": ["adam", "sgd", "rmsprop"],
                    "loss": loss_reg,
                    "metric": ["mae"],
                }

        elif "cnn" in name:
            if st == "none":
                cfg = {
                    "epochs": [50],
                    "batch_size": [32],
                    "conv_layers": [2],
                    "filters": [[32, 64]],
                    "kernel_size": [3],
                    "pool_size": [2],
                    "dense_layers": [1],
                    "dense_neurons": [[128]],
                    "dropout": [0.2],
                    "batch_norm": [True],
                    "activation": ["relu"],
                    "optimizer": ["adam"],
                    "loss": ["mean_squared_error"],
                    "metric": ["mae"],
                }
            else:
                cfg = {
                    "epochs": [50, 100],
                    "batch_size": [16, 32, 64],
                    "conv_layers": [2, 3],
                    "filters": [[32, 64], [32, 64, 128]],
                    "kernel_size": [3, 5],
                    "pool_size": [2, 3],
                    "dense_layers": [1, 2],
                    "dense_neurons": [[128], [128, 64]],
                    "dropout": [0.2, 0.3],
                    "batch_norm": [True, False],
                    "activation": ["relu", "tanh"],
                    "optimizer": ["adam", "sgd"],
                    "loss": loss_reg,
                    "metric": ["mae"],
                }
        else:
            cfg = {"epochs": [50], "batch_size": [32], "activation": ["relu"], "optimizer": ["adam"], "loss": ["mean_squared_error"], "metric": ["mae"]}

    else:
        cfg = {"epochs": [50], "batch_size": [32], "activation": ["relu"], "optimizer": ["adam"]}

    if st == "none":
        return _squeeze_for_no_search(cfg)
    return cfg



# -----------------
# Param config pour un RequestModel (fusion + validation)
# -----------------
def build_param_config_for_request_model(rm: RequestModel,
                                         opt_method: str,
                                         classification_type: Optional[str] = None,
                                         use_dynamic_defaults: bool = True) -> dict:
    model: Model = db.session.get(Model, rm.model_id)
    if not model:
        raise ValueError("Model introuvable")

    st = resolve_optimization_method(opt_method)

    selected = db.session.query(RequestHyperparameter).filter_by(
        request_model_id=rm.request_model_id
    ).all()

    base: Dict[str, Any] = {}
    for rh in selected:
        hp = db.session.get(Hyperparameter, rh.hyperparam_id)
        if not hp:
            continue
        parsed = _parse_selected_value(rh.selected_value)

        # si optimisation = none et que c’est une liste simple → prendre le premier
        if st == "none" and isinstance(parsed, list) and not _is_list_of_lists(parsed):
            parsed = parsed[0] if parsed else None

        # 🔑 Forcer liste pour certains hyperparams
        if hp.name in {"filters", "dense_neurons"}:
            if parsed is not None and not isinstance(parsed, list):
                parsed = [parsed]

        base[hp.name] = parsed

    if st != "none":
        base = _ensure_lists_for_search(base)

    return base


# --- helpers pour optimisation : forcer des listes non vides --------------

def _ensure_lists_for_search(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Si optimisation active, s'assure que chaque valeur est une LISTE non vide.
       - scalaire -> [scalaire]
       - liste vide -> erreur
       - liste de listes : conservée telle quelle
    """
    out: Dict[str, Any] = {}
    for k, v in cfg.items():
        if v is None:
            raise ValueError(f"'{k}' ne doit pas être None avec une optimisation active")

        # on laisse passer les listes de listes
        if isinstance(v, list) and any(isinstance(it, list) for it in v):
            if len(v) == 0:
                raise ValueError(f"'{k}' ne doit pas être une liste vide")
            out[k] = v
            continue

        # liste de scalaires
        if isinstance(v, list):
            if len(v) == 0:
                raise ValueError(f"'{k}' ne doit pas être une liste vide")
            out[k] = v
            continue

        # scalaire -> singleton list
        out[k] = [v]
    return out


# -----------------
# >>> NOUVEAU : helper best_params
# -----------------
def _extract_best_params(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """
    Ne conserve que les clés "intéressantes" pour best_params,
    et garde la valeur telle quelle (scalaire ou liste).
    """
    whitelist = {
        "epochs", "batch_size", "neurons", "activation", "optimizer", "loss",
        "n_layers", "neurons_per_layer",
        "conv_layers", "filters", "kernel_size", "pool_size",
        "dense_layers", "dense_neurons",
        "dropout", "batch_norm",
        "metric",
    }
    out: Dict[str, Any] = {}
    for k in whitelist:
        if k in cfg:
            out[k] = cfg[k]
    return out


# -----------------
# Entraînement (intégration pipelines)
# -----------------
def train_request_model(request_model_id: int) -> TrainingResult:
    """
    Entraîne UN modèle (RequestModel) et persiste un TrainingResult + RequestAnalysis (estimation).
    """
    rm = db.session.get(RequestModel, request_model_id)
    if not rm:
        raise ValueError("RequestModel introuvable")

    tr = db.session.get(TrainingRequest, rm.request_id)
    model = db.session.get(Model, rm.model_id)
    if not tr or not model:
        raise ValueError("TrainingRequest ou Model introuvable")

    # 1) Construire param_config (defaults dynamiques + overrides user + validation)
    param_config = build_param_config_for_request_model(
        rm=rm,
        opt_method=tr.optimization_method,
        classification_type=("binary" if model.task_type == "classification" else None),
        use_dynamic_defaults=True,
    )

    # 2) Charger les données et récupérer target_col depuis le dataset si présent
    df = _load_dataframe_for_request(tr)
    ds = db.session.get(Dataset, tr.dataset_id)
    if ds and ds.target_col:
        param_config["target_col"] = ds.target_col

    # 3) Estimation & analyse (avant train)
    estimate_training_analysis_for_request_model(
        request_model_id=rm.request_model_id,
        param_config=param_config,
        search_type=(tr.optimization_method or "none"),
        classification_type=("binary" if model.task_type == "classification" else "regression"),
        use_cv=bool(tr.cross_validation),
        cv=tr.cv_folds,
        n_iter_random=tr.n_iter_random,
    )

    # 4) Récupérer la classe de pipeline
    PipelineClass = _try_import_pipeline(name=model.name, task_type=model.task_type)
    storage_dir = Path("storage") / "models" / f"req_{tr.request_id}" / f"rm_{rm.request_model_id}"
    storage_dir.mkdir(parents=True, exist_ok=True)

    # 5) Defaults bruts depuis la BDD (facultatif, pour info pipeline)
    classification_type_for_defaults = (
        "binary" if model.task_type.lower() == "classification" else None
    )
    db_defaults = load_db_defaults(
        model_id=model.model_id,
        task_type=model.task_type,
        classification_type=classification_type_for_defaults,
        opt_method=resolve_optimization_method(tr.optimization_method),
    )

    # 6) Entraîner
    if not PipelineClass:
        raise ValueError(f"Aucun pipeline trouvé pour le modèle {model.name} ({model.task_type})")

    pipeline = PipelineClass()
    metrics, model_path = pipeline.train(
        df=df,
        param_config=param_config,
        search_type=resolve_optimization_method(tr.optimization_method),
        use_cv=bool(tr.cross_validation),
        cv=(tr.cv_folds or 3),
        n_iter_random=(tr.n_iter_random or 10),
        db_defaults=db_defaults,
        out_dir=storage_dir
    )

    # 7) Persister le résultat
    res = TrainingResult(
        request_model_id=rm.request_model_id,
        metrics=metrics,
        trained_model_path=model_path,
    )
    db.session.add(res)
    db.session.commit()
    return res


MODEL_REGISTRY = {
    ("classification", "SLP"): SLPClassificationPipeline,
    ("classification", "MLP"): MLPClassificationPipeline,
    ("classification", "CNN"): CNNClassificationPipeline,
    ("regression", "SLP"): SLPRegressionPipeline,
    ("regression", "MLP"): MLPRegressionPipeline,
    ("regression", "CNN"): CNNRegressionPipeline,
}



def run_training_request(request_id: int):
    """
    Orchestration complète d'un TrainingRequest :
    - envoie notification démarrage
    - exécute tous les modèles un par un
    - notifie erreurs éventuelles
    - notifie fin avec résultats
    """
    tr = db.session.get(TrainingRequest, request_id)
    if not tr:
        return

    # 1. Notif démarrage
    n = Notification(
        user_id=tr.user_id,
        request_id=tr.request_id,
        type="training_started",
        message=f"L’entraînement de la demande a démarré.",
        admin_user_id=None
    )
    db.session.add(n)
    db.session.commit()

    results = []
    for rm in tr.request_models:
        try:
            res = train_request_model(rm.request_model_id)
            results.append(res)
        except Exception as e:
            # 2. Notif erreur pour ce modèle
            n = Notification(
                user_id=tr.user_id,
                request_id=tr.request_id,
                type="training_error",
                message=f"Erreur avec le modèle {rm.model.name}: {str(e)}",
                admin_user_id=None
            )
            db.session.add(n)
            db.session.commit()

    # 3. Notif fin
    n = Notification(
        user_id=tr.user_id,
        request_id=tr.request_id,
        type="training_completed",
        message=f"L’entraînement sur le dataset « {tr.dataset.name} » est terminé.",
        admin_user_id=None
    )
    db.session.add(n)

    tr.status = "completed"
    db.session.commit()
    return results
