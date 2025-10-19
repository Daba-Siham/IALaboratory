# app/routes/notifications.py
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.routes import admin_required, current_user
from app.extensions import db
from app.models.notifications import Notification
from app.schemas.notifications import (
    NotificationCreateSchema,
    NotificationMarkReadSchema,
    NotificationSchema,
)
from app.schemas.common import PaginationSchema
from marshmallow import ValidationError
from app.models.user import User


bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


@bp.get("/")
@jwt_required()
def list_notifications():
    try:
        user = current_user()
        if not user:
            return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 401

        # Admin => tout, sinon seulement les siennes
        q = db.session.query(Notification).order_by(Notification.created_at.desc())
        if user.role != "admin":
            q = q.filter(Notification.user_id == user.user_id)

        items = q.limit(100).all()
        out = []
        for n in items:
            out.append({
                "notification_id": n.notification_id,
                "user_id": n.user_id,
                "admin_user_id": getattr(n, "admin_user_id", None),
                "request_id": getattr(n, "request_id", None),
                "type": getattr(n, "type", None),
                "message": getattr(n, "message", None),
                "is_read": bool(getattr(n, "is_read", False)),
                "created_at": n.created_at.isoformat() if getattr(n, "created_at", None) else None
            })
        return jsonify(out), 200
    except Exception as e:
        db.session.rollback()
        print("ERROR /api/notifications:", repr(e))
        # Renvoie au moins une liste vide pour que l'UI ne plante pas
        return jsonify({"status": "error", "message": "Internal server error"}), 500

@bp.post("/")
@admin_required
def create_notification():
    data = NotificationCreateSchema().load(request.get_json() or {})
    n = Notification(
        user_id=data["user_id"],
        request_id=data.get("request_id"),
        type=data["type"],
        message=data["message"],
    )
    db.session.add(n)
    db.session.commit()
    return jsonify(NotificationSchema().dump(n)), 201


@bp.patch("/<int:notification_id>/read")
@jwt_required()
def mark_read(notification_id: int):
    user = current_user()
    if not user:
        return jsonify({"status": "error", "message": "Unauthorized"}), 401
    n = db.session.query(Notification).filter(
        Notification.notification_id == notification_id,
        Notification.user_id == user.user_id
    ).first()
    if not n:
        return jsonify({"status": "error", "message": "Notification introuvable"}), 404

    data = request.get_json() or {}
    is_read = bool(data.get("is_read", True))
    n.is_read = is_read
    db.session.commit()
    return jsonify({"status": "ok"})

# Alias POST pour coller à ton front
@bp.post("/<int:notification_id>/read")
@jwt_required()
def mark_read_post(notification_id: int):
    return mark_read(notification_id)

@bp.route("/unread", methods=["GET"])
@jwt_required()
def list_unread_notifications():
    user_id = get_jwt_identity()
    notifs = (
        db.session.query(Notification)
        .filter_by(user_id=user_id, is_read=False)
        .order_by(Notification.created_at.desc())
        .all()
    )

    return jsonify([
        {
            "notification_id": n.notification_id,
            "message": n.message,
            "type": n.type,
            "request_id": n.request_id,
            "created_at": n.created_at.isoformat(),
            "is_read": n.is_read,
        }
        for n in notifs
    ])

@bp.route("/<int:notification_id>/read", methods=["POST"])
@jwt_required()
def mark_as_read(notification_id):
    user_id = get_jwt_identity()
    notif = (
        db.session.query(Notification)
        .filter_by(notification_id=notification_id, user_id=user_id)
        .first()
    )
    if not notif:
        return jsonify({"error": "Notification introuvable"}), 404

    notif.is_read = True
    db.session.commit()

    return jsonify({"success": True})
