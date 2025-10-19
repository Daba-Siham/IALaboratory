# app/dl/utils.py
from __future__ import annotations

import json
import os
import random
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, Mapping, Optional

import numpy as np

# TensorFlow est optionnel jusqu'à ce qu'on sauve/charge un modèle
try:
    import tensorflow as tf  # type: ignore
except Exception:  # pragma: no cover
    tf = None  # permettra d'éviter d'importer TF si on ne s'en sert pas


# -----------------------------------------------------------------------------
# Seeds / déterminisme
# -----------------------------------------------------------------------------
def set_global_seed(seed: int = 42) -> None:
    """Fixe les graines pour numpy, random, (et TensorFlow si dispo)."""
    random.seed(seed)
    np.random.seed(seed)
    if tf is not None:
        try:
            tf.random.set_seed(seed)  # TF 2.x
            # Conseillé mais pas obligatoire :
            os.environ.setdefault("TF_DETERMINISTIC_OPS", "1")
            os.environ.setdefault("PYTHONHASHSEED", str(seed))
        except Exception:
            pass


# -----------------------------------------------------------------------------
# Métriques
# -----------------------------------------------------------------------------
def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """Retourne MAE, MSE, RMSE, R2, MAPE (si valeurs non-nulles)."""
    from sklearn.metrics import (
        mean_absolute_error,
        mean_squared_error,
        r2_score,
        mean_absolute_percentage_error,
    )

    y_true = np.asarray(y_true).ravel()
    y_pred = np.asarray(y_pred).ravel()

    mae = float(mean_absolute_error(y_true, y_pred))
    mse = float(mean_squared_error(y_true, y_pred))
    rmse = float(np.sqrt(mse))
    r2 = float(r2_score(y_true, y_pred))
    # MAPE peut exploser si y_true≈0 ; on gère proprement
    try:
        mape = float(mean_absolute_percentage_error(y_true, y_pred))
    except Exception:
        mape = float("nan")

    return {"mae": mae, "mse": mse, "rmse": rmse, "r2": r2, "mape": mape}


def classification_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    average: str = "macro",
    labels: Optional[Iterable[Any]] = None,
) -> Dict[str, Any]:
    """Retourne accuracy/precision/recall/f1 + report texte + matrice de confusion."""
    from sklearn.metrics import (
        accuracy_score,
        precision_score,
        recall_score,
        f1_score,
        classification_report,
        confusion_matrix,
    )

    y_true = np.asarray(y_true).ravel()
    # y_pred peut être proba ou logits -> argmax si nécessaire
    y_pred = np.asarray(y_pred)
    if y_pred.ndim > 1:
        y_pred = y_pred.argmax(axis=1)
    y_pred = y_pred.ravel()

    acc = float(accuracy_score(y_true, y_pred))
    prec = float(precision_score(y_true, y_pred, average=average, zero_division=0))
    rec = float(recall_score(y_true, y_pred, average=average, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, average=average, zero_division=0))
    report = classification_report(y_true, y_pred, zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=labels)

    return {
        "accuracy": acc,
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "report": report,
        "confusion_matrix": cm.tolist(),
        "labels": list(labels) if labels is not None else None,
    }


# -----------------------------------------------------------------------------
# Sauvegarde / chargement modèles + artefacts
# -----------------------------------------------------------------------------
def _ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def ensure_dir(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def save_metrics_json(metrics: Mapping[str, Any], out_dir: str | Path, base_name: str) -> Path:
    """Sauvegarde un dict de métriques en JSON."""
    out_dir = ensure_dir(out_dir)
    p = Path(out_dir) / f"{base_name}_metrics.json"
    with p.open("w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False)
    return p


def _extract_keras_from_scikeras(model: Any):
    """Retourne (keras_model, params) à partir d'un wrapper SciKeras si possible."""
    keras_model = getattr(model, "model_", None) or getattr(model, "model", None)
    params = {}
    try:
        if hasattr(model, "get_params"):
            params = model.get_params(deep=False)
            # Nettoyage des objets non-sérialisables
            params = {
                k: (asdict(v) if is_dataclass(v) else str(v) if callable(v) else v)
                for k, v in params.items()
            }
    except Exception:
        params = {}
    return keras_model, params


def save_keras_model(
    model: Any,
    out_dir: str | Path,
    base_name: str,
    include_wrapper_params: bool = True,
) -> Dict[str, str]:
    """
    Sauvegarde un modèle Keras (ou wrapper SciKeras) au format .keras
    + un JSON de métadonnées. Retourne les chemins.
    """
    if tf is None:
        raise RuntimeError("TensorFlow n'est pas disponible pour la sauvegarde du modèle.")

    out_dir = ensure_dir(out_dir)
    stamp = _ts()
    model_path = Path(out_dir) / f"{base_name}_{stamp}.keras"
    meta_path = Path(out_dir) / f"{base_name}_{stamp}.json"

    keras_model = None
    meta: Dict[str, Any] = {"saved_at": stamp, "base_name": base_name}

    # Si wrapper SciKeras
    km, params = _extract_keras_from_scikeras(model)
    if km is not None and hasattr(km, "save"):
        keras_model = km
        if include_wrapper_params and params:
            meta["scikeras_params"] = params

    # Sinon, on essaye de sauver l'objet tel quel s'il a .save (un vrai keras.Model)
    if keras_model is None and hasattr(model, "save"):
        keras_model = model

    if keras_model is None:
        # On ne sait pas sauvegarder -> on log juste les params
        raise TypeError(
            "Objet modèle non reconnu. Passe un wrapper SciKeras (model.model_) "
            "ou un tf.keras.Model avec .save()."
        )

    # Sauvegarde du modèle
    keras_model.save(model_path.as_posix())

    # Métadonnées
    with meta_path.open("w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

    return {"model_path": model_path.as_posix(), "meta_path": meta_path.as_posix()}


def load_keras_model(model_path: str | Path) -> Any:
    """Charge un modèle .keras (tf.keras.models.load_model)."""
    if tf is None:
        raise RuntimeError("TensorFlow n'est pas disponible pour charger le modèle.")
    from tensorflow.keras.models import load_model  # type: ignore

    return load_model(Path(model_path).as_posix())


# -----------------------------------------------------------------------------
# Petites aides
# -----------------------------------------------------------------------------
def safe_join(*parts: str) -> str:
    return str(Path(*parts))


def default_models_dir() -> str:
    return safe_join("storage", "models")


def default_datasets_dir() -> str:
    return safe_join("storage", "datasets")
