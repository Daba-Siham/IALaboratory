# app/routes/admin.py
from decimal import Decimal
from flask import Blueprint, request, jsonify, current_app
from app.routes import admin_required
from app.extensions import db
from app.models.payments import Invoice
from app.models.notifications import Notification
from app.models.decisions import RequestDecision

from sqlalchemy.orm import joinedload
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.models.user import User
from werkzeug.security import check_password_hash, generate_password_hash


from app.models.training import RequestAnalysis, TrainingRequest, RequestModel
from app.models.dataset import Dataset, InfoDataset
from app.services.analysis_service import estimate_training_analysis_for_request_model
from app.services.training_service import build_param_config_for_request_model
from app.config import COST_PER_SEC
from datetime import datetime, timezone
from app.models.payments import Invoice
from app.services.training_service import run_training_request
from app.services.pricing_service import estimate_cost_from_request



bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@bp.post("/requests/<int:request_id>/decide")
@admin_required
def decide_request(request_id: int):
    """
    Action d'admin sur une demande:
      action ∈ {accept, reject, request_payment}
      reason (texte)
      amount, currency (si request_payment)
    Effets :
      - update status de TrainingRequest
      - crée RequestDecision (trace)
      - crée Notification à l'utilisateur
      - (optionnel) crée Invoice si paiement demandé
    """
    tr = db.session.get(TrainingRequest, request_id)
    if not tr:
        return jsonify({"status": "error", "message": "Demande introuvable"}), 404

    payload = request.get_json() or {}
    action = payload.get("action")
    reason = payload.get("reason")
    

    prev_status = tr.status
    notif_type = "info"

    if action == "accept":
        try:
            tr.status = "accepted"
            notif_type = "request_accepted"

            analyses = db.session.query(RequestAnalysis).join(RequestModel).filter(
                RequestModel.request_id == tr.request_id
            ).all()
            total_seconds = sum(int(a.estimated_time_sec or 0) for a in analyses)

            n = Notification(
                user_id=tr.user_id,
                request_id=tr.request_id,
                admin_user_id=get_jwt_identity(),  # ⚡️ l’admin courant
                type="request_accepted",
                message=f"Votre demande sur le dataset « {tr.dataset.name} » a été acceptée. "
                f"Temps estimé ≈ {total_seconds//60} min."
            )
            db.session.add(n)
            db.session.commit()

            run_training_request(tr.request_id)
        except Exception as e:
            current_app.logger.exception(f"Erreur dans decide_request accept: {e}")
            return jsonify({"status": "error", "message": str(e)}), 500


    elif action == "reject":
        tr.status = "rejected"
        notif_type = "request_rejected"

        n = Notification(
            user_id=tr.user_id,
            request_id=tr.request_id,
            type="request_rejected",
            message=reason or f"Votre demande #{tr.request_id} a été rejetée."
        )
        db.session.add(n)

    elif action == "request_payment":
        analyses = db.session.query(RequestAnalysis).join(RequestModel).filter(
            RequestModel.request_id == tr.request_id
        ).all()
        total_seconds = sum(Decimal(a.estimated_time_sec or 0) for a in analyses)

        amount = payload.get("amount")
        if amount is None:
            amount = sum(estimate_cost_from_request(a) for a in analyses)
            if amount == 0:
                amount = estimate_cost_from_request(
                    type("tmp", (), {"estimated_time_sec": 60})()
                )

        currency = (payload.get("currency") or "MAD").upper()
        amount = Decimal(str(amount)).quantize(Decimal("0.0001"))

        inv = Invoice(
            request_id=tr.request_id,
            user_id=tr.user_id,
            currency=currency,
            amount_total=amount,
            status="open",
            description=payload.get("description") or "Frais d'entraînement",
        )
        db.session.add(inv)

        tr.status = "payment_requested"
        notif_type = "payment_required"

        n = Notification(
            user_id=tr.user_id,
            request_id=tr.request_id,
            type="payment_required",
            message=f"Un paiement de {amount} {currency} est requis avant l’entraînement."
        )
        db.session.add(n)

    else:
        return jsonify({"status": "error", "message": "Action inconnue"}), 400

    admin_id = get_jwt_identity()
    # Trace de décision
    dec = RequestDecision(
        request_id=tr.request_id,
        admin_user_id=admin_id,
        action=action,
        reason=reason,
        previous_status=prev_status,
        new_status=tr.status,
        payload=payload,
        created_at=datetime.now(timezone.utc)
    )
    db.session.add(dec)

    db.session.commit()

    resp = {"status": "ok", "new_status": tr.status}
    if action == "request_payment":
        resp["amount_total"] = float(inv.amount_total)
        resp["currency"] = inv.currency

    return jsonify(resp)




COST_PER_MIN = 0.02  # € par minute (exemple)

@bp.get("/requests/<int:request_id>/analysis")
def admin_request_analysis(request_id: int):
    tr = db.session.query(TrainingRequest).options(joinedload(TrainingRequest.request_models)).get(request_id)
    if not tr:
        return jsonify({"error":"TrainingRequest not found"}), 404

    ds = db.session.get(Dataset, tr.dataset_id)
    info = db.session.query(InfoDataset).filter_by(dataset_id=tr.dataset_id).order_by(InfoDataset.info_id.desc()).first()

    result = {
        "request_id": tr.request_id,
        "dataset": {
            "dataset_id": ds.dataset_id,
            "name": ds.name,
            "target_col": ds.target_col,
            "status": ds.status,
            "n_rows": info.n_rows if info else None,
            "n_columns": info.n_columns if info else None,
        },
        "models": [],
    }

    for rm in tr.request_models:
        cfg = build_param_config_for_request_model(rm, tr.optimization_method, classification_type=("binary" if rm.model.task_type=="classification" else None))
        est = estimate_training_analysis_for_request_model(
            request_model_id=rm.request_model_id,
            param_config=cfg,
            search_type=(tr.optimization_method or "none"),
            classification_type=("binary" if rm.model.task_type=="classification" else "regression"),
            use_cv=bool(tr.cross_validation),
            cv=tr.cv_folds,
            n_iter_random=tr.n_iter_random,
        )
        minutes = (est.estimated_time_sec or 0.0) / 60.0
        cost = round(minutes * COST_PER_MIN, 4)
        result["models"].append({
            "request_model_id": rm.request_model_id,
            "model_name": rm.model.name,
            "task_type": rm.model.task_type,
            "param_config": cfg,
            "estimated_time_sec": est.estimated_time_sec,
            "estimated_cost": cost,
            "complexity": est.complexity_level,
        })

    return jsonify(result), 200


@bp.get("/pricing")
@admin_required
def get_pricing():
    return jsonify({"cost_per_sec": COST_PER_SEC})

@bp.post("/pricing")
@admin_required
def update_pricing():
    data = request.get_json() or {}
    new_val = data.get("cost_per_sec")
    try:
        new_val = float(new_val)
        if new_val <= 0:
            raise ValueError
    except Exception:
        return jsonify({"status": "error", "message": "Valeur invalide"}), 400
    # ⚠️ Ici tu peux le stocker en DB dans une table Settings
    # pour simplifier on l'écrase dans config globale
    global COST_PER_SEC
    COST_PER_SEC = new_val
    return jsonify({"status": "ok", "cost_per_sec": COST_PER_SEC})

@bp.put("/users/<int:user_id>/status")
@jwt_required()
def update_user_status(user_id):
    current = db.session.get(User, get_jwt_identity())
    if not current or current.role != "admin":
        return jsonify({"status": "error", "message": "Accès refusé"}), 403

    payload = request.get_json() or {}
    new_status = payload.get("status")

    if new_status not in {"accepted", "rejected"}:
        return jsonify({"status": "error", "message": "Statut invalide"}), 400

    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 404

    old_status = user.status
    user.status = new_status
    db.session.commit()

    return jsonify({
        "status": "ok",
        "user_id": user.user_id,
        "old_status": old_status,
        "new_status": new_status
    }), 200
