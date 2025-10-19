# app/services/decisions_service.py
from __future__ import annotations

from decimal import Decimal
from typing import Optional, Dict, Any

from app.extensions import db
from app.models.training import TrainingRequest
from app.models.decisions import RequestDecision
from app.services.notifications_service import send_notification
from app.services.payments_service import create_invoice


_ALLOWED_ACTIONS = {"accept", "reject", "request_payment"}


def decide_request(
    request_id: int,
    admin_user_id: Optional[int],
    action: str,
    reason: Optional[str] = None,
    amount: Optional[Decimal] = None,
    currency: str = "MAD",
    description: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Applique une décision admin sur une demande:
      - accept  -> status='accepted'  + notif request_accepted
      - reject  -> status='rejected'  + notif request_rejected
      - request_payment -> status='payment_requested' + invoice + notif payment_required
    Retourne un dict avec new_status et, si présent, invoice_id.
    """
    if action not in _ALLOWED_ACTIONS:
        raise ValueError("Action inconnue.")

    tr = db.session.get(TrainingRequest, request_id)
    if not tr:
        raise ValueError("Demande introuvable.")

    previous_status = tr.status
    notif_type = "info"
    extra: Dict[str, Any] = {}

    if action == "accept":
        tr.status = "accepted"
        notif_type = "request_accepted"

    elif action == "reject":
        tr.status = "rejected"
        notif_type = "request_rejected"

    elif action == "request_payment":
        if not amount or Decimal(str(amount)) <= 0:
            raise ValueError("Montant invalide pour la demande de paiement.")
        inv = create_invoice(
            request_id=request_id,
            user_id=tr.user_id,
            currency=currency,
            amount_total=Decimal(str(amount)),
            description=description or "Frais d'entraînement",
        )
        extra["invoice_id"] = inv.invoice_id
        tr.status = "payment_requested"
        notif_type = "payment_required"

    # Trace de décision
    dec = RequestDecision(
        request_id=request_id,
        admin_user_id=admin_user_id,
        action=action,
        reason=reason,
        previous_status=previous_status,
        new_status=tr.status,
        payload={
            "amount": str(amount) if amount is not None else None,
            "currency": currency,
            "description": description,
        },
    )
    db.session.add(dec)

    # Notification utilisateur
    send_notification(
        user_id=tr.user_id,
        notif_type=notif_type,
        message=reason or f"Décision: {action}",
        request_id=request_id,
        admin_user_id=admin_user_id,
    )

    db.session.commit()
    return {"new_status": tr.status, **extra}
