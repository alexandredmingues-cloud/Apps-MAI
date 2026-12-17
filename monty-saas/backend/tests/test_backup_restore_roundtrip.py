"""Preuve de sauvegarde/restauration PostgreSQL (pg_dump -> pg_restore).

Le test ne touche jamais la base source : il crée une base jetable `*_test`, y restaure
un dump custom, compare les comptes de lignes, puis la supprime. Il est ignoré si les
outils PostgreSQL sont absents ou si la cible n'est pas une base de test.
"""

from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.parse
import uuid

import psycopg

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

DEFAULT_SYNC_DSN = "postgresql+psycopg://monty:monty@127.0.0.1:5432/monty_test"
TABLES = ("agencies", "properties", "crm_contacts", "alembic_version")


def _sync_dsn() -> str:
    return (
        os.environ.get("MONTY_TEST_DATABASE_URL_SYNC")
        or os.environ.get("TEST_DATABASE_URL_SYNC")
        or DEFAULT_SYNC_DSN
    ).strip()


def _libpq_dsn() -> str:
    return _sync_dsn().replace("postgresql+psycopg://", "postgresql://").replace(
        "postgresql+asyncpg://", "postgresql://"
    )


def _parts() -> urllib.parse.SplitResult:
    return urllib.parse.urlsplit(_libpq_dsn())


def _database_name() -> str:
    return _parts().path.lstrip("/").split("?", 1)[0]


def _is_safe_test_target() -> bool:
    name = _database_name()
    return name.endswith("_test") or "_ci" in name


def _tools_available() -> bool:
    return all(shutil.which(tool) for tool in ("pg_dump", "pg_restore", "createdb", "dropdb"))


def _postgres_available() -> bool:
    if not (_is_safe_test_target() and _tools_available()):
        return False
    try:
        with psycopg.connect(_libpq_dsn(), connect_timeout=2):
            return True
    except Exception:
        return False


PG_AVAILABLE = _postgres_available()
SKIP_REASON = (
    "pg_dump/pg_restore absents ou PostgreSQL de test injoignable "
    "(définir MONTY_TEST_DATABASE_URL_SYNC vers une base finissant par _test)"
)


@unittest.skipUnless(PG_AVAILABLE, SKIP_REASON)
class BackupRestoreRoundTripTests(unittest.TestCase):
    def test_dump_and_restore_preserve_rows(self) -> None:
        parts = _parts()
        host = parts.hostname or "127.0.0.1"
        port = str(parts.port or 5432)
        user = urllib.parse.unquote(parts.username or "postgres")
        password = urllib.parse.unquote(parts.password or "")
        source_dsn = _libpq_dsn()
        scratch_db = f"monty_restore_{uuid.uuid4().hex[:8]}_test"
        auth = ""
        if parts.username:
            auth = urllib.parse.quote(parts.username, safe="")
            if parts.password:
                auth += ":" + urllib.parse.quote(parts.password, safe="")
            auth += "@"
        scratch_dsn = f"postgresql://{auth}{host}:{port}/{scratch_db}"

        env = os.environ.copy()
        if password:
            env["PGPASSWORD"] = password
        connection_args = ["-h", host, "-p", port, "-U", user]

        with tempfile.TemporaryDirectory() as tmp:
            dump_file = pathlib.Path(tmp) / "monty_test.dump"
            dump = subprocess.run(
                [
                    "pg_dump",
                    source_dsn,
                    "--format=custom",
                    "--compress=1",
                    "--no-owner",
                    "--no-acl",
                    f"--file={dump_file}",
                ],
                capture_output=True,
                text=True,
                env=env,
                timeout=180,
            )
            self.assertEqual(dump.returncode, 0, dump.stderr)
            self.assertGreater(dump_file.stat().st_size, 0)

            create = subprocess.run(
                ["createdb", *connection_args, scratch_db],
                capture_output=True,
                text=True,
                env=env,
                timeout=60,
            )
            self.assertEqual(create.returncode, 0, create.stderr)
            try:
                restore = subprocess.run(
                    [
                        "pg_restore",
                        "--no-owner",
                        "--no-acl",
                        "--dbname",
                        scratch_dsn,
                        str(dump_file),
                    ],
                    capture_output=True,
                    text=True,
                    env=env,
                    timeout=300,
                )
                # Un client pg_dump plus récent que le serveur émet des SET de GUC inconnus
                # (ex. PG17 -> PG16 : transaction_timeout). On tolère uniquement cette
                # incompatibilité de version, jamais une erreur de restauration réelle.
                if restore.returncode != 0:
                    unexpected = [
                        line
                        for line in restore.stderr.splitlines()
                        if line.startswith("pg_restore: error:")
                        and 'unrecognized configuration parameter "transaction_timeout"' not in line
                    ]
                    self.assertEqual(unexpected, [], restore.stderr)

                with psycopg.connect(source_dsn) as source, psycopg.connect(scratch_dsn) as restored:
                    for table in TABLES:
                        expected = source.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                        actual = restored.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                        self.assertEqual(actual, expected, f"{table}: {actual} != {expected}")
                    revision = restored.execute("SELECT version_num FROM alembic_version").fetchone()
                    self.assertIsNotNone(revision)
            finally:
                subprocess.run(
                    ["dropdb", "--force", *connection_args, scratch_db],
                    capture_output=True,
                    text=True,
                    env=env,
                    timeout=60,
                )


if __name__ == "__main__":
    unittest.main()
