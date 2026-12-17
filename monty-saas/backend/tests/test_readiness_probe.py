from __future__ import annotations

import asyncio
from dataclasses import replace
from pathlib import Path
import sys
import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.responses import Response

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.v1 import router as api_router  # noqa: E402
from app.core.config import load_settings  # noqa: E402


class ReadinessProbeTests(unittest.TestCase):
    def setUp(self) -> None:
        api_router._READINESS_CACHE["at"] = 0.0
        api_router._READINESS_CACHE["payload"] = None

    def test_without_database_reports_degraded_and_never_claims_persistence(self) -> None:
        settings = replace(load_settings(), database_url="", environment="development")
        response = Response()
        res = asyncio.run(api_router.readiness_check(response, settings=settings, sf=None))
        self.assertEqual(res.status, "degraded")
        self.assertFalse(res.database_configured)
        self.assertIsNone(res.database_reachable)
        self.assertIsNone(res.persistence_write_ok)
        self.assertIsNone(res.migrations_current)
        self.assertIsNotNone(res.checked_at)
        # Hors production la sonde reste informative : seul le statut l'expose.
        self.assertEqual(response.status_code, 200)

    def test_storage_probe_is_verified_and_leaves_no_file_behind(self) -> None:
        settings = replace(load_settings(), database_url="", environment="development")
        res = asyncio.run(api_router.readiness_check(Response(), settings=settings, sf=None))
        self.assertIs(res.storage_writable, True)
        uploads = BACKEND_DIR / "storage" / "uploads"
        leftovers = list(uploads.glob("_healthcheck/*.txt")) if uploads.exists() else []
        self.assertEqual(leftovers, [])

    def test_production_degraded_readiness_fails_with_http_503(self) -> None:
        """Un 200 « degraded » a laissé B-001 invisible : la production doit renvoyer 503."""
        settings = replace(
            load_settings(),
            database_url="",
            environment="production",
            jwt_secret="x" * 48,
        )
        response = Response()
        res = asyncio.run(api_router.readiness_check(response, settings=settings, sf=None))
        self.assertEqual(res.status, "degraded")
        self.assertEqual(response.status_code, 503)

    def test_production_degraded_readiness_stays_503_on_cached_payload(self) -> None:
        settings = replace(
            load_settings(),
            database_url="",
            environment="production",
            jwt_secret="x" * 48,
        )
        asyncio.run(api_router.readiness_check(Response(), settings=settings, sf=None))
        cached_response = Response()
        res = asyncio.run(api_router.readiness_check(cached_response, settings=settings, sf=None))
        self.assertEqual(res.status, "degraded")
        self.assertEqual(cached_response.status_code, 503)


class HealthHttpStatusTests(unittest.TestCase):
    """Le statut doit survivre à la couche FastAPI, pas seulement au retour de fonction."""

    def _client(self, settings) -> TestClient:
        api_router._READINESS_CACHE["at"] = 0.0
        api_router._READINESS_CACHE["payload"] = None
        app = FastAPI()
        app.include_router(api_router.router)
        app.dependency_overrides[api_router.get_settings] = lambda: settings
        app.dependency_overrides[api_router.get_db_session_factory] = lambda: None
        return TestClient(app)

    def test_readiness_returns_503_over_http_in_production(self) -> None:
        settings = replace(
            load_settings(), database_url="", environment="production", jwt_secret="x" * 48
        )
        res = self._client(settings).get("/api/v1/health/ready")
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.json()["status"], "degraded")

    def test_readiness_stays_200_over_http_outside_production(self) -> None:
        settings = replace(load_settings(), database_url="", environment="development")
        res = self._client(settings).get("/api/v1/health/ready")
        self.assertEqual(res.status_code, 200)

    def test_liveness_returns_503_when_production_has_no_database(self) -> None:
        """Sans base configurée, le health check Render doit échouer (B-001), pas répondre 200."""
        settings = replace(
            load_settings(), database_url="", environment="production", jwt_secret="x" * 48
        )
        res = self._client(settings).get("/api/v1/health")
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.json()["status"], "degraded")
        self.assertFalse(res.json()["database_configured"])

    def test_liveness_stays_200_outside_production_without_database(self) -> None:
        settings = replace(load_settings(), database_url="", environment="development")
        res = self._client(settings).get("/api/v1/health")
        self.assertEqual(res.status_code, 200)


if __name__ == "__main__":
    unittest.main()
