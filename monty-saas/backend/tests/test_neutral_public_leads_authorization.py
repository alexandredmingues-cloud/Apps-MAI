"""Authorization of the neutral public lead queue (0039).

Only an explicit platform administrator may list or assign neutral leads.
A regular agency director must never reach those endpoints.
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

from app.api.v1.deps import get_db_session_factory  # noqa: E402
from app.main import create_app  # noqa: E402

AGENCY_ID = "44444444-4444-4444-8444-444444444444"
DIRECTOR_ID = "usr-neutral-director"
PLATFORM_ADMIN_ID = "usr-neutral-platform-admin"


class NeutralPublicLeadAuthorizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._env_backup = {
            key: os.environ.get(key)
            for key in ("ENVIRONMENT", "ENABLE_DEV_AUTH", "JWT_SECRET", "DATABASE_URL", "PLATFORM_ADMIN_USER_IDS")
        }
        os.environ["ENVIRONMENT"] = "development"
        os.environ["ENABLE_DEV_AUTH"] = "true"
        os.environ["JWT_SECRET"] = "monty-test-jwt-secret-for-neutral-leads-0123456789"
        os.environ["PLATFORM_ADMIN_USER_IDS"] = PLATFORM_ADMIN_ID
        os.environ.pop("DATABASE_URL", None)

        app = create_app()
        app.dependency_overrides[get_db_session_factory] = lambda: None
        cls.client = TestClient(app, raise_server_exceptions=False)
        cls.client.__enter__()
        cls.director_token = cls._session(DIRECTOR_ID)
        cls.admin_token = cls._session(PLATFORM_ADMIN_ID)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.client.__exit__(None, None, None)
        for key, value in cls._env_backup.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    @classmethod
    def _session(cls, user_id: str) -> str:
        response = cls.client.post(
            "/api/v1/auth/dev-session",
            json={"user_id": user_id, "agency_id": AGENCY_ID, "role": "DIRECTOR"},
        )
        assert response.status_code == 200, response.text
        return response.json()["access_token"]

    def test_regular_director_cannot_list_neutral_leads(self) -> None:
        response = self.client.get(
            "/api/v1/crm/public-leads/neutral",
            headers={"Authorization": f"Bearer {self.director_token}"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertIn("administrateurs plateforme", response.json()["detail"])

    def test_regular_director_cannot_assign_neutral_lead(self) -> None:
        response = self.client.post(
            "/api/v1/crm/public-leads/00000000-0000-4000-8000-000000000000/assign",
            json={"agency_id": AGENCY_ID},
            headers={"Authorization": f"Bearer {self.director_token}"},
        )
        self.assertEqual(response.status_code, 403)

    def test_platform_admin_without_postgres_gets_explicit_unavailable(self) -> None:
        response = self.client.get(
            "/api/v1/crm/public-leads/neutral",
            headers={"Authorization": f"Bearer {self.admin_token}"},
        )
        self.assertEqual(response.status_code, 503)
        self.assertIn("PostgreSQL", response.json()["detail"])


if __name__ == "__main__":
    unittest.main()
