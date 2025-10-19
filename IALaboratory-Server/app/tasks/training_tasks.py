# app/tasks/training_tasks.py
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any, Dict

from celery import shared_task
from app.extensions import db

# imports paresseux à l’intérieur des fonctions pour éviter de charger TF au démarrage

def _notify(user_id: int, title: str, message: str) -> None:
    try:
        from flask import current_app
        from app.services.notifications_service import create_notification
        with current_app.app_context():
            create_notification(user_id=user_id, title=title, message=message)
    except Exception:
        # logger si app context dispo, sinon silencieux
        try:
            from flask import current_app
            current_app.logger.exception("Notification failed")
        except Exception:
            pass

@shared_task(name="train_models_task")
def train_models_task(request_model_ids: list[int]):
    """Tâche Celery: entraîne plusieurs RequestModel."""
    from app.services.training_service import train_request_model
    results = []
    for rid in request_model_ids:
        res = train_request_model(rid)
        results.append(res.result_id)
    return results

@shared_task(name="train_request_task")
def train_request_task(training_request_id: int) -> Dict[str, Any]:
    """Tâche Celery: exécute un TrainingRequest complet."""
    from app.models.training import TrainingRequest
    from app.services.training_service import run_training_request

    req = db.session.get(TrainingRequest, training_request_id)
    if not req:
        raise ValueError(f"TrainingRequest #{training_request_id} introuvable")

    # Marquer "running"
    req.status = "running"
    if hasattr(req, 'started_at'):
        req.started_at = datetime.now(timezone.utc)
    db.session.commit()

    try:
        results = run_training_request(training_request_id)

        req.status = "succeeded"
        if hasattr(req, 'finished_at'):
            req.finished_at = datetime.now(timezone.utc)
        db.session.commit()

        if getattr(req, "user_id", None):
            _notify(req.user_id, "Entraînement terminé ✅", f"Votre entraînement #{training_request_id} est terminé.")
        return {"ok": True, "result_ids": [r.result_id for r in results]}

    except Exception as e:
        req.status = "failed"
        if hasattr(req, 'finished_at'):
            req.finished_at = datetime.now(timezone.utc)
        if hasattr(req, 'error_message'):
            req.error_message = str(e)[:1000]
        db.session.commit()

        if getattr(req, "user_id", None):
            _notify(req.user_id, "Échec d'entraînement ❌", f"Votre entraînement #{training_request_id} a échoué.")
        raise