# app/routes/payments.py
import secrets
from datetime import datetime, timezone, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.routes import admin_required, current_user
from app.extensions import db
from app.models.payments import Invoice, Payment, Refund
from app.models.training import TrainingRequest
from app.schemas.payments import (
    InvoiceCreateSchema, InvoiceUpdateSchema, InvoiceSchema,
    InitCheckoutSchema, PaymentSchema,
    RefundCreateSchema, RefundSchema,
    BillingProfileUpsertSchema, BillingProfileSchema,
)
from app.models.payments import BillingProfile

from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models import Invoice


bp = Blueprint("payments", __name__)


# ---------- INVOICES ----------

@bp.post("/invoices")
@admin_required
def create_invoice():
    data = InvoiceCreateSchema().load(request.get_json() or {})
    tr = db.session.get(TrainingRequest, data["request_id"])
    if not tr or tr.user_id != data["user_id"]:
        return jsonify({"status": "error", "message": "Incohérence request_id/user_id"}), 400

    inv = Invoice(
        request_id=tr.request_id,
        user_id=tr.user_id,
        currency=data["currency"],
        amount_total=data["amount_total"],
        status="open",
        due_at=data.get("due_at"),
        description=data.get("description"),
    )
    db.session.add(inv)
    db.session.commit()
    return jsonify(InvoiceSchema().dump(inv)), 201


@bp.get("/invoices/<int:invoice_id>")
@jwt_required()
def get_invoice(invoice_id: int):
    user = current_user()
    inv = db.session.get(Invoice, invoice_id)
    if not inv:
        return jsonify({"status": "error", "message": "Facture introuvable"}), 404
    if user.role != "admin" and inv.user_id != user.user_id:
        return jsonify({"status": "error", "message": "Accès refusé"}), 403
    return jsonify(InvoiceSchema().dump(inv))


@bp.patch("/invoices/<int:invoice_id>")
@admin_required
def update_invoice(invoice_id: int):
    inv = db.session.get(Invoice, invoice_id)
    if not inv:
        return jsonify({"status": "error", "message": "Facture introuvable"}), 404
    data = InvoiceUpdateSchema().load(request.get_json() or {})
    for k in ["description", "due_at", "status"]:
        if k in data:
            setattr(inv, k, data[k])
    db.session.commit()
    return jsonify(InvoiceSchema().dump(inv))


# ---------- PAYMENTS ----------

@bp.post("/checkout")
@jwt_required()
def init_checkout():
    """
    Crée un Payment pour une Invoice et renvoie les infos de checkout.
    Ici on simule : provider=stripe par défaut, checkout_url fictive.
    """
    user = current_user()
    data = InitCheckoutSchema().load(request.get_json() or {})
    inv = db.session.get(Invoice, data["invoice_id"])
    if not inv:
        return jsonify({"status": "error", "message": "Facture introuvable"}), 404
    if user.role != "admin" and inv.user_id != user.user_id:
        return jsonify({"status": "error", "message": "Accès refusé"}), 403

    provider = data.get("provider") or "stripe"
    pay = Payment(
        invoice_id=inv.invoice_id,
        request_id=inv.request_id,
        amount=inv.amount_total,
        currency=inv.currency,
        provider=provider,
        provider_payment_id=None,
        client_secret=secrets.token_urlsafe(24),
        checkout_url=f"https://payments.example/checkout/{secrets.token_hex(8)}",
        status="pending",
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
    )
    db.session.add(pay)
    db.session.commit()
    return jsonify(PaymentSchema().dump(pay)), 201


@bp.get("/payments/<int:payment_id>")
@jwt_required()
def get_payment(payment_id: int):
    user = current_user()
    pay = db.session.get(Payment, payment_id)
    if not pay:
        return jsonify({"status": "error", "message": "Paiement introuvable"}), 404
    inv = pay.invoice
    if user.role != "admin" and inv and inv.user_id != user.user_id:
        return jsonify({"status": "error", "message": "Accès refusé"}), 403
    return jsonify(PaymentSchema().dump(pay))


# ---------- REFUNDS ----------

@bp.post("/refunds")
@admin_required
def create_refund():
    data = RefundCreateSchema().load(request.get_json() or {})
    pay = db.session.get(Payment, data["payment_id"])
    if not pay:
        return jsonify({"status": "error", "message": "Paiement introuvable"}), 404

    amount = data.get("amount") or pay.amount
    if amount > pay.amount:
        return jsonify({"status": "error", "message": "Montant > paiement"}), 400

    ref = Refund(
        payment_id=pay.payment_id,
        amount=amount,
        reason=data.get("reason"),
        status="pending",
    )
    db.session.add(ref)
    db.session.commit()
    return jsonify(RefundSchema().dump(ref)), 201


# ---------- BILLING PROFILE ----------

@bp.post("/billing-profile")
@jwt_required()
def upsert_billing_profile():
    user = current_user()
    data = BillingProfileUpsertSchema().load(request.get_json() or {})
    if user.role != "admin" and data["user_id"] != user.user_id:
        return jsonify({"status": "error", "message": "Accès refusé"}), 403

    bp_row = db.session.query(BillingProfile).filter_by(user_id=data["user_id"]).first()
    if not bp_row:
        bp_row = BillingProfile(user_id=data["user_id"])
        db.session.add(bp_row)

    for k in ["company_name", "full_name", "address", "country", "city", "zip", "vat_number"]:
        if k in data:
            setattr(bp_row, k, data[k])

    db.session.commit()
    return jsonify(BillingProfileSchema().dump(bp_row))


@bp.get("/invoices")
@jwt_required()
def list_invoices():
    user_id = get_jwt_identity()
    invoices = Invoice.query.filter_by(user_id=user_id).all()
    return jsonify([
        {
            "invoice_id": i.invoice_id,
            "amount_total": float(i.amount_total),
            "currency": i.currency,
            "status": i.status,
            "created_at": i.created_at.isoformat()
        }
        for i in invoices
    ])
