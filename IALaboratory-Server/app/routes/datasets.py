# app/routes/datasets.py

from __future__ import annotations

import os
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
from flask import Blueprint, request, jsonify, send_file, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db, cache
from app.models import user
from app.models.dataset import Dataset, Preprocessing, InfoDataset
from app.schemas.datasets import AnalyzeDatasetSchema, PreprocessStageSchema
from app.utils.file_storage import ensure_dir 

from werkzeug.utils import secure_filename

from app.services.analysis_service import compute_and_store_info
from app.services.preprocessing_service import apply_and_store_preprocessing

from app.models.user import User
bp = Blueprint("datasets", __name__, url_prefix="/api/datasets")


# ...
def _user_id_from_identity():
    uid = get_jwt_identity()
    if uid is None:
        return None
    # essayer comme entier
    try:
        return int(uid)
    except (TypeError, ValueError):
        pass
    # sinon, via l'email
    u = User.query.filter_by(email=str(uid)).first()
    return getattr(u, "user_id", getattr(u, "id", None)) if u else None

def _serialize_dataset(ds: Dataset) -> dict:
    cleaned_available = False
    cleaned_name = None

    try:
        ds_id = getattr(ds, "dataset_id", getattr(ds, "id", None))
        pp = db.session.query(Preprocessing).filter_by(dataset_id=ds_id).first()

        if pp and pp.output_file_path:
            raw = str(pp.output_file_path).strip()  # <- enlève l’espace en tête éventuel
            if raw:
                p = Path(raw)

                # On construit une liste de chemins candidats à tester
                candidates = []
                if not p.is_absolute():
                    app_root = Path(current_app.root_path)
                    proj_root = app_root.parent
                    candidates += [(app_root / p).resolve(), (proj_root / p).resolve()]
                else:
                    candidates.append(p)
                    # Cas Windows/anciens chemins absolus qui ont bougé : on rebase à partir de "storage"
                    if not p.exists() and "storage" in p.parts:
                        try:
                            idx = p.parts.index("storage")
                            rebased = (Path(current_app.root_path) / Path(*p.parts[idx:])).resolve()
                            candidates.append(rebased)
                        except ValueError:
                            pass

                target = next((c for c in candidates if c.exists()), None)
                if target:
                    cleaned_available = True
                    cleaned_name = target.name

    except Exception as e:
        # On log en warning, mais JAMAIS on ne casse la sérialisation
        current_app.logger.warning(f"_serialize_dataset cleaned check failed (ds={getattr(ds,'dataset_id', None)}): {e}")

    return {
        "dataset_id": getattr(ds, "dataset_id", getattr(ds, "id", None)),
        "user_id": ds.user_id,
        "name": ds.name,
        "file_path": ds.file_path,
        "status": getattr(ds, "status", "ready"),
        "target_col": getattr(ds, "target_col", getattr(ds, "target_column", None)),
        "created_at": ds.created_at.isoformat() if getattr(ds, "created_at", None) else None,
        # NEW
        "cleaned_available": cleaned_available,
        "cleaned_name": cleaned_name,
    }

def _serialize_info(ds: Dataset, info: InfoDataset) -> dict:
    return {
        "dataset_id": ds.dataset_id,
        "name": ds.name,
        "status": getattr(ds, "status", "ready"),
        "target_col": getattr(ds, "target_col", getattr(ds, "target_column", None)),
        "info_id": info.info_id,
        "n_rows": info.n_rows,
        "n_columns": info.n_columns,
        "columns_overview": info.columns_overview or {},
        "numeric_stats": info.numeric_stats or {},
        "missing_values": info.missing_values or {},
        "duplicated_rows": info.duplicated_rows or 0,
        "categorical_distribution": info.categorical_distribution or {},
        "memory_usage_mb": float(info.memory_usage_mb) if info.memory_usage_mb is not None else None,
        "created_at": info.created_at.isoformat() if getattr(info, "created_at", None) else None,
    }


@bp.get("")
@jwt_required()
def list_datasets():
    """
    /api/datasets
    /api/datasets?owner=me | scope=me | mine=1
    """
    user_id = _user_id_from_identity()
    if not user_id:
        return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 401

    scope = request.args.get("owner") or request.args.get("scope") or request.args.get("mine")
    q = db.session.query(Dataset)
    if scope in ("me", "1", "true", "True"):
        q = q.filter(Dataset.user_id == user_id)

    rows = q.order_by(Dataset.created_at.desc()).all()
    return jsonify({"items": [_serialize_dataset(d) for d in rows]}), 200

@bp.get("/mine")
@jwt_required()
def list_mine():
    try:
        user_id = _user_id_from_identity()
        if not user_id:
            return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 401
        rows = db.session.query(Dataset).filter_by(user_id=user_id).order_by(Dataset.created_at.desc()).all()
        return jsonify({"items": [_serialize_dataset(d) for d in rows]}), 200
    except Exception as e:
        current_app.logger.exception(f"/datasets/mine failed: {e}")
        return jsonify({"status": "error", "message": "internal"}), 500

# --- Aperçu des premières lignes d'un dataset -------------------------------
@bp.get("/<int:dataset_id>/preview")
@jwt_required()
def preview_dataset(dataset_id: int):
    """Retourne les N premières lignes pour aperçu."""
    user_id = _user_id_from_identity()
    if not user_id:
        return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 401

    ds = db.session.get(Dataset, dataset_id)
    if not ds or ds.user_id != user_id:
        return jsonify({"status": "error", "message": "Dataset introuvable"}), 404

    try:
        n = int(request.args.get("rows", 20))
    except Exception:
        n = 20
    
    src = (request.args.get("source") or "raw").lower()
    file_path = ds.file_path
    if src == "cleaned":
        pp = db.session.query(Preprocessing).filter_by(dataset_id=dataset_id).first()
        if not pp or not pp.output_file_path or not os.path.exists(pp.output_file_path):
            return jsonify({"status": "error", "message": "cleaned_not_found"}), 404
        file_path = pp.output_file_path

    try:
        df = pd.read_csv(file_path, nrows=n)
        cols = list(df.columns)
        rows = df.fillna("").astype(str).to_dict(orient="records")
        return jsonify({"columns": cols, "rows": rows}), 200
    except Exception as e:
        current_app.logger.exception(f"/datasets/{dataset_id}/preview failed: {e}")
        return jsonify({"status": "error", "message": "preview_failed"}), 500

@bp.get("/<int:dataset_id>/info")
@jwt_required()
def get_dataset_info(dataset_id: int):
    try:
        user_id = _user_id_from_identity()
        if not user_id:
            return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 401

        ds = db.session.get(Dataset, dataset_id)
        if not ds or ds.user_id != user_id:
            return jsonify({"status": "error", "message": "Dataset introuvable"}), 404

        src = (request.args.get("source") or "raw").lower()
        fresh = str(request.args.get("fresh") or "").lower() in ("1", "true", "yes")

        # --- Nettoyé ---
        if src == "cleaned":
            pp = db.session.query(Preprocessing).filter_by(dataset_id=dataset_id).first()
            if not pp or not pp.output_file_path or not os.path.exists(pp.output_file_path):
                return jsonify({"status": "error", "message": "cleaned_not_found"}), 404

            if fresh:
                compute_and_store_info(dataset_id, source="cleaned")

            info = (
                db.session.query(InfoDataset)
                .filter_by(dataset_id=dataset_id, source="cleaned")
                .first()
            )

            if not info:
                compute_and_store_info(dataset_id, source="cleaned")
                info = (
                    db.session.query(InfoDataset)
                    .filter_by(dataset_id=dataset_id, source="cleaned")
                    .first()
                )
            return jsonify(_serialize_info(ds, info)), 200


        # --- RAW ---
        if fresh:
            compute_and_store_info(dataset_id, source="raw")

        info = (
            db.session.query(InfoDataset)
            .filter_by(dataset_id=dataset_id, source="raw")
            .first()
        )

        if not info:
            compute_and_store_info(dataset_id, source="raw")
            info = (
                db.session.query(InfoDataset)
                .filter_by(dataset_id=dataset_id, source="raw")
                .first()
            )

        return jsonify(_serialize_info(ds, info)), 200

    except Exception as e:
        current_app.logger.exception(f"/datasets/{dataset_id}/info failed: {e}")
        return jsonify({"status": "error", "message": "internal"}), 500

@bp.post("/upload")
@jwt_required()
def upload_dataset():
    file = request.files.get("file")
    if not file:
        return jsonify({"error": "file manquant"}), 400

    user_claim = get_jwt_identity()
    try:
        user_id = int(user_claim)
    except (TypeError, ValueError):
        user_id = user_claim

    name = request.form.get("name") or file.filename
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe = secure_filename(file.filename) or f"dataset_{ts}.csv"
    out_dir = Path("storage/datasets/raw")
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{ts}__{safe}"
    file.save(path.as_posix())

    ds = Dataset(user_id=user_id, name=name, file_path=path.as_posix())
    # Si un champ "status" existe DANS le modèle, on le renseigne après coup
    if hasattr(Dataset, "status"):
        ds.status = "uploaded"
    db.session.add(ds)
    db.session.commit()

    dataset_id = getattr(ds, "dataset_id", None) or getattr(ds, "id", None)
    return jsonify({"status": "success", "dataset_id": dataset_id}), 201



@bp.post("/<int:dataset_id>/info/recompute")
def recompute_info(dataset_id: int):
    info_id = compute_and_store_info(dataset_id)
    return jsonify({"info_id": info_id})

@bp.post("/<int:dataset_id>/preprocess")
def preprocess_dataset(dataset_id: int):
    """
    JSON:
    {
      "remove_columns": [],
      "convert_numeric": [],
      "handle_nulls": "mean|median|mode|constant|drop_rows|none",
      "fill_constant": 0,
      "encoding": "label|onehot|target|none",
      "drop_first": true,
      "outlier_method": "zscore|minmax|iqr|none",
      "outlier_columns": [],
      "oversampling": "random|smote|adasyn|none",
      "target_col": "label"
    }
    """
    cfg = request.get_json(silent=True) or {}
    pid = apply_and_store_preprocessing(dataset_id, cfg)
    return jsonify({"preprocess_id": pid}), 201


@bp.post("/<int:dataset_id>/analyze")
@jwt_required()
def analyze(dataset_id: int):
    """
    (Re)calcule infoDataset depuis le CSV (version simple).
    """
    _ = AnalyzeDatasetSchema().load(request.get_json(silent=True) or {})
    user_claim = get_jwt_identity()
    try:
        user_id = int(user_claim)
    except (TypeError, ValueError):
        user_id = user_claim

    ds = db.session.get(Dataset, dataset_id)
    if not ds or ds.user_id != user_id:
        return jsonify({"status": "error", "message": "Dataset introuvable"}), 404

    # Lire CSV
    df = pd.read_csv(ds.file_path)

    # Calculs principaux
    n_rows, n_cols = df.shape
    # columns_overview: types
    columns_overview = {col: str(df[col].dtype) for col in df.columns}
    # numeric_stats
    numeric_stats = df.select_dtypes(include=["float64", "int64", "float32", "int32"]).describe().to_dict()
    # missing
    missing_values = df.isnull().sum().to_dict()
    # duplicated
    duplicated_rows = int(df.duplicated().sum())
    # categorical_distribution
    cat_cols = df.select_dtypes(include=["object", "category"]).columns
    categorical_distribution = {}
    for col in cat_cols:
        n_unique = df[col].nunique(dropna=True)
        if 1 < n_unique <= 20:
            vc = (df[col].value_counts(normalize=True, dropna=True).round(3) * 100).astype(float).to_dict()
            categorical_distribution[col] = vc
    # memory usage MB
    memory_usage_mb = round(df.memory_usage(deep=True).sum() / (1024 * 1024), 2)

    info = InfoDataset(
        dataset_id=ds.dataset_id,
        n_rows=n_rows,
        n_columns=n_cols,
        columns_overview=columns_overview,
        numeric_stats=numeric_stats,
        missing_values=missing_values,
        duplicated_rows=duplicated_rows,
        categorical_distribution=categorical_distribution,
        memory_usage_mb=memory_usage_mb,
    )
    db.session.add(info)
    db.session.commit()

    return jsonify({
        "status": "ok",
        "info": {
            "info_id": info.info_id,
            "n_rows": n_rows,
            "n_columns": n_cols,
            "memory_usage_mb": float(memory_usage_mb),
        }
    })


# --- Prétraitement en 2 étapes: STAGE (cache) puis COMMIT (persiste) ---

def _cache_key(user_id: int, dataset_id: int) -> str:
    return f"pp:{user_id}:{dataset_id}"

@bp.post("/<int:dataset_id>/target")
@jwt_required()
def set_target_col(dataset_id):
    user_id = _user_id_from_identity()
    if not user_id:
        return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 401

    ds = db.session.get(Dataset, dataset_id)
    if not ds or ds.user_id != user_id:
        return jsonify({"status": "error", "message": "Dataset introuvable"}), 404

    payload = request.get_json() or {}
    target_col = (payload.get("target_col") or "").strip()
    if not target_col:
        return jsonify({"error": "target_col manquant"}), 400

    # Vérifie l’existence dans le CSV
    import pandas as pd
    try:
        df = pd.read_csv(ds.file_path, nrows=5)
        if target_col not in df.columns:
            return jsonify({"error": f"Colonne '{target_col}' introuvable dans le fichier."}), 400
    except Exception as e:
        return jsonify({"error": f"Lecture fichier impossible: {e}"}), 400

    # selon le nom retenu dans le modèle :
    if hasattr(ds, "target_col"):
        ds.target_col = target_col
    else:
        ds.target_column = target_col

    db.session.commit()
    return jsonify({"message": "Colonne cible définie", "target_col": target_col})


@bp.post("/<int:dataset_id>/preprocess/stage")
@jwt_required()
def preprocess_stage(dataset_id: int):
    ds = db.session.get(Dataset, dataset_id)
    user_id = _user_id_from_identity()
    if not user_id:
        return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 401
    if not ds or ds.user_id != user_id:
        return jsonify({"status": "error", "message": "Dataset introuvable"}), 404

    # Normaliser avant validation (les schémas n'aiment pas oversampling: null)
    raw = request.get_json(silent=True) or {}
    if raw.get("oversampling", "...") is None:
        raw.pop("oversampling", None)
    if isinstance(raw.get("convert_numeric"), bool):
        raw["convert_numeric_columns"] = []

    payload = PreprocessStageSchema().load(raw)

    key = _cache_key(user_id, dataset_id)
    plan = cache.get(key) or {}
    plan.update({k: v for k, v in payload.items() if v is not None})
    cache.set(key, plan, timeout=3600)

    return jsonify({"status": "ok", "plan": plan}), 200


@bp.post("/<int:dataset_id>/preprocess/commit")
@jwt_required()
def preprocess_commit(dataset_id: int):
    ds = db.session.get(Dataset, dataset_id)
    user_id = _user_id_from_identity()
    if not user_id:
        return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 401
    if not ds or ds.user_id != user_id:
        return jsonify({"status": "error", "message": "Dataset introuvable"}), 404

    key = _cache_key(user_id, dataset_id)
    plan = cache.get(key) or {}

    # Lire CSV
    df = pd.read_csv(ds.file_path)

    # normalise les noms de colonnes (espaces, BOM, etc.)
    df.columns = df.columns.map(lambda c: str(c).strip())

    # 1) Remove columns
    rc = plan.get("remove_columns") or []
    # normalise les noms demandés
    rc = [str(c).strip() for c in rc]
    for c in rc:
        if c in df.columns:
            df = df.drop(columns=[c])

    # 2) Convert numeric
    cn_cols = plan.get("convert_numeric_columns") or plan.get("convert_numeric") or []
    if cn_cols:
        # convertir uniquement ces colonnes
        for c in cn_cols:
            if c in df.columns:
                df[c] = pd.to_numeric(df[c].astype(str).str.strip(), errors="coerce")
    elif isinstance(plan.get("convert_numeric"), bool) and plan.get("convert_numeric"):
        # vieux comportement: convertir toutes les colonnes de type object
        for c in df.columns:
            if df[c].dtype == "object":
                df[c] = pd.to_numeric(df[c].astype(str).str.strip(), errors="coerce")

    # 3) Handle nulls
    hn = plan.get("handle_nulls")
    if hn and hn != "none":
        if hn in ("drop", "drop_rows"):
            df = df.dropna()
        elif hn in ("mean", "median", "mode"):
            num_cols = df.select_dtypes(include=["float64", "int64", "float32", "int32"]).columns
            if hn == "mean":
                df[num_cols] = df[num_cols].fillna(df[num_cols].mean())
            elif hn == "median":
                df[num_cols] = df[num_cols].fillna(df[num_cols].median())
            else:
                for c in df.columns:
                    mode_series = df[c].mode()
                    if not mode_series.empty:
                        df[c] = df[c].fillna(mode_series.iloc[0])

    # 4) Encoding (simplifié)
    enc = plan.get("encoding")
    if enc and enc != "none":
        cat_cols = df.select_dtypes(include=["object", "category"]).columns
        if enc == "label":
            for c in cat_cols:
                df[c], _ = pd.factorize(df[c], sort=True)
        elif enc == "onehot":
            df = pd.get_dummies(df, columns=list(cat_cols), drop_first=True)

    # 5) Outliers (optionnel – ignoré si none)
    if plan.get("outlier_method") == "zscore":
        from numpy import abs as np_abs
        try:
            from scipy.stats import zscore
            cols = plan.get("outlier_columns") or []
            cols = [c for c in cols if c in df.columns]
            if cols:
                z = df[cols].select_dtypes(include=["float64", "int64", "float32", "int32"]).apply(zscore)
                df = df[(np_abs(z) < 3).all(axis=1)]
        except Exception:
            # si scipy absent, on ignore gentiment
            pass

    # --- Sauvegarde fichier nettoyé (chemin ABSOLU et stable) ---
    root = Path(current_app.config.get("UPLOAD_FOLDER", "storage"))
    # si relatif → on l’ancre sur root_path de l’app
    if not root.is_absolute():
        root = (Path(current_app.root_path) / root).resolve()

    base = root / "datasets" / str(user_id)
    ensure_dir(base)

    cleaned_name = f"{Path(ds.file_path).stem}_cleaned.csv"
    out_path = (base / cleaned_name).resolve()

    df.to_csv(out_path, index=False)

    # Persist preprocessing
    pp = db.session.query(Preprocessing).filter_by(dataset_id=ds.dataset_id).first()
    if not pp:
        pp = Preprocessing(dataset_id=ds.dataset_id)
        db.session.add(pp)

    pp.remove_columns = plan.get("remove_columns")
    pp.convert_numeric = bool(plan.get("convert_numeric", False))
    pp.handle_nulls = plan.get("handle_nulls")
    pp.encoding = plan.get("encoding")
    pp.outlier_method = plan.get("outlier_method")
    pp.outlier_columns = plan.get("outlier_columns")
    pp.oversampling = plan.get("oversampling")
    pp.output_file_path = str(out_path)
    pp.applied_at = datetime.now(timezone.utc)

    if hasattr(ds, "status"):
        ds.status = "preprocessed"

    # --- (NOUVEAU) recalculer info sur le DF nettoyé et le persister ---
    n_rows, n_cols = df.shape
    columns_overview = {col: str(df[col].dtype) for col in df.columns}
    numeric_stats = df.select_dtypes(include=["float64", "int64", "float32", "int32"]).describe().to_dict()
    missing_values = df.isnull().sum().to_dict()
    duplicated_rows = int(df.duplicated().sum())

    cat_cols = df.select_dtypes(include=["object", "category"]).columns
    categorical_distribution = {}
    for col in cat_cols:
        n_unique = df[col].nunique(dropna=True)
        if 1 < n_unique <= 20:
            vc = (df[col].value_counts(normalize=True, dropna=True).round(3) * 100).astype(float).to_dict()
            categorical_distribution[col] = vc

    memory_usage_mb = round(df.memory_usage(deep=True).sum() / (1024 * 1024), 2)

    # 🔽 Supprimer l’ancien InfoDataset pour ce dataset + source="cleaned"
    db.session.query(InfoDataset).filter_by(dataset_id=ds.dataset_id, source="cleaned").delete()

    # 🔽 Créer un nouvel enregistrement CLEANED
    info = InfoDataset(
        dataset_id=ds.dataset_id,
        n_rows=n_rows,
        n_columns=n_cols,
        columns_overview=columns_overview,
        numeric_stats=numeric_stats,
        missing_values=missing_values,
        duplicated_rows=duplicated_rows,
        categorical_distribution=categorical_distribution,
        memory_usage_mb=memory_usage_mb,
        created_at=datetime.now(timezone.utc),   
        source="cleaned",
    )
    db.session.add(info)

    db.session.commit()
    cache.delete(key)

    return jsonify({"status": "ok", "output_file_path": str(out_path)}), 200


# Alias attendu par les tests: /preprocess/apply → commit
@bp.post("/<int:dataset_id>/preprocess/apply")
@jwt_required()
def preprocess_apply_alias(dataset_id: int):
    return preprocess_commit(dataset_id)


@bp.get("/<int:dataset_id>/download-cleaned")
@jwt_required()
def download_cleaned(dataset_id: int):
    user_id = _user_id_from_identity()
    if not user_id:
        return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 401

    ds = db.session.get(Dataset, dataset_id)
    if not ds or ds.user_id != user_id:
        return jsonify({"status": "error", "message": "Dataset introuvable"}), 404

    pp = db.session.query(Preprocessing).filter_by(dataset_id=dataset_id).first()
    if not pp or not pp.output_file_path:
        return jsonify({"status": "error", "message": "Dataset nettoyé introuvable"}), 404

    p = Path(pp.output_file_path)

    # 1) Si relatif → essayer app_root/storage ET project_root/storage
    candidates = []
    if not p.is_absolute():
        app_root = Path(current_app.root_path)
        proj_root = app_root.parent
        candidates += [(app_root / p).resolve(), (proj_root / p).resolve()]
    else:
        candidates.append(p)

        # 2) Si absolu mais introuvable et qu'il contient "storage", rebaser sous app_root
        if not p.exists() and "storage" in p.parts:
            try:
                idx = p.parts.index("storage")
                rebased = (Path(current_app.root_path) / Path(*p.parts[idx:])).resolve()
                candidates.append(rebased)
            except ValueError:
                pass

    target = next((c for c in candidates if c.exists()), None)
    if not target:
        return jsonify({"status": "error", "message": "Dataset nettoyé introuvable"}), 404

    return send_file(target, as_attachment=True, download_name=target.name)


@bp.delete("/<int:dataset_id>")
@jwt_required()
def delete_dataset(dataset_id: int):
    user_id = _user_id_from_identity()
    if not user_id:
        return jsonify({"status": "error", "message": "Utilisateur introuvable"}), 401

    ds = db.session.get(Dataset, dataset_id)
    if not ds or ds.user_id != user_id:
        return jsonify({"status": "error", "message": "Dataset introuvable"}), 404

    try:
        # Supprimer le fichier du stockage si existe
        if ds.file_path and os.path.exists(ds.file_path):
            try:
                os.remove(ds.file_path)
            except Exception as e:
                current_app.logger.warning(f"Impossible de supprimer le fichier {ds.file_path}: {e}")

        # Supprimer aussi les preprocessing associés
        db.session.query(Preprocessing).filter_by(dataset_id=dataset_id).delete()
        db.session.query(InfoDataset).filter_by(dataset_id=dataset_id).delete()

        db.session.delete(ds)
        db.session.commit()

        return jsonify({"status": "success", "message": "Dataset supprimé"}), 200
    except Exception as e:
        current_app.logger.exception(f"Echec suppression dataset {dataset_id}: {e}")
        return jsonify({"status": "error", "message": "Erreur interne lors de la suppression"}), 500
