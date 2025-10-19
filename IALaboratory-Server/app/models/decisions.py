# app/models/decisions.py
from sqlalchemy import func, UniqueConstraint
from sqlalchemy.dialects.sqlite import JSON as SQLiteJSON
try:
    from app.models.sqltypes import JSONBCompat as PGJSON
    JSONType = PGJSON
except Exception:  # pragma: no cover
    JSONType = SQLiteJSON

from app.extensions import db


class RequestDecision(db.Model):
    """
    Table: requestDecisions
    (decision_id, request_id, admin_user_id, action, reason, previous_status, new_status, payload, created_at)
    """
    __tablename__ = "request_decisions"

    decision_id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey("training_requests.request_id", ondelete="CASCADE"), nullable=False, index=True)
    admin_user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="SET NULL"), index=True)

    action = db.Column(db.String(30), nullable=False)          # request_accepted/request_rejected/payment_requested/...
    reason = db.Column(db.Text)
    previous_status = db.Column(db.String(30))
    new_status = db.Column(db.String(30))
    payload = db.Column(JSONType)                              # ex: {"amount": 75, "currency": "EUR"}

    created_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), nullable=False)

    request = db.relationship("TrainingRequest", foreign_keys=[request_id])
    admin = db.relationship("User", foreign_keys=[admin_user_id])

    def __repr__(self) -> str:
        return f"<RequestDecision id={self.decision_id} req={self.request_id} action={self.action}>"


class PasswordReset(db.Model):
    """
    Table: passwordResets
    (reset_id, user_id, token, code, expires_at, used_at, created_at)
    - token UNIQUE (lien email)
    """
    __tablename__ = "password_resets"

    reset_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)

    token = db.Column(db.String(255), unique=True, nullable=False)  # lien sécurisé
    code = db.Column(db.String(10))                                 # OTP optionnel

    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    used_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), nullable=False)

    user = db.relationship("User", foreign_keys=[user_id])

    def __repr__(self) -> str:
        return f"<PasswordReset id={self.reset_id} user={self.user_id} used={self.used_at is not None}>"
