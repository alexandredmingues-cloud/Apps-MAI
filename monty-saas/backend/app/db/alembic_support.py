from __future__ import annotations

# Helpers purs (sans dépendance Alembic) utilisés par `alembic/env.py`.
# Ils sont testables isolément : `tests/test_alembic_support.py`.

_PSYCOPG_PREFIX = "postgresql+psycopg://"


def normalize_migration_url(raw_url: str | None) -> str:
    """Retourne un DSN SQLAlchemy synchrone utilisable par Alembic.

    `requirements.txt` n'installe que le pilote psycopg 3 : un DSN `postgresql://` laissé
    tel quel fait résoudre SQLAlchemy vers `psycopg2` (absent) et bloque `alembic upgrade`.
    """
    url = (raw_url or "").strip()
    if not url:
        return ""
    for prefix in ("postgres://", "postgresql://", "postgresql+asyncpg://"):
        if url.startswith(prefix):
            return _PSYCOPG_PREFIX + url[len(prefix) :]
    return url


def ensure_version_table_statements() -> tuple[str, ...]:
    """DDL idempotent garantissant que `alembic_version.version_num` accepte les identifiants longs.

    Alembic crée la table en `VARCHAR(32)` ; plusieurs révisions de ce dépôt dépassent cette
    taille (`0008_portfolio_pipeline_and_public_leads` = 40 caractères), ce qui fait échouer
    l'upgrade sur une base vierge. On élargit la colonne au lieu de renommer des révisions
    déjà publiées.
    """
    return (
        "CREATE TABLE IF NOT EXISTS alembic_version ("
        "version_num VARCHAR(255) NOT NULL, "
        "CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num))",
        "ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR(255)",
    )
