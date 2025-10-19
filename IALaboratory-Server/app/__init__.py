# app/__init__.py
import logging
from flask import Flask, jsonify
from .config import DevelopmentConfig, TestingConfig, ProductionConfig
from .extensions import db, migrate, jwt, mail, cache, limiter, init_celery
from .errors import register_error_handlers
from app.routes import register_blueprints
from dotenv import load_dotenv
load_dotenv()

# ➕ AJOUTE :
from flask_cors import CORS
import os


def _select_config():
    import os
    name = (os.getenv("FLASK_CONFIG") or "development").lower()
    if name.startswith("prod"):
        return ProductionConfig
    if name.startswith("test"):
        return TestingConfig
    return DevelopmentConfig


def create_app(config_class=None) -> Flask:
    app = Flask(__name__)

    # Config
    config_class = config_class or _select_config()
    app.config.from_object(config_class)

    # ➕ CORS strict pour /api/*
    origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": ["http://localhost:5173", "http://127.0.0.1:5173"],
                "supports_credentials": True,
                "allow_headers": ["Content-Type", "Authorization"],
                "expose_headers": ["Content-Type", "Authorization"],
                "methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
                "max_age": 86400,
            }
        }
    )

    

    # Logging
    logging.basicConfig(level=logging.INFO)
    app.logger.setLevel(logging.INFO)

    # Extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    mail.init_app(app)
    cache.init_app(app)
    limiter.init_app(app)
    app.celery = init_celery(app)

    # Erreurs JSON
    register_error_handlers(app)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"}), 200

    register_blueprints(app)

    @app.shell_context_processor
    def make_shell_context():
        return {"db": db}
    
    @app.before_request
    def handle_options_preflight():
        from flask import request, make_response
        if request.method == "OPTIONS":
            resp = make_response("")
            # les en-têtes CORS seront ajoutés par flask-cors
            return resp

    return app
