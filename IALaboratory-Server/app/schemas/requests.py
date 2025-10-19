# app/schemas/requests.py
from marshmallow import Schema, fields, validate, validates_schema, ValidationError


_OPT_METHODS = ["none", "grid", "random"]


class HyperparamSelectionSchema(Schema):
    """
    Sélection d'un hyperparamètre par l'utilisateur pour un modèle donné.
    selected_value est laissé en String pour accepter "20,50,100" ou "relu".
    (La logique de parsing peut se faire côté service.)
    """
    hyperparam_id = fields.Integer(required=True)
    selected_value = fields.String(required=True, validate=validate.Length(min=1))


class ModelSelectionSchema(Schema):
    """
    Modèle choisi dans la demande.
    - use_default_hyperparams = True => 'hyperparameters' doit être vide/absent.
    - use_default_hyperparams = False => au moins 1 hyperparamètre.
    """
    model_id = fields.Integer(required=True)
    use_default_hyperparams = fields.Boolean(required=True)
    hyperparameters = fields.List(fields.Nested(HyperparamSelectionSchema), required=False)

    @validates_schema
    def validate_defaults_vs_hp(self, data, **kwargs):
        use_default = data.get("use_default_hyperparams", True)
        hps = data.get("hyperparameters") or []
        if use_default and hps:
            raise ValidationError(
                "Quand 'use_default_hyperparams' est True, ne pas fournir 'hyperparameters'.",
                field_name="hyperparameters"
            )
        if not use_default and len(hps) == 0:
            raise ValidationError(
                "Fournir au moins un hyperparamètre quand 'use_default_hyperparams' est False.",
                field_name="hyperparameters"
            )


class TrainingRequestCreateSchema(Schema):
    """
    Création d'une demande d'entraînement.
    - cross_validation=true => cv_folds requis (>=2)
    - optimization_method='random' => n_iter_random requis (>=1)
    - modèles: unique par model_id
    - si optimization_method != 'none' ET modèle sans défauts => vérifier qu'au moins un HP a plusieurs valeurs (ex. '20,50')
    """
    dataset_id = fields.Integer(required=True)

    cross_validation = fields.Boolean(required=True)
    cv_folds = fields.Integer(required=False, allow_none=True, validate=validate.Range(min=2))

    optimization_method = fields.String(required=True, validate=validate.OneOf(_OPT_METHODS))
    n_iter_random = fields.Integer(required=False, allow_none=True, validate=validate.Range(min=1))

    status = fields.String(required=False, load_default="pending")  # sera forcé côté service si besoin
    models = fields.List(fields.Nested(ModelSelectionSchema), required=True, validate=validate.Length(min=1))

    @validates_schema
    def validate_cv_and_optim(self, data, **kwargs):
        # CV
        if data.get("cross_validation"):
            if not data.get("cv_folds"):
                raise ValidationError("cv_folds est requis quand cross_validation=true.", field_name="cv_folds")
        # Optim
        method = data.get("optimization_method", "none")
        if method == "random" and not data.get("n_iter_random"):
            raise ValidationError("n_iter_random est requis quand optimization_method='random'.", field_name="n_iter_random")

    @validates_schema
    def validate_unique_models(self, data, **kwargs):
        # unicité des modèles choisis
        model_ids = [m["model_id"] for m in data.get("models", [])]
        if len(model_ids) != len(set(model_ids)):
            raise ValidationError("Un même modèle ne peut pas être sélectionné plusieurs fois.", field_name="models")

    @validates_schema
    def validate_hp_for_optimization(self, data, **kwargs):
        """
        Si optimisation (grid/random), vérifier que :
        - Si use_default_hyperparams = True : OK (tous les hyperparamètres seront utilisés pour l'optimisation)
        - Si use_default_hyperparams = False : au moins un hyperparamètre avec plusieurs valeurs
        """
        method = data.get("optimization_method", "none")
        if method == "none":
            return

        for m in data.get("models", []):
            if m.get("use_default_hyperparams", True):
                # Avec les hyperparamètres par défaut, l'optimisation utilisera tous les hyperparamètres disponibles
                # Pas besoin de validation supplémentaire
                continue
            
            # Si l'utilisateur spécifie ses propres hyperparamètres, vérifier qu'il y en a au moins un avec plusieurs valeurs
            hps = m.get("hyperparameters") or []
            has_multi = any(("," in hp.get("selected_value", "")) for hp in hps)
            if not has_multi:
                raise ValidationError(
                    "Avec optimisation activée et hyperparamètres personnalisés, fournir au moins un hyperparamètre avec plusieurs valeurs (ex: '32,64').",
                    field_name="models"
                )
