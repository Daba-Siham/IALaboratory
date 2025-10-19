# scripts/seed_models.py
import sys, os, json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

from app import create_app
from app.extensions import db
from app.models.model_defs import Model, Hyperparameter, DefaultHyperparamSet, DefaultHyperparameter
from app.services.training_service import build_default_params_for 

# --- helpers ------------------------------------------------------------

def upsert_model(name: str, task_type: str, description: str) -> Model:
    """Créer ou mettre à jour un modèle ML."""
    m = db.session.query(Model).filter_by(name=name, task_type=task_type).first()
    if not m:
        m = Model(name=name, task_type=task_type)
        db.session.add(m)
    m.description = description
    db.session.flush()
    return m

def set_hyperparams(model_id: int, items: dict):
    """Met à jour le catalogue des hyperparamètres possibles pour un modèle."""
    db.session.query(Hyperparameter).filter_by(model_id=model_id).delete()
    for name, value in items.items():
        if isinstance(value, (list, dict)):
            value = json.dumps(value)
        hp = Hyperparameter(model_id=model_id, name=name, value=str(value))
        db.session.add(hp)

def insert_default_set(model: Model, task_type: str,
                       classification_type: str | None,
                       search_type: str):
    # Supprimer l’ancien set identique
    db.session.query(DefaultHyperparamSet).filter_by(
        model_id=model.model_id,
        task_type=task_type,
        classification_type=classification_type,
        optimization_method=search_type
    ).delete()

    cfg = build_default_params_for(model.name, task_type, classification_type, search_type)

    default_set = DefaultHyperparamSet(
        model_id=model.model_id,
        task_type=task_type,
        classification_type=classification_type,
        optimization_method=search_type,
        description=f"Defaults for {model.name} ({task_type}/{classification_type}/{search_type})"
    )
    db.session.add(default_set)
    db.session.flush()

    for name, values in cfg.items():
        db.session.add(DefaultHyperparameter(
            set_id=default_set.set_id,
            name=name,
            default_value=json.dumps(values)
        ))


# --- main ---------------------------------------------------------------

def main():
    app = create_app()
    with app.app_context():

        # ---------------- Classification --------------------------------
        classif_models = [
            ("SLP", "Single-layer perceptron"),
            ("MLP", "Multi-layer perceptron"),
            ("CNN", "Convolutional neural network"),
        ]

        for name, desc in classif_models:
            model = upsert_model(name, "classification", desc)

            # hyperparams catalogue générique (tous les possibles)
            if name == "SLP":
                set_hyperparams(
                    model.model_id,
                    {
                        "epochs": [10, 20, 50, 100],
                        "batch_size": [4, 8, 16, 32, 64, 128, 256, 512],
                        "neurons": [4, 8, 16, 32, 64, 128, 256, 512],
                        "activation": ["relu", "tanh", "leaky_relu"],
                        "optimizer": ["adam", "sgd", "rmsprop"],
                        "loss": ["binary_crossentropy", "sparse_categorical_crossentropy", "categorical_crossentropy"],
                    }
                )
            elif name == "MLP":
                set_hyperparams(
                    model.model_id,
                    {
                        "epochs": [10, 20, 50, 100],
                        "batch_size": [4, 8, 16, 32, 64, 128, 256, 512],
                        "n_layers": [1, 2, 3, 4],
                        "neurons_per_layer": [[64, 32], [128, 64], [64, 32, 16], [128, 64, 32]],
                        "activation": ["relu", "tanh", "leaky_relu"],
                        "optimizer": ["adam", "sgd", "rmsprop"],
                        "loss": ["binary_crossentropy", "sparse_categorical_crossentropy", "categorical_crossentropy"],
                    }
                )
            elif name == "CNN":
                set_hyperparams(
                    model.model_id,
                    {
                        "epochs": [10, 20, 50, 100],
                        "batch_size": [16, 32, 64, 128, 256, 512],
                        "conv_layers": [1, 2, 3, 4],
                        "filters": [[32, 64], [32, 64, 128], [64, 128], [64, 128, 256]],
                        "kernel_size": [3, 5, 7],
                        "pool_size": [2, 3],
                        "batch_norm": [True, False],
                        "dense_layers": [0, 1, 2],
                        "dense_neurons": [[128], [128, 64], [256], [256, 128]],
                        "dropout": [0.0, 0.2, 0.3, 0.4, 0.5],
                        "activation": ["relu", "tanh", "leaky_relu"],
                        "optimizer": ["adam", "sgd", "rmsprop"],
                        "loss": ["binary_crossentropy", "sparse_categorical_crossentropy", "categorical_crossentropy"],
                    }
                )

            # 4 cas: binary/multi × none/grid
            for ctype in ["binary", "multi"]:
                for search_type in ["none", "grid"]:
                    insert_default_set(model, "classification", ctype, search_type)

        # ---------------- Régression ------------------------------------
        regress_models = [
            ("SLP", "Single-layer perceptron"),
            ("MLP", "Multi-layer perceptron"),
            ("CNN", "Convolutional neural network"),
        ]

        for name, desc in regress_models:
            model = upsert_model(name, "regression", desc)

            if name == "SLP":
                set_hyperparams(
                    model.model_id,
                    {
                        "epochs": [10, 20, 50, 100],
                        "batch_size": [4, 8, 16, 32, 64, 128, 256, 512],
                        "neurons": [4, 8, 16, 32, 64, 128, 256, 512],
                        "activation": ["relu", "tanh", "leaky_relu"],
                        "optimizer": ["adam", "sgd", "rmsprop"],
                        "loss": ["mean_squared_error", "mean_absolute_error", "huber", "log_cosh"],
                        "metric": ["mae", "mse", "mape", "cosine"],
                    }
                )
            elif name == "MLP":
                set_hyperparams(
                    model.model_id,
                    {
                        "epochs": [10, 20, 50, 100],
                        "batch_size": [4, 8, 16, 32, 64, 128, 256, 512],
                        "n_layers": [1, 2, 3, 4],
                        "neurons_per_layer": [[64, 32], [128, 64], [64, 32, 16], [128, 64, 32]],
                        "activation": ["relu", "tanh", "leaky_relu"],
                        "optimizer": ["adam", "sgd", "rmsprop"],
                        "loss": ["mean_squared_error", "mean_absolute_error", "huber", "log_cosh"],
                        "metric": ["mae", "mse", "mape", "cosine"],
                    }
                )
            elif name == "CNN":
                set_hyperparams(
                    model.model_id,
                    {
                        "epochs": [10, 20, 50, 100],
                        "batch_size": [16, 32, 64, 128, 256, 512],
                        "conv_layers": [1, 2, 3, 4],
                        "filters": [[32, 64], [32, 64, 128], [64, 128], [64, 128, 256]],
                        "kernel_size": [3, 5, 7],
                        "pool_size": [2, 3],
                        "batch_norm": [True, False],
                        "dense_layers": [0, 1, 2],
                        "dense_neurons": [[128], [128, 64], [256], [256, 128]],
                        "dropout": [0.0, 0.2, 0.3, 0.4, 0.5],
                        "activation": ["relu", "tanh", "leaky_relu"],
                        "optimizer": ["adam", "sgd", "rmsprop"],
                        "loss": ["mean_squared_error", "mean_absolute_error", "huber", "log_cosh"],
                        "metric": ["mae", "mse", "mape", "cosine"],
                    }
                )

            # régression: seulement none et grid
            for search_type in ["none", "grid"]:
                insert_default_set(model, "regression", None, search_type)

        # ---------------- Commit ---------------------------------------
        db.session.commit()
        print("✅ seed models + hyperparameters + defaults OK (4 cas classif générés)")

if __name__ == "__main__":
    main()
