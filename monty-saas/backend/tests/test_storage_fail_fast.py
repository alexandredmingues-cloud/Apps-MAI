"""Échec d'écriture sur le stockage objet : doit être visible, pas silencieux.

Constat corrigé : avec un backend distant configuré (S3/Supabase), une erreur
réseau faisait retomber `put_bytes` sur le disque local et renvoyait un succès.
L'API répondait 201, l'objet était absent du bucket, et le fichier écrit sur une
réplique était invisible des autres.
"""
from __future__ import annotations

import dataclasses
import pathlib
import socket
import sys
import tempfile
import unittest

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import load_settings  # noqa: E402
from app.core.storage import ObjectStorageAdapter, StorageUploadError  # noqa: E402


def _closed_port() -> int:
    """Port libre puis libéré : la connexion est refusée pour de vrai, sans mock."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _remote_settings(**overrides):
    base = load_settings()
    values = dict(
        supabase_url="",
        supabase_service_role_key="",
        s3_endpoint=f"http://127.0.0.1:{_closed_port()}",
        s3_bucket="monty-vault",
        s3_access_key="AKIAEXAMPLE",
        s3_secret_key="secret",
        s3_region="eu-west-3",
        storage_allow_local_fallback=False,
    )
    values.update(overrides)
    return dataclasses.replace(base, **values)


class RemoteStorageFailureTests(unittest.TestCase):
    def test_remote_backend_failure_raises_instead_of_writing_locally(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            adapter = ObjectStorageAdapter(_remote_settings(), local_root=pathlib.Path(tmpdir))
            self.assertEqual(adapter.active_backend, "s3")

            with self.assertRaises(StorageUploadError) as raised:
                adapter.put_bytes(object_key="apk/rel-1-monty.apk", raw_bytes=b"PK\x03\x04apk")

            self.assertEqual(raised.exception.backend, "s3")
            self.assertEqual(raised.exception.object_key, "apk/rel-1-monty.apk")
            self.assertEqual(list(pathlib.Path(tmpdir).rglob("*")), [])

    def test_supabase_failure_raises_too(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            settings = _remote_settings(
                supabase_url=f"http://127.0.0.1:{_closed_port()}",
                supabase_service_role_key="service-role",
            )
            adapter = ObjectStorageAdapter(settings, local_root=pathlib.Path(tmpdir))
            self.assertEqual(adapter.active_backend, "supabase")
            with self.assertRaises(StorageUploadError):
                adapter.put_bytes(object_key="documents/d1.pdf", raw_bytes=b"%PDF-1.4")
            self.assertEqual(list(pathlib.Path(tmpdir).rglob("*")), [])

    def test_explicit_opt_in_restores_local_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            adapter = ObjectStorageAdapter(
                _remote_settings(storage_allow_local_fallback=True),
                local_root=pathlib.Path(tmpdir),
            )
            with self.assertLogs("app.core.storage", level="WARNING"):
                result = adapter.put_bytes(object_key="apk/rel-2.apk", raw_bytes=b"PK\x03\x04apk")
            self.assertEqual(result.backend, "local")
            self.assertEqual(pathlib.Path(result.local_path).read_bytes(), b"PK\x03\x04apk")

    def test_local_backend_is_unaffected(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            settings = dataclasses.replace(
                load_settings(),
                supabase_url="",
                supabase_service_role_key="",
                s3_endpoint="",
                s3_bucket="",
                s3_access_key="",
                s3_secret_key="",
            )
            adapter = ObjectStorageAdapter(settings, local_root=pathlib.Path(tmpdir))
            self.assertEqual(adapter.active_backend, "local")
            result = adapter.put_bytes(object_key="documents/d2.pdf", raw_bytes=b"%PDF-1.4")
            self.assertEqual(result.backend, "local")

    def test_error_message_carries_no_payload_or_secret(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            adapter = ObjectStorageAdapter(_remote_settings(), local_root=pathlib.Path(tmpdir))
            with self.assertRaises(StorageUploadError) as raised:
                adapter.put_bytes(object_key="apk/rel-3.apk", raw_bytes=b"PK\x03\x04SECRET-CONTENT")
            message = str(raised.exception)
            self.assertNotIn("SECRET-CONTENT", message)
            self.assertNotIn("secret", message.lower().replace("échec", ""))

    def test_apk_upload_maps_storage_failure_to_503(self) -> None:
        from fastapi import HTTPException

        from app.api.v1 import mobile_releases_router as apk_module

        with tempfile.TemporaryDirectory() as tmpdir:
            adapter = ObjectStorageAdapter(_remote_settings(), local_root=pathlib.Path(tmpdir))
            with self.assertRaises(HTTPException) as raised:
                apk_module._store_apk_object(adapter, object_key="apk/rel-4.apk", raw_bytes=b"PK\x03\x04")
            self.assertEqual(raised.exception.status_code, 503)


if __name__ == "__main__":
    unittest.main()
