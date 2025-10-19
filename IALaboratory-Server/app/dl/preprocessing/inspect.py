from __future__ import annotations
import numpy as np, pandas as pd

def build_dataset_info(df: pd.DataFrame) -> dict:
    info = {
        "n_rows": int(df.shape[0]),
        "n_columns": int(df.shape[1]),
        "columns_overview": [],
        "numeric_stats": {},
        "missing_values": df.isna().sum().astype(int).to_dict(),
        "duplicated_rows": int(df.duplicated().sum()),
        "categorical_distribution": {},
        "memory_usage_mb": round(float(df.memory_usage(deep=True).sum()) / (1024*1024), 3),
    }
    # colonnes
    for c in df.columns:
        s = df[c]
        info["columns_overview"].append({
            "name": c,
            "dtype": str(s.dtype),
            "nunique": int(s.nunique(dropna=True)),
            "samples": [str(v) for v in s.dropna().astype(str).unique()[:3]],
        })
    # stats num
    num = df.select_dtypes(include=[np.number])
    if not num.empty:
        info["numeric_stats"] = num.describe().to_dict()
    # dist catégorielles (cardinalité <= 20)
    cats = df.select_dtypes(include=["object","category"]).columns
    for c in cats:
        k = df[c].nunique(dropna=True)
        if 1 < k <= 20:
            vc = (df[c].value_counts(normalize=True, dropna=True) * 100).round(3)
            info["categorical_distribution"][c] = {str(k): float(v) for k,v in vc.to_dict().items()}
    return info
