# app/dl/pipelines/regression/SLPmodelR.py
from __future__ import annotations

from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, Tuple, Optional, List

import itertools
import numpy as np
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler, StandardScaler
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error

from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense, LeakyReLU, Input
from tensorflow.keras.optimizers import Adam, SGD, RMSprop

from app.dl.pipelines.dl_utils import CompatibleKerasRegressor


class SLPRegressionPipeline:
    """
    Pipeline SLP pour régression (compatible training_service):
      train(
        df, param_config, search_type, use_cv, cv, n_iter_random, db_defaults=None
      ) -> (metrics: dict, model_path: str)

    Hyperparamètres attendus (clés côté utilisateur/BDD):
      - epochs (int | [int,...])                # alias BDD: nbr_epochs
      - batch_size (int | [int,...])
      - neurons (int | [int,...])
      - activation ('relu'|'tanh'|'leaky_relu' | [...])
      - optimizer ('adam'|'sgd'|'rmsprop' | [...])
      - loss ('mean_squared_error'|'mean_absolute_error'|'huber'|'log_cosh' | [...])
      - metric ('mae'|'mse'|'mape'|'cosine' | [...])  # peut être string ou liste
      - scale (bool, optionnel)
      - scaling_method ('minmax'|'standard', optionnel)
      - scale_cols ([str,...], optionnel)
      - target_col (str, optionnel)
    """

    # ---------- Helpers data ----------

    def _infer_target_col(self, df: pd.DataFrame, param_config: Dict[str, Any]) -> str:
        if "target_col" in param_config and param_config["target_col"] in df.columns:
            return param_config["target_col"]
        for cand in ["target", "label", "y", "class"]:
            if cand in df.columns:
                return cand
        return df.columns[-1]

    def _split_xy(self, df: pd.DataFrame, target_col: str) -> Tuple[pd.DataFrame, pd.Series]:
        X = df.drop(columns=[target_col])
        y = df[target_col]
        if hasattr(y, "values"):
            y = y.values.ravel()
        return X, pd.Series(y)

    def _maybe_scale(
        self,
        X_train: pd.DataFrame,
        X_val: pd.DataFrame,
        scale: bool,
        scaling_method: str,
        scale_cols: Optional[List[str]],
    ) -> Tuple[pd.DataFrame, pd.DataFrame, Optional[object], List[str]]:
        if not scale:
            return X_train, X_val, None, []

        if not scale_cols:
            numeric_cols = X_train.select_dtypes(
                include=["float64", "int64", "float32", "int32"]
            ).columns.tolist()
            # évite de scaler des colonnes binaires pures {0,1}
            scale_cols = [
                c for c in numeric_cols
                if set(np.unique(X_train[c].dropna())) not in [{0}, {1}, {0, 1}]
            ]

        if not scale_cols:
            return X_train, X_val, None, []

        scaler = MinMaxScaler() if scaling_method == "minmax" else StandardScaler()
        X_train_scaled = X_train.copy()
        X_val_scaled = X_val.copy()
        X_train_scaled[scale_cols] = scaler.fit_transform(X_train_scaled[scale_cols])
        X_val_scaled[scale_cols] = scaler.transform(X_val_scaled[scale_cols])
        return X_train_scaled, X_val_scaled, scaler, scale_cols

    # ---------- Utils HP ----------

    def _as_list(self, v):
        return v if isinstance(v, list) else [v]

    def _pick_scalar(self, v):
        return v[0] if isinstance(v, list) else v

    def _map_db_defaults(self, db_defaults: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Mappe les clés DB -> clés pipeline pour SLP régression.
        """
        if not db_defaults:
            return {}
        m = {}
        if "nbr_epochs" in db_defaults:
            m["epochs"] = db_defaults["nbr_epochs"]
        for k in (
            "batch_size", "neurons", "activation", "optimizer",
            "loss", "metric", "metrics",  # metric|metrics (les deux possibles)
            "scale", "scaling_method", "scale_cols",
        ):
            if k in db_defaults:
                m[k] = db_defaults[k]
        # si la BDD stocke 'allowed_metrics' etc., on ignore ici: on veut une valeur effective
        # Normalise 'metrics' -> 'metric'
        if "metrics" in m and "metric" not in m:
            m["metric"] = m.pop("metrics")
        return m

    def _merge_cfg(self, user_cfg: Dict[str, Any], db_cfg: Dict[str, Any]) -> Dict[str, Any]:
        merged = dict(db_cfg or {})
        merged.update(user_cfg or {})
        return merged

    def _normalize_metric_name(self, metric) -> str:
        # accepte 'mae'|'mse'|'mape'|'cosine'
        if isinstance(metric, list) and metric:
            metric = metric[0]
        metric = str(metric).lower().strip()
        if metric not in {"mae", "mse", "mape", "cosine"}:
            metric = "mae"
        return metric

    def _keras_metrics_from_name(self, metric_name: str) -> List[str]:
        if metric_name == "mae":
            return ["mae"]
        if metric_name == "mse":
            return ["mse"]
        if metric_name == "mape":
            return ["mape"]
        if metric_name == "cosine":
            return ["cosine_similarity"]
        return ["mae"]

    def _normalize_param_config(
        self,
        param_config: Dict[str, Any],
        db_defaults: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Fusion DB + user + fallbacks et normalisation des structures.
        """
        db_cfg = self._map_db_defaults(db_defaults)
        cfg = self._merge_cfg(param_config or {}, db_cfg)

        # Fallbacks
        cfg.setdefault("epochs", 50)
        cfg.setdefault("batch_size", 32)
        cfg.setdefault("neurons", 64)
        cfg.setdefault("activation", "relu")
        cfg.setdefault("optimizer", "adam")
        cfg.setdefault("loss", "mean_squared_error")
        cfg.setdefault("metric", "mae")
        cfg.setdefault("scale", False)
        cfg.setdefault("scaling_method", "minmax")

        # Normalise types scalaires
        cfg["epochs"] = self._pick_scalar(cfg["epochs"])
        cfg["batch_size"] = self._pick_scalar(cfg["batch_size"])
        cfg["neurons"] = self._pick_scalar(cfg["neurons"])
        cfg["activation"] = self._pick_scalar(cfg["activation"])
        cfg["optimizer"] = self._pick_scalar(cfg["optimizer"])
        cfg["loss"] = self._pick_scalar(cfg["loss"])

        # Metric -> nom canonique + liste Keras
        metric_name = self._normalize_metric_name(cfg.get("metric"))
        cfg["metric"] = metric_name
        cfg["keras_metrics"] = self._keras_metrics_from_name(metric_name)

        return cfg

    # ---------- Modèle Keras ----------

    def _build_keras_model(
        self,
        input_dim: int,
        neurons: int,
        activation: str,
        optimizer: str,
        loss: str,
        metrics: List[str],
    ):
        model = Sequential()
        model.add(Input(shape=(input_dim,)))

        if activation == "leaky_relu":
            model.add(Dense(int(neurons)))
            model.add(LeakyReLU(alpha=0.1))
        else:
            model.add(Dense(int(neurons), activation=activation))

        # Sortie régression
        model.add(Dense(1, activation="linear"))

        # Optimizer
        if optimizer == "adam":
            opt = Adam()
        elif optimizer == "sgd":
            opt = SGD()
        elif optimizer == "rmsprop":
            opt = RMSprop()
        else:
            opt = Adam()

        model.compile(optimizer=opt, loss=loss, metrics=metrics)
        return model

    # ---------- Entraînement principal ----------

    def train(
        self,
        df: pd.DataFrame,
        param_config: Dict[str, Any],
        search_type: str = "none",
        use_cv: bool = False,
        cv: Optional[int] = None,
        n_iter_random: Optional[int] = None,
        db_defaults: Optional[Dict[str, Any]] = None,
        out_dir: Optional[Path] = None,
    ) -> Tuple[Dict[str, Any], str]:
        """
        Entraîne SLP régression et retourne (metrics, model_path).
        """
        # 1) Target & split
        target_col = self._infer_target_col(df, param_config)
        X, y = self._split_xy(df, target_col)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

        # 2) Fusion/normalisation HP
        cfg = self._normalize_param_config(param_config, db_defaults=db_defaults)

        # 3) Scaling (optionnel)
        X_train, X_test, scaler, scaled_cols = self._maybe_scale(
            X_train, X_test, bool(cfg.get("scale")), cfg.get("scaling_method", "minmax"), cfg.get("scale_cols")
        )

        # 4) Builder scikeras
        def build_reg(neurons, activation, optimizer, loss, epochs, batch_size, metrics):
            return CompatibleKerasRegressor(
                build_fn=lambda: self._build_keras_model(
                    input_dim=X_train.shape[1],
                    neurons=int(neurons),
                    activation=str(activation),
                    optimizer=str(optimizer),
                    loss=str(loss),
                    metrics=list(metrics),
                ),
                epochs=int(epochs),
                batch_size=int(batch_size),
                verbose=0,
            )

        best_params = None
        cv_std = None

        # 5) Entraînement
        if search_type == "none":
            params = {
                "epochs": cfg["epochs"],
                "batch_size": cfg["batch_size"],
                "neurons": cfg["neurons"],
                "activation": cfg["activation"],
                "optimizer": cfg["optimizer"],
                "loss": cfg["loss"],
                "metrics": cfg["keras_metrics"],
            }
            reg = build_reg(**params)

            if not use_cv:
                reg.fit(X_train, y_train)
                y_pred = reg.predict(X_test)
                r2, mae, mse, rmse = self._eval_reg(y_test, y_pred)
            else:
                K = int(cv or 3)
                r2_scores = []
                for i in range(K):
                    X_sub, X_val, y_sub, y_val = train_test_split(
                        X_train, y_train, test_size=1 / K, random_state=i
                    )
                    cvi = build_reg(**params)
                    cvi.fit(X_sub, y_sub)
                    yp = cvi.predict(X_val)
                    r2_scores.append(r2_score(y_val, yp))
                r2 = float(np.mean(r2_scores))
                cv_std = float(np.std(r2_scores))
                # fit final
                reg.fit(X_train, y_train)
                y_pred = reg.predict(X_test)
                _, mae, mse, rmse = self._eval_reg(y_test, y_pred)

            best_params = {
                k: (v if k != "metrics" else cfg["metric"]) for k, v in params.items()
            }
            best_model = reg

        else:
            # espace de recherche
            space = {
                "epochs": self._as_list(param_config.get("epochs", cfg["epochs"])),
                "batch_size": self._as_list(param_config.get("batch_size", cfg["batch_size"])),
                "neurons": self._as_list(param_config.get("neurons", cfg["neurons"])),
                "activation": self._as_list(param_config.get("activation", cfg["activation"])),
                "optimizer": self._as_list(param_config.get("optimizer", cfg["optimizer"])),
                "loss": self._as_list(param_config.get("loss", cfg["loss"])),
                # la metric reste fixe (on ne l'optimise pas ici)
            }

            def hp_to_reg(hp: Dict[str, Any]):
                return build_reg(
                    neurons=hp["neurons"],
                    activation=hp["activation"],
                    optimizer=hp["optimizer"],
                    loss=hp["loss"],
                    epochs=hp["epochs"],
                    batch_size=hp["batch_size"],
                    metrics=cfg["keras_metrics"],
                )

            best_model = None
            best_score = -np.inf
            best_params = None

            if search_type == "grid":
                names = list(space.keys())
                values = list(space.values())
                for combo in itertools.product(*values):
                    hp = dict(zip(names, combo))
                    try:
                        model = hp_to_reg(hp)
                        if use_cv:
                            K = int(cv or 3)
                            scores = []
                            for i in range(K):
                                X_sub, X_val, y_sub, y_val = train_test_split(
                                    X_train, y_train, test_size=1 / K, random_state=i
                                )
                                mi = hp_to_reg(hp)
                                mi.fit(X_sub, y_sub)
                                yp = mi.predict(X_val)
                                scores.append(r2_score(y_val, yp))
                            score = float(np.mean(scores))
                        else:
                            X_sub, X_val, y_sub, y_val = train_test_split(
                                X_train, y_train, test_size=0.2, random_state=42
                            )
                            model.fit(X_sub, y_sub)
                            yp = model.predict(X_val)
                            score = float(r2_score(y_val, yp))
                        if score > best_score:
                            best_score = score
                            best_params = hp
                            best_model = model
                    except Exception:
                        continue

            elif search_type == "random":
                n_iter = int(n_iter_random or 10)
                keys = list(space.keys())
                for _ in range(n_iter):
                    hp = {k: np.random.choice(space[k]) for k in keys}
                    try:
                        model = hp_to_reg(hp)
                        if use_cv:
                            K = int(cv or 3)
                            scores = []
                            for i in range(K):
                                X_sub, X_val, y_sub, y_val = train_test_split(
                                    X_train, y_train, test_size=1 / K, random_state=i
                                )
                                mi = hp_to_reg(hp)
                                mi.fit(X_sub, y_sub)
                                yp = mi.predict(X_val)
                                scores.append(r2_score(y_val, yp))
                            score = float(np.mean(scores))
                        else:
                            X_sub, X_val, y_sub, y_val = train_test_split(
                                X_train, y_train, test_size=0.2, random_state=42
                            )
                            model.fit(X_sub, y_sub)
                            yp = model.predict(X_val)
                            score = float(r2_score(y_val, yp))
                        if score > best_score:
                            best_score = score
                            best_params = hp
                            best_model = model
                    except Exception:
                        continue
            else:
                raise ValueError(f"Méthode d'optimisation inconnue: {search_type}")

            if best_model is None:
                # fallback: premiers éléments
                fallback = {k: v[0] for k, v in space.items()}
                best_model = hp_to_reg(fallback)
                best_model.fit(X_train, y_train)
                best_params = fallback
                # métriques finales
                y_pred = best_model.predict(X_test)
                r2, mae, mse, rmse = self._eval_reg(y_test, y_pred)
            else:
                # fit final sur tout le train
                best_model.fit(X_train, y_train)
                y_pred = best_model.predict(X_test)
                r2, mae, mse, rmse = self._eval_reg(y_test, y_pred)

        # 6) Sauvegarde du modèle
        model_path = self._save_model(best_model, out_dir=out_dir)

        # 7) Métriques retournées
        metrics: Dict[str, Any] = {
            "r2": float(r2),
            "mae": float(mae),
            "mse": float(mse),
            "rmse": float(rmse),
            "best_params": {
                **{k: (int(v) if isinstance(v, (int, np.integer)) else v) for k, v in best_params.items()
                   if k in {"epochs", "batch_size", "neurons", "activation", "optimizer", "loss"}},
                "metric": cfg["metric"],
            },
            "cv_std": cv_std,
            "target_col": target_col,
        }
        return metrics, model_path

    # ---------- Metrics helpers ----------

    def _eval_reg(self, y_true, y_pred):
        mae = mean_absolute_error(y_true, y_pred)
        mse = mean_squared_error(y_true, y_pred)
        rmse = float(np.sqrt(mse))
        r2 = r2_score(y_true, y_pred)
        return float(r2), float(mae), float(mse), rmse

    # ---------- Sauvegarde du modèle ----------

    def _save_model(self, reg: CompatibleKerasRegressor, out_dir: Optional[Path] = None) -> str:
        if out_dir is None:
            base = Path("storage") / "models" / "tmp"
        else:
            base = out_dir
        base.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        path = base / f"slp_reg_{ts}.h5"

        try:
            keras_model = getattr(reg, "model_", None)
            if keras_model is not None:
                keras_model.save(path, include_optimizer=False)
            else:
                path.write_bytes(b"slp_regression_model_placeholder")
        except Exception:
            path.write_bytes(b"slp_regression_model_placeholder")

        # 🔑 Retourne toujours relatif à "storage"
        return str(path.relative_to(Path("storage")))
