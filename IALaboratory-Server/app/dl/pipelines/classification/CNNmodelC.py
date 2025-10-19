# app/dl/pipelines/classification/CNNmodelC.py
from __future__ import annotations

from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, Tuple, Optional, List

import numpy as np
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler, StandardScaler
from sklearn.metrics import accuracy_score, classification_report

from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import (
    Input, Dense, LeakyReLU, Conv1D, MaxPooling1D, Flatten, Dropout, BatchNormalization
)
from tensorflow.keras.optimizers import Adam, SGD, RMSprop

from app.dl.pipelines.dl_utils import (
    random_search_manual,
    grid_search_manual,
    CompatibleKerasClassifier,
)


class CNNClassificationPipeline:
    """
    Pipeline CNN 1D pour classification (compatible training_service):
      train(
        df, param_config, search_type, use_cv, cv, n_iter_random, db_defaults=None
      ) -> (metrics: dict, model_path: str)

    Hyperparamètres attendus:
      - epochs (int | [int,...])
      - batch_size (int | [int,...])
      - conv_layers (int | [int,...])
      - filters ([int,...] | [[...],...])     # une taille par couche conv
      - kernel_size (int | [int,...])
      - pool_size (int | [int,...])
      - dense_layers (int | [int,...])
      - dense_neurons ([int,...] | [[...],...])
      - dropout (float | [float,...])         # appliqué sur les couches denses
      - batch_norm (bool | [bool,...])        # BN sur conv & denses
      - activation ('relu'|'tanh'|'leaky_relu' | [...])
      - optimizer ('adam'|'sgd'|'rmsprop' | [...])
      - loss ('binary_crossentropy'|'categorical_crossentropy'|'sparse_categorical_crossentropy')
      - scale (bool, optionnel)
      - scaling_method ('minmax'|'standard', optionnel)
      - scale_cols ([str,...], optionnel)
      - target_col (str, optionnel)

    Mapping des defaults BDD (models.default_params) automatiquement géré:
      - nbr_epochs           -> epochs
      - batch_size           -> batch_size
      - conv_layers          -> conv_layers
      - filter_input         -> filters
      - filters              -> filters
      - kernel_size          -> kernel_size
      - pool_size            -> pool_size
      - dense_layers         -> dense_layers
      - dense_neurons        -> dense_neurons
      - dropout              -> dropout
      - batch_norm           -> batch_norm
      - activation           -> activation
      - optimizer            -> optimizer
      - loss                 -> loss
      - scale / scaling_method / scale_cols (optionnels)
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

    def _classification_type(self, y: pd.Series) -> str:
        try:
            n_unique = len(np.unique(y))
        except Exception:
            n_unique = y.nunique()
        return "binary" if n_unique <= 2 else "multiclass"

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
            # éviter les colonnes binaires {0,1}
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

    def _first_nonempty_list_of_lists(self, lol: List[Any], fallback: List[int]) -> List[int]:
        """
        Si liste de listes: retourne la première sous-liste non vide, sinon cast en liste d'int.
        """
        if any(isinstance(x, list) for x in lol):
            for x in lol:
                if isinstance(x, list) and len(x) > 0:
                    return [int(v) for v in x]
            return fallback
        return [int(v) for v in lol] if isinstance(lol, list) else fallback

    def _normalize_len(self, values: List[int], target_len: int) -> List[int]:
        """Ajuste la longueur d'une liste à target_len (complète avec la dernière valeur ou tronque)."""
        if not values:
            values = [64]
        if len(values) < target_len:
            values = values + [values[-1]] * (target_len - len(values))
        elif len(values) > target_len:
            values = values[:target_len]
        return values

    def _map_db_defaults(self, db_defaults: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Mappe les clés DB -> clés pipeline pour CNN.
        """
        if not db_defaults:
            return {}
        m = {}
        # génériques
        if "nbr_epochs" in db_defaults:
            m["epochs"] = db_defaults["nbr_epochs"]
        if "batch_size" in db_defaults:
            m["batch_size"] = db_defaults["batch_size"]
        # CNN
        for k in ("conv_layers", "kernel_size", "pool_size", "dense_layers",
                  "dense_neurons", "dropout", "batch_norm", "activation",
                  "optimizer", "loss", "filters"):
            if k in db_defaults:
                m[k] = db_defaults[k]
        # alias filters
        if "filter_input" in db_defaults and "filters" not in m:
            m["filters"] = db_defaults["filter_input"]
        # scaling optionnels
        if "scale" in db_defaults:
            m["scale"] = db_defaults["scale"]
        if "scaling_method" in db_defaults:
            m["scaling_method"] = db_defaults["scaling_method"]
        if "scale_cols" in db_defaults:
            m["scale_cols"] = db_defaults["scale_cols"]
        return m

    def _merge_cfg(self, user_cfg: Dict[str, Any], db_cfg: Dict[str, Any]) -> Dict[str, Any]:
        merged = dict(db_cfg or {})
        merged.update(user_cfg or {})
        return merged

    def _normalize_param_config(
        self,
        param_config: Dict[str, Any],
        classification_type: str,
        n_features: int,
        db_defaults: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Fusion DB + user + fallbacks et normalisation des structures (conv/denses).
        """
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
        if "loss" not in cfg:
            cfg["loss"] = "binary_crossentropy" if classification_type == "binary" \
                          else "sparse_categorical_crossentropy"

        # Corrige loss si incohérence
        if classification_type == "multiclass" and cfg.get("loss") == "binary_crossentropy":
            cfg["loss"] = "sparse_categorical_crossentropy"
        if classification_type == "binary" and cfg.get("loss") not in ["binary_crossentropy"]:
            cfg["loss"] = "binary_crossentropy"

        # Normaliser entiers scalaires
        cfg["conv_layers"] = int(self._pick_scalar(cfg["conv_layers"]))
        cfg["dense_layers"] = int(self._pick_scalar(cfg["dense_layers"]))
        cfg["kernel_size"] = int(self._pick_scalar(cfg["kernel_size"]))
        cfg["pool_size"] = int(self._pick_scalar(cfg["pool_size"]))

        # filters / dense_neurons peuvent être liste de listes si optimisation
        filters = cfg["filters"]
        filters = self._first_nonempty_list_of_lists(filters, fallback=[32, 64])
        filters = self._normalize_len(filters, cfg["conv_layers"])
        cfg["filters"] = filters

        dense_neurons = cfg["dense_neurons"]
        dense_neurons = self._first_nonempty_list_of_lists(dense_neurons, fallback=[128])
        dense_neurons = self._normalize_len(dense_neurons, cfg["dense_layers"])
        cfg["dense_neurons"] = dense_neurons

        # scaling
        cfg.setdefault("scale", False)
        cfg.setdefault("scaling_method", "minmax")

        # pool_size ne doit pas dépasser n_features (longueur séquence)
        if cfg["pool_size"] > max(1, n_features):
            cfg["pool_size"] = max(1, n_features)

        return cfg

    # ---------- Modèle Keras ----------

    def _build_keras_model(
        self,
        input_shape: tuple[int, int],                 # (seq_len, 1)
        n_classes: int,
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
    ):
        model = Sequential()
        model.add(Input(shape=input_shape))

        seq_len = input_shape[0]

        # Convolutions 1D
        for i in range(conv_layers):
            if activation == "leaky_relu":
                model.add(Conv1D(int(filters[i]), int(kernel_size), padding="same"))
                model.add(LeakyReLU(alpha=0.1))
            else:
                model.add(Conv1D(int(filters[i]), int(kernel_size), padding="same", activation=activation))

            if batch_norm:
                model.add(BatchNormalization())

            # pool_size dynamique mais borné
            ps = min(int(pool_size), max(1, seq_len))
            if ps > 1:
                model.add(MaxPooling1D(pool_size=ps))
                seq_len = max(1, seq_len // ps)

            if seq_len < 2:
                break

        model.add(Flatten())

        # Denses
        for i in range(dense_layers):
            if activation == "leaky_relu":
                model.add(Dense(int(dense_neurons[i])))
                model.add(LeakyReLU(alpha=0.1))
            else:
                model.add(Dense(int(dense_neurons[i]), activation=activation))
            if batch_norm:
                model.add(BatchNormalization())
            if float(dropout) > 0:
                model.add(Dropout(float(dropout)))

        # Sortie
        if n_classes == 2:
            model.add(Dense(1, activation="sigmoid"))
        else:
            model.add(Dense(n_classes, activation="softmax"))

        # Optimizer
        if optimizer == "adam":
            opt = Adam()
        elif optimizer == "sgd":
            opt = SGD()
        elif optimizer == "rmsprop":
            opt = RMSprop()
        else:
            opt = Adam()

        model.compile(optimizer=opt, loss=loss, metrics=["accuracy"])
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
        db_defaults: Optional[Dict[str, Any]] = None,   # defaults BDD
        out_dir: Optional[Path] = None,
    ) -> Tuple[Dict[str, Any], str]:
        """
        Entraîne CNN classification 1D et retourne (metrics, model_path).
        """
        # 1) Target & split
        target_col = self._infer_target_col(df, param_config)
        X, y = self._split_xy(df, target_col)
        class_type = self._classification_type(y)
        n_classes = len(np.unique(y))

        stratify = y if class_type == "binary" or n_classes > 1 else None
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, stratify=stratify, random_state=42
        )

        # 2) Fusion/normalisation HP
        cfg = self._normalize_param_config(param_config, class_type, n_features=X_train.shape[1], db_defaults=db_defaults)

        # 3) Scaling (tabulaire) puis reshape (N, F) -> (N, F, 1)
        X_train, X_test, scaler, scaled_cols = self._maybe_scale(
            X_train, X_test, bool(cfg.get("scale")), cfg.get("scaling_method", "minmax"), cfg.get("scale_cols")
        )
        X_train_np = X_train.astype("float32").to_numpy()
        X_test_np = X_test.astype("float32").to_numpy()
        X_train_np = np.expand_dims(X_train_np, axis=-1)  # (N, F, 1)
        X_test_np = np.expand_dims(X_test_np, axis=-1)    # (N, F, 1)

        input_shape = (X_train_np.shape[1], 1)

        # 4) Builder scikeras
        def build_clf(
            conv_layers, filters, kernel_size, pool_size,
            dense_layers, dense_neurons, dropout, batch_norm,
            activation, optimizer, loss, epochs, batch_size
        ):
            # normalize lists (peuvent venir en listes de listes)
            filters_n = self._first_nonempty_list_of_lists(filters, [32, 64])
            filters_n = self._normalize_len(filters_n, int(conv_layers))

            dense_n = self._first_nonempty_list_of_lists(dense_neurons, [128])
            dense_n = self._normalize_len(dense_n, int(dense_layers))

            return CompatibleKerasClassifier(
                build_fn=lambda: self._build_keras_model(
                    input_shape=input_shape,
                    n_classes=(2 if class_type == "binary" else n_classes),
                    conv_layers=int(conv_layers),
                    filters=filters_n,
                    kernel_size=int(kernel_size),
                    pool_size=int(pool_size),
                    dense_layers=int(dense_layers),
                    dense_neurons=dense_n,
                    dropout=float(dropout),
                    batch_norm=bool(self._pick_scalar([batch_norm])),
                    activation=str(activation),
                    optimizer=str(optimizer),
                    loss=str(loss),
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
                "epochs": self._pick_scalar(cfg["epochs"]),
                "batch_size": self._pick_scalar(cfg["batch_size"]),
                "conv_layers": self._pick_scalar(cfg["conv_layers"]),
                "filters": cfg["filters"],
                "kernel_size": self._pick_scalar(cfg["kernel_size"]),
                "pool_size": self._pick_scalar(cfg["pool_size"]),
                "dense_layers": self._pick_scalar(cfg["dense_layers"]),
                "dense_neurons": cfg["dense_neurons"],
                "dropout": self._pick_scalar(cfg["dropout"]),
                "batch_norm": self._pick_scalar(cfg["batch_norm"]),
                "activation": self._pick_scalar(cfg["activation"]),
                "optimizer": self._pick_scalar(cfg["optimizer"]),
                "loss": self._pick_scalar(cfg["loss"]),
            }
            clf = build_clf(**params)

            if not use_cv:
                clf.fit(X_train_np, y_train)
                y_pred = clf.predict(X_test_np)
                y_true, y_pred = self._postprocess_preds(y_test, y_pred, class_type)
                acc = float(accuracy_score(y_true, y_pred))
            else:
                K = int(cv or 3)
                scores = []
                for i in range(K):
                    X_sub, X_val, y_sub, y_val = train_test_split(
                        X_train_np, y_train, test_size=1 / K, stratify=y_train, random_state=i
                    )
                    cvi = build_clf(**params)
                    cvi.fit(X_sub, y_sub)
                    yp = cvi.predict(X_val)
                    yt, yp = self._postprocess_preds(y_val, yp, class_type)
                    scores.append(accuracy_score(yt, yp))
                acc = float(np.mean(scores))
                cv_std = float(np.std(scores))
                clf.fit(X_train_np, y_train)

            best_params = params
            best_model = clf

        else:
            # espace de recherche
            space = {
                "epochs": self._as_list(cfg["epochs"]),
                "batch_size": self._as_list(cfg["batch_size"]),
                "conv_layers": self._as_list(cfg["conv_layers"]),
                "filters": self._as_list(cfg["filters"]),
                "kernel_size": self._as_list(cfg["kernel_size"]),
                "pool_size": self._as_list(cfg["pool_size"]),
                "dense_layers": self._as_list(cfg["dense_layers"]),
                "dense_neurons": self._as_list(cfg["dense_neurons"]),
                "dropout": self._as_list(cfg["dropout"]),
                "batch_norm": self._as_list(cfg["batch_norm"]),
                "activation": self._as_list(cfg["activation"]),
                "optimizer": self._as_list(cfg["optimizer"]),
                "loss": self._as_list(cfg["loss"]),
            }

            def model_builder(hp: Dict[str, Any]):
                return build_clf(
                    conv_layers=hp["conv_layers"],
                    filters=hp["filters"],
                    kernel_size=hp["kernel_size"],
                    pool_size=hp["pool_size"],
                    dense_layers=hp["dense_layers"],
                    dense_neurons=hp["dense_neurons"],
                    dropout=hp["dropout"],
                    batch_norm=hp["batch_norm"],
                    activation=hp["activation"],
                    optimizer=hp["optimizer"],
                    loss=hp["loss"],
                    epochs=hp["epochs"],
                    batch_size=hp["batch_size"],
                )

            if search_type == "grid":
                best_model, best_params, best_score = grid_search_manual(
                    X=X_train_np, y=y_train, model_builder=model_builder,
                    param_config=space, cv=int(cv or 3), use_cv=bool(use_cv)
                )
            elif search_type == "random":
                n_iter = int(n_iter_random or 10)
                best_model, best_params, best_score = random_search_manual(
                    X=X_train_np, y=y_train, model_builder=model_builder,
                    param_config=space, n_iter=n_iter, cv=int(cv or 3), use_cv=bool(use_cv)
                )
            else:
                raise ValueError(f"Méthode d'optimisation inconnue: {search_type}")

            if best_model is None:
                # fallback première combinaison valide
                fallback = {
                    "epochs": space["epochs"][0],
                    "batch_size": space["batch_size"][0],
                    "conv_layers": space["conv_layers"][0],
                    "filters": space["filters"][0],
                    "kernel_size": space["kernel_size"][0],
                    "pool_size": space["pool_size"][0],
                    "dense_layers": space["dense_layers"][0],
                    "dense_neurons": space["dense_neurons"][0],
                    "dropout": space["dropout"][0],
                    "batch_norm": space["batch_norm"][0],
                    "activation": space["activation"][0],
                    "optimizer": space["optimizer"][0],
                    "loss": space["loss"][0],
                }
                best_model = build_clf(**fallback)
                best_model.fit(X_train_np, y_train)
                best_params = fallback
                acc = None
            else:
                best_model.fit(X_train_np, y_train)
                y_pred = best_model.predict(X_test_np)
                y_true, y_pred = self._postprocess_preds(y_test, y_pred, class_type)
                acc = float(accuracy_score(y_true, y_pred))

        # 6) Rapport détaillé
        try:
            y_pred_test = best_model.predict(X_test_np)
            y_true_test, y_pred_test = self._postprocess_preds(y_test, y_pred_test, class_type)
            report = classification_report(y_true_test, y_pred_test, digits=4)
        except Exception:
            report = None

        # 7) Sauvegarde du modèle
        model_path = self._save_model(best_model, out_dir=out_dir)

        # 8) Métriques
        metrics: Dict[str, Any] = {
            "accuracy": acc,
            "best_params": best_params,
            "cv_std": cv_std,
            "classification_type": class_type,
            "target_col": target_col,
        }
        if report:
            metrics["classification_report"] = report
        
        print(">>> DEBUG: début summary")
        print(best_model.model_.summary())
        print(">>> DEBUG: fin summary")

        return metrics, model_path

    # ---------- Post-traitement des prédictions ----------

    def _postprocess_preds(self, y_true, y_pred, class_type: str):
        y_true = np.array(y_true)
        y_pred = np.array(y_pred)

        if class_type == "binary":
            if y_pred.ndim == 1 and not np.array_equal(np.unique(y_pred), [0, 1]):
                y_pred = (y_pred > 0.5).astype(int)
            elif y_pred.ndim > 1 and y_pred.shape[1] == 1:
                y_pred = (y_pred[:, 0] > 0.5).astype(int)
        else:
            if y_pred.ndim > 1:
                y_pred = np.argmax(y_pred, axis=1)

        return y_true, y_pred

    # ---------- Sauvegarde du modèle ----------

    def _save_model(self, clf: CompatibleKerasClassifier, out_dir: Optional[Path] = None) -> str:
        base = Path("storage") / "models" / "tmp" if out_dir is None else out_dir
        base.mkdir(parents=True, exist_ok=True)

        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        path = base / f"cnn_cls_{ts}.h5"

        try:
            keras_model = getattr(clf, "model_", None)

            # scikeras: parfois le vrai modèle est dans .model
            if keras_model is not None and hasattr(keras_model, "model"):
                keras_model = keras_model.model

            if keras_model is not None:
                keras_model.save(path, include_optimizer=False)
            else:
                path.write_bytes(b"cnn_classification_model_placeholder")

        except Exception as e:
            path.write_bytes(f"save_error: {e}".encode())

        # Renvoie un chemin relatif à "storage" quand c’est possible
        try:
            return str(path.relative_to(Path("storage")))
        except ValueError:
            return str(path)
