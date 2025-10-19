# app/routes/admin_profile.py
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.security import check_password_hash, generate_password_hash
from app.extensions import db
from app.models.user import User

bp = Blueprint("admin_profile", __name__)

@bp.post("/update")
@jwt_required()
def update_profile():
    uid = get_jwt_identity()
    user = db.session.get(User, uid)
    if not user:
        return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 404
    
    data = request.get_json() or {}

    # Vérifier mot de passe si on veut le changer
    if data.get("newPassword"):
        if not data.get("currentPassword"):
            return jsonify({"status": "error", "message": "Mot de passe actuel requis"}), 400
        if not user.check_password(data["currentPassword"]):
            return jsonify({"status": "error", "message": "Mot de passe actuel incorrect"}), 400
        user.set_password(data["newPassword"])

    # Mettre à jour les autres champs
    user.nom = data.get("nom", user.nom)
    user.prenom = data.get("prenom", user.prenom)
    user.email = data.get("email", user.email)
    user.telephone = data.get("telephone", user.telephone)

    db.session.commit()

    return jsonify({
        "status": "success",
        "user": {
            "user_id": user.user_id,
            "nom": user.nom,
            "prenom": user.prenom,
            "email": user.email,
            "telephone": user.telephone,
            "role": user.role,
            "created_at": user.created_at.isoformat() if user.created_at else None,
        }
    })
