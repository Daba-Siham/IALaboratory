# tests/test_payments.py
import uuid

import os
import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("RUN_PAYMENTS"),
    reason="Tests paiements désactivés par défaut. Exporter RUN_PAYMENTS=1 pour les activer."
)

def test_create_invoice_and_webhook_success(client, register_and_login):
    access, _ = register_and_login()

    # crée une invoice
    r = client.post("/payments/invoices", json={"amount": 1999, "currency": "MAD"},
                    headers={"Authorization": f"Bearer {access}"})
    assert r.status_code in (200, 201), r.data
    inv = r.get_json()
    invoice_id = inv["invoice_id"]

    # simule un webhook PSP (adapte à ton format)
    fake_event = {
        "type": "payment_succeeded",
        "invoice_id": invoice_id,
        "payment_id": str(uuid.uuid4()),
        "amount": 1999,
        "currency": "MAD",
    }
    r = client.post("/webhooks/payments", json=fake_event)
    assert r.status_code == 200, r.data

    # vérifie l’update
    r = client.get(f"/payments/invoices/{invoice_id}", headers={"Authorization": f"Bearer {access}"})
    assert r.status_code == 200
    refreshed = r.get_json()
    assert refreshed["status"] in ("paid", "succeeded")
