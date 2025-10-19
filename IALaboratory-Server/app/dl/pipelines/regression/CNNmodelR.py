# app/dl/pipelines/regression/CNNmodelR.py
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
from tensorflow.keras.layers import (
    Input,
    Dense,
    LeakyReLU,
    Conv1D,
    MaxPooling1D,
    Flatten,
    Dropout,
    BatchNormalization,
)
from tensorflow.keras.optimizers import Adam, SGD, RMSprop

from app.dl.pipelines.dl_utils import CompatibleKerasRegressor


class CNNRegressionPipeline:
    """
    Pipeline CNN 1D (régression) compatible avec training_service:
      metrics, model_path = pipeline.train(
        df, param_config, search_type, use_cv, cv, n_iter_random, db_defaults=None
      )

    Hyperparamètres supportés (clés param_config):
      - epochs (int | [int,...])
      - batch_size (int | [int,...])
      - conv_layers (int | [int,...])
      - filters (list[int] | list[list[int]] | [...])
      - kernel_size (int | [int,...])
      - pool_size (int | [int,...])
      - dense_layers (int | [int,...])
      - dense_neurons (list[int] | list[list[int]] | [...])
      - dropout (float | [float,...])
      - batch_norm (bool | [bool,...])
      - activation ('relu'|'tanh'|'leaky_relu'|...)
      - optimizer ('adam'|'sgd'|'rmsprop'|...)
      - loss ('mean_squared_error'|'mean_absolute_error'|'huber'|'log_cosh'|...)
      - metric ('mae'|'mse'|'mape'|'cosine')
      - scale (bool)
      - scaling_method ('minmax'|'standard')
      - scale_cols ([str,...])
      - target_col (str)
    """

    # ---------------- Data helpers ----------------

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

    def _reshape_cnn(self, X: pd.DataFrame | np.ndarray) -> np.ndarray:
        arr = X.values if hasattr(X, "values") else X
        arr = np.asarray(arr, dtype=np.float32)
        # (n_samples, seq_len) -> (n_samples, seq_len, 1)
        return np.expand_dims(arr, axis=-1)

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
            numeric = X_train.select_dtypes(include=["float64", "int64", "float32", "int32"]).columns.tolist()
            # éviter de scaler des colonnes binaires
            scale_cols = [c for c in numeric if set(np.unique(X_train[c].dropna())) not in [{0}, {1}, {0, 1}]]

        if not scale_cols:
            return X_train, X_val, None, []

        scaler = MinMaxScaler() if scaling_method == "minmax" else StandardScaler()
        Xtr = X_train.copy()
        Xva = X_val.copy()
        Xtr[scale_cols] = scaler.fit_transform(Xtr[scale_cols])
        Xva[scale_cols] = scaler.transform(Xva[scale_cols])
        return Xtr, Xva, scaler, scale_cols

    # ---------------- Param/HP utils ----------------

    def _as_list(self, v):
        return v if isinstance(v, list) else [v]

    def _pick_scalar(self, v):
        return v[0] if isinstance(v, list) else v

    def _normalize_metric_name(self, metric) -> str:
        if isinstance(metric, list) and metric:
            metric = metric[0]
        metric = str(metric).lower().strip()
        return metric if metric in {"mae", "mse", "mape", "cosine"} else "mae"

    def _keras_metrics_from_name(self, metric_name: str) -> List[str]:
        return {
            "mae": ["mae"],
            "mse": ["mse"],
            "mape": ["mape"],
            "cosine": ["cosine_similarity"],
        }.get(metric_name, ["mae"])

    def _map_db_defaults(self, db_defaults: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        if not db_defaults:
            return {}
        m: Dict[str, Any] = {}
        alias = {
            "nbr_epochs": "epochs",
            "filters_list": "filters",
            "kernel": "kernel_size",
            "pool": "pool_size",
            "cnn_layers": "conv_layers",
            "dense_units": "dense_neurons",
            "dense": "dense_layers",
            "metrics": "metric",
        }
        for k, v in (db_defaults or {}).items():
            m[alias.get(k, k)] = v
        return m

    def _merge_cfg(self, user_cfg: Dict[str, Any], db_cfg: Dict[str, Any]) -> Dict[str, Any]:
        merged = dict(db_cfg or {})
        merged.update(user_cfg or {})
        return merged

    def _normalize_list_length(self, values, length: int) -> List[int]:
        if isinstance(values, (int, float, np.integer)):
            values = [int(values)]
        out = list(map(int, values))
        if len(out) < length:
            out = out + [out[-1]] * (length - len(out))
        elif len(out) > length:
            out = out[:length]
        return out

    def _extract_first_option_if_list_of_lists(self, value):
        # filters / dense_neurons peuvent être list[list[int]]
        if isinstance(value, list) and value and isinstance(value[0], list):
            return value[0]
        return value

    def _normalize_param_config(
        self, param_config: Dict[str, Any], db_defaults: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        db_cfg = self._map_db_defaults(db_defaults)
        cfg = self._merge_cfg(param_config or {}, db_cfg)

        # Fallbacks
        cfg.setdefault("epochs", 50)
        cfg.setdefault("batch_size", 32)
        cfg.setdefault("conv_layers", 2)
        cfg.setdefault("filters", [32, 64])
        cfg.setdefault("kernel_size", 3)
        cfg.setdefault("pool_size", 2)
        cfg.setdefault("dense_layers", 1)
        cfg.setdefault("dense_neurons", [128])
        cfg.setdefault("dropout", 0.2)
        cfg.setdefault("batch_norm", True)
        cfg.setdefault("activation", "relu")
        cfg.setdefault("optimizer", "adam")
        cfg.setdefault("loss", "mean_squared_error")
        cfg.setdefault("metric", "mae")
        cfg.setdefault("scale", False)
        cfg.setdefault("scaling_method", "minmax")

        # Normaliser scalaires
        cfg["epochs"] = int(self._pick_scalar(cfg["epochs"]))
        cfg["batch_size"] = int(self._pick_scalar(cfg["batch_size"]))
        cfg["conv_layers"] = int(self._pick_scalar(cfg["conv_layers"]))
        cfg["kernel_size"] = int(self._pick_scalar(cfg["kernel_size"]))
        cfg["pool_size"] = int(self._pick_scalar(cfg["pool_size"]))
        cfg["dense_layers"] = int(self._pick_scalar(cfg["dense_layers"]))
        cfg["dropout"] = float(self._pick_scalar(cfg["dropout"]))
        cfg["batch_norm"] = bool(self._pick_scalar(cfg["batch_norm"]))
        cfg["activation"] = self._pick_scalar(cfg["activation"])
        cfg["optimizer"] = self._pick_scalar(cfg["optimizer"])
        cfg["loss"] = self._pick_scalar(cfg["loss"])

        # Metric
        metric_name = self._normalize_metric_name(cfg.get("metric"))
        cfg["metric"] = metric_name
        cfg["keras_metrics"] = self._keras_metrics_from_name(metric_name)

        # Normaliser listes dépendantes de *_layers
        cfg["filters"] = self._extract_first_option_if_list_of_lists(cfg["filters"])
        cfg["filters"] = self._normalize_list_length(cfg["filters"], cfg["conv_layers"])

        cfg["dense_neurons"] = self._extract_first_option_if_list_of_lists(cfg["dense_neurons"])
        cfg["dense_neurons"] = self._normalize_list_length(cfg["dense_neurons"], cfg["dense_layers"])

        return cfg

    # ---------------- Keras model ----------------

    def _build_keras_model(
        self,
        seq_len: int,
        conv_layers: int,
        filters: List[int],
        kernel_size: int,
        pool_size: int,
        dense_layers: int,
        dense_neurons: List[int],
        dropout: float,
        batch_norm: bool,
        activation: str,
        optimizer: str,
        loss: str,
        metrics: List[str],
    ):
        model = Sequential()
        model.add(Input(shape=(seq_len, 1)))

        current_len = seq_len
        for i in range(int(conv_layers)):
            if activation == "leaky_relu":
                model.add(Conv1D(int(filters[i]), kernel_size, padding="same"))
                model.add(LeakyReLU(alpha=0.1))
            else:
                model.add(Conv1D(int(filters[i]), kernel_size, padding="same", activation=activation))

            if batch_norm:
                model.add(BatchNormalization())

            # pooling utile seulement si >1
            ps = int(min(pool_size, max(1, current_len)))
            if ps > 1:
                model.add(MaxPooling1D(pool_size=ps))
                current_len //= ps

            if current_len < 2:
                break

        model.add(Flatten())

        for i in range(int(dense_layers)):
            if activation == "leaky_relu":
                model.add(Dense(int(dense_neurons[i])))
                model.add(LeakyReLU(alpha=0.1))
            else:
                model.add(Dense(int(dense_neurons[i]), activation=activation))

            if batch_norm:
                model.add(BatchNormalization())
            if dropout > 0:
                model.add(Dropout(dropout))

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

    # ---------------- Train ----------------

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
        # 1) target & split
        target_col = self._infer_target_col(df, param_config)
        X, y = self._split_xy(df, target_col)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

        # 2) config normalisée
        cfg = self._normalize_param_config(param_config, db_defaults=db_defaults)

        # 3) scaling optionnel (avant reshape)
        X_train, X_test, _, _ = self._maybe_scale(
            X_train, X_test, bool(cfg.get("scale")), cfg.get("scaling_method", "minmax"), cfg.get("scale_cols")
        )

        seq_len = X_train.shape[1]

        # 4) builder scikeras
        def build_reg(hp: Dict[str, Any]) -> CompatibleKerasRegressor:
            # normaliser longueur des listes dépendantes
            filters = self._normalize_list_length(
                self._extract_first_option_if_list_of_lists(hp["filters"]),
                int(hp["conv_layers"]),
            )
            dense_neurons = self._normalize_list_length(
                self._extract_first_option_if_list_of_lists(hp["dense_neurons"]),
                int(hp["dense_layers"]),
            )

            return CompatibleKerasRegressor(
                build_fn=lambda: self._build_keras_model(
                    seq_len=seq_len,
                    conv_layers=int(hp["conv_layers"]),
                    filters=filters,
                    kernel_size=int(hp["kernel_size"]),
                    pool_size=int(hp["pool_size"]),
                    dense_layers=int(hp["dense_layers"]),
                    dense_neurons=dense_neurons,
                    dropout=float(hp["dropout"]),
                    batch_norm=bool(hp["batch_norm"]),
                    activation=str(hp["activation"]),
                    optimizer=str(hp["optimizer"]),
                    loss=str(hp["loss"]),
                    metrics=list(cfg["keras_metrics"]),
                ),
                epochs=int(hp["epochs"]),
                batch_size=int(hp["batch_size"]),
                verbose=0,
            )

        # Helpers fit/predict avec reshape 3D
        def fit_and_score(reg: CompatibleKerasRegressor, XA, yA, XB, yB) -> float:
            XA3 = self._reshape_cnn(XA)
            XB3 = self._reshape_cnn(XB)
            reg.fit(XA3, yA)
            yp = reg.predict(XB3)
            return float(r2_score(yB, yp))

        # 5) entraînement
        best_params = None
        best_model = None
        r2 = mae = mse = rmse = None
        cv_std = None

        if search_type == "none":
            hp = {
                "epochs": cfg["epochs"],
                "batch_size": cfg["batch_size"],
                "conv_layers": cfg["conv_layers"],
                "filters": cfg["filters"],
                "kernel_size": cfg["kernel_size"],
                "pool_size": cfg["pool_size"],
                "dense_layers": cfg["dense_layers"],
                "dense_neurons": cfg["dense_neurons"],
                "dropout": cfg["dropout"],
                "batch_norm": cfg["batch_norm"],
                "activation": cfg["activation"],
                "optimizer": cfg["optimizer"],
                "loss": cfg["loss"],
            }
            reg = build_reg(hp)

            if not use_cv:
                # fit final
                reg.fit(self._reshape_cnn(X_train), y_train)
                y_pred = reg.predict(self._reshape_cnn(X_test))
                r2, mae, mse, rmse = self._eval_reg(y_test, y_pred)
            else:
                K = int(cv or 3)
                scores = []
                for i in range(K):
                    X_sub, X_val, y_sub, y_val = train_test_split(
                        X_train, y_train, test_size=1 / K, random_state=i
                    )
                    cvi = build_reg(hp)
                    score = fit_and_score(cvi, X_sub, y_sub, X_val, y_val)
                    scores.append(score)
                r2 = float(np.mean(scores))
                cv_std = float(np.std(scores))
                # fit final sur train puis test metrics
                reg.fit(self._reshape_cnn(X_train), y_train)
                y_pred = reg.predict(self._reshape_cnn(X_test))
                _, mae, mse, rmse = self._eval_reg(y_test, y_pred)

            best_params = {
                "epochs": hp["epochs"],
                "batch_size": hp["batch_size"],
                "conv_layers": hp["conv_layers"],
                "filters": self._normalize_list_length(
                    self._extract_first_option_if_list_of_lists(hp["filters"]), hp["conv_layers"]
                ),
                "kernel_size": hp["kernel_size"],
                "pool_size": hp["pool_size"],
                "dense_layers": hp["dense_layers"],
                "dense_neurons": self._normalize_list_length(
                    self._extract_first_option_if_list_of_lists(hp["dense_neurons"]), hp["dense_layers"]
                ),
                "dropout": hp["dropout"],
                "batch_norm": hp["batch_norm"],
                "activation": hp["activation"],
                "optimizer": hp["optimizer"],
                "loss": hp["loss"],
                "metric": cfg["metric"],
            }
            best_model = reg

        else:
            # espace de recherche
            space = {
                "epochs": self._as_list(param_config.get("epochs", cfg["epochs"])),
                "batch_size": self._as_list(param_config.get("batch_size", cfg["batch_size"])),
                "conv_layers": self._as_list(param_config.get("conv_layers", cfg["conv_layers"])),
                "filters": self._as_list(param_config.get("filters", cfg["filters"])),
                "kernel_size": self._as_list(param_config.get("kernel_size", cfg["kernel_size"])),
                "pool_size": self._as_list(param_config.get("pool_size", cfg["pool_size"])),
                "dense_layers": self._as_list(param_config.get("dense_layers", cfg["dense_layers"])),
                "dense_neurons": self._as_list(param_config.get("dense_neurons", cfg["dense_neurons"])),
                "dropout": self._as_list(param_config.get("dropout", cfg["dropout"])),
                "batch_norm": self._as_list(param_config.get("batch_norm", cfg["batch_norm"])),
                "activation": self._as_list(param_config.get("activation", cfg["activation"])),
                "optimizer": self._as_list(param_config.get("optimizer", cfg["optimizer"])),
                "loss": self._as_list(param_config.get("loss", cfg["loss"])),
            }

            def hp_from_combo(combo_names, combo_vals) -> Dict[str, Any]:
                hp = dict(zip(combo_names, combo_vals))
                # assurer types
                hp["conv_layers"] = int(hp["conv_layers"])
                hp["dense_layers"] = int(hp["dense_layers"])
                hp["kernel_size"] = int(hp["kernel_size"])
                hp["pool_size"] = int(hp["pool_size"])
                hp["dropout"] = float(hp["dropout"])
                hp["batch_norm"] = bool(hp["batch_norm"])
                return hp

            best_score = -np.inf
            names = list(space.keys())

            if search_type == "grid":
                values = list(space.values())
                iterator = itertools.product(*values)
            elif search_type == "random":
                n_iter = int(n_iter_random or 10)
                rng = np.random.default_rng(1234)
                # échantillonneur aléatoire
                def sample_once():
                    return [rng.choice(space[k]) for k in names]

                iterator = (sample_once() for _ in range(n_iter))
            else:
                raise ValueError(f"Méthode d'optimisation inconnue: {search_type}")

            for combo in iterator:
                try:
                    hp = hp_from_combo(names, combo)
                    model = build_reg(hp)
                    if use_cv:
                        K = int(cv or 3)
                        scores = []
                        for i in range(K):
                            X_sub, X_val, y_sub, y_val = train_test_split(
                                X_train, y_train, test_size=1 / K, random_state=i
                            )
                            mi = build_reg(hp)
                            score = fit_and_score(mi, X_sub, y_sub, X_val, y_val)
                            scores.append(score)
                        score = float(np.mean(scores))
                    else:
                        X_sub, X_val, y_sub, y_val = train_test_split(
                            X_train, y_train, test_size=0.2, random_state=42
                        )
                        score = fit_and_score(model, X_sub, y_sub, X_val, y_val)
                    if score > best_score:
                        best_score = score
                        best_params = hp
                        best_model = model
                except Exception:
                    continue

            if best_model is None:
                # fallback sur valeurs par défaut normalisées
                best_params = {
                    "epochs": cfg["epochs"],
                    "batch_size": cfg["batch_size"],
                    "conv_layers": cfg["conv_layers"],
                    "filters": cfg["filters"],
                    "kernel_size": cfg["kernel_size"],
                    "pool_size": cfg["pool_size"],
                    "dense_layers": cfg["dense_layers"],
                    "dense_neurons": cfg["dense_neurons"],
                    "dropout": cfg["dropout"],
                    "batch_norm": cfg["batch_norm"],
                    "activation": cfg["activation"],
                    "optimizer": cfg["optimizer"],
                    "loss": cfg["loss"],
                }
                best_model = build_reg(best_params)

            # fit final + métriques test
            best_model.fit(self._reshape_cnn(X_train), y_train)
            y_pred = best_model.predict(self._reshape_cnn(X_test))
            r2, mae, mse, rmse = self._eval_reg(y_test, y_pred)

            # enrichir best_params normalisés
            best_params = {
                "epochs": int(best_params["epochs"]),
                "batch_size": int(best_params["batch_size"]),
                "conv_layers": int(best_params["conv_layers"]),
                "filters": self._normalize_list_length(
                    self._extract_first_option_if_list_of_lists(best_params["filters"]),
                    int(best_params["conv_layers"]),
                ),
                "kernel_size": int(best_params["kernel_size"]),
                "pool_size": int(best_params["pool_size"]),
                "dense_layers": int(best_params["dense_layers"]),
                "dense_neurons": self._normalize_list_length(
                    self._extract_first_option_if_list_of_lists(best_params["dense_neurons"]),
                    int(best_params["dense_layers"]),
                ),
                "dropout": float(best_params["dropout"]),
                "batch_norm": bool(best_params["batch_norm"]),
                "activation": str(best_params["activation"]),
                "optimizer": str(best_params["optimizer"]),
                "loss": str(best_params["loss"]),
                "metric": cfg["metric"],
            }

        # 6) sauvegarde
        model_path = self._save_model(best_model, out_dir=out_dir)

        # 7) retour métriques
        metrics: Dict[str, Any] = {
            "r2": float(r2),
            "mae": float(mae),
            "mse": float(mse),
            "rmse": float(rmse),
            "best_params": best_params,
            "cv_std": cv_std,
            "target_col": target_col,
        }
        return metrics, model_path

    # ---------------- Metrics helpers ----------------

    def _eval_reg(self, y_true, y_pred):
        mae = mean_absolute_error(y_true, y_pred)
        mse = mean_squared_error(y_true, y_pred)
        rmse = float(np.sqrt(mse))
        r2 = r2_score(y_true, y_pred)
        return float(r2), float(mae), float(mse), rmse

    # ---------------- Save ----------------

    def _save_model(self, reg: CompatibleKerasRegressor, out_dir: Optional[Path] = None) -> str:
        if out_dir is None:
            base = Path("storage") / "models" / "tmp"
        else:
            base = out_dir
        base.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        path = base / f"cnn_reg_{ts}.h5"

        try:
            keras_model = getattr(reg, "model_", None)
            if keras_model is not None:
                keras_model.save(path, include_optimizer=False)
            else:
                path.write_bytes(b"cnn_regression_model_placeholder")
        except Exception:
            path.write_bytes(b"cnn_regression_model_placeholder")

        # 🔑 Retourne toujours relatif à "storage"
        return str(path.relative_to(Path("storage")))

