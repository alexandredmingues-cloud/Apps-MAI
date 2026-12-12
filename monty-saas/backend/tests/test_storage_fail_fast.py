"""Le stockage objet ne doit jamais basculer silencieusement sur le disque local."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest
import urllib.error
from unittest.mock import patch

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings  # noqa: E402
from app.core.storage import ObjectStorageAdapter, StorageUnavailableError  # noqa: E402


def _settings(**overrides) -> Settings:
    values = {
        "environment": "test",
        "database_url": "",
        "redis_url": "",
        "jwt_secret": "test-secret-not-a-real-secret",
        "jwt_ttl_minutes": 60,
        "allowed_origins": ["http://localhost:3000"],
        "openai_api_key": "",
        "openai_model_fast": "gpt-4.1-mini",
        "openai_model_complex": "gpt-4.1",
        "stripe_secret_key": "",
        "stripe_webhook_secret": "",
        "s3_endpoint": "",
        "s3_bucket": "",
        "s3_access_key": "",
        "s3_secret_key": "",
        "supabase_url": "",
        "supabase_service_role_key": "",
        "supabase_storage_bucket": "documents",
        "storage_local_root_persistent": True,
    }
    values.update(overrides)
    return Settings(**values)


def _upload(adapter: ObjectStorageAdapter, root: pathlib.Path) -> None:
    adapter.put_bytes(
        object_key="docs/acte.pdf",
        raw_bytes=b"%PDF-1.4",
        content_type="application/pdf",
    )


class CloudUploadFailFastTests(unittest.TestCase):
    def test_supabase_upload_failure_does_not_write_local(self) -> None:
        settings = _settings(
            supabase_url="https://project.supabase.co",
            supabase_service_role_key="service-role-test-only",
            storage_allow_local_fallback=False,
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            adapter = ObjectStorageAdapter(settings, local_root=root)
            with patch("app.core.storage.urllib.request.urlopen", side_effect=urllib.error.URLError("offline")):
                with self.assertRaises(StorageUnavailableError) as ctx:
                    _upload(adapter, root)
            self.assertIn("supabase", str(ctx.exception))
            self.assertFalse((root / "docs/acte.pdf").exists())

    def test_s3_upload_failure_does_not_write_local(self) -> None:
        settings = _settings(
            s3_endpoint="https://s3.eu-west-3.amazonaws.com",
            s3_bucket="monty-vault",
            s3_access_key="AKIA_TEST",
            s3_secret_key="secret_key_for_sigv4_unit_test",
            s3_region="eu-west-3",
            storage_allow_local_fallback=False,
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            adapter = ObjectStorageAdapter(settings, local_root=root)
            with patch("app.core.storage.urllib.request.urlopen", side_effect=urllib.error.URLError("offline")):
                with self.assertRaises(StorageUnavailableError) as ctx:
                    _upload(adapter, root)
            self.assertIn("s3", str(ctx.exception))
            self.assertFalse((root / "docs/acte.pdf").exists())

    def test_development_opt_in_still_allows_explicit_local_fallback(self) -> None:
        settings = _settings(
            supabase_url="https://project.supabase.co",
            supabase_service_role_key="service-role-test-only",
            storage_allow_local_fallback=True,
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            adapter = ObjectStorageAdapter(settings, local_root=root)
            with patch("app.core.storage.urllib.request.urlopen", side_effect=urllib.error.URLError("offline")):
                info = adapter.put_bytes(
                    object_key="docs/acte.pdf",
                    raw_bytes=b"%PDF-1.4",
                    content_type="application/pdf",
                )
            self.assertEqual(info.backend, "local")
            self.assertEqual((root / "docs/acte.pdf").read_bytes(), b"%PDF-1.4")

    def test_production_refuses_fallback_even_when_switch_is_true(self) -> None:
        settings = _settings(
            environment="production",
            supabase_url="https://project.supabase.co",
            supabase_service_role_key="service-role-test-only",
            storage_allow_local_fallback=True,
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            adapter = ObjectStorageAdapter(settings, local_root=root)
            with patch("app.core.storage.urllib.request.urlopen", side_effect=urllib.error.URLError("offline")):
                with self.assertRaises(StorageUnavailableError):
                    _upload(adapter, root)
            self.assertFalse((root / "docs/acte.pdf").exists())


if __name__ == "__main__":
    unittest.main()
