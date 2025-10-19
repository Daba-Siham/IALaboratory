# app/dl/preprocessing/transforms.py
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Literal, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder, MinMaxScaler
from imblearn.over_sampling import RandomOverSampler, SMOTE, ADASYN


EncodingType = Literal["label", "onehot", "target", "none"]
HandleNullsType = Literal["drop_rows", "mean", "median", "mode", "constant", "none"]
OutlierMethod = Literal["zscore", "minmax", "iqr", "none"]
OversamplingType = Literal["random", "smote", "adasyn", "none"]


@dataclass
class PreprocessingConfig:
    remove_columns: List[str] = field(default_factory=list)
    convert_numeric: List[str] = field(default_factory=list)
    handle_nulls: HandleNullsType = "none"
    fill_constant: Optional[float] = None  # utilisé si handle_nulls == "constant"
    encoding: EncodingType = "none"
    drop_first: bool = False               # seulement pour onehot
    outlier_method: OutlierMethod = "none"
    outlier_columns: List[str] = field(default_factory=list)
    oversampling: OversamplingType = "none"
    target_col: Optional[str] = None       # requis pour target encoding & oversampling


def _remove_columns(df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
    cols = [c for c in cols if c in df.columns]
    return df.drop(columns=cols) if cols else df


def _convert_numeric(df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
    for c in cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def _handle_nulls(df: pd.DataFrame, how: HandleNullsType, fill_constant: Optional[float] = None) -> pd.DataFrame:
    if how == "none":
        return df
    if how == "drop_rows":
        return df.dropna()
    num_cols = df.select_dtypes(include=[np.number]).columns
    obj_cols = df.columns.difference(num_cols)

    if how == "mean":
        df[num_cols] = df[num_cols].fillna(df[num_cols].mean())
        df[obj_cols] = df[obj_cols].fillna(df[obj_cols].mode().iloc[0] if not df[obj_cols].mode().empty else "")
    elif how == "median":
        df[num_cols] = df[num_cols].fillna(df[num_cols].median())
        df[obj_cols] = df[obj_cols].fillna(df[obj_cols].mode().iloc[0] if not df[obj_cols].mode().empty else "")
    elif how == "mode":
        for c in df.columns:
            mode_val = df[c].mode()
            df[c] = df[c].fillna(mode_val.iloc[0] if not mode_val.empty else 0)
    elif how == "constant":
        val = 0 if fill_constant is None else fill_constant
        df = df.fillna(val)
    return df


def _encode(df: pd.DataFrame, enc: EncodingType, target_col: Optional[str], drop_first: bool) -> pd.DataFrame:
    if enc == "none":
        return df
    cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
    if target_col and target_col in cat_cols:
        # On n’encode pas la target ici (elle sera encodée côté modèle si besoin)
        cat_cols.remove(target_col)

    if not cat_cols:
        return df

    if enc == "label":
        for c in cat_cols:
            df[c] = LabelEncoder().fit_transform(df[c].astype(str))
        return df

    if enc == "onehot":
        return pd.get_dummies(df, columns=cat_cols, drop_first=drop_first)

    if enc == "target":
        if target_col is None or target_col not in df.columns:
            raise ValueError("target_col requis pour le target encoding")
        # On s’assure que la target est numérique
        if df[target_col].dtype not in [np.int64, np.int32, np.float32, np.float64]:
            df[target_col] = LabelEncoder().fit_transform(df[target_col].astype(str))
        for c in cat_cols:
            means = df.groupby(c)[target_col].mean()
            df[c] = df[c].map(means)
        return df

    return df


def _outliers(df: pd.DataFrame, method: OutlierMethod, cols: List[str]) -> pd.DataFrame:
    cols = [c for c in cols if c in df.columns]
    if method == "none" or not cols:
        return df

    if method == "zscore":
        for c in cols:
            mu, sigma = df[c].mean(), df[c].std()
            if sigma == 0 or np.isnan(sigma):
                continue
            df[c] = (df[c] - mu) / sigma
        return df

    if method == "minmax":
        scaler = MinMaxScaler()
        df[cols] = scaler.fit_transform(df[cols])
        return df

    if method == "iqr":
        before = df.shape[0]
        mask = pd.Series(True, index=df.index)
        for c in cols:
            Q1 = df[c].quantile(0.25)
            Q3 = df[c].quantile(0.75)
            IQR = Q3 - Q1
            mask &= (df[c] >= Q1 - 1.5 * IQR) & (df[c] <= Q3 + 1.5 * IQR)
        df = df.loc[mask]
        # Option: logger combien ont été supprimées
        # removed = before - df.shape[0]
        return df

    return df


def _oversample_if_needed(df: pd.DataFrame, method: OversamplingType, target_col: Optional[str]) -> pd.DataFrame:
    if method == "none":
        return df
    if not target_col or target_col not in df.columns:
        return df

    y = df[target_col]
    # oversampling = classification only (si y semble catégorielle)
    # -> On encode la cible si object
    if y.dtype.name in ["object", "category"]:
        y = LabelEncoder().fit_transform(y.astype(str))
    elif y.dtype.kind in ["f"]:
        # cible float -> probablement régression => pas d'oversampling
        return df

    X = df.drop(columns=[target_col])
    sampler = {
        "random": RandomOverSampler(),
        "smote": SMOTE(),
        "adasyn": ADASYN(),
    }.get(method)
    if sampler is None:
        return df

    X_res, y_res = sampler.fit_resample(X, y)
    df_res = pd.concat(
        [pd.DataFrame(X_res, columns=X.columns), pd.Series(y_res, name=target_col)],
        axis=1
    )
    return df_res


def apply_preprocessing_steps(df: pd.DataFrame, cfg: PreprocessingConfig) -> pd.DataFrame:
    """
    Applique séquentiellement toutes les étapes du config.
    """
    # 1) remove
    df = _remove_columns(df, cfg.remove_columns)

    # 2) convert numeric
    df = _convert_numeric(df, cfg.convert_numeric)

    # 3) NA
    df = _handle_nulls(df, cfg.handle_nulls, cfg.fill_constant)

    # 4) encoding
    df = _encode(df, cfg.encoding, cfg.target_col, cfg.drop_first)

    # 5) outliers
    df = _outliers(df, cfg.outlier_method, cfg.outlier_columns)

    # 6) oversampling (classification only)
    df = _oversample_if_needed(df, cfg.oversampling, cfg.target_col)

    return df
