# app/utils/file_storage.py
from __future__ import annotations

import io
import os
import shutil
from pathlib import Path
from typing import Optional
from flask import current_app


def ensure_dir(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


# -----------------------------------------------------------------------------
# Abstraction simple Local/S3
# -----------------------------------------------------------------------------
class BaseStorage:
    def save_bytes(self, data: bytes, path: str) -> str:  # returns URI/Path
        raise NotImplementedError

    def save_file(self, src_path: str | Path, dst_path: str) -> str:
        with open(src_path, "rb") as f:
            return self.save_bytes(f.read(), dst_path)

    def open(self, path: str) -> io.BytesIO:
        raise NotImplementedError

    def delete(self, path: str) -> None:
        raise NotImplementedError

    def url_for(self, path: str) -> str:
        """Retourne une URL accessible (S3) ou un chemin (local)."""
        raise NotImplementedError


class LocalStorage(BaseStorage):
    def __init__(self, base_dir: str = "storage"):
        self.base_dir = ensure_dir(base_dir)  # un seul mkdir ici

    def _full(self, path: str) -> Path:
        p = self.base_dir / path
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def save(self, src_path: str | Path, rel_path: str) -> str:
        dst = self._full(rel_path)
        # move/copy plus robuste que Path.replace pour cross-device
        shutil.move(str(src_path), dst)
        return str(dst)

    def save_bytes(self, data: bytes, path: str) -> str:
        p = self._full(path)
        with open(p, "wb") as f:
            f.write(data)
        return str(p)

    def open(self, path: str) -> io.BytesIO:
        p = self._full(path)
        return io.BytesIO(open(p, "rb").read())

    def delete(self, path: str) -> None:
        p = self._full(path)
        try:
            p.unlink(missing_ok=True)
        except Exception:
            pass

    def url_for(self, path: str) -> str:
        # en local on renvoie juste le chemin absolu
        return str(self._full(path))


class S3Storage(BaseStorage):
    def __init__(self, bucket: str, base_prefix: str = "", public: bool = True):
        import boto3  # type: ignore
        self.s3 = boto3.client("s3")
        self.bucket = bucket
        self.base_prefix = base_prefix.strip("/")
        self.public = public

    def _key(self, path: str) -> str:
        path = path.lstrip("/")
        if self.base_prefix:
            return f"{self.base_prefix}/{path}"
        return path

    def save_bytes(self, data: bytes, path: str) -> str:
        key = self._key(path)
        extra = {"ACL": "public-read"} if self.public else {}
        self.s3.put_object(Bucket=self.bucket, Key=key, Body=data, **extra)
        return f"s3://{self.bucket}/{key}"

    def open(self, path: str) -> io.BytesIO:
        key = self._key(path)
        obj = self.s3.get_object(Bucket=self.bucket, Key=key)
        return io.BytesIO(obj["Body"].read())

    def delete(self, path: str) -> None:
        key = self._key(path)
        try:
            self.s3.delete_object(Bucket=self.bucket, Key=key)
        except Exception:
            pass

    def url_for(self, path: str) -> str:
        key = self._key(path)
        if self.public:
            region = os.getenv("AWS_REGION", "us-east-1")
            return f"https://{self.bucket}.s3.{region}.amazonaws.com/{key}"
        return self.s3.generate_presigned_url(
            ClientMethod="get_object",
            Params={"Bucket": self.bucket, "Key": key},
            ExpiresIn=3600,
        )


# -----------------------------------------------------------------------------
# Factory
# -----------------------------------------------------------------------------
def get_storage() -> BaseStorage:
    """Sélectionne le driver selon app.config['STORAGE_DRIVER'] ('s3' ou 'local')."""
    driver = current_app.config.get("STORAGE_DRIVER", "local").lower()
    if driver == "s3":
        bucket = current_app.config["S3_BUCKET"]
        base_prefix = current_app.config.get("S3_BASE_PREFIX", "")
        public = bool(current_app.config.get("S3_PUBLIC", True))
        return S3Storage(bucket=bucket, base_prefix=base_prefix, public=public)
    base_dir = current_app.config.get("UPLOAD_FOLDER", "storage")
    return LocalStorage(base_dir=base_dir)


def safe_join(base: str | Path, *paths: str | Path) -> Path:
    """
    Construit un chemin fils sous 'base' en bloquant toute évasion (.., chemins absolus).
    Crée aussi le dossier parent si nécessaire.
    """
    base = Path(base).resolve()
    final = base.joinpath(*[Path(p) for p in paths]).resolve()
    if not str(final).startswith(str(base)):
        raise ValueError("Unsafe path outside base directory")
    final.parent.mkdir(parents=True, exist_ok=True)
    return final

# Compat pour certaines routes qui importent safe_join depuis ici
try:
    from werkzeug.utils import safe_join as _werkzeug_safe_join
    def safe_join(directory, *paths):
        return _werkzeug_safe_join(str(directory), *paths)
except Exception:  # fallback très simple
    def safe_join(directory, *paths):
        from pathlib import Path
        return str(Path(directory).joinpath(*paths))
