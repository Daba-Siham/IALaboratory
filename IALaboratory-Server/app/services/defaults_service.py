# app/services/defaults_service.py
from __future__ import annotations
import json
from typing import Any, Dict, Optional

from app.extensions import db
from app.models.model_defs import DefaultHyperparamSet, DefaultHyperparameter


def _parse_default_text(text: str) -> Any:
    """
    Les valeurs en BDD sont stockées en JSON (via seed). Par sécurité :
    - on tente json.loads
    - en cas d'échec, on renvoie la chaîne brute
    """
    if text is None:
        return None
    s = str(text).strip()
    try:
        return json.loads(s)
    except Exception:
        return s


def load_db_defaults(
    *,
    model_id: int,
    task_type: str,
    classification_type: Optional[str],
    opt_method: str,
) -> Dict[str, Any]:
    """
    Charge le 'set' de defaults correspondant à (model_id, task_type, classification_type, optimization_method)
    et le transforme en dict {name: value}, où value est déjà parsé (listes/scalaires).
    S'il n'y a pas de set exact, renvoie {}.
    """
    st = (opt_method or "none").lower()
    q = db.session.query(DefaultHyperparamSet).filter_by(
        model_id=model_id,
        task_type=task_type,
        classification_type=classification_type,
        optimization_method=st,
    )
    dset = q.first()
    if not dset:
        return {}

    rows = db.session.query(DefaultHyperparameter).filter_by(set_id=dset.set_id).all()
    out: Dict[str, Any] = {}
    for r in rows:
        out[r.name] = _parse_default_text(r.default_value)
    return out


def get_defaults_from_db(model_id: int,
                         task_type: str,
                         classification_type: Optional[str],
                         opt_method: str) -> Dict[str, Any]:
    """
    Retourne un dict {nom: valeur} depuis les tables defaults_*.
    """
    st = (opt_method or "none").lower()
    if st == "random":
        st = "grid"
        
    q = db.session.query(DefaultHyperparamSet).filter_by(
        model_id=model_id,
        task_type=task_type,
        optimization_method=st
    )
    if classification_type:
        q = q.filter_by(classification_type=classification_type)

    dhs = q.first()
    if not dhs:
        return {}

    values = db.session.query(DefaultHyperparameter).filter_by(set_id=dhs.set_id).all()

    out = {}
    for v in values:
        try:
            # Essayer de parser JSON (listes, dicts)
            import json
            parsed = json.loads(v.default_value)
        except Exception:
            parsed = v.default_value
        out[v.name] = parsed
    return out
