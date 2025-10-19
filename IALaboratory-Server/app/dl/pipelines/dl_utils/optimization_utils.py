# optimization_utils.py
# Compatible avec le backend (classification OU régression)
from __future__ import annotations

import random
import numpy as np
from typing import Any, Dict, Iterable, Tuple, Optional, List
from sklearn.model_selection import train_test_split


__all__ = ["random_search_manual", "grid_search_manual"]


# ----------------------------
# Helpers robustes & agnostiques
# ----------------------------
def _as_list(v) -> List[Any]:
    return v if isinstance(v, list) else [v]


def _is_classification_target(y: Iterable[Any]) -> bool:
    """
    Heuristique simple pour décider si l'on doit STRATIFIER:
      - y non numérique / bool → classification
      - y entier → classification si pas trop de classes
      - y float → REGRESSION sauf si très peu de valeurs distinctes (cas discrets)
    """
    y_arr = np.asarray(y)
    kind = y_arr.dtype.kind  # 'i' int, 'f' float, 'b' bool, 'O' object, 'U'/'S' string
    n = y_arr.shape[0]
    try:
        uniq = np.unique(y_arr[~np.isnan(y_arr)]) if kind == "f" else np.unique(y_arr)
    except Exception:
        uniq = np.unique(y_arr)

    n_unique = len(uniq)

    if kind in {"O", "U", "S", "b"}:
        return True  # catégoriel / bool
    if kind == "i":
        # si pas trop de classes distinctes relativement à l'échantillon → classification
        return n_unique <= max(50, n // 2)
    if kind == "f":
        # flot continu → probablement régression, sauf s'il y a très peu de valeurs
        return n_unique <= max(10, int(np.sqrt(max(1, n))))
    # fallback
    return False


def _safe_tts(
    X,
    y,
    test_size: float,
    stratify_flag: bool,
    random_state: int,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    train_test_split qui tombe en NON stratifié si ce n'est pas faisable (petites classes, etc.).
    """
    strat = y if stratify_flag else None
    try:
        return train_test_split(X, y, test_size=test_size, stratify=strat, random_state=random_state)
    except ValueError:
        # ex: trop peu d'exemples dans une classe pour stratifier → on repasse en non-stratifié
        return train_test_split(X, y, test_size=test_size, random_state=random_state)


def _score_model(model, X_val, y_val) -> float:
    """
    Utilise model.score si disponible (CompatibleKerasClassifier/Regressor le fournit).
    Convertit proprement en float.
    """
    s = model.score(X_val, y_val)
    if isinstance(s, (list, tuple, np.ndarray)):
        s = np.mean(s)
    return float(s)


# ----------------------------
# Random search
# ----------------------------
def random_search_manual(
    X,
    y,
    model_builder,
    param_config: Dict[str, List[Any]],
    n_iter: int = 10,
    cv: int = 3,
    use_cv: bool = True,
):
    """
    Recherche aléatoire manuelle (compatible classification/régression).
    - Ne STRATIFIE que lorsque c'est pertinent (classification détectée automatiquement).
    - Attend que `model_builder(params)` renvoie un estimator scikit/Scikeras
      avec .fit(X, y) et .score(X, y).
    - `param_config` peut contenir des scalaires ou des listes (convertis en listes ici).
    """
    # Normaliser param_config → toutes les valeurs en listes
    space = {k: _as_list(v) for k, v in param_config.items()}

    best_score = -np.inf
    best_model = None
    best_params = None

    # Décider de la stratification
    stratify_flag = _is_classification_target(y)

    for i in range(int(n_iter)):
        current_params = {k: random.choice(v) for k, v in space.items()}
        print(f"\n🔁 Essai {i+1}/{n_iter} : {current_params}")

        try:
            model = model_builder(current_params)

            if use_cv:
                scores = []
                K = int(max(2, cv))
                for j in range(K):
                    X_tr, X_va, y_tr, y_va = _safe_tts(
                        X, y, test_size=1.0 / K, stratify_flag=stratify_flag, random_state=j
                    )
                    model.fit(X_tr, y_tr)
                    score = _score_model(model, X_va, y_va)
                    scores.append(score)
                mean_score = float(np.mean(scores))
                print(f"✅ Score moyen (CV={K}) : {mean_score:.4f}")
            else:
                X_tr, X_va, y_tr, y_va = _safe_tts(
                    X, y, test_size=0.2, stratify_flag=stratify_flag, random_state=42
                )
                model.fit(X_tr, y_tr)
                mean_score = _score_model(model, X_va, y_va)
                print(f"✅ Score validation : {mean_score:.4f}")

            if mean_score > best_score:
                best_score = mean_score
                best_model = model
                best_params = current_params

        except Exception as e:
            print(f"❌ Erreur: {e}")

    return best_model, best_params, float(best_score)


# ----------------------------
# Grid search
# ----------------------------
def grid_search_manual(
    X,
    y,
    model_builder,
    param_config: Dict[str, List[Any]],
    cv: int = 3,
    use_cv: bool = True,
):
    """
    Recherche exhaustive manuelle (compatible classification/régression).
    - Ne STRATIFIE que lorsque c'est pertinent (classification détectée automatiquement).
    - Attend que `model_builder(params)` renvoie un estimator scikit/Scikeras
      avec .fit(X, y) et .score(X, y).
    - `param_config` peut contenir des scalaires ou des listes (convertis en listes ici).
    """
    from itertools import product

    # Normaliser param_config → toutes les valeurs en listes
    space = {k: _as_list(v) for k, v in param_config.items()}

    keys = list(space.keys())
    values = list(space.values())
    all_combinations = list(product(*values))

    print(f"🔍 Test de {len(all_combinations)} combinaisons...")

    best_score = -np.inf
    best_model = None
    best_params = None

    stratify_flag = _is_classification_target(y)

    for i, combo in enumerate(all_combinations, start=1):
        current_params = dict(zip(keys, combo))
        print(f"\n🔁 Essai {i}/{len(all_combinations)} : {current_params}")

        try:
            model = model_builder(current_params)

            if use_cv:
                scores = []
                K = int(max(2, cv))
                for j in range(K):
                    X_tr, X_va, y_tr, y_va = _safe_tts(
                        X, y, test_size=1.0 / K, stratify_flag=stratify_flag, random_state=j
                    )
                    model.fit(X_tr, y_tr)
                    score = _score_model(model, X_va, y_va)
                    scores.append(score)
                mean_score = float(np.mean(scores))
                print(f"✅ Score moyen (CV={K}) : {mean_score:.4f}")
            else:
                X_tr, X_va, y_tr, y_va = _safe_tts(
                    X, y, test_size=0.2, stratify_flag=stratify_flag, random_state=42
                )
                model.fit(X_tr, y_tr)
                mean_score = _score_model(model, X_va, y_va)
                print(f"✅ Score validation : {mean_score:.4f}")

            if mean_score > best_score:
                best_score = mean_score
                best_model = model
                best_params = current_params

        except Exception as e:
            print(f"❌ Erreur: {e}")

    return best_model, best_params, float(best_score)
