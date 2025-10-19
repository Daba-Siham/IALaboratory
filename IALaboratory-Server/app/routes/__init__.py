# app/routes/__init__.py
import importlib
from types import ModuleType
from functools import wraps
from flask import jsonify
from werkzeug.local import LocalProxy
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db
from app.models.user import User

# --- Exports utilitaires (admin_required, current_user) --------------------
try:
    from flask_jwt_extended import verify_jwt_in_request, get_jwt
    from flask_jwt_extended import current_user as _jwt_current_user
except Exception:
    verify_jwt_in_request = None
    def get_jwt():
        return {}
    _jwt_current_user = None

def current_user():
    """Ne dépend PAS de flask_jwt_extended.current_user (pas de user_lookup_loader requis)."""
    uid = get_jwt_identity()
    try:
        uid = int(uid)
    except (TypeError, ValueError):
        pass
    if uid is None:
        return None
    return db.session.get(User, uid)
    
def admin_required(fn):
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        uid = get_jwt_identity()
        u = db.session.get(User, uid)  # récupère le vrai user
        if not u:
            return jsonify({"status": "error", "message": "Unauthorized"}), 401
        if str(u.role).lower() != "admin":
            return jsonify({"status": "error", "message": "Forbidden"}), 403
        return fn(*args, **kwargs)
    return wrapper
# --------------------------------------------------------------------------

# module, prefix /api/..., alias sans /api, nom de l'alias
PAIRS = [
    ("app.routes.auth",          "/api/auth",          "/auth",          "auth_alias"),
    ("app.routes.datasets",      "/api/datasets",      "/datasets",      "datasets_alias"),
    ("app.routes.requests",      "/api/requests",      "/requests",      "requests_alias"),
    ("app.routes.training",      "/api/training",      "/training",      "training_alias"),
    ("app.routes.payments",      "/api/payments",      "/payments",      "payments_alias"),
    ("app.routes.webhooks",      "/api/webhooks",      "/webhooks",      "webhooks_alias"),
    ("app.routes.notifications", "/api/notifications", "/notifications", "notifications_alias"),
    ("app.routes.admin",         "/api/admin",         "/admin",         "admin_alias"),
    ("app.routes.users",         "/api/admin/users",   "/admin/users",   "users_alias"),
    ("app.routes.admin_defaults","/api/admin/defaults","/admin/defaults","admin_defaults_alias"),
    ("app.routes.admin_profile", "/api/admin/profile", "/admin/profile", "admin_profile_alias"),
    ("app.routes.users", "/api/users", "/users", "users_alias"),
    ("app.routes.logs",          "/api/logs",          "/logs",          "logs_alias"),
]

def _get_bp(mod: ModuleType):
    """Récupère 'bp' s'il existe, sinon le premier Blueprint du module."""
    bp = getattr(mod, "bp", None)
    if bp is not None:
        return bp
    from flask import Blueprint as BP
    for name in dir(mod):
        obj = getattr(mod, name)
        if isinstance(obj, BP):
            return obj
    return None

def register_blueprints(app):
    for module_path, api_prefix, alias_prefix, alias_name in PAIRS:
        try:
            mod = importlib.import_module(module_path)
            bp = _get_bp(mod)
            if not bp:
                app.logger.warning(f"[routes] No Blueprint found in {module_path}, skip")
                continue

            # Enregistrement /api/...
            if bp.name not in app.blueprints:
                app.register_blueprint(bp, url_prefix=api_prefix)
                app.logger.info(f"Registered blueprint: {module_path} -> {api_prefix}")
            else:
                app.logger.info(f"[routes] Blueprint {bp.name} already registered, skip")

            # Enregistrement de l'alias sans /api (même BP, nom différent)
            if alias_name not in app.blueprints:
                app.register_blueprint(bp, url_prefix=alias_prefix, name=alias_name)
                app.logger.info(f"Registered blueprint: {alias_name} -> {alias_prefix}")
            else:
                app.logger.info(f"[routes] {alias_name} already registered, skip")

        except Exception as e:
            app.logger.warning(f"Skipping blueprint {module_path}: {e}")
