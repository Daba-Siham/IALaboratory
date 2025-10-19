# app/routes/admin_defaults.py
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app.routes import admin_required
from app.extensions import db
from app.models.model_defs import (
    Model, Hyperparameter,
    DefaultHyperparamSet, DefaultHyperparameter
)

bp = Blueprint("admin_defaults", __name__) 

@bp.get("/models")
@jwt_required()
@admin_required
def list_models():
    models = db.session.query(Model).all()
    out = []
    for m in models:
        sets = db.session.query(DefaultHyperparamSet).filter_by(model_id=m.model_id).all()
        out.append({
            "model_id": m.model_id,
            "name": m.name,
            "task_type": m.task_type,
            "sets": [{
                "set_id": s.set_id,
                "task_type": s.task_type,
                "classification_type": s.classification_type,
                "optimization_method": s.optimization_method,
                "description": s.description,
            } for s in sets]
        })
    return jsonify(out), 200

@bp.get("/sets/<int:set_id>")
@jwt_required()
@admin_required
def get_set_details(set_id: int):
    s = db.session.get(DefaultHyperparamSet, set_id)
    if not s:
        return jsonify({"status":"error","message":"Set introuvable"}), 404
    params = db.session.query(DefaultHyperparameter).filter_by(set_id=set_id).all()
    return jsonify({
        "set_id": s.set_id,
        "model_id": s.model_id,
        "task_type": s.task_type,
        "classification_type": s.classification_type,
        "optimization_method": s.optimization_method,
        "description": s.description,
        "params": [{"default_id": p.default_id, "name": p.name, "default_value": p.default_value} for p in params]
    }), 200

@bp.post("/sets/<int:set_id>")
@jwt_required()
@admin_required
def update_set(set_id: int):
    s = db.session.get(DefaultHyperparamSet, set_id)
    if not s:
        return jsonify({"status":"error","message":"Set introuvable"}), 404

    raw = request.get_json(force=True) or {}
    params = raw.get("params", [])
    desc = raw.get("description")

    db.session.query(DefaultHyperparameter).filter_by(set_id=set_id).delete()

    for p in params:
        db.session.add(DefaultHyperparameter(
            set_id=set_id,
            name=p["name"],
            default_value=str(p.get("default_value", ""))  # stocké en texte (JSON autorisé)
        ))

    if desc is not None:
        s.description = desc

    db.session.commit()
    return jsonify({"status":"ok"}), 200

@bp.get("/catalog/<int:model_id>/<int:set_id>")
@jwt_required()
@admin_required
def get_hyperparam_catalog(model_id: int, set_id: int):
    rows = db.session.query(Hyperparameter).filter_by(model_id=model_id).all()
    model = db.session.get(Model, model_id)
    s = db.session.get(DefaultHyperparamSet, set_id)

    if not model or not s:
        return jsonify({"status": "error", "message": "Model ou Set introuvable"}), 404

    def normalize_values(val):
        if isinstance(val, list):
            return [str(v).lower() if isinstance(v, bool) else v for v in val]
        return val

    out = {}
    for r in rows:
        try:
            import json
            val = json.loads(r.value)
        except Exception:
            val = r.value

        if not isinstance(val, list):
            val = [val]
        val = normalize_values(val)

        # --- Cas spécial LOSS ---
        if r.name == "loss":
            if model.task_type == "classification":
                if s.classification_type == "binary":
                    val = ["binary_crossentropy"]
                elif s.classification_type == "multi":
                    val = ["sparse_categorical_crossentropy", "categorical_crossentropy"]
            # sinon régression : pas de modif

        out[r.name] = val

    return jsonify(out)
