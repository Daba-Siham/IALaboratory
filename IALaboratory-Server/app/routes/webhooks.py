# app/routes/webhooks.py
from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models.payments import PaymentWebhook, Payment
from app.schemas.payments import WebhookEventSchema, PaymentWebhookSchema

bp = Blueprint("webhooks", __name__)


@bp.post("/<provider>")
def receive_webhook(provider: str):
    """
    Réception webhook fournisseur (Stripe/PayPal/CMI...).
    Ici: on stocke l'event puis on essaie d'associer à un Payment.
    A adapter selon le PSP (signature, format...).
    """
    payload = request.get_json(force=True, silent=True) or {}
    try:
        data = WebhookEventSchema().load({"provider": provider, **payload})
    except Exception as e:
        # ne pas planter, log côté serveur si besoin
        data = {"provider": provider, "event_type": payload.get("event_type", "unknown"), "payload": payload}

    # Associer à un payment si possible
    linked_payment_id = None
    ppid = None
    try:
        ppid = payload.get("data", {}).get("object", {}).get("id") or payload.get("provider_payment_id")
        if ppid:
            pay = db.session.query(Payment).filter_by(provider_payment_id=ppid).first()
            if pay:
                linked_payment_id = pay.payment_id
    except Exception:
        pass

    wh = PaymentWebhook(
        provider=data.get("provider"),
        event_type=data.get("event_type", "unknown"),
        payload=data.get("payload", payload),
        linked_payment_id=linked_payment_id,
        status="processed",
    )
    db.session.add(wh)

    # Mise à jour basique du paiement
    try:
        if linked_payment_id:
            pay = db.session.get(Payment, linked_payment_id)
            event_type = data.get("event_type", "")
            if "succeeded" in event_type:
                pay.status = "succeeded"
            elif "failed" in event_type:
                pay.status = "failed"
            elif "canceled" in event_type:
                pay.status = "canceled"
            db.session.add(pay)
    except Exception as e:
        wh.status = "error"
        wh.error_message = str(e)

    db.session.commit()
    return jsonify(PaymentWebhookSchema().dump(wh)), 201
