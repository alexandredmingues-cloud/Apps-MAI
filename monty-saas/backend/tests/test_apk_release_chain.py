"""Chaîne complète de distribution APK : publication, stockage distant, téléchargement.

Le défaut corrigé : la route de téléchargement ne lisait que le service en
mémoire. Après un redémarrage, `/mobile/releases/latest` servait la version
depuis PostgreSQL mais `/mobile/releases/{id}/download` répondait 404 — l'APK
pourtant présent dans le bucket devenait inaccessible.

Ces tests utilisent un **vrai serveur HTTP** comme bucket (aucun mock) : les
octets publiés sont réellement envoyés en PUT, puis réellement relus en GET.
"""
from __future__ import annotations

import base64
import hashlib
import http.server
import io
import pathlib
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zipfile

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import load_settings  # noqa: E402
from app.core.security import create_access_token  # noqa: E402
from app.core.storage import ObjectStorageAdapter  # noqa: E402
from app.domain.mobile_releases_service import (  # noqa: E402
    ArtifactCorruptedError,
    ArtifactUnavailableError,
    build_download_plan,
    mobile_releases_service,
)

PLATFORM_ADMIN_ID = "platform-admin-1"
AGENCY_ID = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"


def build_signed_apk(version: str = "9.9") -> bytes:
    """APK minimal mais conforme aux contrôles serveur (ZIP + manifest + dex + signature v1)."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        archive.writestr("AndroidManifest.xml", f"<manifest versionName='{version}'/>".encode())
        archive.writestr("classes.dex", b"dex\n035\x00" + b"\x00" * 30_000)
        archive.writestr("META-INF/CERT.SF", b"Signature-Version: 1.0\n")
        archive.writestr("assets/padding.bin", b"\x00" * 30_000)
    return buffer.getvalue()


class _BucketHandler(http.server.BaseHTTPRequestHandler):
    def do_PUT(self) -> None:  # noqa: N802 - API http.server
        length = int(self.headers.get("content-length", "0"))
        body = self.rfile.read(length)
        self.server.objects[self.path.split("?", 1)[0]] = body
        self.send_response(200)
        self.send_header("ETag", '"' + hashlib.sha256(body).hexdigest() + '"')
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802 - API http.server
        body = self.server.objects.get(self.path.split("?", 1)[0])
        if body is None:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/vnd.android.package-archive")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args) -> None:  # silence les logs du serveur de test
        return


class _Bucket:
    def __init__(self) -> None:
        self._server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _BucketHandler)
        self._server.objects = {}
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def __enter__(self) -> "_Bucket":
        self._thread.start()
        return self

    def __exit__(self, *_exc) -> None:
        self._server.shutdown()
        self._server.server_close()

    @property
    def endpoint(self) -> str:
        return f"http://127.0.0.1:{self._server.server_address[1]}"

    def objects(self) -> dict[str, bytes]:
        return self._server.objects


class _EnvMixin(unittest.TestCase):
    """Configure l'environnement lu par `load_settings()` et isole le service en mémoire."""

    env: dict[str, str] = {}

    def setUp(self) -> None:
        import os

        self._saved_env = dict(os.environ)
        self._saved_releases = dict(mobile_releases_service._releases)
        self._saved_dir = mobile_releases_service._storage_dir
        self._tmpdir = tempfile.TemporaryDirectory()
        mobile_releases_service._storage_dir = pathlib.Path(self._tmpdir.name)
        mobile_releases_service._releases.clear()
        os.environ.pop("DATABASE_URL", None)
        os.environ.update(self.env)

    def tearDown(self) -> None:
        import os

        mobile_releases_service._releases.clear()
        mobile_releases_service._releases.update(self._saved_releases)
        mobile_releases_service._storage_dir = self._saved_dir
        self._tmpdir.cleanup()
        os.environ.clear()
        os.environ.update(self._saved_env)

    def admin_headers(self) -> dict[str, str]:
        settings = load_settings()
        token = create_access_token(
            subject_user_id=PLATFORM_ADMIN_ID,
            agency_id=AGENCY_ID,
            role="SUPER_ADMIN",
            secret=settings.effective_jwt_secret,
            ttl_seconds=600,
        )
        return {"Authorization": f"Bearer {token}"}


class RemoteStorageChainTests(_EnvMixin):
    def setUp(self) -> None:
        self.bucket = _Bucket().__enter__()
        self.env = {
            "S3_ENDPOINT": self.bucket.endpoint,
            "S3_BUCKET": "monty-vault",
            "S3_ACCESS_KEY": "AKIAEXAMPLE",
            "S3_SECRET_KEY": "secret-example",
            "S3_REGION": "eu-west-3",
            "SUPABASE_URL": "",
            "SUPABASE_SERVICE_ROLE_KEY": "",
            "PLATFORM_ADMIN_USER_IDS": PLATFORM_ADMIN_ID,
            "STORAGE_ALLOW_LOCAL_FALLBACK": "false",
        }
        super().setUp()

    def tearDown(self) -> None:
        super().tearDown()
        self.bucket.__exit__(None, None, None)

    def test_upload_stores_in_bucket_without_local_copy(self) -> None:
        from app.main import create_app

        apk = build_signed_apk("9.9")
        client = TestClient(create_app())
        response = client.post(
            "/api/v1/admin/mobile/releases/upload",
            json={
                "file_name": "monty-9.9.apk",
                "content_base64": base64.b64encode(apk).decode(),
                "version_name": "9.9",
                "version_code": 909,
                "release_notes": "Chaîne de test",
            },
            headers=self.admin_headers(),
        )
        self.assertEqual(response.status_code, 201, response.text)
        payload = response.json()
        self.assertEqual(payload["storage_backend"], "s3")
        self.assertEqual(payload["sha256"], hashlib.sha256(apk).hexdigest())

        objects = self.bucket.objects()
        self.assertEqual(len(objects), 1, f"objets reçus : {list(objects)}")
        stored = next(iter(objects.values()))
        self.assertEqual(hashlib.sha256(stored).hexdigest(), payload["sha256"])

        # Aucune copie implicite sur le disque éphémère du conteneur.
        self.assertEqual(list(pathlib.Path(self._tmpdir.name).rglob("*.apk")), [])

    def test_download_redirects_to_bucket_and_bytes_match_checksum(self) -> None:
        from app.main import create_app

        apk = build_signed_apk("9.8")
        client = TestClient(create_app())
        upload = client.post(
            "/api/v1/admin/mobile/releases/upload",
            json={
                "file_name": "monty-9.8.apk",
                "content_base64": base64.b64encode(apk).decode(),
                "version_name": "9.8",
                "version_code": 908,
            },
            headers=self.admin_headers(),
        )
        self.assertEqual(upload.status_code, 201, upload.text)
        release = upload.json()

        download = client.get(f"/api/v1/mobile/releases/{release['id']}/download", follow_redirects=False)
        self.assertEqual(download.status_code, 302, download.text)
        self.assertEqual(download.headers["x-checksum-sha256"], release["sha256"])
        self.assertIn(self.bucket.endpoint, download.headers["location"])

        # Récupération réelle sur le réseau : le bucket n'est pas l'application ASGI.
        with urllib.request.urlopen(download.headers["location"], timeout=10) as served:
            body = served.read()
        self.assertEqual(hashlib.sha256(body).hexdigest(), release["sha256"])

    def test_latest_release_is_advertised_with_download_path(self) -> None:
        from app.main import create_app

        client = TestClient(create_app())
        apk = build_signed_apk("9.7")
        upload = client.post(
            "/api/v1/admin/mobile/releases/upload",
            json={
                "file_name": "monty-9.7.apk",
                "content_base64": base64.b64encode(apk).decode(),
                "version_name": "9.7",
                "version_code": 907,
            },
            headers=self.admin_headers(),
        )
        self.assertEqual(upload.status_code, 201, upload.text)
        release = upload.json()

        latest = client.get("/api/v1/mobile/releases/latest")
        self.assertEqual(latest.status_code, 200)
        body = latest.json()
        self.assertTrue(body["available"])
        self.assertEqual(body["release"]["id"], release["id"])
        self.assertEqual(body["release"]["download_path"], f"/api/v1/mobile/releases/{release['id']}/download")
        self.assertTrue(body["release"]["signed_download_url"].startswith(self.bucket.endpoint))

    def test_missing_object_is_a_404_not_a_silent_local_serve(self) -> None:
        from app.main import create_app

        client = TestClient(create_app())
        apk = build_signed_apk("9.6")
        upload = client.post(
            "/api/v1/admin/mobile/releases/upload",
            json={
                "file_name": "monty-9.6.apk",
                "content_base64": base64.b64encode(apk).decode(),
                "version_name": "9.6",
                "version_code": 906,
            },
            headers=self.admin_headers(),
        )
        release = upload.json()
        self.bucket.objects().clear()

        download = client.get(f"/api/v1/mobile/releases/{release['id']}/download", follow_redirects=False)
        self.assertEqual(download.status_code, 302)
        with self.assertRaises(urllib.error.HTTPError) as raised:
            urllib.request.urlopen(download.headers["location"], timeout=10)
        self.assertEqual(raised.exception.code, 404, "objet absent du bucket : le client doit voir un 404")


class LocalStorageChainTests(_EnvMixin):
    env = {
        "S3_ENDPOINT": "",
        "S3_BUCKET": "",
        "S3_ACCESS_KEY": "",
        "S3_SECRET_KEY": "",
        "SUPABASE_URL": "",
        "SUPABASE_SERVICE_ROLE_KEY": "",
        "PLATFORM_ADMIN_USER_IDS": PLATFORM_ADMIN_ID,
    }

    def _publish(self, client, version: str = "1.4") -> dict:
        apk = build_signed_apk(version)
        response = client.post(
            "/api/v1/admin/mobile/releases/upload",
            json={
                "file_name": f"monty-{version}.apk",
                "content_base64": base64.b64encode(apk).decode(),
                "version_name": version,
                "version_code": int(version.replace(".", "")),
            },
            headers=self.admin_headers(),
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_local_download_serves_verified_bytes(self) -> None:
        from app.main import create_app

        client = TestClient(create_app())
        release = self._publish(client)

        download = client.get(f"/api/v1/mobile/releases/{release['id']}/download")
        self.assertEqual(download.status_code, 200)
        self.assertEqual(download.headers["x-checksum-sha256"], release["sha256"])
        self.assertEqual(hashlib.sha256(download.content).hexdigest(), release["sha256"])

    def test_corrupted_local_artifact_is_refused(self) -> None:
        from app.main import create_app

        client = TestClient(create_app())
        release = self._publish(client, "1.5")

        (path,) = pathlib.Path(self._tmpdir.name).glob("*.apk")
        path.write_bytes(b"PK\x03\x04" + b"corrompu".decode().encode() + b"\x00" * 60_000)

        download = client.get(f"/api/v1/mobile/releases/{release['id']}/download")
        self.assertEqual(download.status_code, 500)
        self.assertIn("SHA-256", download.json()["detail"])

    def test_unknown_release_is_404(self) -> None:
        from app.main import create_app

        client = TestClient(create_app())
        response = client.get("/api/v1/mobile/releases/rel-inexistant/download")
        self.assertEqual(response.status_code, 404)


class DownloadPlanTests(unittest.TestCase):
    """La décision de service est une fonction pure : testable sans base ni réseau."""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def _release(self, **overrides):
        from app.domain.mobile_releases_service import MobileAppRelease

        payload = b"PK\x03\x04contenu"
        path = pathlib.Path(self._tmpdir.name) / "monty.apk"
        path.write_bytes(payload)
        base = dict(
            id="rel-test",
            version_name="2.0",
            version_code=200,
            package_id="com.example",
            min_android_sdk=24,
            min_android_label="Android 7.0 minimum",
            sha256=hashlib.sha256(payload).hexdigest(),
            file_size_bytes=len(payload),
            file_name="monty.apk",
            storage_path=str(path),
            release_notes="",
            signature_verified=True,
            is_published=True,
            is_recommended=True,
            download_count=0,
            published_by="tests",
            created_at="2026-01-01T00:00:00+00:00",
            updated_at="2026-01-01T00:00:00+00:00",
            object_key="",
        )
        base.update(overrides)
        return MobileAppRelease(**base)

    def _local_storage(self):
        settings = load_settings()
        import dataclasses

        return ObjectStorageAdapter(
            dataclasses.replace(
                settings,
                supabase_url="",
                supabase_service_role_key="",
                s3_endpoint="",
                s3_bucket="",
                s3_access_key="",
                s3_secret_key="",
            )
        )

    def test_remote_object_key_wins_over_local_path(self) -> None:
        import dataclasses

        settings = dataclasses.replace(
            load_settings(),
            supabase_url="",
            supabase_service_role_key="",
            s3_endpoint="http://127.0.0.1:9",
            s3_bucket="bucket",
            s3_access_key="AKIA",
            s3_secret_key="secret",
            s3_region="eu-west-3",
        )
        plan = build_download_plan(
            self._release(storage_path="", object_key="apk/rel-test-versione.apk"),
            storage=ObjectStorageAdapter(settings),
        )
        self.assertEqual(plan.kind, "redirect")
        self.assertIn("/bucket/apk/rel-test-versione.apk", plan.url)

    def test_local_plan_verifies_checksum(self) -> None:
        plan = build_download_plan(self._release(), storage=self._local_storage())
        self.assertEqual(plan.kind, "file")
        self.assertIsNotNone(plan.path)

        corrupt = self._release(sha256="0" * 64)
        with self.assertRaises(ArtifactCorruptedError):
            build_download_plan(corrupt, storage=self._local_storage())

    def test_unpublished_or_missing_artifact_is_unavailable(self) -> None:
        storage = self._local_storage()
        with self.assertRaises(ArtifactUnavailableError):
            build_download_plan(self._release(is_published=False), storage=storage)
        with self.assertRaises(ArtifactUnavailableError):
            build_download_plan(self._release(storage_path=""), storage=storage)
        with self.assertRaises(ArtifactUnavailableError):
            build_download_plan(
                self._release(storage_path=str(pathlib.Path(self._tmpdir.name) / "absent.apk")),
                storage=storage,
            )


if __name__ == "__main__":
    unittest.main()
