from __future__ import annotations

# Helpers purs utilisés par alembic/env.py et testables sans connexion PostgreSQL.

_PSYCOPG_PREFIX = "postgresql+psycopg://"


def normalize_migration_url(raw_url: str | None) -> str:
    """Normalise les DSN PostgreSQL vers le pilote synchrone installé (psycopg 3).

    Les DSN Render/Supabase sont souvent fournis sous la forme postgresql://.
    Sans normalisation, SQLAlchemy peut tenter d'importer psycopg2, absent du
    projet. Les identifiants URL-encodés sont conservés tels quels.
    """
    url = (raw_url or "").strip()
    if not url:
        return ""
    for prefix in ("postgres://", "postgresql://", "postgresql+asyncpg://"):
        if url.startswith(prefix):
            return _PSYCOPG_PREFIX + url[len(prefix) :]
    return url
