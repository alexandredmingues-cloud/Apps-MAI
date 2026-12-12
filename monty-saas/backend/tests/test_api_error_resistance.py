"""Résistance aux erreurs d'infrastructure (mission #65).

Constat visé : quand PostgreSQL est injoignable, une route métier doit échouer
proprement (5xx générique) sans exposer la chaîne de connexion, le nom du pilote
ou une trace Python, et l'API doit rester joignable sur ses routes système.
"""
from __future__ import annotations

import os
import pathlib
import sys
import unittest

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402

from app.api.v1.deps import get_db_session_factory  # noqa: E402
from app.main import create_app  # noqa: E402

# Port fermé : la connexion échoue immédiatement, sans dépendre d'un serveur réel.
DEAD_DSN = "postgresql+asyncpg://monty:monty@127.0.0.1:1/monty_dead"
AGENCY_ID = "33333333-3333-4333-8333-333333333333"

LEAK_MARKERS = ("postgresql", "asyncpg", "Traceback", "monty:monty", "127.0.0.1:1")


class ApiErrorResistanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._env_backup = {
            key: os.environ.get(key)
            for key in ("ENVIRONMENT", "ENABLE_DEV_AUTH", "JWT_SECRET", "DATABASE_URL")
        }
        os.environ["ENVIRONMENT"] = "development"
        os.environ["ENABLE_DEV_AUTH"] = "true"
        os.environ["JWT_SECRET"] = "monty-test-jwt-secret-for-error-resistance-0123456789"
        os.environ.pop("DATABASE_URL", None)

        cls.engine = create_async_engine(DEAD_DSN)
        cls.dead_factory = async_sessionmaker(cls.engine, expire_on_commit=False)

        app = create_app()
        app.dependency_overrides[get_db_session_factory] = lambda: cls.dead_factory
        cls.client = TestClient(app, raise_server_exceptions=False)
        cls.client.__enter__()
        cls.token = cls.client.post(
            "/api/v1/auth/dev-session",
            json={"user_id": "usr-error-resistance", "agency_id": AGENCY_ID, "role": "DIRECTOR"},
        ).json()["access_token"]

    @classmethod
    def tearDownClass(cls) -> None:
        cls.client.__exit__(None, None, None)
        for key, value in cls._env_backup.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}

    def test_business_route_fails_closed_without_leaking_internals(self) -> None:
        response = self.client.get("/api/v1/crm/contacts", headers=self._headers())
        self.assertGreaterEqual(response.status_code, 500, response.text)
        self.assertLess(response.status_code, 600, response.text)
        body = response.text
        for marker in LEAK_MARKERS:
            self.assertNotIn(marker, body, f"fuite d'information interne : {marker}")

    def test_system_routes_survive_a_database_outage(self) -> None:
        health = self.client.get("/api/v1/health")
        self.assertEqual(health.status_code, 200, health.text)
        self.assertIn("status", health.json())

    def test_authentication_failures_do_not_touch_the_database(self) -> None:
        anonymous = self.client.get("/api/v1/crm/contacts")
        self.assertEqual(anonymous.status_code, 401, anonymous.text)
        forged = self.client.get(
            "/api/v1/crm/contacts",
            headers={"Authorization": "Bearer not-a-jwt"},
        )
        self.assertEqual(forged.status_code, 401, forged.text)


if __name__ == "__main__":
    unittest.main()
