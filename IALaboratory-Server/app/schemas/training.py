# app/schemas/training.py
from marshmallow import Schema, fields, validate, validates_schema, ValidationError


class TrainingResultsQuerySchema(Schema):
    """
    Filtrage simple des résultats d'un request_model (pour l'UI).
    """
    include_best_only = fields.Boolean(required=False, missing=False)
    limit = fields.Integer(required=False, validate=validate.Range(min=1, max=100), missing=50)


class TrainingResultSchema(Schema):
    """
    Sérialisation d'une ligne de trainingResults.
    """
    result_id = fields.Integer()
    request_model_id = fields.Integer()
    metrics = fields.Raw()  # JSON libre (accuracy, cv, optimization, best, etc.)
    trained_model_path = fields.String(allow_none=True)
    created_at = fields.DateTime()


class RequestAnalysisSchema(Schema):
    """
    Sérialisation d'une ligne de requestAnalyses.
    """
    analysis_id = fields.Integer()
    request_model_id = fields.Integer()
    ops_per_epoch = fields.Float(allow_none=True)
    time_per_epoch_sec = fields.Decimal(allow_none=True, as_string=True)
    total_epochs = fields.Integer(allow_none=True)
    estimated_time_sec = fields.Decimal(allow_none=True, as_string=True)
    n_parameters = fields.Integer(allow_none=True)
    complexity_level = fields.String(allow_none=True)
    created_at = fields.DateTime()


class StartTrainingSchema(Schema):
    """
    Démarrer un entraînement (souvent côté admin).
    - Au minimum: request_id OU request_model_ids (liste d'IDs).
    """
    request_id = fields.Integer(required=False, allow_none=True)
    request_model_ids = fields.List(fields.Integer(), required=False)

    @validates_schema
    def validate_targets(self, data, **kwargs):
        if not data.get("request_id") and not data.get("request_model_ids"):
            raise ValidationError("Fournir 'request_id' ou 'request_model_ids'.")


class DownloadModelSchema(Schema):
    """
    Pour sécuriser le téléchargement d'un modèle entraîné.
    """
    result_id = fields.Integer(required=True)
