from __future__ import annotations

import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool, text

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

database_url = os.environ.get("DATABASE_URL_SYNC") or os.environ.get("DATABASE_URL", "")
if database_url.startswith("postgresql+asyncpg://"):
    database_url = database_url.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1)
elif database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
elif database_url.startswith("postgresql://"):
    # SQLAlchemy selects psycopg2 for a bare `postgresql://` URL, but this project
    # ships psycopg 3. Accept the standard DSN used by Render/Supabase.
    database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)

if database_url:
    config.set_main_option("sqlalchemy.url", database_url)


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=None, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


# Les migrations modifient des objets cluster-wide (`ALTER ROLE` de 0021, rôles 0020) : deux
# exécutions concurrentes se marchent dessus. Un verrou consultatif sérialise les migrations.
_MIGRATION_LOCK_KEY = 918273645


def _ensure_alembic_version_column_width(connection) -> None:
    """Alembic creates `alembic_version.version_num` as VARCHAR(32) by default.

    Several revision identifiers in this project are longer than 32 characters
    (e.g. `0008_portfolio_pipeline_and_public_leads`), so a fresh
    `alembic upgrade head` fails with `StringDataRightTruncation` and the schema
    silently stays stuck on the previous revision. Widen the column up front for
    both fresh and already-initialised databases.
    """
    existing_table = connection.execute(text("SELECT to_regclass('public.alembic_version')")).scalar()
    if existing_table is None:
        connection.execute(
            text(
                "CREATE TABLE IF NOT EXISTS alembic_version ("
                "version_num VARCHAR(255) NOT NULL, "
                "CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num))"
            )
        )
        connection.commit()
        return

    current_width = connection.execute(
        text(
            "SELECT character_maximum_length FROM information_schema.columns "
            "WHERE table_schema = 'public' AND table_name = 'alembic_version' "
            "AND column_name = 'version_num'"
        )
    ).scalar()
    if current_width is not None and current_width < 255:
        connection.execute(text("ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR(255)"))
    # Termine la transaction de lecture/DDL : Alembic doit démarrer sur une connexion propre,
    # sinon ses migrations s'exécutent dans une transaction externe et sont annulées.
    connection.commit()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as lock_connection:
        lock_connection.execute(text("SELECT pg_advisory_lock(:key)"), {"key": _MIGRATION_LOCK_KEY})
        lock_connection.commit()
        try:
            with connectable.connect() as connection:
                _ensure_alembic_version_column_width(connection)
                context.configure(connection=connection, target_metadata=None)
                with context.begin_transaction():
                    context.run_migrations()
        finally:
            lock_connection.execute(
                text("SELECT pg_advisory_unlock(:key)"), {"key": _MIGRATION_LOCK_KEY}
            )
            lock_connection.commit()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
