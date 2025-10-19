# app/routes/auth.py
import secrets
from datetime import datetime, timedelta, timezone

from flask import Blueprint, request, jsonify, current_app
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity, decode_token
)

from app.extensions import db
from app.models.user import User
from app.models.decisions import PasswordReset

# (Facultatif si tu veux valider les payloads – sinon tu peux retirer ces imports)
from app.schemas.auth import (
    ForgotPasswordSchema,
    ResetPasswordSchema,
    UpdateProfileSchema,
)

bp = Blueprint("auth", __name__)

def _json_error(message, code=400, errors=None):
    payload = {"status": "error", "message": message}
    if errors:
        payload["errors"] = errors
    return jsonify(payload), code

# Helper robuste pour convertir l’identity en User
# def _current_user_from_identity():
#     uid = get_jwt_identity()
#     if uid is None:
#         return None
#     # Essayer comme entier (PK)
#     try:
#         u = db.session.get(User, int(uid))
#         if u:
#             return u
#     except (TypeError, ValueError):
#         pass
#     # Sinon, tenter comme email
#     return User.query.filter_by(email=str(uid)).first()

def _current_user_from_identity():
    uid = get_jwt_identity()
    if uid is None:
        return None
    try:
        return db.session.get(User, int(uid))
    except (TypeError, ValueError):
        return None
# ---------- AUTH DE BASE (attendu par les tests) ----------

@bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password")

    if not email or not password:
        return _json_error("email et password sont requis", 400)

    existing = User.query.filter_by(email=email).first()
    if existing:
        return jsonify({"status": "success", "message": "Déjà inscrit"}), 200

    role = (data.get("role") or "user").strip()
    status = "pending" if role == "user" else "active"

    user = User(
        email=email,
        password_hash=generate_password_hash(password),
        role=role,
        nom=data.get("nom"),
        prenom=data.get("prenom"),
        telephone=data.get("telephone"),
        status=status
    )

    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"status": "success", "message": "Déjà inscrit"}), 200

    return jsonify({
        "status": "success",
        "message": "Utilisateur créé" if status == "active" else "Compte en attente de validation par un administrateur"
    }), 201

@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password")

    if not email or not password:
        return _json_error("email et password sont requis", 400)

    user = User.query.filter_by(email=email).first()
    if not user:
        return _json_error("Identifiants invalides", 401)

    status = (user.status or "").strip().lower()
    if user.role != "admin" and status != "accepted":
        return jsonify({
            "status": "error",
            "message": f"Votre compte est en attente de validation par un administrateur (status={status})"
        }), 403
    
    if not user.password_hash or not check_password_hash(user.password_hash, password):
        return _json_error("Identifiants invalides", 401)

    identity = str(getattr(user, "id", None) or getattr(user, "user_id", None))
    claims = {"role": user.role}
    access  = create_access_token(identity=identity, additional_claims=claims)
    refresh = create_refresh_token(identity=identity, additional_claims=claims)

    return jsonify({"status": "success", "access_token": access, "refresh_token": refresh}), 200


@bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    identity = get_jwt_identity()  # string (puisqu'on a forcé au login)
    access = create_access_token(identity=identity)
    return jsonify({"status": "success", "access_token": access}), 200


# ---------- FONCTIONS SUPPLÉMENTAIRES (on les garde) ----------

@bp.post("/forgot")
def forgot():
    data = request.get_json() or {}
    email = (data.get("email") or "").strip().lower()
    if not email:
        return jsonify({"status": "ok"})

    user = db.session.query(User).filter_by(email=email).first()
    if not user:
        return jsonify({"status": "ok"})

    uid = getattr(user, "user_id", None) or getattr(user, "id", None)
    if uid is None:
        current_app.logger.error("User sans identifiant (ni user_id ni id)")
        return jsonify({"status": "ok"})

    token = secrets.token_urlsafe(48)
    code = f"{secrets.randbelow(999999):06d}"

    pr = PasswordReset(
        user_id=uid,
        token=token,
        code=code,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
    )
    db.session.add(pr)
    db.session.commit()

    try:
        from app.utils.mailer import send_password_reset
        reset_link = f"{request.host_url.rstrip('/')}/reset-password?token={token}"
        send_password_reset(to_email=user.email, reset_link=reset_link, code=code)
    except Exception as e:
        current_app.logger.exception(f"Erreur d'envoi email à {user.email}: {e}")

    # ✅ utile en dev pour tester rapidement dans le navigateur
    if current_app.debug:
        return jsonify({"status": "ok", "debug_code": code})

    return jsonify({"status": "ok"})


@bp.post("/reset")
def reset():
    try:
        payload = request.get_json(silent=True) or {}
        token = (payload.get("token") or "").strip()
        code = (payload.get("code") or "").strip()
        new_password = payload.get("new_password")

        if not (token or code):
            return jsonify({"status": "error", "message": "token ou code requis"}), 400
        if not new_password:
            return jsonify({"status": "error", "message": "new_password requis"}), 400

        now = datetime.now(timezone.utc)
        q = db.session.query(PasswordReset).filter(
            or_(PasswordReset.token == token, PasswordReset.code == code)
        ).order_by(PasswordReset.created_at.desc())

        pr = q.first()
        if not pr:
            return jsonify({"status": "error", "message": "Demande introuvable"}), 404
        if pr.used_at is not None:
            return jsonify({"status": "error", "message": "Lien/code déjà utilisé"}), 400
        if pr.expires_at and pr.expires_at < now:
            return jsonify({"status": "error", "message": "Lien/code expiré"}), 400

        user = db.session.get(User, pr.user_id)
        if not user:
            return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 404

        user.password_hash = generate_password_hash(new_password)
        pr.used_at = now
        db.session.commit()
        return jsonify({"status": "ok"}), 200
    except Exception as e:
        current_app.logger.exception(f"/auth/reset unexpected error: {e}")
        return jsonify({"status": "error", "message": "Erreur interne"}), 500



@bp.get("/me")
@jwt_required()
def me():
    user = _current_user_from_identity()
    if not user:
        return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 404
    return jsonify({
        "user_id": getattr(user, "user_id", getattr(user, "id", None)),
        "nom": getattr(user, "nom", None),
        "prenom": getattr(user, "prenom", None),
        "telephone": getattr(user, "telephone", None),
        "email": user.email,
        "role": getattr(user, "role", None),
        "status": getattr(user, "status", None), 
        "created_at": user.created_at.isoformat() if getattr(user, "created_at", None) else None
    }), 200



@bp.put("/me")
@jwt_required()
def update_me():
    user = _current_user_from_identity()
    if not user:
        return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 404

    data = UpdateProfileSchema().load(request.get_json() or {})

    new_email = data.get("email")
    if new_email and new_email != user.email:
        exists = db.session.query(User).filter(
            User.email == new_email,
            User.user_id != getattr(user, "user_id", getattr(user, "id", None))
        ).first()
        if exists:
            return jsonify({"status": "error", "message": "Email déjà utilisé"}), 409
        user.email = new_email

    if "nom" in data: user.nom = data["nom"]
    if "prenom" in data: user.prenom = data["prenom"]
    if "telephone" in data: user.telephone = data["telephone"]
    if "password" in data:
        from app.utils.security import hash_password
        user.password = hash_password(data["password"])

    db.session.commit()
    return jsonify({"status": "ok"}), 200