# app/dl/pipelines/classification/__init__.py
"""
Pipelines de classification (SLP/MLP/CNN).

On n'importe pas les classes directement pour éviter de charger Keras
au démarrage. On expose les modules pour des imports explicites :

    from app.dl.pipelines.classification import SLPmodelC
    from app.dl.pipelines.classification import MLPmodelC
    from app.dl.pipelines.classification import CNNmodelC
"""

# Import "léger" des modules (pas des classes) – évite les effets de bord coûteux.
from . import baseClassificationModel  # noqa: F401
from . import SLPmodelC               # noqa: F401
from . import MLPmodelC               # noqa: F401
from . import CNNmodelC               # noqa: F401

__all__ = [
    "baseClassificationModel",
    "SLPmodelC",
    "MLPmodelC",
    "CNNmodelC",
]
