# app/models/sqltypes.py
from sqlalchemy.types import JSON as SAJSON, TypeDecorator
from sqlalchemy.dialects.postgresql import JSONB

class JSONBCompat(TypeDecorator):
    """PostgreSQL -> JSONB ; SQLite et autres -> JSON"""
    impl = SAJSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(JSONB())
        return dialect.type_descriptor(SAJSON())
