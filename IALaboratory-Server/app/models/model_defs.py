# app/models/model_defs.py
from app.extensions import db
from sqlalchemy.orm import relationship
from sqlalchemy import UniqueConstraint
from app.models.sqltypes import JSONBCompat


class Model(db.Model):
    __tablename__ = "models"

    model_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    task_type = db.Column(db.String(30), nullable=False)  # "classification" | "regression"
    description = db.Column(db.Text)
    # ⚠️ Était JSONB -> devient JSONBCompat
    # default_params = db.Column(JSONBCompat, nullable=True)

    hyperparameters = relationship(
        "Hyperparameter",
        back_populates="model",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    default_sets = relationship(
        "DefaultHyperparamSet",
        back_populates="model",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        UniqueConstraint("name", name="uq_models_name"),
    )


class Hyperparameter(db.Model):
    __tablename__ = "hyperparameters"

    hyperparam_id = db.Column(db.Integer, primary_key=True)
    model_id = db.Column(db.Integer, db.ForeignKey("models.model_id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    # On stocke le "catalogue" des valeurs en texte (CSV/JSON)
    value = db.Column(db.Text, nullable=True)

    model = relationship("Model", back_populates="hyperparameters")

    __table_args__ = (
        UniqueConstraint("model_id", "name", name="uq_hp_model_name"),
    )

    def __repr__(self) -> str:
        return f"<Hyperparam id={self.hyperparam_id} model={self.model_id} name={self.name}>"

class DefaultHyperparamSet(db.Model):
    __tablename__ = "default_hyperparam_sets"

    set_id = db.Column(db.Integer, primary_key=True)
    model_id = db.Column(db.Integer, db.ForeignKey("models.model_id"), nullable=False)
    task_type = db.Column(db.String(30), nullable=False)          # classification | regression
    classification_type = db.Column(db.String(30), nullable=True) # binary | multi-class | NULL
    optimization_method = db.Column(db.String(30), nullable=False, default="none")  # none | grid | random ...
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())

    model = relationship("Model", back_populates="default_sets")
    defaults = relationship("DefaultHyperparameter", back_populates="set", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint(
            "model_id", "task_type", "classification_type", "optimization_method",
            name="uq_default_set_signature"
        ),
    )


class DefaultHyperparameter(db.Model):
    __tablename__ = "default_hyperparameters"

    default_id = db.Column(db.Integer, primary_key=True)
    set_id = db.Column(db.Integer, db.ForeignKey("default_hyperparam_sets.set_id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    default_value = db.Column(db.Text, nullable=False)  # JSON string

    set = relationship("DefaultHyperparamSet", back_populates="defaults")
