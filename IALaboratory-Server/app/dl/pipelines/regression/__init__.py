# app/dl/pipelines/regression/__init__.py
"""
Pipelines de régression (SLP/MLP/CNN).

On expose les modules pour des imports explicites :

    from app.dl.pipelines.regression import SLPmodelR
    from app.dl.pipelines.regression import MLPmodelR
    from app.dl.pipelines.regression import CNNmodelR
"""

from . import baseRegressionModel  # noqa: F401
from . import SLPmodelR               # noqa: F401
from . import MLPmodelR               # noqa: F401
from . import CNNmodelR               # noqa: F401

__all__ = [
    "baseRegressionModel",
    "SLPmodelR",
    "MLPmodelR",
    "CNNmodelR",
]
