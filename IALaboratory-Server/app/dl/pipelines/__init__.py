# app/dl/pipelines/__init__.py
"""
Sous-package des pipelines DL.

Astuce : on évite d'importer directement les sous-modules lourds ici
pour ne pas charger Keras/TensorFlow au démarrage. On les importe au besoin.
"""

# Expose les namespaces pour des imports explicites :
#   from app.dl.pipelines.classification import SLPmodelC
#   from app.dl.pipelines.dl_utils import random_search_manual, grid_search_manual
__all__ = ["classification", "dl_utils"]
