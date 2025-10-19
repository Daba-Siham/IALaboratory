# app/tasks/__init__.py
from __future__ import annotations

# Import des tâches pour qu'elles soient enregistrées
from .training_tasks import train_request_task, train_models_task

__all__ = ['train_request_task', 'train_models_task']
