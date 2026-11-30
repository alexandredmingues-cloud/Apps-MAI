"""Tests de sécurité du stockage objet : confinement des clés et traversée de répertoire."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings  # noqa: E402
from app.core.storage import ObjectStorageAdapter  # noqa: E402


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
    }
    values.update(overrides)
    return Settings(**values)


class ObjectKeyNormalizationTests(unittest.TestCase):
    def test_accepts_relative_nested_keys(self) -> None:
        self.assertEqual(
            ObjectStorageAdapter.normalize_object_key("portal/agency-1/doc-1-accord.pdf"),
            "portal/agency-1/doc-1-accord.pdf",
        )
        self.assertEqual(ObjectStorageAdapter.normalize_object_key("/releases/app.apk"), "releases/app.apk")

    def test_rejects_traversal_and_absolute_keys(self) -> None:
        for bad in ("", "..", "../escape.apk", "a/../../escape.apk", "a//b", "a/./b", "a\x00b"):
            with self.subTest(key=bad), self.assertRaises(ValueError):
                ObjectStorageAdapter.normalize_object_key(bad)

    def test_windows_separators_cannot_escape(self) -> None:
        self.assertEqual(ObjectStorageAdapter.normalize_object_key("a\\b\\c.pdf"), "a/b/c.pdf")
        with self.assertRaises(ValueError):
            ObjectStorageAdapter.normalize_object_key("..\\escape.apk")


class LocalBackendContainmentTests(unittest.TestCase):
    def _adapter(self, root: pathlib.Path) -> ObjectStorageAdapter:
        return ObjectStorageAdapter(_settings(), local_root=root)

    def test_issue_signed_url_rejects_sibling_directory_escape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "uploads"
            root.mkdir()
            sibling = pathlib.Path(tmp) / "uploads-other"
            sibling.mkdir()
            (sibling / "secret.txt").write_text("secret", encoding="utf-8")
            adapter = self._adapter(root)
            with self.assertRaises(ValueError):
                adapter.issue_signed_url(object_key="../uploads-other/secret.txt")

    def test_put_bytes_writes_only_inside_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "uploads"
            root.mkdir()
            adapter = self._adapter(root)
            info = adapter.put_bytes(object_key="portal/agency-1/doc.pdf", raw_bytes=b"%PDF-1.4", content_type="application/pdf")
            self.assertEqual(info.backend, "local")
            written = pathlib.Path(info.local_path)
            self.assertTrue(written.exists())
            self.assertTrue(written.resolve().is_relative_to(root.resolve()))

    def test_put_bytes_rejects_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "uploads"
            root.mkdir()
            adapter = self._adapter(root)
            with self.assertRaises(ValueError):
                adapter.put_bytes(object_key="../../pwned.pdf", raw_bytes=b"x", content_type="application/pdf")
            self.assertFalse((pathlib.Path(tmp) / "pwned.pdf").exists())


class SupabaseKeyEncodingTests(unittest.TestCase):
    def test_supabase_signed_url_encodes_spaces_without_allowing_traversal(self) -> None:
        settings = _settings(supabase_url="https://project.supabase.co", supabase_service_role_key="service-key")
        with tempfile.TemporaryDirectory() as tmp:
            adapter = ObjectStorageAdapter(settings, local_root=pathlib.Path(tmp))
            info = adapter.issue_signed_url(object_key="portal/agency 1/accord de prêt.pdf")
            self.assertEqual(info.backend, "supabase")
            self.assertIn("accord%20de%20pr%C3%AAt.pdf", info.signed_url)
            with self.assertRaises(ValueError):
                adapter.issue_signed_url(object_key="portal/../../other/secret.pdf")


if __name__ == "__main__":
    unittest.main()
