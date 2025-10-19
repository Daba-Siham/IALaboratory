from __future__ import annotations
import csv, os
import pandas as pd

POSSIBLE_DELIMS = [",", ";", "\t", "|"]

def _sniff(path: str) -> str | None:
    try:
        with open(path, "rb") as f:
            sample = f.read(64 * 1024).decode("utf-8", errors="ignore")
        dialect = csv.Sniffer().sniff(sample, delimiters=",".join(POSSIBLE_DELIMS))
        return dialect.delimiter if dialect.delimiter in POSSIBLE_DELIMS else None
    except Exception:
        return None

def load_dataframe_smart(path: str, delimiter: str | None = None, encoding: str | None = None) -> pd.DataFrame:
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    delims = [d for d in [delimiter, _sniff(path), ",", ";", "\t", "|"] if d]
    encs = [e for e in [encoding, "utf-8", "latin-1", "cp1252"] if e]
    last_err = None
    for enc in encs:
        for sep in delims:
            try:
                df = pd.read_csv(path, sep=sep, encoding=enc)
                if df.shape[1] >= 1:
                    return df
            except Exception as e:
                last_err = e
    raise ValueError(f"Impossible de lire {path} ({last_err})")

def save_dataframe_smart(df: pd.DataFrame, out_dir: str, base_name: str) -> str:
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"{base_name}.csv")
    df.to_csv(out, index=False)
    return out
