# wsgi.py
# Point d'entrée WSGI pour la prod (ex: gunicorn wsgi:app)
import os
from dotenv import load_dotenv

load_dotenv()  # charge .env si présent

from app import create_app  # app factory
from app.config import Config

# On essaie d'importer les variantes si elles existent
try:
    from app.config import DevelopmentConfig, TestingConfig, ProductionConfig
except Exception:  # classes absentes -> fallback sur Config
    DevelopmentConfig = TestingConfig = ProductionConfig = Config

env = (os.getenv("APP_ENV") or os.getenv("FLASK_ENV") or "production").lower()
cfg_map = {
    "development": DevelopmentConfig,
    "dev": DevelopmentConfig,
    "testing": TestingConfig,
    "test": TestingConfig,
    "production": ProductionConfig,
    "prod": ProductionConfig,
}
cfg_cls = cfg_map.get(env, Config)

# L'objet attendu par le serveur WSGI
app = create_app(cfg_cls)
