# app/dl/pipelines/dl_utils.py
# (si tu as déjà ce fichier pour random_search_manual / grid_search_manual,
#  colle simplement ces classes dedans)

from __future__ import annotations
from typing import Any, Dict

from scikeras.wrappers import KerasClassifier, KerasRegressor
from sklearn.base import BaseEstimator, ClassifierMixin, RegressorMixin

__all__ = ["CompatibleKerasClassifier", "CompatibleKerasRegressor"]

class CompatibleKerasClassifier(KerasClassifier, BaseEstimator, ClassifierMixin):
    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self._estimator_type = "classifier"
        self.keras_model = None  # alias du vrai Sequential
        self.model = None        # ⚡ on le garde comme attribut normal

    def fit(self, X, y, **kwargs):
        out = super().fit(X, y, **kwargs)
        # Après fit, scikeras stocke le modèle entraîné dans model_
        self.keras_model = getattr(self, "model_", None)
        self.model = self.keras_model  # ⚡ alias direct, pas un property
        return out

    def __sklearn_tags__(self) -> Dict[str, Any]:
        tags = super().__sklearn_tags__()
        tags.update({
            "_skip_test": True,
            "estimator_type": "classifier",
            "requires_fit": True,
            "requires_positive_X": False,
            "X_types": ["2darray"],
            "multioutput": False,
            "allow_nan": False,
            "stateless": False,
            "requires_y": True,
        })
        return tags

    def _more_tags(self) -> Dict[str, Any]:
        return self.__sklearn_tags__()


class CompatibleKerasRegressor(KerasRegressor, BaseEstimator, RegressorMixin):
    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self._estimator_type = "regressor"
        self.keras_model = None
        self.model = None

    def fit(self, X, y, **kwargs):
        out = super().fit(X, y, **kwargs)
        self.keras_model = getattr(self, "model_", None)
        self.model = self.keras_model
        return out

    def __sklearn_tags__(self) -> Dict[str, Any]:
        tags = super().__sklearn_tags__()
        tags.update({
            "_skip_test": True,
            "estimator_type": "regressor",
            "requires_fit": True,
            "requires_positive_X": False,
            "X_types": ["2darray"],
            "multioutput": False,
            "allow_nan": False,
            "stateless": False,
            "requires_y": True,
            "poor_score": True,
        })
        return tags

    def _more_tags(self) -> Dict[str, Any]:
        return self.__sklearn_tags__()
