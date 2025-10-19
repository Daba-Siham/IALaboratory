# app/routes/users.py
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app.routes import admin_required
from app.extensions import db
from app.models.user import User
from app.schemas.common import PaginationSchema
from marshmallow import ValidationError

from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models.dataset import Dataset
from app.models.training import RequestModel, TrainingRequest, TrainingResult
from app.models.payments import Invoice
from app.models.model_defs import Model 
from app.models.notifications import Notification

bp = Blueprint("users_admin", __name__)


@bp.get("/")
@admin_required
def list_users():
    try:
        params = PaginationSchema().load(request.args)
    except ValidationError as e:
        return jsonify({"status": "error", "errors": e.messages}), 400

    q = db.session.query(User).order_by(User.user_id.asc())
    page = params["page"]
    page_size = params["page_size"]
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return jsonify({
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "user_id": u.user_id,
                "nom": u.nom,
                "prenom": u.prenom,
                "telephone": u.telephone,
                "email": u.email,
                "role": u.role,
                "status": u.status, 
                "created_at": u.created_at.isoformat() if u.created_at else None
            } for u in items
        ]
    })


@bp.post("/")
@admin_required
def create_user():
    data = request.get_json() or {}
    required = ["nom", "prenom", "email", "password", "role"]
    for f in required:
        if f not in data:
            return jsonify({"status": "error", "message": f"'{f}' requis"}), 400

    if db.session.query(User).filter_by(email=data["email"]).first():
        return jsonify({"status": "error", "message": "Email déjà utilisé"}), 409
    
    u = User(
        nom=data["nom"],
        prenom=data["prenom"],
        telephone=data.get("telephone"),
        email=data["email"],
        role=data.get("role", "user"),
        status="accepted"
    )
    u.set_password(data["password"])   

    db.session.add(u)
    db.session.commit()
    return jsonify({"status": "ok", "user_id": u.user_id}), 201


@bp.put("/<int:user_id>")
@admin_required
def update_user(user_id: int):
    u = db.session.get(User, user_id)
    if not u:
        return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 404

    data = request.get_json() or {}

    # email unique
    new_email = data.get("email")
    if new_email and new_email != u.email:
        if db.session.query(User).filter(User.email == new_email, User.user_id != u.user_id).first():
            return jsonify({"status": "error", "message": "Email déjà utilisé"}), 409
        u.email = new_email

    if "nom" in data:
        u.nom = data["nom"]
    if "prenom" in data:
        u.prenom = data["prenom"]
    if "telephone" in data:
        u.telephone = data["telephone"]
    if "role" in data:
        u.role = data["role"]
    if "password" in data and data["password"]:
        u.set_password(data["password"])   # ✅ toujours utiliser la méthode du modèle

    db.session.commit()
    return jsonify({"status": "ok"})


@bp.delete("/<int:user_id>")
@admin_required
def delete_user(user_id: int):
    u = db.session.get(User, user_id)
    if not u:
        return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 404
    db.session.delete(u)
    db.session.commit()
    return jsonify({"status": "ok"})


@bp.get("/me/stats")
@jwt_required()
def user_stats():
    user_id = get_jwt_identity()

    # Nombre de datasets créés
    datasets_count = db.session.query(Dataset).filter_by(user_id=user_id).count()

    # Nombre de requêtes d’entraînement
    training_requests_count = db.session.query(TrainingRequest).filter_by(user_id=user_id).count()

    # Nombre de modèles entraînés
    trained_models_count = (
        db.session.query(TrainingResult)
        .join(TrainingRequest, TrainingResult.request_model_id == TrainingRequest.request_id)
        .filter(TrainingRequest.user_id == user_id)
        .count()
    )

    # Nombre de factures
    invoices_count = db.session.query(Invoice).filter_by(user_id=user_id).count()

    # Les 5 derniers datasets
    recent_datasets = [
        {
            "name": d.name,
            "status": d.status,
            "created_at": d.created_at.isoformat() if d.created_at else None,
        }
        for d in db.session.query(Dataset)
            .filter_by(user_id=user_id)
            .order_by(Dataset.created_at.desc())
            .limit(5)
    ]

    # Les 5 dernières requêtes d’entraînement
    recent_trainings = []
    trainings = (
        db.session.query(TrainingRequest)
        .filter_by(user_id=user_id)
        .order_by(TrainingRequest.created_at.desc())
        .limit(5)
        .all()
    )

    for t in trainings:
        dataset = db.session.get(Dataset, t.dataset_id)
        # récupérer les modèles liés
        rms = db.session.query(RequestModel).filter_by(request_id=t.request_id).all()
        model_names = []
        for rm in rms:
            m = db.session.query(Model).get(rm.model_id)
            if m:
                model_names.append(m.name)

        recent_trainings.append({
            "status": t.status,
            "created_at": t.created_at.isoformat() if t.created_at else None,
            "dataset_name": dataset.name if dataset else None,
            "models": model_names,
        })

    return jsonify({
        "datasets_count": datasets_count,
        "training_requests_count": training_requests_count,
        "trained_models_count": trained_models_count,
        "invoices_count": invoices_count,
        "recent_datasets": recent_datasets,
        "recent_trainings": recent_trainings,
    })


@bp.post("/payments/<int:invoice_id>/pay")
@jwt_required()
def pay_invoice(invoice_id):
    inv = db.session.get(Invoice, invoice_id)
    if not inv:
        return jsonify({"error": "Facture introuvable"}), 404

    if inv.status == "paid":
        return jsonify({"message": "Déjà payée"}), 400

    inv.status = "paid"
    tr = db.session.get(TrainingRequest, inv.request_id)
    tr.status = "accepted"

    notif = Notification(
        user_id=tr.user_id,
        request_id=tr.request_id,
        type="payment_confirmed",
        message=f"Votre paiement de {inv.amount_total} {inv.currency} a bien été reçu."
    )
    db.session.add(notif)
    db.session.commit()

    return jsonify({"status": "ok", "message": "Paiement confirmé"})
