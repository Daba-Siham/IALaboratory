# app/schemas/__init__.py
"""
Expose les schémas Marshmallow pour import facile dans les routes.
"""
from .auth import (
    RegisterSchema,
    LoginSchema,
    ForgotPasswordSchema,
    ResetPasswordSchema,
    UpdateProfileSchema,
)

from .datasets import (
    PreprocessStageSchema,
    AnalyzeDatasetSchema,
)

from .requests import (
    HyperparamSelectionSchema,
    ModelSelectionSchema,
    TrainingRequestCreateSchema,
)
