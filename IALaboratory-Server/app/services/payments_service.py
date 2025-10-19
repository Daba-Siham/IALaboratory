# app/services/payments_service.py
from __future__ import annotations

import secrets
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from typing import Optional, Tuple

from app.extensions import db
from app.models.payments import (
    Invoice, Payment, Refund, PaymentWebhook, BillingProfile
)
from app.models.training import TrainingRequest


# -------- Invoices --------

def create_invoice(
    request_id: int,
    user_id: int,
    currency: str,
    amount_total: Decimal,
    description: Optional[str] = None,
    due_at: Optional[datetime] = None,
) -> Invoice:
    """Crée une facture liée à une demande, pour un utilisateur donné."""
    tr = db.session.get(TrainingRequest, request_id)
    if not tr or tr.user_id != user_id:
        raise ValueError("Incohérence request_id/user_id ou demande introuvable.")

    inv = Invoice(
        request_id=tr.request_id,
        user_id=tr.user_id,
        currency=currency.upper(),
        amount_total=amount_total,
        status="open",
        due_at=due_at,
        description=description,
    )
    db.session.add(inv)
    db.session.commit()
    return inv


# -------- Payments / Checkout --------

def init_checkout(invoice_id: int, provider: str = "stripe") -> Payment:
    """
    Prépare un paiement pour une facture.
    Intégration PSP simulée (client_secret + checkout_url factices).
    Branche ton PSP réel ici plus tard.
    """
    inv = db.session.get(Invoice, invoice_id)
    if not inv:
        raise ValueError("Facture introuvable.")

    pay = Payment(
        invoice_id=inv.invoice_id,
        request_id=inv.request_id,
        amount=inv.amount_total,
        currency=inv.currency,
        provider=provider,
        # Dans une vraie intégration, tu récupères un ID PSP ici:
        provider_payment_id=None,
        client_secret=secrets.token_urlsafe(24),
        checkout_url=f"https://payments.example/checkout/{secrets.token_hex(8)}",
        status="pending",
        status_detail=None,
        paid_at=None,
        canceled_at=None,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
    )
    db.session.add(pay)
    db.session.commit()
    return pay


def mark_payment_status(
    payment_id: int,
    status: str,
    status_detail: Optional[str] = None,
    provider_payment_id: Optional[str] = None,
    paid: bool = False,
    canceled: bool = False,
) -> Payment:
    """Met à jour le statut d'un paiement (utile hors webhook)."""
    pay = db.session.get(Payment, payment_id)
    if not pay:
        raise ValueError("Paiement introuvable.")

    pay.status = status
    pay.status_detail = status_detail
    if provider_payment_id:
        pay.provider_payment_id = provider_payment_id
    if paid:
        pay.paid_at = datetime.now(timezone.utc)
    if canceled:
        pay.canceled_at = datetime.now(timezone.utc)

    db.session.commit()
    return pay


# -------- Refunds --------

def create_refund(
    payment_id: int,
    amount: Optional[Decimal] = None,
    reason: Optional[str] = None,
) -> Refund:
    """Crée un remboursement (traitement PSP réel à brancher si besoin)."""
    pay = db.session.get(Payment, payment_id)
    if not pay:
        raise ValueError("Paiement introuvable.")

    refund_amount = amount or pay.amount
    if refund_amount > pay.amount:
        raise ValueError("Montant du remboursement supérieur au paiement.")

    ref = Refund(
        payment_id=pay.payment_id,
        amount=refund_amount,
        reason=reason,
        status="pending",  # à passer à 'succeeded' après confirmation PSP
        provider_refund_id=None,
    )
    db.session.add(ref)
    db.session.commit()
    return ref


# -------- Webhooks (PSP) --------

def record_webhook_event(
    provider: str,
    event_type: str,
    payload: dict,
) -> PaymentWebhook:
    """
    Enregistre l’événement webhook et tente de lier un Payment (via provider_payment_id).
    Met à jour un statut basique si trouvé.
    """
    # Tentative d’extraction d’un ID PSP
    provider_payment_id = (
        payload.get("provider_payment_id")
        or payload.get("data", {}).get("object", {}).get("id")
        or payload.get("object", {}).get("id")
    )

    linked_payment_id = None
    if provider_payment_id:
        pay = db.session.query(Payment).filter_by(provider_payment_id=provider_payment_id).first()
        if pay:
            linked_payment_id = pay.payment_id

    wh = PaymentWebhook(
        provider=provider,
        event_type=event_type,
        payload=payload,
        linked_payment_id=linked_payment_id,
        status="processed",
        error_message=None,
    )
    db.session.add(wh)

    # Mise à jour naïve du statut paiement selon event_type
    if linked_payment_id:
        try:
            pay = db.session.get(Payment, linked_payment_id)
            et = (event_type or "").lower()
            if "succeeded" in et or "paid" in et:
                pay.status = "succeeded"
                pay.paid_at = datetime.now(timezone.utc)
            elif "failed" in et:
                pay.status = "failed"
            elif "canceled" in et or "cancelled" in et:
                pay.status = "canceled"
                pay.canceled_at = datetime.now(timezone.utc)
            db.session.add(pay)
        except Exception as e:
            wh.status = "error"
            wh.error_message = str(e)

    db.session.commit()
    return wh


# -------- Billing profile --------

def upsert_billing_profile(
    user_id: int,
    company_name: Optional[str] = None,
    full_name: Optional[str] = None,
    address: Optional[str] = None,
    country: Optional[str] = None,  # ISO2
    city: Optional[str] = None,
    zip: Optional[str] = None,
    vat_number: Optional[str] = None,
) -> BillingProfile:
    """Crée/MàJ le profil de facturation d’un utilisateur."""
    bp = db.session.query(BillingProfile).filter_by(user_id=user_id).first()
    if not bp:
        bp = BillingProfile(user_id=user_id)
        db.session.add(bp)

    bp.company_name = company_name
    bp.full_name = full_name
    bp.address = address
    bp.country = country
    bp.city = city
    bp.zip = zip
    bp.vat_number = vat_number

    db.session.commit()
    return bp
