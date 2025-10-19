# app/dl/pipelines/regression/MLPmodelR.py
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


class MLPRegressionPipeline:
    """
    Pipeline MLP (régression) compatible avec training_service:
      metrics, model_path = pipeline.train(
        df, param_config, search_type, use_cv, cv, n_iter_random, db_defaults=None
      )

    Hyperparamètres supportés:
      - epochs (int | [int,...])
      - batch_size (int | [int,...])
      - n_layers (int | [int,...])
      - neurons_per_layer (list[int] | list[list[int]] | [...])
      - activation ('relu'|'tanh'|'leaky_relu'|...)
      - optimizer ('adam'|'sgd'|'rmsprop'|...)
      - loss ('mean_squared_error'|'mean_absolute_error'|'huber'|'log_cosh'|...)
      - metric ('mae'|'mse'|'mape'|'cosine')
      - scale (bool)
      - scaling_method ('minmax'|'standard')
      - scale_cols ([str,...])
      - target_col (str)
    """

    # --------- Data helpers ---------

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
            numeric_cols = X_train.select_dtypes(include=["float64", "int64", "float32", "int32"]).columns.tolist()
            # éviter de scaler des colonnes binaires {0,1}
            scale_cols = [c for c in numeric_cols if set(np.unique(X_train[c].dropna())) not in [{0}, {1}, {0, 1}]]

        if not scale_cols:
            return X_train, X_val, None, []

        scaler = MinMaxScaler() if scaling_method == "minmax" else StandardScaler()
        Xtr = X_train.copy()
        Xva = X_val.copy()
        Xtr[scale_cols] = scaler.fit_transform(Xtr[scale_cols])
        Xva[scale_cols] = scaler.transform(Xva[scale_cols])
        return Xtr, Xva, scaler, scale_cols

    # --------- HP utils ---------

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
        """
        Mappe clés BDD → clés pipeline.
        """
        if not db_defaults:
            return {}
        m: Dict[str, Any] = {}

        # alias possibles
        alias = {
            "nbr_epochs": "epochs",
            "layers": "n_layers",
            "hidden_layers": "n_layers",
            "units": "neurons_per_layer",
            "hidden_units": "neurons_per_layer",
            "hidden_sizes": "neurons_per_layer",
            "metrics": "metric",
        }
        for k, v in (db_defaults or {}).items():
            m[alias.get(k, k)] = v
        return m

    def _merge_cfg(self, user_cfg: Dict[str, Any], db_cfg: Dict[str, Any]) -> Dict[str, Any]:
        merged = dict(db_cfg or {})
        merged.update(user_cfg or {})
        return merged

    def _normalize_layers(self, n_layers: int, neurons_per_layer) -> List[int]:
        """
        Garantit une liste de longueur n_layers.
        neurons_per_layer peut être:
          - list[int]
          - list[list[int]]  (auquel cas on choisit la 1ère)
          - int (répété n_layers fois)
        """
        # Si on reçoit une "liste d'options" (liste de listes), on prend la première comme valeur effective
        if isinstance(neurons_per_layer, list) and neurons_per_layer and isinstance(neurons_per_layer[0], list):
            neurons_per_layer = neurons_per_layer[0]

        if isinstance(neurons_per_layer, (int, np.integer, float)):
            neurons = [int(neurons_per_layer)] * int(n_layers)
        else:
            neurons = [int(x) for x in neurons_per_layer]

        if len(neurons) < int(n_layers):
            neurons = neurons + [neurons[-1]] * (int(n_layers) - len(neurons))
        elif len(neurons) > int(n_layers):
            neurons = neurons[: int(n_layers)]
        return neurons

    def _normalize_param_config(
        self,
        param_config: Dict[str, Any],
        db_defaults: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Fusionne defaults BDD + overrides utilisateur + fallbacks.
        """
        db_cfg = self._map_db_defaults(db_defaults)
        cfg = self._merge_cfg(param_config or {}, db_cfg)

        # Fallbacks
        cfg.setdefault("epochs", 50)
        cfg.setdefault("batch_size", 32)
        cfg.setdefault("n_layers", 2)
        cfg.setdefault("neurons_per_layer", [64, 32])
        cfg.setdefault("activation", "relu")
        cfg.setdefault("optimizer", "adam")
        cfg.setdefault("loss", "mean_squared_error")
        cfg.setdefault("metric", "mae")
        cfg.setdefault("scale", False)
        cfg.setdefault("scaling_method", "minmax")

        # Normaliser scalaires
        cfg["epochs"] = int(self._pick_scalar(cfg["epochs"]))
        cfg["batch_size"] = int(self._pick_scalar(cfg["batch_size"]))
        cfg["n_layers"] = int(self._pick_scalar(cfg["n_layers"]))
        cfg["activation"] = self._pick_scalar(cfg["activation"])
        cfg["optimizer"] = self._pick_scalar(cfg["optimizer"])
        cfg["loss"] = self._pick_scalar(cfg["loss"])

        # Metric
        metric_name = self._normalize_metric_name(cfg.get("metric"))
        cfg["metric"] = metric_name
        cfg["keras_metrics"] = self._keras_metrics_from_name(metric_name)

        # Neurones par couche → liste de longueur n_layers
        cfg["neurons_per_layer"] = self._normalize_layers(cfg["n_layers"], cfg["neurons_per_layer"])

        return cfg

    # --------- Modèle Keras ---------

    def _build_keras_model(
        self,
        input_dim: int,
        n_layers: int,
        neurons_per_layer: List[int],
        activation: str,
        optimizer: str,
        loss: str,
        metrics: List[str],
    ):
        model = Sequential()
        model.add(Input(shape=(input_dim,)))

        # 1ère couche
        if activation == "leaky_relu":
            model.add(Dense(int(neurons_per_layer[0])))
            model.add(LeakyReLU(alpha=0.1))
        else:
            model.add(Dense(int(neurons_per_layer[0]), activation=activation))

        # couches suivantes
        for i in range(1, int(n_layers)):
            if activation == "leaky_relu":
                model.add(Dense(int(neurons_per_layer[i])))
                model.add(LeakyReLU(alpha=0.1))
            else:
                model.add(Dense(int(neurons_per_layer[i]), activation=activation))

        # sortie régression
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

    # --------- Entraînement principal ---------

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
        Entraîne MLP régression et retourne (metrics, model_path).
        """
        # 1) target & split
        target_col = self._infer_target_col(df, param_config)
        X, y = self._split_xy(df, target_col)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

        # 2) normaliser config
        cfg = self._normalize_param_config(param_config, db_defaults=db_defaults)

        # 3) scaling optionnel
        X_train, X_test, scaler, scaled_cols = self._maybe_scale(
            X_train, X_test, bool(cfg.get("scale")), cfg.get("scaling_method", "minmax"), cfg.get("scale_cols")
        )

        # 4) builder scikeras
        def build_reg(n_layers, neurons_per_layer, activation, optimizer, loss, epochs, batch_size, metrics):
            neurons = self._normalize_layers(int(n_layers), neurons_per_layer)
            return CompatibleKerasRegressor(
                build_fn=lambda: self._build_keras_model(
                    input_dim=X_train.shape[1],
                    n_layers=int(n_layers),
                    neurons_per_layer=neurons,
                    activation=str(activation),
                    optimizer=str(optimizer),
                    loss=str(loss),
                    metrics=list(metrics),
                ),
                epochs=int(epochs),
                batch_size=int(batch_size),
                verbose=0,
            )

        # 5) entraînement selon le mode
        best_params = None
        best_model = None
        cv_std = None

        if search_type == "none":
            params = {
                "n_layers": cfg["n_layers"],
                "neurons_per_layer": cfg["neurons_per_layer"],
                "activation": cfg["activation"],
                "optimizer": cfg["optimizer"],
                "loss": cfg["loss"],
                "epochs": cfg["epochs"],
                "batch_size": cfg["batch_size"],
                "metrics": cfg["keras_metrics"],
            }
            reg = build_reg(**params)

            if not use_cv:
                reg.fit(X_train, y_train)
                y_pred = reg.predict(X_test)
                r2, mae, mse, rmse = self._eval_reg(y_test, y_pred)
            else:
                K = int(cv or 3)
                scores = []
                for i in range(K):
                    X_sub, X_val, y_sub, y_val = train_test_split(
                        X_train, y_train, test_size=1 / K, random_state=i
                    )
                    cvi = build_reg(**params)
                    cvi.fit(X_sub, y_sub)
                    yp = cvi.predict(X_val)
                    scores.append(r2_score(y_val, yp))
                r2 = float(np.mean(scores))
                cv_std = float(np.std(scores))
                # fit final + métriques sur test
                reg.fit(X_train, y_train)
                y_pred = reg.predict(X_test)
                _, mae, mse, rmse = self._eval_reg(y_test, y_pred)

            best_params = {
                "n_layers": params["n_layers"],
                "neurons_per_layer": params["neurons_per_layer"],
                "activation": params["activation"],
                "optimizer": params["optimizer"],
                "loss": params["loss"],
                "epochs": params["epochs"],
                "batch_size": params["batch_size"],
                "metric": cfg["metric"],
            }
            best_model = reg

        else:
            # espace de recherche
            # on accepte que l'utilisateur fournisse: n_layers (liste), neurons_per_layer (liste OU liste de listes)
            space = {
                "epochs": self._as_list(param_config.get("epochs", cfg["epochs"])),
                "batch_size": self._as_list(param_config.get("batch_size", cfg["batch_size"])),
                "n_layers": self._as_list(param_config.get("n_layers", cfg["n_layers"])),
                "activation": self._as_list(param_config.get("activation", cfg["activation"])),
                "optimizer": self._as_list(param_config.get("optimizer", cfg["optimizer"])),
                "loss": self._as_list(param_config.get("loss", cfg["loss"])),
            }
            neurons_option = param_config.get("neurons_per_layer", cfg["neurons_per_layer"])
            # normaliser "options" pour neurons_per_layer
            # - si list[list[int]] -> options directes
            # - si list[int] -> on utilisera comme base qu'on ajuste à n_layers
            if isinstance(neurons_option, list) and neurons_option and isinstance(neurons_option[0], list):
                neurons_choices = [list(map(int, ns)) for ns in neurons_option]
            else:
                neurons_choices = [list(map(int, self._as_list(neurons_option)))]

            def hp_to_model(hp: Dict[str, Any]):
                nL = int(hp["n_layers"])
                # choisir une config neurones cohérente
                neurons = self._normalize_layers(nL, neurons_choices[0])
                return build_reg(
                    n_layers=nL,
                    neurons_per_layer=neurons,
                    activation=hp["activation"],
                    optimizer=hp["optimizer"],
                    loss=hp["loss"],
                    epochs=hp["epochs"],
                    batch_size=hp["batch_size"],
                    metrics=cfg["keras_metrics"],
                )

            best_score = -np.inf
            best_params = None
            best_model = None

            if search_type == "grid":
                names = list(space.keys())
                values = list(space.values())
                for combo in itertools.product(*values):
                    hp = dict(zip(names, combo))
                    try:
                        model = hp_to_model(hp)
                        if use_cv:
                            K = int(cv or 3)
                            scores = []
                            for i in range(K):
                                X_sub, X_val, y_sub, y_val = train_test_split(
                                    X_train, y_train, test_size=1 / K, random_state=i
                                )
                                mi = hp_to_model(hp)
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
                        # sinon, continue
                    except Exception:
                        continue

            elif search_type == "random":
                n_iter = int(n_iter_random or 10)
                keys = list(space.keys())
                for _ in range(n_iter):
                    hp = {k: np.random.choice(space[k]) for k in keys}
                    try:
                        model = hp_to_model(hp)
                        if use_cv:
                            K = int(cv or 3)
                            scores = []
                            for i in range(K):
                                X_sub, X_val, y_sub, y_val = train_test_split(
                                    X_train, y_train, test_size=1 / K, random_state=i
                                )
                                mi = hp_to_model(hp)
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
                # fallback simple: premiers éléments
                fallback = {k: v[0] for k, v in space.items()}
                best_model = hp_to_model(fallback)
                best_model.fit(X_train, y_train)
                best_params = fallback

            # fit final + métriques test
            best_model.fit(X_train, y_train)
            y_pred = best_model.predict(X_test)
            r2, mae, mse, rmse = self._eval_reg(y_test, y_pred)

            # enrichir best_params
            best_params = {
                "n_layers": int(best_params["n_layers"]),
                "neurons_per_layer": self._normalize_layers(int(best_params["n_layers"]), neurons_choices[0]),
                "activation": best_params["activation"],
                "optimizer": best_params["optimizer"],
                "loss": best_params["loss"],
                "epochs": int(best_params["epochs"]),
                "batch_size": int(best_params["batch_size"]),
                "metric": cfg["metric"],
            }

        # 6) sauvegarde du modèle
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

    # --------- Metrics helpers ---------

    def _eval_reg(self, y_true, y_pred):
        mae = mean_absolute_error(y_true, y_pred)
        mse = mean_squared_error(y_true, y_pred)
        rmse = float(np.sqrt(mse))
        r2 = r2_score(y_true, y_pred)
        return float(r2), float(mae), float(mse), rmse

    # --------- Save ---------

    def _save_model(self, reg: CompatibleKerasRegressor, out_dir: Optional[Path] = None) -> str:
        if out_dir is None:
            base = Path("storage") / "models" / "tmp"
        else:
            base = out_dir
        base.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        path = base / f"mlp_reg_{ts}.h5"

        try:
            keras_model = getattr(reg, "model_", None)
            if keras_model is not None:
                keras_model.save(path, include_optimizer=False)
            else:
                path.write_bytes(b"mlp_regression_model_placeholder")
        except Exception:
            path.write_bytes(b"mlp_regression_model_placeholder")

        # 🔑 Retourne toujours relatif à "storage"
        return str(path.relative_to(Path("storage")))

