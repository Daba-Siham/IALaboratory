# app/errors.py
from flask import jsonify
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge
from marshmallow import ValidationError

def _json_error(message: str, status_code: int, **extra):
    payload = {"status": "error", "message": message}
    payload.update(extra or {})
    response = jsonify(payload)
    response.status_code = status_code
    return response


def register_error_handlers(app):
    @app.errorhandler(ValidationError)
    def handle_validation_error(err: ValidationError):
        # Erreurs de schémas Marshmallow
        return _json_error("Invalid request", 400, errors=err.messages)

    @app.errorhandler(RequestEntityTooLarge)
    def handle_payload_too_large(err: RequestEntityTooLarge):
        return _json_error("Payload too large", 413)

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        # Toute exception HTTP standard (404, 405, 403, etc.)
        description = err.description if hasattr(err, "description") else str(err)
        return _json_error(description, err.code or 500)

    @app.errorhandler(429)
    def handle_rate_limit(err):
        # Flask-Limiter
        return _json_error("Too many requests", 429)

    @app.errorhandler(Exception)
    def handle_uncaught_exception(err: Exception):
        # Dernier recours (erreurs non gérées)
        app.logger.exception(err)
        return _json_error("Internal server error", 500)
    
    if ValidationError:
        @app.errorhandler(ValidationError)
        def handle_marshmallow_error(err):
            return jsonify({"status": "error", "message": "Payload invalide", "errors": err.messages}), 400
