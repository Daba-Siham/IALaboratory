# tests/test_email.py
import os
from app import create_app
import pytest

@pytest.mark.skipif(os.environ.get("TEST_EMAIL") is None, reason="Définir TEST_EMAIL pour lancer ce test")
def test_email_sending():
    app = create_app()
    with app.app_context():
        test_email = os.environ["TEST_EMAIL"]
        assert "@" in test_email
        # TODO: appelle ta fonction d'envoi de mail ici
        # ex: send_reset_email(test_email)
        assert True
