# app/extensions.py
import os
from flask import current_app
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_mail import Mail
from flask_caching import Cache
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from celery import Celery

# Instances globales des extensions
db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
mail = Mail()
cache = Cache()

# Rate limiter (limite par IP)
# limiter = Limiter(key_func=get_remote_address, default_limits=[])

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=os.getenv("RATELIMIT_STORAGE_URI", "memory://"),
)

# --- Celery (tâches asynchrones) ---
celery = Celery(__name__)


def init_celery(app=None) -> Celery:
    """
    Configure Celery pour utiliser la config Flask et exécuter les tâches
    dans le contexte application (app_context).
    """
    app = app or current_app

    celery.conf.update(
        broker_url=app.config["CELERY_BROKER_URL"],
        result_backend=app.config["CELERY_RESULT_BACKEND"],
        task_serializer=app.config["CELERY_TASK_SERIALIZER"],
        accept_content=app.config["CELERY_ACCEPT_CONTENT"],
        result_serializer=app.config["CELERY_RESULT_SERIALIZER"],
        timezone=app.config["CELERY_TIMEZONE"],
        enable_utc=True,
    )

    # Permet d'avoir le contexte Flask dans chaque tâche
    class AppContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = AppContextTask

    # Applique le rate limit par défaut depuis la config
    # (on attend que l'app soit initialisée)
    limiter._default_limits = [lambda: app.config.get("RATELIMIT_DEFAULT", "200 per hour")]

    return celery
