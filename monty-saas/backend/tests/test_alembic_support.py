from __future__ import annotations

import pathlib
import sys
import unittest

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.alembic_support import normalize_migration_url  # noqa: E402


class NormalizeMigrationUrlTests(unittest.TestCase):
    def test_plain_postgresql_dsn_uses_installed_psycopg3_driver(self) -> None:
        self.assertEqual(
            normalize_migration_url("postgresql://monty:p%40ss@db:5432/monty_saas"),
            "postgresql+psycopg://monty:p%40ss@db:5432/monty_saas",
        )

    def test_legacy_postgres_scheme_is_rewritten(self) -> None:
        self.assertEqual(
            normalize_migration_url("postgres://monty:secret@db:5432/monty_saas"),
            "postgresql+psycopg://monty:secret@db:5432/monty_saas",
        )

    def test_asyncpg_dsn_is_rewritten_for_sync_alembic(self) -> None:
        self.assertEqual(
            normalize_migration_url("postgresql+asyncpg://monty:secret@db:5432/monty_saas"),
            "postgresql+psycopg://monty:secret@db:5432/monty_saas",
        )

    def test_already_sync_dsn_is_unchanged(self) -> None:
        dsn = "postgresql+psycopg://monty:secret@db:5432/monty_saas"
        self.assertEqual(normalize_migration_url(dsn), dsn)

    def test_empty_dsn_returns_empty(self) -> None:
        self.assertEqual(normalize_migration_url(""), "")
        self.assertEqual(normalize_migration_url(None), "")


if __name__ == "__main__":
    unittest.main()
