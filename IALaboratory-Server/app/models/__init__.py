# app/models/__init__.py
"""
Expose les modèles à Alembic (autogenerate) en important les modules ici.
"""
from .user import User
from .model_defs import Model, Hyperparameter, DefaultHyperparamSet, DefaultHyperparameter
from .dataset import Dataset, Preprocessing, InfoDataset
from .training import (
    TrainingRequest, RequestModel, RequestHyperparameter,
    TrainingResult, RequestAnalysis
)
from .payments import Invoice, Payment, Refund, PaymentWebhook, BillingProfile
from .notifications import Notification
from .decisions import RequestDecision, PasswordReset  # si c’est dans un fichier séparé
