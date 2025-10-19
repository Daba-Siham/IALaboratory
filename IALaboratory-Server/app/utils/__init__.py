# app/utils/__init__.py
"""
Paquet utilitaires de l'application.

⚠️ Évite d'importer ici l'app Flask, `db`, ou tout ce qui pourrait créer
des imports circulaires. Limite-toi à de petits helpers *purs* et à des
ré-exports facultatifs.
"""

from __future__ import annotations

import logging

# Un logger de package (facultatif)
logger = logging.getLogger(__name__)

# Ré-exports *facultatifs* (protégés) pour convenance.
# Si un module n'existe pas encore, on n'échoue pas à l'import du package.
try:  # file_storage helpers
    from .file_storage import LocalStorage, S3Storage, get_storage  # type: ignore
except Exception:  # pragma: no cover
    LocalStorage = S3Storage = get_storage = None  # type: ignore

try:  # security helpers
    from .security import hash_password, verify_password, password_policy  # type: ignore
except Exception:  # pragma: no cover
    hash_password = verify_password = password_policy = None  # type: ignore

try:  # mail helpers
    from .mailer import send_mail, render_template_and_send  # type: ignore
except Exception:  # pragma: no cover
    send_mail = render_template_and_send = None  # type: ignore

__all__ = [
    "logger",
    "LocalStorage", "S3Storage", "get_storage",
    "hash_password", "verify_password", "password_policy",
    "send_mail", "render_template_and_send",
]
