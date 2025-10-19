from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import cache
from typing import Literal, Optional, List

import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder, MinMaxScaler

from app.extensions import db
from app.models.dataset import Dataset, Preprocessing
from app.dl.preprocessing.io import load_dataframe_smart, save_dataframe_smart



Encoding = Literal["none","label","onehot","target"]
HandleNulls = Literal["none","drop_rows","mean","median","mode","constant"]
Outliers = Literal["none","zscore","minmax","iqr"]
Oversampling = Literal["none","random","smote","adasyn"]

@dataclass
class PreprocessConfig:
    remove_columns: List[str] = field(default_factory=list)
    convert_numeric: List[str] = field(default_factory=list)
    handle_nulls: HandleNulls = "none"
    fill_constant: float | None = None
    encoding: Encoding = "none"
    drop_first: bool = False
    outlier_method: Outliers = "none"
    outlier_columns: List[str] = field(default_factory=list)
    oversampling: Oversampling = "none"
    target_col: str | None = None

def _remove(df, cols): return df.drop(columns=[c for c in cols if c in df.columns]) if cols else df
def _to_numeric(df, cols):
    for c in cols:
        if c in df.columns: df[c] = pd.to_numeric(df[c], errors="coerce")
    return df

def _handle_nulls(df, how: HandleNulls, fill_constant: float | None):
    if how == "none": return df
    if how == "drop_rows": return df.dropna()
    num = df.select_dtypes(include=[np.number]).columns
    obj = df.columns.difference(num)
    if how == "mean":
        df[num] = df[num].fillna(df[num].mean()); df[obj] = df[obj].fillna(df[obj].mode().iloc[0] if not df[obj].mode().empty else "")
    elif how == "median":
        df[num] = df[num].fillna(df[num].median()); df[obj] = df[obj].fillna(df[obj].mode().iloc[0] if not df[obj].mode().empty else "")
    elif how == "mode":
        for c in df.columns:
            m = df[c].mode(); df[c] = df[c].fillna(m.iloc[0] if not m.empty else 0)
    elif how == "constant":
        df = df.fillna(0 if fill_constant is None else fill_constant)
    return df

def _encode(df, enc: Encoding, target_col: str | None, drop_first: bool):
    if enc == "none": return df
    cats = df.select_dtypes(include=["object","category"]).columns.tolist()
    if target_col and target_col in cats: cats.remove(target_col)
    if not cats: return df
    if enc == "label":
        for c in cats: df[c] = LabelEncoder().fit_transform(df[c].astype(str)); return df
    if enc == "onehot":
        return pd.get_dummies(df, columns=cats, drop_first=drop_first)
    if enc == "target":
        if not target_col or target_col not in df.columns:
            raise ValueError("target_col requis pour target encoding")
        if df[target_col].dtype.kind not in "if":
            df[target_col] = LabelEncoder().fit_transform(df[target_col].astype(str))
        for c in cats:
            means = df.groupby(c)[target_col].mean()
            df[c] = df[c].map(means)
        return df
    return df

def _outliers(df, method: Outliers, cols: list[str]):
    cols = [c for c in cols if c in df.columns]
    if method == "none" or not cols: return df
    if method == "zscore":
        for c in cols:
            mu, sigma = df[c].mean(), df[c].std()
            if sigma and not np.isnan(sigma): df[c] = (df[c] - mu) / sigma
        return df
    if method == "minmax":
        df[cols] = MinMaxScaler().fit_transform(df[cols]); return df
    if method == "iqr":
        mask = pd.Series(True, index=df.index)
        for c in cols:
            Q1, Q3 = df[c].quantile([0.25, 0.75]); IQR = Q3 - Q1
            mask &= (df[c] >= Q1 - 1.5*IQR) & (df[c] <= Q3 + 1.5*IQR)
        return df.loc[mask]
    return df

def _oversample(df, target_col: str | None, method: Oversampling):
    if method == "none" or not target_col or target_col not in df.columns: return df
    from imblearn.over_sampling import RandomOverSampler, SMOTE, ADASYN
    y = df[target_col]
    # oversampling => seulement si cible catégorielle
    if y.dtype.kind in "f": return df
    if y.dtype.name in ["object","category"]:
        y = LabelEncoder().fit_transform(y.astype(str))
    X = df.drop(columns=[target_col])
    sampler = {"random": RandomOverSampler(), "smote": SMOTE(), "adasyn": ADASYN()}.get(method)
    if not sampler: return df
    Xr, yr = sampler.fit_resample(X, y)
    return pd.concat([pd.DataFrame(Xr, columns=X.columns), pd.Series(yr, name=target_col)], axis=1)

def apply_and_store_preprocessing(dataset_id: int, cfg_dict: dict, out_root: str | None = None) -> int:
    ds = db.session.get(Dataset, dataset_id)
    if not ds: raise ValueError("Dataset introuvable")
    df = load_dataframe_smart(ds.file_path)
    cfg = PreprocessConfig(**cfg_dict)

    # pipeline
    df = _remove(df, cfg.remove_columns)
    df = _to_numeric(df, cfg.convert_numeric)
    df = _handle_nulls(df, cfg.handle_nulls, cfg.fill_constant)
    df = _encode(df, cfg.encoding, cfg.target_col, cfg.drop_first)
    df = _outliers(df, cfg.outlier_method, cfg.outlier_columns)
    df = _oversample(df, cfg.target_col, cfg.oversampling)

    # save
    from pathlib import Path
    if out_root is None:
        out_root = Path("storage/datasets/processed") / f"ds_{dataset_id}"
    out_root = str(out_root)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = save_dataframe_smart(df, out_root, f"preprocessed_{ts}")

    # persist
    pr = Preprocessing(
        dataset_id=dataset_id,
        remove_columns=cfg.remove_columns,
        convert_numeric=cfg.convert_numeric,
        handle_nulls=cfg.handle_nulls,
        encoding=cfg.encoding,
        outlier_method=cfg.outlier_method,
        outlier_columns=cfg.outlier_columns,
        oversampling=cfg.oversampling,
        output_file_path=out_path,
        applied_at=datetime.now(timezone.utc),
    )
    db.session.add(pr)
    db.session.commit()
    return pr.preprocess_id


# -----------------
# Cache "plan" (stage)
# -----------------
def _cache_key(user_id: int, dataset_id: int) -> str:
    return f"pp:{user_id}:{dataset_id}"

def get_plan_from_cache(user_id: int, dataset_id: int) -> dict:
    return cache.get(_cache_key(user_id, dataset_id)) or {}

def stage_update_plan(user_id: int, dataset_id: int, payload: dict) -> dict:
    """
    Merge (update) le plan de prétraitement en cache et le retourne.
    """
    key = _cache_key(user_id, dataset_id)
    plan = cache.get(key) or {}
    plan.update({k: v for k, v in (payload or {}).items() if v is not None})
    cache.set(key, plan, timeout=3600)
    return plan

def clear_plan_from_cache(user_id: int, dataset_id: int) -> None:
    cache.delete(_cache_key(user_id, dataset_id))

# -----------------
# Application du plan & persistance
# -----------------
def _normalize_plan_to_cfg(dataset: Dataset, plan: dict) -> dict:
    """
    Traduit l'ancien "plan" dict (côté routes) vers le PreprocessConfig attendu
    par apply_and_store_preprocessing.
    """
    cfg: dict = {}
    # suppression de colonnes
    cfg["remove_columns"] = plan.get("remove_columns") or []

    # conversion numérique : peut être True (tout object) ou liste de colonnes
    cn = plan.get("convert_numeric")
    if cn is True:
        # charge un df juste pour détecter les colonnes object
        from app.dl.preprocessing.io import load_dataframe_smart
        df_tmp = load_dataframe_smart(dataset.file_path)
        cfg["convert_numeric"] = df_tmp.select_dtypes(include=["object"]).columns.tolist()
    elif isinstance(cn, list):
        cfg["convert_numeric"] = cn
    else:
        cfg["convert_numeric"] = []

    # gestion des NaN
    hn = plan.get("handle_nulls") or "none"
    # compat: certains anciens plans utilisaient "drop"
    if hn == "drop":
        hn = "drop_rows"
    cfg["handle_nulls"] = hn
    cfg["fill_constant"] = plan.get("fill_constant")

    # encodage
    cfg["encoding"] = plan.get("encoding") or "none"
    cfg["drop_first"] = bool(plan.get("drop_first", False))

    # outliers
    cfg["outlier_method"] = plan.get("outlier_method") or "none"
    cfg["outlier_columns"] = plan.get("outlier_columns") or []

    # oversampling
    cfg["oversampling"] = plan.get("oversampling") or "none"

    # target
    cfg["target_col"] = plan.get("target_col") or dataset.target_col

    return cfg

def apply_plan_and_persist(dataset: Dataset, user_id: int, plan: dict) -> str:
    """
    Conserve la signature attendue par tes routes:
    - Convertit le plan en PreprocessConfig dict
    - Appelle apply_and_store_preprocessing(dataset_id, cfg_dict)
    - Retourne le chemin du fichier de sortie
    """
    cfg_dict = _normalize_plan_to_cfg(dataset, plan)
    preprocess_id = apply_and_store_preprocessing(dataset.dataset_id, cfg_dict)

    pr = db.session.get(Preprocessing, preprocess_id)
    return pr.output_file_path if pr else ""
