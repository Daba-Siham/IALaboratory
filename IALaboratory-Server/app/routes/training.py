# app/routes/training.py
import os
from pathlib import Path
from flask import Blueprint, request, jsonify, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.routes import admin_required, current_user

from app.schemas.training import (
    StartTrainingSchema,
    TrainingResultsQuerySchema,
    TrainingResultSchema,
    RequestAnalysisSchema,
    DownloadModelSchema,
)
from app.models.training import (
    TrainingRequest,
    RequestModel,
    TrainingResult,
    RequestAnalysis,
)
from app.services.training_service import  run_training_request


# Un SEUL blueprint
bp = Blueprint("training", __name__)

def _uid():
    claim = get_jwt_identity()
    try:
        return int(claim)
    except (TypeError, ValueError):
        return claim



@bp.get("/<int:request_id>/result")
@jwt_required()
def get_training_result(request_id: int):
    """Renvoie le dernier résultat d’entraînement pour une demande.
       Le payload contient toujours 'metrics' et 'model_path'."""
    tr = db.session.get(TrainingRequest, request_id)
    if not tr:
        return jsonify({"status": "error", "message": "Demande introuvable"}), 404

    uid = _uid()
    if tr.user_id != uid:
        return jsonify({"status": "error", "message": "Accès refusé"}), 403

    res = (
        db.session.query(TrainingResult)
        .join(RequestModel, RequestModel.request_model_id == TrainingResult.request_model_id)
        .filter(RequestModel.request_id == request_id)
        .order_by(TrainingResult.created_at.desc())
        .first()
    )

    payload = {
        "status": "ok",
        "request_id": request_id,
        "result_id": None,
        "metrics": {},
        "model_path": None,             # <- clé attendue par le test
        "trained_model_path": None,     # <- on garde aussi cet alias
        "created_at": None,
    }

    if res:
        payload.update({
            "result_id": res.result_id,
            "metrics": res.metrics or {},
            "model_path": res.trained_model_path,
            "trained_model_path": res.trained_model_path,
            "created_at": res.created_at.isoformat() if res.created_at else None,
        })

    return jsonify(payload), 200


@bp.get("/models/<int:request_model_id>/results")
@jwt_required()
def list_results_for_model(request_model_id: int):
    user = current_user()
    rm = db.session.get(RequestModel, request_model_id)
    if not rm:
        return jsonify({"status": "error", "message": "Modèle de demande introuvable"}), 404
    if user.role != "admin":
        tr = rm.training_request  # relation vers TrainingRequest
        if not tr or tr.user_id != user.user_id:
            return jsonify({"status": "error", "message": "Accès refusé"}), 403

    params = TrainingResultsQuerySchema().load(request.args)
    q = db.session.query(TrainingResult).filter(
        TrainingResult.request_model_id == request_model_id
    ).order_by(TrainingResult.result_id.desc())
    items = q.limit(params["limit"]).all()

    return jsonify(TrainingResultSchema(many=True).dump(items))

@bp.get("/models/<int:request_model_id>/analyses")
@jwt_required()
def list_analyses_for_model(request_model_id: int):
    user = current_user()
    rm = db.session.get(RequestModel, request_model_id)
    if not rm:
        return jsonify({"status": "error", "message": "Modèle de demande introuvable"}), 404
    if user.role != "admin":
        tr = rm.training_request  # relation vers TrainingRequest
        if not tr or tr.user_id != user.user_id:
            return jsonify({"status": "error", "message": "Accès refusé"}), 403

    items = db.session.query(RequestAnalysis).filter(
        RequestAnalysis.request_model_id == request_model_id
    ).order_by(RequestAnalysis.analysis_id.desc()).all()

    out = []
    for a in items:
        out.append({
            "analysis_id": a.analysis_id,
            "ops_per_epoch": a.ops_per_epoch,
            "time_per_epoch_sec": str(a.time_per_epoch_sec) if a.time_per_epoch_sec is not None else None,
            "total_epochs": a.total_epochs,
            "estimated_time_sec": str(a.estimated_time_sec) if a.estimated_time_sec is not None else None,
            "n_parameters": a.n_parameters,
            "complexity_level": a.complexity_level,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        })
    return jsonify(out), 200

@bp.get("/requests/<int:request_id>/results")
@jwt_required()
def list_results_for_request(request_id: int):
    user = current_user()
    tr = db.session.query(TrainingRequest).options(
        joinedload(TrainingRequest.request_models).joinedload(RequestModel.results)
    ).filter(TrainingRequest.request_id == request_id).first()

    if not tr:
        return jsonify({"status": "error", "message": "Demande introuvable"}), 404
    if user.role != "admin" and tr.user_id != user.user_id:
        return jsonify({"status": "error", "message": "Accès refusé"}), 403

    all_results = []
    out = []
    for rm in tr.request_models:
        results_payload = []
        for res in rm.results:
            results_payload.append({
                "result_id": res.result_id,
                "metrics": res.metrics,
                "trained_model_path": res.trained_model_path,
                "created_at": res.created_at.isoformat() if res.created_at else None,
                "is_best": False  # on met false par défaut
            })
            all_results.append((rm.model_id, res, results_payload[-1]))
        out.append({
            "request_model_id": rm.request_model_id,
            "model_id": rm.model_id,
            "results": results_payload
        })

    # 🔥 Choisir le meilleur résultat global (exemple simple : meilleure accuracy si classification)
    best_payload = None
    best_score = -float("inf")
    for model_id, res, payload in all_results:
        score = None
        if res.metrics:
            if "accuracy" in res.metrics:
                score = res.metrics["accuracy"]
            elif "r2" in res.metrics:
                score = res.metrics["r2"]
            elif "mse" in res.metrics:
                score = -res.metrics["mse"]
        if score is not None and score > best_score:
            best_score = score
            best_payload = payload

    if best_payload:
        best_payload["is_best"] = True

    return jsonify(out)

@bp.get("/download")
@jwt_required()
def download_model():
    data = DownloadModelSchema().load(request.args)
    res = db.session.get(TrainingResult, data["result_id"])
    if not res:
        return jsonify({"status": "error", "message": "Résultat introuvable"}), 404

    user = current_user()
    if user.role != "admin":
        tr = res.request_model.training_request
        if not tr or tr.user_id != user.user_id:
            return jsonify({"status": "error", "message": "Accès refusé"}), 403

    # 🔑 Correction : base_dir à la racine projet
    project_root = Path(__file__).resolve().parent.parent.parent
    storage_dir = project_root / "storage"

    model_path = Path(res.trained_model_path)
    if not model_path.is_absolute():
        model_path = storage_dir / model_path

    if not model_path.exists():
        return jsonify({
            "status": "error",
            "message": f"Fichier modèle introuvable: {model_path}"
        }), 404

    return send_file(model_path, as_attachment=True, download_name=model_path.name)

# Optionnel: endpoint “run” par request_id (équivalent à /start mais plus direct)
@bp.post("/requests/<int:request_id>/run")
@admin_required
def run_request(request_id: int):
    tr = db.session.get(TrainingRequest, request_id)
    if not tr:
        return jsonify({"error": "TrainingRequest not found"}), 404

    results = run_training_request(request_id)

    return jsonify({
        "status": "done",
        "request_id": request_id,
        "result_ids": [r.result_id for r in results]
    }), 200
