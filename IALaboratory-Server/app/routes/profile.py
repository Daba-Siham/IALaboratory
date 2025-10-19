# app/routes/profile.py
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from app.routes import current_user
from app.extensions import db

bp = Blueprint("profile", __name__, url_prefix="/api/users")

@bp.get("/me")
@jwt_required()
def get_me():
    u = current_user()
    if not u:
        return jsonify({"status": "error", "message": "Non authentifié"}), 401

    return jsonify({
        "user_id": u.user_id,
        "nom": u.nom,
        "prenom": u.prenom,
        "email": u.email,
        "telephone": u.telephone,
        "role": u.role,
        "created_at": u.created_at.isoformat() if u.created_at else None
    })

@bp.put("/me")
@jwt_required()
def update_me():
    u = current_user()
    if not u:
        return jsonify({"status": "error", "message": "Non authentifié"}), 401

    data = request.get_json() or {}
    if "nom" in data: u.nom = data["nom"]
    if "prenom" in data: u.prenom = data["prenom"]
    if "telephone" in data: u.telephone = data["telephone"]
    if "email" in data: u.email = data["email"]

    db.session.commit()
    return jsonify({"status": "ok"})
