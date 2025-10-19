# app/services/notifications_service.py
from __future__ import annotations

from typing import Optional, Dict, Any

from app.extensions import db
from app.models.notifications import Notification
from datetime import datetime, timezone
from app.models.user import User
from app.models.training import TrainingRequest
from app.models.dataset import Dataset

def send_notification(
    user_id: int,
    notif_type: str,
    message: str,
    request_id: Optional[int] = None,
    admin_user_id: Optional[int] = None,
) -> Notification:
    """Crée et retourne une notification."""
    n = Notification(
        user_id=user_id,
        admin_user_id=admin_user_id,
        request_id=request_id,
        type=notif_type,
        message=message,
    )
    db.session.add(n)
    db.session.commit()
    return n


def list_notifications(
    user_id: int,
    unread_only: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    """Liste paginée des notifications d’un utilisateur."""
    q = db.session.query(Notification).filter(Notification.user_id == user_id)
    if unread_only:
        q = q.filter(Notification.is_read.is_(False))

    total = q.count()
    items = (
        q.order_by(Notification.notification_id.desc())
         .offset((page - 1) * page_size)
         .limit(page_size)
         .all()
    )
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": items,
    }


def mark_notification_read(notification_id: int, user_id: int, is_read: bool = True) -> Notification:
    """Marque une notification comme lue (vérifie l’appartenance)."""
    n = db.session.query(Notification).filter(
        Notification.notification_id == notification_id,
        Notification.user_id == user_id
    ).first()
    if not n:
        raise ValueError("Notification introuvable.")
    n.is_read = bool(is_read)
    db.session.commit()
    return n


def create_notification(user_id: int, title: str, message: str, payload: dict = None):
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        payload=payload or {},
        created_at=datetime.now(timezone.utc),
        is_read=False
    )
    db.session.add(notif)
    db.session.commit()
    return notif
