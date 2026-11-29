"""Chaîne APK avec PostgreSQL réel : publication, redémarrage, téléchargement distant.

Ces tests ne s'exécutent que si `MONTY_TEST_DATABASE_URL` pointe vers une base
migrée (`alembic upgrade head`). En CI, le job `backend-postgres` fournit un
service `postgres:16`, exécute les migrations puis cette suite — sans quoi le
scénario « redémarrage du backend » ne serait vérifié par rien.

Le scénario reproduit le défaut corrigé :
1. publication de l'APK par un administrateur plateforme (stockage distant) ;
2. redémarrage simulé (état mémoire vidé, application reconstruite) ;
3. la version reste annoncée et téléchargeable depuis le bucket, SHA-256 à l'appui.
"""
from __future__ import annotations

import base64
import hashlib
import os
import pathlib
import sys
import unittest
import urllib.request

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from tests.test_apk_release_chain import (  # noqa: E402
    AGENCY_ID,
    PLATFORM_ADMIN_ID,
    _Bucket,
    build_signed_apk,
)

DATABASE_URL = os.environ.get("MONTY_TEST_DATABASE_URL", "").strip()


@unittest.skipUnless(
    DATABASE_URL,
    "MONTY_TEST_DATABASE_URL absent : les tests PostgreSQL réels tournent dans le job CI "
    "`backend-postgres` (service postgres:16), pas sur un poste sans base.",
)
class ApkChainWithPostgresTests(unittest.TestCase):
    def setUp(self) -> None:
        import time

        from fastapi.testclient import TestClient

        from app.core.security import create_access_token
        from app.core.config import load_settings
        from app.domain.mobile_releases_service import mobile_releases_service

        self.bucket = _Bucket().__enter__()
        self._saved_env = dict(os.environ)
        os.environ.update(
            {
                "DATABASE_URL": DATABASE_URL,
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
        )
        self._saved_releases = dict(mobile_releases_service._releases)
        mobile_releases_service._releases.clear()

        from app.main import create_app

        self._create_app = create_app
        self.client = TestClient(create_app())
        token = create_access_token(
            subject_user_id=PLATFORM_ADMIN_ID,
            agency_id=AGENCY_ID,
            role="SUPER_ADMIN",
            secret=load_settings().effective_jwt_secret,
            ttl_seconds=600,
        )
        self.headers = {"Authorization": f"Bearer {token}"}
        # Évite toute collision avec des exécutions précédentes sur la même base.
        self.version_code = int(time.time()) % 900_000 + 1000

    def tearDown(self) -> None:
        from app.domain.mobile_releases_service import mobile_releases_service

        release_id = getattr(self, "release_id", None)
        if release_id:
            self.client.patch(
                f"/api/v1/admin/mobile/releases/{release_id}",
                json={"is_published": False, "is_recommended": False},
                headers=self.headers,
            )
        mobile_releases_service._releases.clear()
        mobile_releases_service._releases.update(getattr(self, "_saved_releases", {}))
        os.environ.clear()
        os.environ.update(self._saved_env)
        self.bucket.__exit__(None, None, None)

    def _publish(self) -> dict:
        apk = build_signed_apk(f"4.{self.version_code % 100}")
        response = self.client.post(
            "/api/v1/admin/mobile/releases/upload",
            json={
                "file_name": f"monty-{self.version_code}.apk",
                "content_base64": base64.b64encode(apk).decode(),
                "version_name": f"4.{self.version_code % 100}",
                "version_code": self.version_code,
                "release_notes": "Chaîne PostgreSQL",
            },
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 201, response.text)
        payload = response.json()
        self.release_id = payload["id"]
        self.apk_sha = hashlib.sha256(apk).hexdigest()
        return payload

    def test_release_survives_restart_and_streams_from_bucket(self) -> None:
        from app.domain.mobile_releases_service import mobile_releases_service

        release = self._publish()
        self.assertEqual(release["sha256"], self.apk_sha)
        self.assertEqual(release["storage_backend"], "s3")

        # --- redémarrage : plus rien en mémoire, métadonnées uniquement en base ---
        mobile_releases_service._releases.clear()
        restarted = self._create_app()
        from fastapi.testclient import TestClient

        client = TestClient(restarted)

        listed = client.get("/api/v1/admin/mobile/releases", headers=self.headers)
        self.assertEqual(listed.status_code, 200, listed.text)
        entry = next(r for r in listed.json()["releases"] if r["id"] == self.release_id)
        self.assertEqual(entry["sha256"], self.apk_sha)
        # La clé objet est persistée, puis relue depuis la base (la réponse d'upload ne l'expose pas).
        self.assertEqual(entry["object_key"], f"apk/{self.release_id}-{entry['file_name']}")

        latest = client.get("/api/v1/mobile/releases/latest")
        self.assertEqual(latest.status_code, 200)
        self.assertEqual(latest.json()["release"]["id"], self.release_id)

        download = client.get(
            f"/api/v1/mobile/releases/{self.release_id}/download", follow_redirects=False
        )
        self.assertEqual(download.status_code, 302, download.text)
        self.assertEqual(download.headers["x-checksum-sha256"], self.apk_sha)
        with urllib.request.urlopen(download.headers["location"], timeout=10) as served:
            body = served.read()
        self.assertEqual(hashlib.sha256(body).hexdigest(), self.apk_sha)

    def test_admin_can_unpublish_after_restart(self) -> None:
        from app.domain.mobile_releases_service import mobile_releases_service

        release = self._publish()
        mobile_releases_service._releases.clear()

        from fastapi.testclient import TestClient

        client = TestClient(self._create_app())
        patched = client.patch(
            f"/api/v1/admin/mobile/releases/{self.release_id}",
            json={"is_published": False},
            headers=self.headers,
        )
        self.assertEqual(patched.status_code, 200, patched.text)
        self.assertFalse(patched.json()["is_published"])

        latest = client.get("/api/v1/mobile/releases/latest")
        self.assertFalse(latest.json()["available"])
        self.assertEqual(release["id"], self.release_id)


if __name__ == "__main__":
    unittest.main()
