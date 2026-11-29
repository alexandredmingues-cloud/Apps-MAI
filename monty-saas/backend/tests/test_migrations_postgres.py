"""Vérifie que la chaîne de migrations s'applique sur une base PostgreSQL vierge.

Régression corrigée : `alembic_version.version_num` était créé en VARCHAR(32)
alors que la révision 0008 fait 39 caractères, ce qui cassait tout `upgrade head`
sur une base neuve (staging, CI, reprise après sinistre).

Exécution : `MONTY_TEST_DATABASE_URL=postgresql://postgres:test@127.0.0.1:55432/monty_ci \
python -m pytest tests/test_migrations_postgres.py`
"""
from __future__ import annotations

import os
import pathlib
import sys
import unittest

import sqlalchemy as sa

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

TEST_DATABASE_URL = os.environ.get("MONTY_TEST_DATABASE_URL", "").strip()

requires_postgres = unittest.skipUnless(
    TEST_DATABASE_URL,
    "MONTY_TEST_DATABASE_URL non défini : test d'intégration PostgreSQL ignoré.",
)


@requires_postgres
class MigrationChainTests(unittest.TestCase):
    def setUp(self) -> None:
        from alembic import command
        from alembic.config import Config
        from alembic.script import ScriptDirectory

        os.environ["DATABASE_URL"] = TEST_DATABASE_URL
        os.environ.pop("DATABASE_URL_SYNC", None)
        self._command = command
        self._config = Config(str(BACKEND_DIR / "alembic.ini"))
        self._config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
        self._head = ScriptDirectory.from_config(self._config).get_current_head()
        self._engine = sa.create_engine(TEST_DATABASE_URL, poolclass=sa.pool.NullPool)

    def tearDown(self) -> None:
        self._engine.dispose()

    def _current_revision(self) -> str | None:
        with self._engine.connect() as conn:
            if not sa.inspect(conn).has_table("alembic_version"):
                return None
            return conn.execute(sa.text("SELECT version_num FROM alembic_version")).scalar()

    def _assert_version_column_is_wide_enough(self) -> None:
        with self._engine.connect() as conn:
            length = conn.execute(
                sa.text(
                    """
                    SELECT character_maximum_length
                    FROM information_schema.columns
                    WHERE table_name = 'alembic_version' AND column_name = 'version_num'
                    """
                )
            ).scalar()
        self.assertIsNotNone(length)
        self.assertGreaterEqual(int(length), max(len(self._head), 40))

    def test_upgrade_head_on_database_then_idempotent(self) -> None:
        self._command.upgrade(self._config, "head")
        self.assertEqual(self._current_revision(), self._head)
        self._assert_version_column_is_wide_enough()

        # Un second passage doit être un no-op sans erreur (déploiements rejoués).
        self._command.upgrade(self._config, "head")
        self.assertEqual(self._current_revision(), self._head)
