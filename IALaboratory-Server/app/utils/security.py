# app/utils/security.py
from __future__ import annotations

import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import List, Tuple

from werkzeug.security import check_password_hash, generate_password_hash


# -------------------------
# Password hashing
# -------------------------
def hash_password(pwd: str) -> str:
    # même méthode que le seed (scrypt ou pbkdf2:sha256, mais choisis UNE seule)
    return generate_password_hash(pwd, method="scrypt")  # ou "pbkdf2:sha256"

def verify_password(hashed: str, plain: str) -> bool:
    return check_password_hash(hashed, plain)


# -------------------------
# Password policy (basique)
# -------------------------
def validate_password(password: str) -> Tuple[bool, List[str]]:
    """
    Politique simple : >= 8 chars, 1 minuscule, 1 majuscule, 1 chiffre, 1 spécial.
    """
    errors: List[str] = []
    if len(password) < 8:
        errors.append("Au moins 8 caractères.")
    if not re.search(r"[a-z]", password):
        errors.append("Inclure une lettre minuscule.")
    if not re.search(r"[A-Z]", password):
        errors.append("Inclure une lettre majuscule.")
    if not re.search(r"\d", password):
        errors.append("Inclure un chiffre.")
    if not re.search(r"[^\w\s]", password):
        errors.append("Inclure un caractère spécial.")
    return (len(errors) == 0, errors)


# -------------------------
# Tokens utilitaires
# -------------------------
def generate_token_urlsafe(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def generate_temporary_token(expire_minutes: int = 30) -> str:
    """
    Construit un token autoportant très simple "token|timestamp".
    (Si tu utilises Flask-JWT-Extended, préfère les JWT pour les accès.)
    """
    token = generate_token_urlsafe(24)
    stamp = int((datetime.now(timezone.utc) + timedelta(minutes=expire_minutes)).timestamp())
    return f"{token}|{stamp}"


def is_temporary_token_valid(token: str) -> bool:
    try:
        _, stamp = token.split("|", 1)
        return int(stamp) >= int(datetime.now(timezone.utc).timestamp())
    except Exception:
        return False
