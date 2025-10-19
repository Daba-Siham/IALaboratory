# app/services/analysis_service.py
from __future__ import annotations

import numpy as np
import pandas as pd
from datetime import datetime, timezone
from sqlalchemy.orm import joinedload

from app.models.training import RequestModel, RequestAnalysis, TrainingRequest
from app.extensions import db
from app.models.dataset import Dataset, InfoDataset
from app.dl.preprocessing.io import load_dataframe_smart
from app.dl.preprocessing.inspect import build_dataset_info

# -----------------
# Calcul infoDataset
# -----------------

def _columns_overview(df: pd.DataFrame) -> dict:
    return {col: str(df[col].dtype) for col in df.columns}

def _numeric_stats(df: pd.DataFrame) -> dict:
    return df.select_dtypes(include=["float64", "int64", "float32", "int32"]).describe().to_dict()

def _missing_values(df: pd.DataFrame) -> dict:
    return df.isnull().sum().to_dict()

def _categorical_distribution(df: pd.DataFrame) -> dict:
    out = {}
    cat_cols = df.select_dtypes(include=["object", "category"]).columns
    for col in cat_cols:
        n_unique = df[col].nunique(dropna=True)
        if 1 < n_unique <= 20:
            vc = (df[col].value_counts(normalize=True, dropna=True).round(3) * 100).astype(float).to_dict()
            out[col] = vc
    return out


def compute_and_store_info(dataset_id: int, source: str = "raw") -> int:
    ds = db.session.get(Dataset, dataset_id)
    if not ds:
        raise ValueError("Dataset introuvable")

    # Charger le bon fichier
    if source == "cleaned":
        from app.models.dataset import Preprocessing
        pp = db.session.query(Preprocessing).filter_by(dataset_id=dataset_id).first()
        if not pp or not pp.output_file_path:
            raise ValueError("Fichier nettoyé introuvable")
        file_path = pp.output_file_path
    else:
        file_path = ds.file_path

    df = load_dataframe_smart(file_path)
    payload = build_dataset_info(df)

    # ⚠️ Supprimer l’ancien enregistrement pour ce dataset+source
    db.session.query(InfoDataset).filter_by(dataset_id=dataset_id, source=source).delete()

    # Créer le nouvel InfoDataset
    info = InfoDataset(
        dataset_id=dataset_id,
        source=source,
        n_rows=payload["n_rows"],
        n_columns=payload["n_columns"],
        columns_overview=payload["columns_overview"],
        numeric_stats=payload["numeric_stats"],
        missing_values=payload["missing_values"],
        duplicated_rows=payload["duplicated_rows"],
        categorical_distribution=payload["categorical_distribution"],
        memory_usage_mb=payload["memory_usage_mb"],
        created_at=datetime.now(timezone.utc),
    )
    db.session.add(info)
    db.session.commit()
    return info.info_id


# ---- Alias de compatibilité pour les routes / services ----
def compute_info_dataset(dataset_id: int) -> int:
    """
    Compatibilité: certaines parties du code importent compute_info_dataset.
    Délègue à compute_and_store_info et retourne l'ID de InfoDataset créé.
    """
    return compute_and_store_info(dataset_id)

# -----------------
# Estimation d'analyse pré-entraînement
# -----------------

def _extract_param_value(param_config: dict, names, default=1):
    if isinstance(names, str):
        names = [names]
    for n in names:
        if n in param_config:
            v = param_config[n]
            if isinstance(v, list):
                flat = []
                for item in v:
                    if isinstance(item, list):
                        flat.extend([x for x in item if isinstance(x, (int, float))])
                    elif isinstance(item, (int, float)):
                        flat.append(item)
                return max(flat) if flat else default
            return v
    return default

def _estimate_ops_and_time(n_samples: int, n_features: int, param_config: dict,
                           search_type: str, use_cv: bool, cv: int, n_iter_random: int,
                           classification_type: str) -> dict:
    param_groups = {
        'epochs': ['epochs', 'n_epochs', 'max_epochs', 'nbr_epochs'],
        'batch_size': ['batch_size', 'batch', 'mini_batch_size'],
        'model_size': ['neurons', 'nbr_neurons', 'neurons_per_layer', 'filters', 'dense_neurons', 'hidden_units', 'units'],
        'n_layers': ['n_layers', 'conv_layers', 'dense_layers'],
        'kernel_size': ['kernel_size', 'kernel_sizes'],
    }

    epochs = _extract_param_value(param_config, param_groups['epochs'], 50)
    batch_size = _extract_param_value(param_config, param_groups['batch_size'], 32)
    model_size = _extract_param_value(param_config, param_groups['model_size'], 64)
    n_layers = _extract_param_value(param_config, param_groups['n_layers'], 1)
    kernel_size = _extract_param_value(param_config, param_groups['kernel_size'], 3)

    if search_type == "none":
        n_models = 1
    elif search_type == "grid":
        n_combinations = 1
        for _, values in param_config.items():
            if isinstance(values, list):
                n_combinations *= len(values)
        n_models = n_combinations * (cv if use_cv else 1)
    else:  # random
        n_models = (n_iter_random or 1) * (cv if use_cv else 1)

    if any(k in param_config for k in ['filters', 'conv_layers', 'kernel_size', 'kernel_sizes']):
        complexity_factor = 2.5
        ops_per_sample = n_features * model_size * (kernel_size if isinstance(kernel_size, (int, float)) else 3) * n_layers
    elif any(k in param_config for k in ['n_layers', 'neurons_per_layer']):
        complexity_factor = 1.5
        ops_per_sample = n_features * model_size * n_layers
    else:
        complexity_factor = 1.0
        ops_per_sample = n_features * model_size

    ops_per_epoch = n_samples * ops_per_sample * complexity_factor * 1e-6
    time_per_epoch = ops_per_epoch / 1000.0  # secondes (hypothèse)

    batches_per_epoch = max(1, n_samples / max(1, int(batch_size)))
    total_epochs = int(epochs) * n_models
    estimated_time = time_per_epoch * batches_per_epoch * total_epochs

    if any(k in param_config for k in ['filters', 'conv_layers', 'kernel_size', 'kernel_sizes']):
        conv_params = n_features * model_size * (kernel_size if isinstance(kernel_size, (int, float)) else 3)
        dense_params = model_size * model_size + model_size
        total_params = int(conv_params + dense_params)
    elif any(k in param_config for k in ['n_layers', 'neurons_per_layer']):
        input_params = n_features * model_size
        hidden_params = model_size * model_size * max(0, int(n_layers) - 1)
        n_classes = 1 if (classification_type == 'binary' or 'regression' in classification_type.lower()) else 2
        output_params = model_size * n_classes
        total_params = int(input_params + hidden_params + output_params)
    else:
        input_params = n_features * model_size
        n_classes = 1 if (classification_type == 'binary' or 'regression' in classification_type.lower()) else 2
        output_params = model_size * n_classes
        total_params = int(input_params + output_params + model_size)

    if total_params < 1_000:
        level = "simple"
    elif total_params < 100_000:
        level = "moyen"
    else:
        level = "complexe"

    return {
        "ops_per_epoch": float(ops_per_epoch),
        "time_per_epoch_sec": float(time_per_epoch),
        "total_epochs": int(total_epochs),
        "estimated_time_sec": float(estimated_time),
        "n_parameters": int(total_params),
        "complexity_level": level,
    }

def estimate_training_analysis_for_request_model(request_model_id: int,
                                                 param_config: dict,
                                                 search_type: str,
                                                 classification_type: str,
                                                 use_cv: bool,
                                                 cv: int | None,
                                                 n_iter_random: int | None) -> RequestAnalysis:
    rm = db.session.query(RequestModel) \
        .options(joinedload(RequestModel.training_request)) \
        .filter(RequestModel.request_model_id == request_model_id).first()
    if not rm:
        raise ValueError("RequestModel introuvable")

    tr: TrainingRequest = rm.training_request
    ds = db.session.get(Dataset, tr.dataset_id)
    if not ds:
        raise ValueError("Dataset introuvable")

    info = db.session.query(InfoDataset).filter_by(dataset_id=ds.dataset_id) \
        .order_by(InfoDataset.info_id.desc()).first()

    if info:
        n_samples = info.n_rows
        n_features = info.n_columns
    else:
        df = pd.read_csv(ds.file_path)
        n_samples, n_features = df.shape

    cv = int(cv or 1)
    est = _estimate_ops_and_time(
        n_samples=n_samples,
        n_features=n_features,
        param_config=param_config,
        search_type=search_type,
        use_cv=bool(use_cv),
        cv=cv,
        n_iter_random=int(n_iter_random or 1),
        classification_type=classification_type or "binary",
    )

    ra = RequestAnalysis(
        request_model_id=request_model_id,
        ops_per_epoch=est["ops_per_epoch"],
        time_per_epoch_sec=est["time_per_epoch_sec"],
        total_epochs=est["total_epochs"],
        estimated_time_sec=est["estimated_time_sec"],
        n_parameters=est["n_parameters"],
        complexity_level=est["complexity_level"],
    )
    db.session.add(ra)
    db.session.commit()
    return ra
