# app/models/payments.py
from sqlalchemy import func, UniqueConstraint, CheckConstraint
from sqlalchemy.dialects.sqlite import JSON as SQLiteJSON
try:
    # Postgres JSONB si dispo
    from app.models.sqltypes import JSONBCompat as PGJSON
    JSONType = PGJSON
except Exception:  # pragma: no cover
    JSONType = SQLiteJSON

from app.extensions import db


class Invoice(db.Model):
    """
    Table: invoices
    (invoice_id, request_id, user_id, currency, amount_total, status, due_at, description, created_at, updated_at)
    """
    __tablename__ = "invoices"

    invoice_id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey("training_requests.request_id", ondelete="SET NULL"), index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)

    currency = db.Column(db.String(10), nullable=False, default="MAD")
    amount_total = db.Column(db.Numeric(12, 2), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="open")  # draft/open/paid/canceled/expired
    due_at = db.Column(db.DateTime(timezone=True))
    description = db.Column(db.Text)

    created_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint("status IN ('draft','open','paid','canceled','expired')", name="ck_invoices_status"),
    )

    # Relations simples (pas de back_populates obligatoire)
    request = db.relationship("TrainingRequest", foreign_keys=[request_id])
    user = db.relationship("User", foreign_keys=[user_id])

    # Paiements
    payments = db.relationship("Payment", back_populates="invoice", lazy="dynamic", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Invoice id={self.invoice_id} req={self.request_id} user={self.user_id} status={self.status}>"


class Payment(db.Model):
    """
    Table: payments
    (payment_id, invoice_id, request_id, amount, currency, provider, provider_payment_id,
     client_secret, checkout_url, status, status_detail, paid_at, canceled_at, expires_at, created_at)
    """
    __tablename__ = "payments"

    payment_id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.invoice_id", ondelete="CASCADE"), nullable=False, index=True)
    request_id = db.Column(db.Integer, db.ForeignKey("training_requests.request_id", ondelete="SET NULL"), index=True)

    amount = db.Column(db.Numeric(12, 2), nullable=False)
    currency = db.Column(db.String(10), nullable=False, default="MAD")

    provider = db.Column(db.String(30), nullable=False)  # stripe/paypal/cmi/...
    provider_payment_id = db.Column(db.String(100), unique=True)  # identifiant côté PSP
    client_secret = db.Column(db.String(255))
    checkout_url = db.Column(db.Text)

    status = db.Column(db.String(30), nullable=False, default="pending")
    status_detail = db.Column(db.Text)

    paid_at = db.Column(db.DateTime(timezone=True))
    canceled_at = db.Column(db.DateTime(timezone=True))
    expires_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint("status IN ('pending','requires_action','succeeded','failed','canceled','refunded')",
                        name="ck_payments_status"),
    )

    # Relations
    invoice = db.relationship("Invoice", back_populates="payments", foreign_keys=[invoice_id])
    request = db.relationship("TrainingRequest", foreign_keys=[request_id])
    refunds = db.relationship("Refund", back_populates="payment", lazy="dynamic", cascade="all, delete-orphan")
    webhooks = db.relationship("PaymentWebhook", back_populates="payment", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Payment id={self.payment_id} invoice={self.invoice_id} status={self.status}>"


class Refund(db.Model):
    """
    Table: refunds
    (refund_id, payment_id, amount, reason, status, provider_refund_id, created_at, processed_at)
    """
    __tablename__ = "refunds"

    refund_id = db.Column(db.Integer, primary_key=True)
    payment_id = db.Column(db.Integer, db.ForeignKey("payments.payment_id", ondelete="CASCADE"), nullable=False, index=True)
    amount = db.Column(db.Numeric(12, 2), nullable=False)

    reason = db.Column(db.String(100))  # ex: requested_by_customer
    status = db.Column(db.String(30), nullable=False, default="pending")  # pending/succeeded/failed
    provider_refund_id = db.Column(db.String(100), unique=True)

    created_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), nullable=False)
    processed_at = db.Column(db.DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint("status IN ('pending','succeeded','failed')", name="ck_refunds_status"),
    )

    payment = db.relationship("Payment", back_populates="refunds", foreign_keys=[payment_id])

    def __repr__(self) -> str:
        return f"<Refund id={self.refund_id} payment={self.payment_id} status={self.status}>"


class PaymentWebhook(db.Model):
    """
    Table: paymentWebhooks
    (event_id, provider, event_type, payload, linked_payment_id, received_at, processed_at, status, error_message)
    """
    __tablename__ = "payment_webhooks"

    event_id = db.Column(db.Integer, primary_key=True)
    provider = db.Column(db.String(30), nullable=False)      # stripe/paypal/cmi/...
    event_type = db.Column(db.String(100), nullable=False)   # ex: payment_intent.succeeded
    payload = db.Column(JSONType, nullable=False)

    linked_payment_id = db.Column(db.Integer, db.ForeignKey("payments.payment_id", ondelete="SET NULL"), index=True)

    received_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), nullable=False)
    processed_at = db.Column(db.DateTime(timezone=True))
    status = db.Column(db.String(20), nullable=False, default="processed")  # processed/ignored/error
    error_message = db.Column(db.Text)

    __table_args__ = (
        CheckConstraint("status IN ('processed','ignored','error')", name="ck_webhooks_status"),
    )

    payment = db.relationship("Payment", back_populates="webhooks", foreign_keys=[linked_payment_id])

    def __repr__(self) -> str:
        return f"<PaymentWebhook id={self.event_id} provider={self.provider} status={self.status}>"


class BillingProfile(db.Model):
    """
    Table: billing_profiles
    (billing_id, user_id, company_name, full_name, address, country, city, zip, vat_number, created_at, updated_at)
    """
    __tablename__ = "billing_profiles"

    billing_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)

    company_name = db.Column(db.String(255))
    full_name = db.Column(db.String(255))
    address = db.Column(db.Text)
    country = db.Column(db.String(2))   # ISO2
    city = db.Column(db.String(100))
    zip = db.Column(db.String(20))
    vat_number = db.Column(db.String(50))

    created_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    user = db.relationship("User", foreign_keys=[user_id])

    def __repr__(self) -> str:
        return f"<BillingProfile id={self.billing_id} user={self.user_id}>"
