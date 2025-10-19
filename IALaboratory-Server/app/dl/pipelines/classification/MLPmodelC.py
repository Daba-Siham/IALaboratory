# app/dl/pipelines/classification/MLPmodelC.py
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
from tensorflow.keras.layers import Dense, LeakyReLU, Input
from tensorflow.keras.optimizers import Adam, SGD, RMSprop

from app.dl.pipelines.dl_utils import (
    random_search_manual,
    grid_search_manual,
    CompatibleKerasClassifier,
)


class MLPClassificationPipeline:
    """
    Pipeline MLP pour classification (compatible training_service):
      train(
        df, param_config, search_type, use_cv, cv, n_iter_random, db_defaults=None
      ) -> (metrics: dict, model_path: str)

    Hyperparamètres attendus côté pipeline:
      - epochs (int | [int,...])
      - batch_size (int | [int,...])
      - n_layers (int | [int,...])               # si liste → on prendra le premier entier
      - neurons_per_layer ([int,...] | [[...],...])  # si optimisation: liste de listes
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
      - n_layers             -> n_layers
      - nbr_neurons_per_layer-> neurons_per_layer
      - activation           -> activation
      - optimizer            -> optimizer
      - loss                 -> loss
    """

    # ---------- Helpers de données ----------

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

    # ---------- Normalisation & fusion des HP ----------

    def _as_list(self, v):
        return v if isinstance(v, list) else [v]

    def _pick_scalar(self, v):
        return v[0] if isinstance(v, list) else v

    def _map_db_defaults(self, db_defaults: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Mappe les clés DB -> clés pipeline pour MLP.
        """
        if not db_defaults:
            return {}
        m = {}
        if "nbr_epochs" in db_defaults:
            m["epochs"] = db_defaults["nbr_epochs"]
        if "batch_size" in db_defaults:
            m["batch_size"] = db_defaults["batch_size"]
        if "n_layers" in db_defaults:
            m["n_layers"] = db_defaults["n_layers"]
        if "nbr_neurons_per_layer" in db_defaults:
            m["neurons_per_layer"] = db_defaults["nbr_neurons_per_layer"]
        if "activation" in db_defaults:
            m["activation"] = db_defaults["activation"]
        if "optimizer" in db_defaults:
            m["optimizer"] = db_defaults["optimizer"]
        if "loss" in db_defaults:
            m["loss"] = db_defaults["loss"]
        # éventuelles options de scaling stockées en DB
        if "scale" in db_defaults:
            m["scale"] = db_defaults["scale"]
        if "scaling_method" in db_defaults:
            m["scaling_method"] = db_defaults["scaling_method"]
        if "scale_cols" in db_defaults:
            m["scale_cols"] = db_defaults["scale_cols"]
        return m

    def _merge_cfg(self, user_cfg: Dict[str, Any], db_cfg: Dict[str, Any]) -> Dict[str, Any]:
        """
        Priorité: user_cfg (overrides) > db_cfg (defaults) > fallbacks.
        """
        merged = dict(db_cfg or {})
        merged.update(user_cfg or {})
        return merged

    def _normalize_layers(
        self,
        n_layers: int,
        neurons_per_layer: List[int]
    ) -> List[int]:
        """
        Harmonise neurons_per_layer à la longueur n_layers.
        """
        if not isinstance(neurons_per_layer, list):
            neurons_per_layer = [int(neurons_per_layer)]
        # flatten si c'est une liste de listes (cas optimisation)
        if any(isinstance(x, list) for x in neurons_per_layer):
            # on prend la première configuration par défaut
            for x in neurons_per_layer:
                if isinstance(x, list) and len(x) > 0:
                    neurons_per_layer = [int(v) for v in x]
                    break

        neurons_per_layer = [int(v) for v in neurons_per_layer] if neurons_per_layer else [64]

        if len(neurons_per_layer) < n_layers:
            last = neurons_per_layer[-1]
            neurons_per_layer = neurons_per_layer + [last] * (n_layers - len(neurons_per_layer))
        elif len(neurons_per_layer) > n_layers:
            neurons_per_layer = neurons_per_layer[:n_layers]
        return neurons_per_layer

    def _normalize_param_config(
        self,
        param_config: Dict[str, Any],
        classification_type: str,
        db_defaults: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Fusion DB + user + fallbacks et normalisation n_layers/neurons_per_layer.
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

        if "loss" not in cfg:
            cfg["loss"] = "binary_crossentropy" if classification_type == "binary" \
                          else "sparse_categorical_crossentropy"

        # Corrige la loss si incohérente avec le type
        if classification_type == "multiclass" and cfg.get("loss") == "binary_crossentropy":
            cfg["loss"] = "sparse_categorical_crossentropy"
        if classification_type == "binary" and cfg.get("loss") not in ["binary_crossentropy"]:
            cfg["loss"] = "binary_crossentropy"

        # Normaliser n_layers (peut venir sous forme de liste si optimisation)
        n_layers = int(self._pick_scalar(cfg["n_layers"]))
        cfg["n_layers"] = n_layers

        # Normaliser neurons_per_layer
        cfg["neurons_per_layer"] = self._normalize_layers(n_layers, cfg["neurons_per_layer"])

        # Scaling options
        cfg.setdefault("scale", False)
        cfg.setdefault("scaling_method", "minmax")

        return cfg

    # ---------- Construction du modèle ----------

    def _build_keras_model(
        self,
        input_dim: int,
        n_classes: int,
        n_layers: int,
        neurons_per_layer: List[int],
        activation: str,
        optimizer: str,
        loss: str,
    ):
        model = Sequential()
        model.add(Input(shape=(input_dim,)))

        # première couche
        if activation == "leaky_relu":
            model.add(Dense(int(neurons_per_layer[0])))
            model.add(LeakyReLU(alpha=0.1))
        else:
            model.add(Dense(int(neurons_per_layer[0]), activation=activation))

        # couches cachées restantes
        for i in range(1, n_layers):
            if activation == "leaky_relu":
                model.add(Dense(int(neurons_per_layer[i])))
                model.add(LeakyReLU(alpha=0.1))
            else:
                model.add(Dense(int(neurons_per_layer[i]), activation=activation))

        # sortie
        if n_classes == 2:
            model.add(Dense(1, activation="sigmoid"))
        else:
            model.add(Dense(n_classes, activation="softmax"))

        # optim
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
        db_defaults: Optional[Dict[str, Any]] = None,  
        out_dir: Optional[Path] = None, 
    ) -> Tuple[Dict[str, Any], str]:
        """
        Entraîne MLP classification et retourne (metrics, model_path).
        """
        # Target & split
        target_col = self._infer_target_col(df, param_config)
        X, y = self._split_xy(df, target_col)
        class_type = self._classification_type(y)
        n_classes = len(np.unique(y))

        stratify = y if class_type == "binary" or n_classes > 1 else None
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, stratify=stratify, random_state=42
        )

        # Fusion/normalisation HP
        cfg = self._normalize_param_config(param_config, class_type, db_defaults=db_defaults)

        # Scaling
        X_train, X_test, scaler, scaled_cols = self._maybe_scale(
            X_train, X_test, bool(cfg.get("scale")), cfg.get("scaling_method", "minmax"), cfg.get("scale_cols")
        )

        # Builder scikeras
        def build_clf(n_layers, neurons_per_layer, activation, optimizer, loss, epochs, batch_size):
            n_layers = int(n_layers)
            neurons = self._normalize_layers(n_layers, neurons_per_layer)
            return CompatibleKerasClassifier(
                build_fn=lambda: self._build_keras_model(
                    input_dim=X_train.shape[1],
                    n_classes=(2 if class_type == "binary" else n_classes),
                    n_layers=n_layers,
                    neurons_per_layer=neurons,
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

        if search_type == "none":
            params = {
                "epochs": self._pick_scalar(cfg["epochs"]),
                "batch_size": self._pick_scalar(cfg["batch_size"]),
                "n_layers": self._pick_scalar(cfg["n_layers"]),
                "neurons_per_layer": cfg["neurons_per_layer"],
                "activation": self._pick_scalar(cfg["activation"]),
                "optimizer": self._pick_scalar(cfg["optimizer"]),
                "loss": self._pick_scalar(cfg["loss"]),
            }
            clf = build_clf(**params)

            if not use_cv:
                clf.fit(X_train, y_train)
                y_pred = clf.predict(X_test)
                y_true, y_pred = self._postprocess_preds(y_test, y_pred, class_type)
                acc = float(accuracy_score(y_true, y_pred))
            else:
                K = int(cv or 3)
                scores = []
                for i in range(K):
                    X_sub, X_val, y_sub, y_val = train_test_split(
                        X_train, y_train, test_size=1 / K, stratify=y_train, random_state=i
                    )
                    cvi = build_clf(**params)
                    cvi.fit(X_sub, y_sub)
                    yp = cvi.predict(X_val)
                    yt, yp = self._postprocess_preds(y_val, yp, class_type)
                    scores.append(accuracy_score(yt, yp))
                acc = float(np.mean(scores))
                cv_std = float(np.std(scores))
                clf.fit(X_train, y_train)

            best_params = params
            best_model = clf

        else:
            # espace de recherche
            space = {
                "epochs": self._as_list(cfg["epochs"]),
                "batch_size": self._as_list(cfg["batch_size"]),
                "n_layers": self._as_list(cfg["n_layers"]),
                "neurons_per_layer": self._as_list(cfg["neurons_per_layer"]),
                "activation": self._as_list(cfg["activation"]),
                "optimizer": self._as_list(cfg["optimizer"]),
                "loss": self._as_list(cfg["loss"]),
            }

            def model_builder(hp: Dict[str, Any]):
                return build_clf(
                    n_layers=hp["n_layers"],
                    neurons_per_layer=hp["neurons_per_layer"],
                    activation=hp["activation"],
                    optimizer=hp["optimizer"],
                    loss=hp["loss"],
                    epochs=hp["epochs"],
                    batch_size=hp["batch_size"],
                )

            if search_type == "grid":
                best_model, best_params, best_score = grid_search_manual(
                    X=X_train, y=y_train, model_builder=model_builder,
                    param_config=space, cv=int(cv or 3), use_cv=bool(use_cv)
                )
            elif search_type == "random":
                n_iter = int(n_iter_random or 10)
                best_model, best_params, best_score = random_search_manual(
                    X=X_train, y=y_train, model_builder=model_builder,
                    param_config=space, n_iter=n_iter, cv=int(cv or 3), use_cv=bool(use_cv)
                )
            else:
                raise ValueError(f"Méthode d'optimisation inconnue: {search_type}")

            if best_model is None:
                # fallback: première combinaison possible
                fallback = {
                    "epochs": space["epochs"][0],
                    "batch_size": space["batch_size"][0],
                    "n_layers": space["n_layers"][0],
                    "neurons_per_layer": space["neurons_per_layer"][0],
                    "activation": space["activation"][0],
                    "optimizer": space["optimizer"][0],
                    "loss": space["loss"][0],
                }
                best_model = build_clf(**fallback)
                best_model.fit(X_train, y_train)
                best_params = fallback
                acc = None
            else:
                best_model.fit(X_train, y_train)
                y_pred = best_model.predict(X_test)
                y_true, y_pred = self._postprocess_preds(y_test, y_pred, class_type)
                acc = float(accuracy_score(y_true, y_pred))

        # Evaluation détaillée
        try:
            y_pred_test = best_model.predict(X_test)
            y_true_test, y_pred_test = self._postprocess_preds(y_test, y_pred_test, class_type)
            report = classification_report(y_true_test, y_pred_test, digits=4)
        except Exception:
            report = None

        # Sauvegarde modèle
        model_path = self._save_model(best_model, out_dir=out_dir)

        # Métriques renvoyées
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
        if out_dir is None:
            base = Path("storage") / "models" / "tmp"
        else:
            base = out_dir

        base.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        path = base / f"mlp_cls_{ts}.h5"

        try:
            keras_model = getattr(clf, "model_", None)

            if keras_model is not None:
                # Ici keras_model est déjà un tf.keras.Sequential
                keras_model.save(path, include_optimizer=False)
            else:
                path.write_bytes(b"mlp_classification_model_placeholder")

        except Exception as e:
            path.write_bytes(f"save_error: {e}".encode())

        return str(path.relative_to(Path("storage")))
