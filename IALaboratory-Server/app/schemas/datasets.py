# app/schemas/datasets.py
from marshmallow import Schema, fields, validate, validates_schema, ValidationError


_HANDLE_NULLS = ["mean", "median", "mode", "drop", "none"]
_ENCODING = ["label", "onehot", "target", "none"]
_OUTLIER_METHODS = ["zscore", "minmax", "iqr", "none"]
_OVERSAMPLING = ["smote", "random", "adasyn", "none"]


class AnalyzeDatasetSchema(Schema):
    """
    Pour (re)calculer infoDataset. La plupart du temps, pas de champs requis :
    l'ID du dataset vient de l'URL (route).
    On garde ici un switch facultatif pour recalcul forcé.
    """
    force = fields.Boolean(required=False, missing=True)

class PreprocessingConfigSchema(Schema):
    remove_columns = fields.List(fields.String(), missing=[])
    convert_numeric = fields.List(fields.String(), missing=[])
    convert_numeric_columns = fields.List(fields.String(), required=False)
    handle_nulls = fields.String(validate=validate.OneOf(
        ["none","drop_rows","mean","median","mode","constant"]), missing="none")
    fill_constant = fields.Float(allow_none=True)
    encoding = fields.String(validate=validate.OneOf(
        ["none","label","onehot","target"]), missing="none")
    drop_first = fields.Boolean(missing=False)
    outlier_method = fields.String(validate=validate.OneOf(
        ["none","zscore","minmax","iqr"]), missing="none")
    outlier_columns = fields.List(fields.String(), missing=[])
    oversampling = fields.String(validate=validate.OneOf(
        ["none","random","smote","adasyn"]), missing="none")
    target_col = fields.String(allow_none=True)
    
class PreprocessStageSchema(Schema):
    remove_columns = fields.List(fields.String(), missing=[])
    # on accepte les deux formes :
    convert_numeric = fields.List(fields.String(), missing=[])
    convert_numeric_columns = fields.List(fields.String(), missing=[])

    handle_nulls = fields.String(
        validate=validate.OneOf(["none", "drop_rows", "mean", "median", "mode", "constant"]),
        missing="none"
    )
    fill_constant = fields.Float(allow_none=True)

    encoding = fields.String(validate=validate.OneOf(["none", "label", "onehot", "target"]), missing="none")
    drop_first = fields.Boolean(missing=False)

    outlier_method = fields.String(validate=validate.OneOf(["none", "zscore", "minmax", "iqr"]), missing="none")
    outlier_columns = fields.List(fields.String(), missing=[])

    oversampling = fields.String(validate=validate.OneOf(["none", "random", "smote", "adasyn"]), missing="none")
    target_col = fields.String(allow_none=True)

    @validates_schema
    def validate_non_empty(self, data, **kwargs):
        if not data:
            raise ValidationError("Au moins un paramètre de prétraitement est requis.")
        # cohérence : si outlier_method présent (≠ none), exiger les colonnes
        if data.get("outlier_method") and data["outlier_method"] != "none":
            if not data.get("outlier_columns"):
                raise ValidationError("Spécifier 'outlier_columns' quand 'outlier_method' est défini.", field_name="outlier_columns")


class DatasetCreateSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1, max=255))
    file_path = fields.String(required=True)
    # NEW (optionnel à la création)
    target_col = fields.String(required=False, allow_none=True)

class DatasetUpdateSchema(Schema):
    name = fields.String(required=False, validate=validate.Length(min=1, max=255))
    status = fields.String(required=False, validate=validate.OneOf(["uploaded", "preprocessed"]))
    # NEW (modif possible après coup)
    target_col = fields.String(required=False, allow_none=True)

class DatasetOutSchema(Schema):
    metadata = fields.Dict(attribute="meta", data_key="metadata", allow_none=True, required=False)
    dataset_id = fields.Integer()
    user_id = fields.Integer()
    name = fields.String()
    file_path = fields.String()
    target_col = fields.String(allow_none=True)
    status = fields.String()
    created_at = fields.DateTime()
