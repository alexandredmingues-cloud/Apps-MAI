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

if database_url:
    config.set_main_option("sqlalchemy.url", database_url)

# `alembic_version.version_num` est créé par défaut en VARCHAR(32) : les révisions
# `0008_portfolio_pipeline_and_public_leads` (39 car.) et suivantes ne tiennent pas,
# ce qui bloquait tout `upgrade head` sur une base neuve. Élargissement idempotent
# avant exécution, pour couvrir base neuve / déjà migrée / bloquée / mode offline.
VERSION_TABLE_SQL = (
    "CREATE TABLE IF NOT EXISTS alembic_version ("
    "version_num VARCHAR(255) NOT NULL, "
    "CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num));"
)
WIDEN_VERSION_TABLE_SQL = (
    "ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR(255);"
)


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=None, literal_binds=True)
    context.execute(VERSION_TABLE_SQL)
    context.execute(WIDEN_VERSION_TABLE_SQL)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        connection.execute(text(VERSION_TABLE_SQL))
        connection.execute(text(WIDEN_VERSION_TABLE_SQL))
        connection.commit()
        context.configure(connection=connection, target_metadata=None)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
