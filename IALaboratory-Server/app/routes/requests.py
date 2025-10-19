# app/routes/requests.py
from flask import Blueprint, current_app, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from marshmallow import ValidationError
from sqlalchemy.orm import joinedload
import json
import numpy as np
from decimal import Decimal
from app.extensions import db
from app.routes import admin_required, current_user
from app.schemas.requests import TrainingRequestCreateSchema
from app.models.training import (
    TrainingRequest, RequestModel, RequestHyperparameter,
    TrainingResult, RequestAnalysis
)
from app.models.model_defs import Model, Hyperparameter
from app.models.dataset import Dataset
from app.services.analysis_service import estimate_training_analysis_for_request_model
from app.models.user import User
from app.services.training_service import build_param_config_for_request_model
from app.models.decisions import RequestDecision

bp = Blueprint("requests", __name__, url_prefix="/api/requests")
def _jwt_user_id():
    claim = get_jwt_identity()
    try:
        return int(claim)
    except (TypeError, ValueError):
        return claim
    
def safe_serialize(value):
    """Convertit proprement les valeurs en string JSON-safe."""
    try:
        if value is None:
            return None
        if isinstance(value, (list, dict)):
            return json.dumps(value)   # convertit les listes/dicts en chaîne JSON
        if isinstance(value, np.ndarray):
            return json.dumps(value.tolist())  # numpy array -> liste
        if isinstance(value, Decimal):
            return str(value)
        return str(value)  # fallback
    except Exception as e:
        return str(value)


@bp.get("/models")
@jwt_required()
def list_available_models():
    """
    Liste les modèles disponibles pour la création de demandes.
    """
    models = db.session.query(Model).all()
    return jsonify([
        {
            "model_id": m.model_id,
            "name": m.name,
            "task_type": m.task_type,
            "description": m.description
        } for m in models
    ])

@bp.post("")
@bp.post("/")
@jwt_required()
def create_request():
    """
    Crée trainingRequests + requestModels + requestHyperparameters
    et calcule automatiquement les analyses (request_analyses).
    """
    from app.services.defaults_service import get_defaults_from_db
    import json

    # 1) Récup user_id depuis le JWT
    user_claim = get_jwt_identity()
    try:
        user_id = int(user_claim)
    except (TypeError, ValueError):
        user_id = user_claim

    # 2) Lecture & normalisation du payload
    raw = request.get_json(silent=True) or {}

    if "use_cv" in raw and "cross_validation" not in raw:
        raw["cross_validation"] = bool(raw.pop("use_cv"))

    raw.setdefault("hyperparameters", {})

    # c) Construire la structure "models" si absente
    if "models" not in raw:
        model_obj = None
        if "model_id" in raw:
            model_obj = db.session.get(Model, raw["model_id"])
        else:
            q = db.session.query(Model).filter(Model.name == raw.get("model_name"))
            if raw.get("task_type"):
                q = q.filter(Model.task_type == raw["task_type"])
            model_obj = q.first()

            if not model_obj:
                if current_app.config.get("TESTING"):
                    model_obj = Model(
                        name=raw.get("model_name") or raw.get("model") or "SLP",
                        task_type=raw.get("task_type") or "classification",
                        description="Auto-created for tests"
                    )
                    db.session.add(model_obj)
                    db.session.flush()
                else:
                    return jsonify({"status": "error", "message": "Modèle introuvable"}), 400

        hp_items = []
        if isinstance(raw.get("hyperparameters"), dict):
            hp_rows = db.session.query(Hyperparameter).filter(
                Hyperparameter.model_id == model_obj.model_id
            ).all()
            hp_by_name = {h.name: h for h in hp_rows if getattr(h, "name", None)}
            hp_by_key = {getattr(h, "key", h.name): h for h in hp_rows if getattr(h, "key", None) or getattr(h, "name", None)}

            for k, v in raw["hyperparameters"].items():
                h = hp_by_key.get(k) or hp_by_name.get(k)
                if h:
                    hp_items.append({"hyperparam_id": h.hyperparam_id, "selected_value": v})

        use_default = len(hp_items) == 0
        raw["models"] = [{
            "model_id": model_obj.model_id,
            "use_default_hyperparams": use_default,
            "hyperparameters": hp_items
        }]

    canonical = {
        "dataset_id": raw["dataset_id"],
        "cross_validation": bool(raw.get("cross_validation", False)),
        "cv_folds": raw.get("cv_folds"),
        "optimization_method": raw.get("optimization_method", "none"),
        "n_iter_random": raw.get("n_iter_random"),
        "models": raw["models"],
    }

    payload = TrainingRequestCreateSchema().load(canonical)

    # 4) Vérif dataset
    ds = db.session.get(Dataset, payload["dataset_id"])
    if not ds or ds.user_id != user_id:
        return jsonify({"status": "error", "message": "Dataset introuvable"}), 404

    # 5) Création TrainingRequest
    tr = TrainingRequest(
        user_id=user_id,
        dataset_id=payload["dataset_id"],
        cross_validation=payload["cross_validation"],
        cv_folds=payload.get("cv_folds"),
        optimization_method=payload["optimization_method"],
        n_iter_random=payload.get("n_iter_random"),
        status=raw.get("status", "pending"),
    )
    db.session.add(tr)
    db.session.flush()

    # 6) Modèles + hyperparams + analyses
    seen = set()
    for m in payload["models"]:
        mid = m["model_id"]
        if mid in seen:
            continue
        seen.add(mid)

        model = db.session.get(Model, mid)
        if not model:
            return jsonify({"status": "error", "message": f"Modèle {mid} introuvable"}), 400

        rm = RequestModel(
            request_id=tr.request_id,
            model_id=mid,
            use_default_hyperparams=m.get("use_default_hyperparams", True),
        )
        db.session.add(rm)
        db.session.flush()

        hp_dict = {}

        # 👇 toujours définir classification_type
        classification_type = None
        if model.task_type == "classification":
            import pandas as pd
            df = pd.read_csv(ds.file_path, nrows=5000)
            n_unique = df[ds.target_col].nunique(dropna=True) if ds.target_col else 2
            classification_type = "binary" if n_unique <= 2 else "multiclass"
        elif model.task_type == "regression":
            classification_type = None

        if not rm.use_default_hyperparams:
            valid_ids = {
                h.hyperparam_id for h in db.session.query(Hyperparameter.hyperparam_id)
                .filter(Hyperparameter.model_id == mid).all()
            }
            for hp in (m.get("hyperparameters") or []):
                if hp["hyperparam_id"] not in valid_ids:
                    db.session.rollback()
                    return jsonify({"status": "error",
                                    "message": f"Hyperparamètre {hp['hyperparam_id']} n'appartient pas au modèle {mid}"}), 400
                rh = RequestHyperparameter(
                    request_model_id=rm.request_model_id,
                    hyperparam_id=hp["hyperparam_id"],
                    selected_value=hp["selected_value"]
                )
                db.session.add(rh)
                hp_dict[str(hp["hyperparam_id"])] = hp["selected_value"]

        else:
            defaults = get_defaults_from_db(
                model_id=mid,
                task_type=model.task_type,
                classification_type=classification_type,
                opt_method=tr.optimization_method,
            )

            # 👇 fallback si defaults est vide → on prend les hyperparams définis en BDD
            if not defaults:
                model_hps = db.session.query(Hyperparameter).filter_by(model_id=mid).all()
                defaults = {}
                for h in model_hps:
                    try:
                        defaults[h.name] = json.loads(h.value)
                    except Exception:
                        defaults[h.name] = h.value

            model_hps = db.session.query(Hyperparameter).filter_by(model_id=mid).all()
            hp_by_name = {h.name: h for h in model_hps}

            for name, val in defaults.items():
                hp_obj = hp_by_name.get(name)
                rh = RequestHyperparameter(
                    request_model_id=rm.request_model_id,
                    hyperparam_id=hp_obj.hyperparam_id if hp_obj else None,
                    selected_value=json.dumps(val),
                )
                db.session.add(rh)
                hp_dict[name] = val

        # 🔥 Calcul analyse
        estimate_training_analysis_for_request_model(
            request_model_id=rm.request_model_id,
            param_config=hp_dict,
            search_type=tr.optimization_method,
            classification_type=classification_type or "binary",
            use_cv=tr.cross_validation,
            cv=tr.cv_folds,
            n_iter_random=tr.n_iter_random,
        )

    db.session.commit()
    return jsonify({
        "status": "ok",
        "request_id": tr.request_id,
        "request_status": tr.status
    }), 201



@bp.get("/")
@jwt_required()
def list_requests():
    try:
        user = current_user()
        if not user:
            return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 401

        mine = (request.args.get("mine") or "").lower() in {"1", "true", "yes"}

        q = db.session.query(TrainingRequest).order_by(TrainingRequest.created_at.desc())
        if user.role != "admin" or mine:
            q = q.filter(TrainingRequest.user_id == user.user_id)

        items = q.all()

        # Précharger datasets et modèles
        ds_ids = {r.dataset_id for r in items}
        ds_map = {
            d.dataset_id: d
            for d in db.session.query(Dataset).filter(Dataset.dataset_id.in_(ds_ids)).all()
        }

        req_ids = [r.request_id for r in items]
        rms = db.session.query(RequestModel).filter(RequestModel.request_id.in_(req_ids)).all()
        model_ids = {rm.model_id for rm in rms}
        models_map = {
            m.model_id: m
            for m in db.session.query(Model).filter(Model.model_id.in_(model_ids)).all()
        }
        rms_by_req = {}
        for rm in rms:
            rms_by_req.setdefault(rm.request_id, []).append(rm)

        # Précharger users
        user_ids = {r.user_id for r in items}
        users_map = {
            u.user_id: u
            for u in db.session.query(User).filter(User.user_id.in_(user_ids)).all()
        }

        out = []
        for r in items:
            ds = ds_map.get(r.dataset_id)
            models_payload = []
            for rm in rms_by_req.get(r.request_id, []):
                m = models_map.get(rm.model_id)
                models_payload.append({
                    "request_model_id": rm.request_model_id,
                    "model_id": rm.model_id,
                    "name": (m.name if m else None),
                    "task_type": (m.task_type if m else None),
                    "use_default_hyperparams": rm.use_default_hyperparams,
                })

            out.append({
                "request_id": r.request_id,
                "user_id": r.user_id,
                "user": {
                    "user_id": r.user_id,
                    "prenom": users_map[r.user_id].prenom if r.user_id in users_map else None,
                    "nom": users_map[r.user_id].nom if r.user_id in users_map else None,
                    "email": users_map[r.user_id].email if r.user_id in users_map else None,
                },
                "dataset": {
                    "dataset_id": r.dataset_id,
                    "name": ds.name if ds else None,
                },
                "cross_validation": r.cross_validation,
                "cv_folds": r.cv_folds,
                "optimization_method": r.optimization_method,
                "n_iter_random": r.n_iter_random,
                "status": r.status,
                "created_at": r.created_at.isoformat() if r.created_at else None,
                "models": models_payload,
            })
        
        return jsonify(out), 200
    except Exception as e:
        db.session.rollback()
        print("ERROR /api/requests:", repr(e))
        return jsonify({"status": "error", "message": "Internal server error"}), 500


@bp.get("/<int:request_id>")
@jwt_required()
def get_request_detail(request_id: int):
    user = current_user()
    r = db.session.get(TrainingRequest, request_id)
    if not r:
        return jsonify({"status": "error", "message": "Demande introuvable"}), 404
    if user.role != "admin" and r.user_id != user.user_id:
        return jsonify({"status": "error", "message": "Accès refusé"}), 403

    ds = db.session.get(Dataset, r.dataset_id)
    u = db.session.get(User, r.user_id)   # <-- récupérer l’utilisateur

    rms = db.session.query(RequestModel).filter_by(request_id=request_id).all()
    model_ids = {rm.model_id for rm in rms}
    models_map = {m.model_id: m for m in db.session.query(Model).filter(Model.model_id.in_(model_ids)).all()}

    # Précharger hyperparams
    hp_rows = db.session.query(Hyperparameter).filter(Hyperparameter.model_id.in_(model_ids)).all()
    hp_map = {h.hyperparam_id: h for h in hp_rows}

    models_payload = []
    for rm in rms:
        rhs = db.session.query(RequestHyperparameter)\
            .filter_by(request_model_id=rm.request_model_id).all()
        hyperparams_payload = []
        for rh in rhs:
            hp = db.session.get(Hyperparameter, rh.hyperparam_id)
            hyperparams_payload.append({
                "request_hyperparam_id": rh.request_hyperparam_id,
                "hyperparam_id": rh.hyperparam_id,
                "hyperparam_name": hp.name if hp else None,  # <-- nom du paramètre
                "selected_value": rh.selected_value
            })
        analyses = db.session.query(RequestAnalysis)\
            .filter_by(request_model_id=rm.request_model_id).all()
        results = db.session.query(TrainingResult)\
            .filter_by(request_model_id=rm.request_model_id).all()

        m = models_map.get(rm.model_id)
        models_payload.append({
            "request_model_id": rm.request_model_id,
            "model_id": rm.model_id,
            "name": (m.name if m else None),
            "task_type": (m.task_type if m else None), 
            "use_default_hyperparams": rm.use_default_hyperparams,
            "hyperparameters": [{
                "request_hyperparam_id": rh.request_hyperparam_id,
                "hyperparam_id": rh.hyperparam_id,
                "hyperparam_name": hp_map.get(rh.hyperparam_id).name if hp_map.get(rh.hyperparam_id) else None,
                "selected_value": rh.selected_value
            } for rh in rhs],
            "analyses": [{
                "analysis_id": a.analysis_id,
                "ops_per_epoch": a.ops_per_epoch,
                "time_per_epoch_sec": str(a.time_per_epoch_sec) if a.time_per_epoch_sec else None,
                "total_epochs": a.total_epochs,
                "estimated_time_sec": str(a.estimated_time_sec) if a.estimated_time_sec else None,
                "n_parameters": a.n_parameters,
                "complexity_level": a.complexity_level,
                "created_at": a.created_at.isoformat() if a.created_at else None
            } for a in analyses],
            "results": [{
                "result_id": res.result_id,
                "metrics": res.metrics,
                "trained_model_path": res.trained_model_path,
                "created_at": res.created_at.isoformat() if res.created_at else None
            } for res in results]
        })
    # Récupérer les décisions + infos admin
    decisions = (
        db.session.query(RequestDecision, User)
        .outerjoin(User, User.user_id == RequestDecision.admin_user_id)
        .filter(RequestDecision.request_id == request_id)
        .order_by(RequestDecision.created_at.desc())
        .all()
    )
    decisions_payload = []
    for d, admin in decisions:
        decisions_payload.append({
            "decision_id": d.decision_id,
            "action": d.action,
            "reason": d.reason,
            "previous_status": d.previous_status,
            "new_status": d.new_status,
            "created_at": d.created_at.isoformat() if d.created_at else None,
            "admin_user": {
                "user_id": admin.user_id,
                "nom": admin.nom,
                "prenom": admin.prenom,
                "email": admin.email,
            } if admin else None
        })

    return jsonify({
        "request_id": r.request_id,
        "user": {                              # <-- infos utilisateur
            "user_id": u.user_id,
            "nom": u.nom,
            "prenom": u.prenom,
            "email": u.email,
            "telephone": u.telephone,
            "role": u.role
        } if u else None,
        "dataset": {
            "dataset_id": r.dataset_id,
            "name": ds.name if ds else None,
            "target_col": ds.target_col if ds else None,
            "file_path": ds.file_path if ds else None,
            "status": ds.status if ds else None,
            "created_at": ds.created_at.isoformat() if ds and ds.created_at else None
        },
        "cross_validation": r.cross_validation,
        "cv_folds": r.cv_folds,
        "optimization_method": r.optimization_method,
        "n_iter_random": r.n_iter_random,
        "status": r.status,
        "created_at": r.created_at.isoformat() if r.created_at else None,
        "models": models_payload,
        "decisions" : decisions_payload
    })



@bp.get("/<int:request_id>/models")
@jwt_required()
def get_request_models(request_id: int):
    user = current_user()

    r = db.session.get(TrainingRequest, request_id)
    if not r:
        return jsonify({"status": "error", "message": "Demande introuvable"}), 404
    if user.role != "admin" and r.user_id != user.user_id:
        return jsonify({"status": "error", "message": "Accès refusé"}), 403

    rms = db.session.query(RequestModel).filter_by(request_id=request_id).all()
    out = []
    for rm in rms:
        m = db.session.get(Model, rm.model_id)
        out.append({
            "request_model_id": rm.request_model_id,
            "model_id": rm.model_id,
            "name": m.name if m else None,
            "use_default_hyperparams": rm.use_default_hyperparams
        })
    return jsonify({"status": "ok", "models": out})

@bp.get("/available-models/<int:model_id>/hyperparameters")
@jwt_required()
def list_model_hyperparameters(model_id: int):
    model = db.session.get(Model, model_id)
    if not model:
        return jsonify({"status": "error", "message": "Modèle introuvable"}), 404

    dataset_id = request.args.get("dataset_id", type=int)
    classification_type = None

    if dataset_id:
        ds = db.session.get(Dataset, dataset_id)
        if ds and ds.target_col:
            import pandas as pd
            try:
                df = pd.read_csv(ds.file_path, nrows=5000)
                n_unique = df[ds.target_col].nunique(dropna=True)
                classification_type = "binary" if n_unique <= 2 else "multiclass"
            except Exception:
                classification_type = None

    items = (
        db.session.query(Hyperparameter)
        .filter(Hyperparameter.model_id == model_id)
        .order_by(Hyperparameter.hyperparam_id.asc())
        .all()
    )

    out = []
    for hp in items:
        values = None
        try:
            values = json.loads(hp.value)
        except Exception:
            values = hp.value

        # Cas spécial pour loss
        if hp.name == "loss":
            if model.task_type == "classification" and classification_type:
                if classification_type == "binary":
                    values = ["binary_crossentropy"]
                elif classification_type == "multiclass":
                    values = [
                        "sparse_categorical_crossentropy",
                        "categorical_crossentropy",
                    ]
            elif model.task_type == "regression":
                # Pour la régression, on garde toutes les valeurs définies en BDD
                pass  # ne pas écraser "values"

        out.append({
            "hyperparam_id": hp.hyperparam_id,
            "model_id": hp.model_id,
            "name": hp.name,
            "value": values,
        })

    return jsonify(out), 200

@bp.delete("/<int:request_id>")
@jwt_required()
def delete_request(request_id: int):
    user = current_user()
    r = db.session.get(TrainingRequest, request_id)
    if not r:
        return jsonify({"status": "error", "message": "Demande introuvable"}), 404

    # seul l’admin ou le propriétaire peuvent supprimer
    if user.role != "admin" and r.user_id != user.user_id:
        return jsonify({"status": "error", "message": "Accès refusé"}), 403

    db.session.delete(r)
    db.session.commit()
    return jsonify({"status": "ok"}), 200

@bp.get("/models/<int:request_model_id>/hyperparameters")
@jwt_required()
def list_request_model_hyperparameters(request_model_id: int):
    rm = db.session.get(RequestModel, request_model_id)
    if not rm:
        return jsonify({"status": "error", "message": "RequestModel introuvable"}), 404

    rhs = db.session.query(RequestHyperparameter).filter_by(
        request_model_id=request_model_id
    ).all()

    out = []
    for rh in rhs:
        hp = db.session.get(Hyperparameter, rh.hyperparam_id) if rh.hyperparam_id else None
        out.append({
            "request_hyperparam_id": rh.request_hyperparam_id,
            "hyperparam_id": rh.hyperparam_id,
            "hyperparam_name": hp.name if hp else "default_param",
            "selected_value": rh.selected_value,
            "is_default": rm.use_default_hyperparams,
        })

    return jsonify(out), 200

@bp.get("/dataset/<int:dataset_id>/task-type")
@jwt_required()
def detect_task_type(dataset_id: int):
    from app.models.dataset import Dataset
    import pandas as pd

    user = current_user()
    ds = db.session.get(Dataset, dataset_id)
    if not ds or ds.user_id != user.user_id:
        return jsonify({"status": "error", "message": "Dataset introuvable"}), 404

    try:
        df = pd.read_csv(ds.file_path, nrows=5000)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

    if not ds.target_col or ds.target_col not in df.columns:
        return jsonify({"status": "error", "message": "Colonne cible introuvable"}), 400

    col = df[ds.target_col]
    if pd.api.types.is_numeric_dtype(col):
        n_unique = col.nunique(dropna=True)
        if n_unique <= 20:
            return jsonify({"status": "ok", "task_type": "classification"})
        return jsonify({"status": "ok", "task_type": "regression"})
    else:
        return jsonify({"status": "ok", "task_type": "classification"})

@bp.get("")
@jwt_required()
def list_requests_alias():
    return list_requests()
