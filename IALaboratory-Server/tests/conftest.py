# tests/conftest.py
import io
import os
import tempfile
import pytest
import pandas as pd

from app import create_app
from app.extensions import db
from app.models.model_defs import Model, Hyperparameter

DEFAULTS = {
    "TESTING": True,
    "SQLALCHEMY_DATABASE_URI": "sqlite://",  # DB mémoire
    "WTF_CSRF_ENABLED": False,
    "UPLOAD_FOLDER": "",   # défini dynamiquement
    "MAIL_SUPPRESS_SEND": True,
    "TASKS_EAGER": True,
    "JWT_TOKEN_LOCATION": ["headers"],
    "JWT_COOKIE_SECURE": False,
    "PROPAGATE_EXCEPTIONS": True,
}


def _seed_minimal_models():
    """Insère ≥1 modèle + HParams pour les tests."""
    if db.session.query(Model).count() > 0:
        return

    m1 = Model(
        name="SLP-Classification",
        task_type="classification",
        description="Test SLP",
        default_params={
            "loss": ["binary_crossentropy"],
            "epochs": [50],
            "metric": ["accuracy"],
            "neurons": [64],
            "optimizer": ["adam"],
            "activation": ["relu"],
            "batch_size": [32],
        },
    )
    db.session.add(m1)
    db.session.flush()

    db.session.add_all([
        Hyperparameter(model_id=m1.model_id, name="epochs",      value='[10, 20, 50, 100]'),
        Hyperparameter(model_id=m1.model_id, name="batch_size",  value='[4, 8, 16, 32, 64, 128, 256, 512]'),
        Hyperparameter(model_id=m1.model_id, name="neurons",     value='[4, 8, 16, 32, 64, 128, 256, 512]'),
        Hyperparameter(model_id=m1.model_id, name="activation",  value='["relu", "tanh", "leaky_relu"]'),
        Hyperparameter(model_id=m1.model_id, name="optimizer",   value='["adam", "sgd", "rmsprop"]'),
        Hyperparameter(model_id=m1.model_id, name="loss",        value='["binary_crossentropy", "sparse_categorical_crossentropy", "categorical_crossentropy"]'),
    ])
    db.session.commit()


@pytest.fixture(scope="session")
def _tmp_storage_base():
    with tempfile.TemporaryDirectory(prefix="app-tests-") as base:
        yield base


@pytest.fixture(scope="session")
def app(_tmp_storage_base):
    app = create_app()  # ⚠️ sans "testing"
    app.config.update(DEFAULTS)
    app.config["UPLOAD_FOLDER"] = os.path.join(_tmp_storage_base, "storage")
    os.makedirs(os.path.join(app.config["UPLOAD_FOLDER"], "datasets"), exist_ok=True)
    os.makedirs(os.path.join(app.config["UPLOAD_FOLDER"], "models"), exist_ok=True)

    with app.app_context():
        db.create_all()
        _seed_minimal_models()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


# Helpers --------------------------------------------------------------

@pytest.fixture()
def register_and_login(client):
    def _do(email="toto@example.com", password="Passw0rd!"):
        r = client.post("/api/auth/register", json={"email": email, "password": password})
        assert r.status_code in (200, 201), r.data

        r = client.post("/api/auth/login", json={"email": email, "password": password})
        assert r.status_code == 200, r.data
        data = r.get_json()
        return data["access_token"], data.get("refresh_token")
    return _do



@pytest.fixture()
def make_csv_bytes():
    def _make(df: pd.DataFrame) -> bytes:
        buf = io.StringIO()
        df.to_csv(buf, index=False)
        return buf.getvalue().encode("utf-8")
    return _make

@pytest.fixture()
def auth_header(register_and_login):
    access, _ = register_and_login()
    def _h(token=None):
        t = token or access
        return {"Authorization": f"Bearer {t}"}
    return _h