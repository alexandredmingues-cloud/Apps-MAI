from __future__ import annotations

import pathlib
import sys
import unittest

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.alembic_support import (  # noqa: E402
    ensure_version_table_statements,
    normalize_migration_url,
)


class NormalizeMigrationUrlTests(unittest.TestCase):
    def test_plain_postgresql_dsn_uses_installed_psycopg3_driver(self) -> None:
        # requirements.txt ne contient pas psycopg2 : un DSN brut faisait échouer `alembic upgrade`.
        self.assertEqual(
            normalize_migration_url("postgresql://monty:secret@db:5432/monty_saas"),
            "postgresql+psycopg://monty:secret@db:5432/monty_saas",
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

    def test_encoded_password_is_preserved(self) -> None:
        self.assertEqual(
            normalize_migration_url("postgresql://monty:p%40ss@db:5432/monty_saas"),
            "postgresql+psycopg://monty:p%40ss@db:5432/monty_saas",
        )

    def test_empty_dsn_returns_empty(self) -> None:
        self.assertEqual(normalize_migration_url(""), "")
        self.assertEqual(normalize_migration_url(None), "")


class EnsureVersionTableTests(unittest.TestCase):
    def test_version_column_is_widened_before_migrations(self) -> None:
        statements = ensure_version_table_statements()
        joined = " ".join(statements)
        self.assertIn("CREATE TABLE IF NOT EXISTS alembic_version", joined)
        self.assertIn("VARCHAR(255)", joined)
        self.assertIn("ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR(255)", joined)

    def test_every_revision_id_fits_the_widened_column(self) -> None:
        versions = pathlib.Path(BACKEND_DIR, "alembic", "versions")
        revision_ids = []
        for path in versions.glob("*.py"):
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.startswith("revision = "):
                    revision_ids.append(line.split('"')[1])
                    break
        self.assertGreaterEqual(len(revision_ids), 12)
        too_long = [r for r in revision_ids if len(r) > 255]
        self.assertEqual(too_long, [])


if __name__ == "__main__":
    unittest.main()
