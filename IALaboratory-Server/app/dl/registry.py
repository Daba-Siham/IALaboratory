# app/dl/registry.py
from __future__ import annotations

from importlib import import_module
from typing import Callable, Dict, Iterable, Optional, Tuple, Type

# Registre paresseux: (task, name) -> "module.path:ClassName"
# task ∈ {"classification","regression"}
_REGISTRY: Dict[Tuple[str, str], str] = {
    # Classification
    ("classification", "slp"): "app.dl.pipelines.classification.SLPmodelC:SLPClassificationPipeline",
    ("classification", "mlp"): "app.dl.pipelines.classification.MLPmodelC:MLPClassificationPipeline",
    ("classification", "cnn"): "app.dl.pipelines.classification.CNNmodelC:CNNClassificationPipeline",
    # Régression
    ("regression", "slp"): "app.dl.pipelines.regression.SLPmodelR:SLPRegressionPipeline",
    ("regression", "mlp"): "app.dl.pipelines.regression.MLPmodelR:MLPRegressionPipeline",
    ("regression", "cnn"): "app.dl.pipelines.regression.CNNmodelR:CNNRegressionPipeline",
}


def _import_string(path: str):
    """Importe 'pkg.mod:ClassName' et retourne la classe."""
    if ":" not in path:
        raise ValueError(f"Chemin invalide (attendu 'module:Class'): {path}")
    mod_path, cls_name = path.split(":", 1)
    mod = import_module(mod_path)
    try:
        return getattr(mod, cls_name)
    except AttributeError:
        raise ImportError(f"Classe '{cls_name}' introuvable dans {mod_path}")


def get_pipeline_class(name: str, task_type: str):
    """
    Retourne la classe du pipeline pour (name, task_type).
    Exemples:
      get_pipeline_class("mlp", "classification")
      get_pipeline_class("cnn", "regression")
    """
    key = (task_type.lower().strip(), name.lower().strip())
    path = _REGISTRY.get(key)
    if not path:
        raise KeyError(f"Pipeline inconnu pour {key}. Dispo: {list(_REGISTRY.keys())}")
    return _import_string(path)


def instantiate_pipeline(name: str, task_type: str, *args, **kwargs):
    """
    Construit une instance de pipeline.
    Ex: instantiate_pipeline("mlp", "regression", df=df, optimization_method="grid")
    """
    cls = get_pipeline_class(name, task_type)
    return cls(*args, **kwargs)


def list_pipelines(task_type: Optional[str] = None) -> Dict[str, Iterable[str]]:
    """
    Liste les pipelines disponibles. Si task_type est fourni, restreint l'affichage.
    Retour:
    {
      "classification": ["slp","mlp","cnn"],
      "regression": ["slp","mlp","cnn"]
    }
    """
    out: Dict[str, set] = {}
    for (task, name) in _REGISTRY.keys():
        if task_type and task != task_type.lower():
            continue
        out.setdefault(task, set()).add(name)
    return {k: sorted(v) for k, v in out.items()}


def register_pipeline(task_type: str, name: str, import_path: str) -> None:
    """
    Permet d'enregistrer dynamiquement un pipeline custom,
    ex: register_pipeline("classification","xgb","my.pkg.module:XGBClassifierPipeline")
    """
    key = (task_type.lower().strip(), name.lower().strip())
    _REGISTRY[key] = import_path
