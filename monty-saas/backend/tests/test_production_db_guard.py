from __future__ import annotations

import asyncio
from dataclasses import replace
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi import HTTPException  # noqa: E402

from app.api.v1.deps import get_db_session_factory, use_postgres_tenant_store  # noqa: E402
from app.core.config import load_settings  # noqa: E402
from app.core.storage import ObjectStorageAdapter  # noqa: E402
from app.db.session import normalize_async_pg_url, verify_database_connectivity  # noqa: E402

_PROD_ENV = {
    "ENVIRONMENT": "production",
    "JWT_SECRET": "y" * 40,
    "ENABLE_DEV_AUTH": "false",
    "STORAGE_LOCAL_ROOT": "/mnt/monty-uploads",
    "STORAGE_LOCAL_ROOT_PERSISTENT": "true",
    "STORAGE_ALLOW_LOCAL_FALLBACK": "false",
}


class ProductionConfigGuardTests(unittest.TestCase):
    def test_production_requires_database_url(self) -> None:
        with patch.dict(os.environ, {**_PROD_ENV, "DATABASE_URL": ""}, clear=False):
            settings = load_settings()
            self.assertTrue(settings.is_production)
            errors = settings.production_config_errors()
            self.assertTrue(any("DATABASE_URL" in e for e in errors))
            with self.assertRaises(RuntimeError) as ctx:
                settings.assert_production_ready()
            self.assertIn("DATABASE_URL", str(ctx.exception))

    def test_production_rejects_non_postgres_database_url(self) -> None:
        with patch.dict(os.environ, {**_PROD_ENV, "DATABASE_URL": "sqlite+aiosqlite:///tmp/monty.db"}, clear=False):
            settings = load_settings()
            self.assertFalse(settings.database_is_postgres)
            with self.assertRaises(RuntimeError) as ctx:
                settings.assert_production_ready()
            self.assertIn("PostgreSQL", str(ctx.exception))

    def test_production_requires_strong_jwt_secret(self) -> None:
        with patch.dict(
            os.environ,
            {
                "ENVIRONMENT": "production",
                "DATABASE_URL": "postgresql+asyncpg://u:p@localhost:5432/monty",
                "JWT_SECRET": "too-short",
                "STORAGE_LOCAL_ROOT": "/mnt/monty-uploads",
                "STORAGE_LOCAL_ROOT_PERSISTENT": "true",
            },
            clear=False,
        ):
            settings = load_settings()
            with self.assertRaises(RuntimeError) as ctx:
                settings.assert_production_ready()
            self.assertIn("JWT_SECRET", str(ctx.exception))

    def test_production_accepts_valid_postgres_and_supabase_urls(self) -> None:
        urls = [
            "postgresql+asyncpg://u:p@localhost:5432/monty",
            "postgres://u:p@db.ref.supabase.co:5432/postgres?sslmode=require",
            "postgresql://postgres.ref:p@aws-0-eu-west-3.pooler.supabase.com:6543/postgres?sslmode=require",
        ]
        for url in urls:
            with self.subTest(url=url):
                with patch.dict(os.environ, {**_PROD_ENV, "DATABASE_URL": url}, clear=False):
                    settings = load_settings()
                    self.assertEqual(settings.production_config_errors(), [])
                    settings.assert_production_ready()

    def test_production_requires_persistent_storage(self) -> None:
        with patch.dict(
            os.environ,
            {
                **_PROD_ENV,
                "DATABASE_URL": "postgresql+asyncpg://u:p@localhost:5432/monty",
                "STORAGE_LOCAL_ROOT": "",
                "STORAGE_LOCAL_ROOT_PERSISTENT": "false",
            },
            clear=False,
        ):
            settings = load_settings()
            errors = settings.production_config_errors()
            self.assertTrue(any("Stockage persistant obligatoire" in e for e in errors))

    def test_production_local_root_requires_explicit_persistence_confirmation(self) -> None:
        with patch.dict(
            os.environ,
            {
                **_PROD_ENV,
                "DATABASE_URL": "postgresql+asyncpg://u:p@localhost:5432/monty",
                "STORAGE_LOCAL_ROOT": "/mnt/monty-uploads",
                "STORAGE_LOCAL_ROOT_PERSISTENT": "false",
            },
            clear=False,
        ):
            settings = load_settings()
            self.assertFalse(settings.storage_persistent)
            self.assertTrue(any("Stockage persistant obligatoire" in e for e in settings.production_config_errors()))

    def test_production_accepts_confirmed_local_volume(self) -> None:
        with patch.dict(os.environ, {**_PROD_ENV, "DATABASE_URL": "postgresql+asyncpg://u:p@localhost:5432/monty"}, clear=False):
            settings = load_settings()
            self.assertTrue(settings.storage_persistent)
            self.assertEqual(settings.production_config_errors(), [])

    def test_production_accepts_cloud_storage_without_local_root(self) -> None:
        with patch.dict(
            os.environ,
            {
                **_PROD_ENV,
                "DATABASE_URL": "postgresql+asyncpg://u:p@localhost:5432/monty",
                "STORAGE_LOCAL_ROOT": "",
                "STORAGE_LOCAL_ROOT_PERSISTENT": "false",
                "SUPABASE_URL": "https://project.supabase.co",
                "SUPABASE_SERVICE_ROLE_KEY": "service-role-test-only",
            },
            clear=False,
        ):
            settings = load_settings()
            self.assertEqual(settings.storage_backend_configured, "supabase")
            self.assertTrue(settings.storage_persistent)
            self.assertEqual(settings.production_config_errors(), [])

    def test_production_rejects_local_fallback_switch(self) -> None:
        with patch.dict(
            os.environ,
            {
                **_PROD_ENV,
                "DATABASE_URL": "postgresql+asyncpg://u:p@localhost:5432/monty",
                "STORAGE_ALLOW_LOCAL_FALLBACK": "true",
            },
            clear=False,
        ):
            settings = load_settings()
            errors = settings.production_config_errors()
            self.assertTrue(any("STORAGE_ALLOW_LOCAL_FALLBACK" in e for e in errors))

    def test_production_refuses_memory_fallback_for_non_uuid_agency(self) -> None:
        with patch.dict(os.environ, {**_PROD_ENV, "DATABASE_URL": "postgresql+asyncpg://u:p@localhost:5432/monty"}, clear=False):
            with self.assertRaises(HTTPException) as ctx:
                use_postgres_tenant_store(object(), "agency-france-reseau")
            self.assertEqual(ctx.exception.status_code, 503)
            self.assertIn("repli mémoire", str(ctx.exception.detail))

    def test_production_uses_postgres_for_uuid_agency(self) -> None:
        with patch.dict(os.environ, {**_PROD_ENV, "DATABASE_URL": "postgresql+asyncpg://u:p@localhost:5432/monty"}, clear=False):
            self.assertTrue(
                use_postgres_tenant_store(object(), "22222222-2222-4222-8222-222222222222")
            )

    def test_development_can_fall_back_to_memory_without_database(self) -> None:
        with patch.dict(os.environ, {"ENVIRONMENT": "development", "DATABASE_URL": ""}, clear=False):
            self.assertFalse(use_postgres_tenant_store(None, "agency-france-reseau"))

    def test_development_allows_missing_database(self) -> None:
        with patch.dict(os.environ, {"ENVIRONMENT": "development", "DATABASE_URL": ""}, clear=False):
            settings = load_settings()
            self.assertEqual(settings.production_config_errors(), [])
            self.assertIsNone(get_db_session_factory(settings))

    def test_db_dependency_fails_closed_in_production_without_database(self) -> None:
        with patch.dict(os.environ, {**_PROD_ENV, "DATABASE_URL": ""}, clear=False):
            settings = load_settings()
            with self.assertRaises(HTTPException) as ctx:
                get_db_session_factory(settings)
            self.assertEqual(ctx.exception.status_code, 503)
            self.assertIn("repli mémoire", ctx.exception.detail)

    def test_create_app_fails_fast_without_database_in_production(self) -> None:
        env = {
            **os.environ,
            **_PROD_ENV,
            "DATABASE_URL": "",
            "PYTHONPATH": str(BACKEND_DIR),
        }
        result = subprocess.run(
            [sys.executable, "-c", "import app.main"],
            cwd=str(BACKEND_DIR),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Configuration de production invalide", result.stderr)

    def test_create_app_boots_in_development_without_database(self) -> None:
        env = {
            **os.environ,
            "ENVIRONMENT": "development",
            "DATABASE_URL": "",
            "PYTHONPATH": str(BACKEND_DIR),
        }
        result = subprocess.run(
            [sys.executable, "-c", "import app.main"],
            cwd=str(BACKEND_DIR),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)


class DatabaseUnavailabilityTests(unittest.IsolatedAsyncioTestCase):
    async def test_verify_database_connectivity_fails_when_unreachable(self) -> None:
        with patch.dict(
            os.environ,
            {
                **_PROD_ENV,
                "DATABASE_URL": "postgresql+asyncpg://u:p@127.0.0.1:1/monty",
            },
            clear=False,
        ):
            settings = load_settings()
        with self.assertRaises(RuntimeError) as ctx:
            await asyncio.wait_for(verify_database_connectivity(settings, timeout_seconds=2.0), timeout=10.0)
        self.assertIn("injoignable", str(ctx.exception))

    async def test_verify_database_connectivity_requires_url(self) -> None:
        with patch.dict(os.environ, {**_PROD_ENV, "DATABASE_URL": ""}, clear=False):
            settings = load_settings()
        with self.assertRaises(RuntimeError):
            await verify_database_connectivity(settings, timeout_seconds=1.0)


class SupabaseUrlNormalizationTests(unittest.TestCase):
    def test_sslmode_is_mapped_to_asyncpg_ssl(self) -> None:
        url = normalize_async_pg_url("postgres://u:p@db.ref.supabase.co:5432/postgres?sslmode=require")
        self.assertTrue(url.startswith("postgresql+asyncpg://"))
        self.assertIn("ssl=require", url)
        self.assertNotIn("sslmode=", url)

    def test_supabase_pooler_disables_prepared_statement_cache(self) -> None:
        url = normalize_async_pg_url(
            "postgresql://postgres.ref:p@aws-0-eu-west-3.pooler.supabase.com:6543/postgres?sslmode=require"
        )
        self.assertIn("prepared_statement_cache_size=0", url)
        self.assertIn("ssl=require", url)

    def test_empty_url_stays_empty(self) -> None:
        self.assertEqual(normalize_async_pg_url(""), "")
        self.assertEqual(normalize_async_pg_url("   "), "")


class StoragePersistenceTests(unittest.TestCase):
    def test_explicit_local_root_is_flagged_persistent(self) -> None:
        base = load_settings()
        self.assertFalse(replace(base, storage_local_root="", storage_local_root_persistent=True).storage_persistent)
        self.assertFalse(
            replace(base, storage_local_root="/mnt/persistent", storage_local_root_persistent=False).storage_persistent
        )
        self.assertTrue(
            replace(base, storage_local_root="/mnt/persistent", storage_local_root_persistent=True).storage_persistent
        )

    def test_bytes_written_survive_adapter_recreation(self) -> None:
        base = load_settings()
        with tempfile.TemporaryDirectory() as tmp:
            settings = replace(base, storage_local_root=tmp)
            adapter = ObjectStorageAdapter(settings)
            info = adapter.put_bytes(object_key="docs/acte.txt", raw_bytes=b"preuve-persistance", content_type="text/plain")
            self.assertEqual(info.backend, "local")
            self.assertTrue(Path(info.local_path).exists())

            recreated = ObjectStorageAdapter(settings)
            info2 = recreated.issue_signed_url(object_key="docs/acte.txt")
            self.assertEqual(Path(info2.local_path).read_bytes(), b"preuve-persistance")


if __name__ == "__main__":
    unittest.main()
