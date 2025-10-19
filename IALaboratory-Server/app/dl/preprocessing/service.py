# app/dl/preprocessing/service.py
from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional

import pandas as pd

from app.extensions import db
from app.dl.preprocessing.io import load_dataframe_smart, save_dataframe_smart
from app.dl.preprocessing.inspect import build_dataset_info
from app.dl.preprocessing.transforms import PreprocessingConfig, apply_preprocessing_steps

# Modèles SQLAlchemy (ajuste si tes noms diffèrent)
from app.models.dataset import Dataset, Preprocessing  # InfoDataset peut être dans le même module
try:
    from app.models.dataset import InfoDataset
except Exception:
    InfoDataset = None  # si pas encore défini


# --------- INFO DATASET ---------

def compute_and_store_info(dataset_id: int) -> int:
    """
    Lit le CSV, calcule les infos (infoDataset) et persiste.
    Retourne info_id créé.
    """
    ds: Dataset = db.session.get(Dataset, dataset_id)
    if not ds:
        raise ValueError("Dataset introuvable")

    df = load_dataframe_smart(ds.file_path)
    info_payload = build_dataset_info(df)

    # Si le modèle InfoDataset n'existe pas encore, tu peux l’ajouter dans app.models.dataset
    if InfoDataset is None:
        raise RuntimeError("Le modèle InfoDataset n'est pas défini. Ajoute-le dans app.models.dataset.")

    info = InfoDataset(
        dataset_id=dataset_id,
        n_rows=info_payload["n_rows"],
        n_columns=info_payload["n_columns"],
        columns_overview=info_payload["columns_overview"],
        numeric_stats=info_payload["numeric_stats"],
        missing_values=info_payload["missing_values"],
        duplicated_rows=info_payload["duplicated_rows"],
        categorical_distribution=info_payload["categorical_distribution"],
        memory_usage_mb=info_payload["memory_usage_mb"],
        created_at=datetime.now(timezone.utc),
    )
    db.session.add(info)
    db.session.commit()
    return info.info_id


# --------- PREPROCESSING ---------

def apply_and_store_preprocessing(
    dataset_id: int,
    config_dict: Dict[str, Any],
    output_root: Optional[str] = None,
) -> int:
    """
    Applique un PreprocessingConfig, sauvegarde le CSV résultant, persiste la ligne 'preprocessing'.
    Retourne preprocess_id créé.
    """
    ds: Dataset = db.session.get(Dataset, dataset_id)
    if not ds:
        raise ValueError("Dataset introuvable")

    df = load_dataframe_smart(ds.file_path)

    cfg = PreprocessingConfig(**config_dict)
    df_out = apply_preprocessing_steps(df, cfg)

    if output_root is None:
        output_root = Path("storage") / "datasets" / "processed" / f"ds_{dataset_id}"
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    _, file_path = save_dataframe_smart(df_out, str(output_root), f"preprocessed_{ts}")

    pr = Preprocessing(
        dataset_id=dataset_id,
        remove_columns=cfg.remove_columns,
        convert_numeric=cfg.convert_numeric,
        handle_nulls=cfg.handle_nulls,
        encoding=cfg.encoding,
        outlier_method=cfg.outlier_method,
        outlier_columns=cfg.outlier_columns,
        oversampling=cfg.oversampling,
        output_file_path=file_path,
        applied_at=datetime.now(timezone.utc),
    )
    db.session.add(pr)
    db.session.commit()
    return pr.preprocess_id
