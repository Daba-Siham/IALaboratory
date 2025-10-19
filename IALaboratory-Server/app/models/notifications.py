# app/models/notifications.py
from sqlalchemy import func, Index
from app.extensions import db


class Notification(db.Model):
    """
    Table: notifications
    (notification_id, user_id, admin_user_id, request_id, type, message, is_read, created_at)
    """
    __tablename__ = "notifications"

    notification_id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    admin_user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="SET NULL"), index=True)
    # request_id = db.Column(db.Integer, db.ForeignKey("training_requests.request_id", ondelete="SET NULL"), index=True)
    request_id = db.Column(db.Integer, nullable=True)

    type = db.Column(db.String(50), nullable=False)   # info, request_accepted, training_completed, payment_required, ...
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False)

    created_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relations simples
    user = db.relationship(
        "User",
        foreign_keys=[user_id],
        back_populates="notifications",
    )
    admin_user = db.relationship(
        "User",
        foreign_keys=[admin_user_id],
        back_populates="notifications_as_admin",
    )
    # request = db.relationship("TrainingRequest", foreign_keys=[request_id])

    # Index composés utiles pour l'UI (filtrage par user et non lus)
    __table_args__ = (
        Index("ix_notifications_user_unread", "user_id", "is_read"),
    )

    def __repr__(self) -> str:
        return f"<Notification id={self.notification_id} user={self.user_id} type={self.type} read={self.is_read}>"
