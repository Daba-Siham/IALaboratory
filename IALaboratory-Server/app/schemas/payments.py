# app/schemas/payments.py
from marshmallow import Schema, fields, validate, validates_schema, ValidationError
from .common import CurrencyField, AmountField


# -------- Invoices --------

class InvoiceCreateSchema(Schema):
    """
    Création d'une facture (souvent par admin).
    """
    request_id = fields.Integer(required=True)
    user_id = fields.Integer(required=True)
    currency = CurrencyField(required=False, missing="MAD")
    amount_total = AmountField(required=True)
    description = fields.String(required=False, allow_none=True)
    due_at = fields.DateTime(required=False, allow_none=True)


class InvoiceUpdateSchema(Schema):
    """
    Mise à jour partielle d'une facture (ex: description, due_at).
    """
    description = fields.String(required=False, allow_none=True)
    due_at = fields.DateTime(required=False, allow_none=True)
    status = fields.String(required=False, validate=validate.OneOf(["draft", "open", "paid", "canceled", "expired"]))


class InvoiceSchema(Schema):
    """
    Sérialisation facture.
    """
    invoice_id = fields.Integer()
    request_id = fields.Integer(allow_none=True)
    user_id = fields.Integer()
    currency = fields.String()
    amount_total = fields.Decimal(as_string=True)
    status = fields.String()
    due_at = fields.DateTime(allow_none=True)
    description = fields.String(allow_none=True)
    created_at = fields.DateTime()
    updated_at = fields.DateTime()


# -------- Payments --------

class InitCheckoutSchema(Schema):
    """
    Lancer un paiement pour une facture.
    """
    invoice_id = fields.Integer(required=True)
    # Optionnel: forcer un PSP si tu en gères plusieurs
    provider = fields.String(required=False, allow_none=True, validate=validate.OneOf(["stripe", "paypal", "cmi", "marocpay"]), load_default=None)


class PaymentSchema(Schema):
    """
    Sérialisation paiement.
    """
    payment_id = fields.Integer()
    invoice_id = fields.Integer()
    request_id = fields.Integer(allow_none=True)
    amount = fields.Decimal(as_string=True)
    currency = fields.String()
    provider = fields.String()
    provider_payment_id = fields.String(allow_none=True)
    client_secret = fields.String(allow_none=True)
    checkout_url = fields.String(allow_none=True)
    status = fields.String()
    status_detail = fields.String(allow_none=True)
    paid_at = fields.DateTime(allow_none=True)
    canceled_at = fields.DateTime(allow_none=True)
    expires_at = fields.DateTime(allow_none=True)
    created_at = fields.DateTime()


# -------- Refunds --------

class RefundCreateSchema(Schema):
    """
    Demande de remboursement.
    - amount: optionnel (par défaut remboursement total).
    """
    payment_id = fields.Integer(required=True)
    amount = AmountField(required=False, allow_none=True)
    reason = fields.String(required=False, allow_none=True, validate=validate.Length(max=100))


class RefundSchema(Schema):
    """
    Sérialisation remboursement.
    """
    refund_id = fields.Integer()
    payment_id = fields.Integer()
    amount = fields.Decimal(as_string=True)
    reason = fields.String(allow_none=True)
    status = fields.String()
    provider_refund_id = fields.String(allow_none=True)
    created_at = fields.DateTime()
    processed_at = fields.DateTime(allow_none=True)


# -------- Webhooks --------

class WebhookEventSchema(Schema):
    """
    Réception d'un webhook PSP (si tu veux valider un minimum).
    (Souvent on lit la raw request pour signature, donc à adapter selon PSP.)
    """
    provider = fields.String(required=True, validate=validate.OneOf(["stripe", "paypal", "cmi", "marocpay"]))
    event_type = fields.String(required=True)
    payload = fields.Raw(required=True)  # JSON libre


class PaymentWebhookSchema(Schema):
    """
    Sérialisation d'un événement webhook en BDD.
    """
    event_id = fields.Integer()
    provider = fields.String()
    event_type = fields.String()
    payload = fields.Raw()
    linked_payment_id = fields.Integer(allow_none=True)
    received_at = fields.DateTime()
    processed_at = fields.DateTime(allow_none=True)
    status = fields.String()
    error_message = fields.String(allow_none=True)


# -------- Billing Profiles --------

class BillingProfileUpsertSchema(Schema):
    """
    Création/MàJ du profil de facturation d'un user.
    """
    user_id = fields.Integer(required=True)
    company_name = fields.String(required=False, allow_none=True, validate=validate.Length(max=255))
    full_name = fields.String(required=False, allow_none=True, validate=validate.Length(max=255))
    address = fields.String(required=False, allow_none=True)
    country = fields.String(required=False, allow_none=True, validate=validate.Length(equal=2))  # ISO2
    city = fields.String(required=False, allow_none=True, validate=validate.Length(max=100))
    zip = fields.String(required=False, allow_none=True, validate=validate.Length(max=20))
    vat_number = fields.String(required=False, allow_none=True, validate=validate.Length(max=50))


class BillingProfileSchema(Schema):
    """
    Sérialisation profil de facturation.
    """
    billing_id = fields.Integer()
    user_id = fields.Integer()
    company_name = fields.String(allow_none=True)
    full_name = fields.String(allow_none=True)
    address = fields.String(allow_none=True)
    country = fields.String(allow_none=True)
    city = fields.String(allow_none=True)
    zip = fields.String(allow_none=True)
    vat_number = fields.String(allow_none=True)
    created_at = fields.DateTime()
    updated_at = fields.DateTime()
