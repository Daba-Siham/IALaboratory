# app/models/training.py
from app.extensions import db
from app.models.sqltypes import JSONBCompat

class TrainingRequest(db.Model):
    __tablename__ = "training_requests"

    request_id = db.Column(db.Integer, primary_key=True)

    # ✅ FKs (clé du problème)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    dataset_id = db.Column(db.Integer, db.ForeignKey("datasets.dataset_id"), nullable=False)

    cross_validation = db.Column(db.Boolean, nullable=False, default=False)
    cv_folds = db.Column(db.Integer, nullable=True)
    optimization_method = db.Column(db.String(20), nullable=False)  # "grid" / "random"
    n_iter_random = db.Column(db.Integer, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="pending")
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())

    # 🔗 Relations
    user = db.relationship("User", back_populates="training_requests")
    dataset = db.relationship("Dataset")
    request_models = db.relationship(
        "RequestModel", back_populates="training_request", cascade="all, delete-orphan"
    )


class RequestModel(db.Model):
    __tablename__ = "request_models"

    request_model_id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey("training_requests.request_id"), nullable=False)
    model_id = db.Column(db.Integer, db.ForeignKey("models.model_id"), nullable=False)
    use_default_hyperparams = db.Column(db.Boolean, nullable=False, default=True)

    training_request = db.relationship("TrainingRequest", back_populates="request_models")
    model = db.relationship("Model")
    selected_hyperparameters = db.relationship(
        "RequestHyperparameter", back_populates="request_model", cascade="all, delete-orphan"
    )
    results = db.relationship(
        "TrainingResult", back_populates="request_model", cascade="all, delete-orphan"
    )
    analyses = db.relationship(
        "RequestAnalysis", back_populates="request_model", cascade="all, delete-orphan"
    )


class RequestHyperparameter(db.Model):
    __tablename__ = "request_hyperparameters"

    request_hyperparam_id = db.Column(db.Integer, primary_key=True)
    request_model_id = db.Column(db.Integer, db.ForeignKey("request_models.request_model_id"), nullable=False)
    hyperparam_id = db.Column(db.Integer, db.ForeignKey("hyperparameters.hyperparam_id"), nullable=False)
    selected_value = db.Column(db.String(120), nullable=True)

    request_model = db.relationship("RequestModel", back_populates="selected_hyperparameters")
    hyperparameter = db.relationship("Hyperparameter")


class TrainingResult(db.Model):
    __tablename__ = "training_results"

    result_id = db.Column(db.Integer, primary_key=True)
    request_model_id = db.Column(db.Integer, db.ForeignKey("request_models.request_model_id"), nullable=False)
    metrics = db.Column(JSONBCompat, nullable=True)
    trained_model_path = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())

    request_model = db.relationship("RequestModel", back_populates="results")


class RequestAnalysis(db.Model):
    __tablename__ = "request_analyses"

    analysis_id = db.Column(db.Integer, primary_key=True)
    request_model_id = db.Column(db.Integer, db.ForeignKey("request_models.request_model_id"), nullable=False)
    ops_per_epoch = db.Column(db.Integer, nullable=True)
    time_per_epoch_sec = db.Column(db.Numeric, nullable=True)
    total_epochs = db.Column(db.Integer, nullable=True)
    estimated_time_sec = db.Column(db.Numeric, nullable=True)
    n_parameters = db.Column(db.Integer, nullable=True)
    complexity_level = db.Column(db.String(20), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())

    request_model = db.relationship("RequestModel", back_populates="analyses")
