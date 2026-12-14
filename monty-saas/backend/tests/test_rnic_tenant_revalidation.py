from __future__ import annotations

import pathlib
import sys
import unittest
from unittest.mock import AsyncMock, patch

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient  # noqa: E402

import app.api.v1.notaries_rnic_router as rnic_router_module  # noqa: E402
from app.api.v1.deps import get_db_session_factory, get_settings  # noqa: E402
from app.core.config import load_settings  # noqa: E402
from app.core.rbac import MontyRole  # noqa: E402
from app.core.security import create_access_token  # noqa: E402
from app.db.postgres_notaries_rnic_repository import PostgresNotariesRnicRepository  # noqa: E402
from app.db.postgres_repositories import PostgresAuthRepository  # noqa: E402
from app.main import create_app  # noqa: E402

USER_ID = "3f1c2d44-1111-4a2b-9c3d-000000000001"
AGENCY_ID = "3f1c2d44-2222-4a2b-9c3d-000000000002"


class RnicTenantRevalidationTests(unittest.TestCase):
    """Le palier RNIC gratuit doit dépendre de la base, pas du seul rôle du JWT."""

    def setUp(self) -> None:
        self.settings = load_settings()
        self.app = create_app()
        # Session factory non nulle : la revalidation en base est donc réellement exécutée.
        self.app.dependency_overrides[get_db_session_factory] = lambda: object()
        self.app.dependency_overrides[get_settings] = lambda: self.settings
        self.client = TestClient(self.app)
        self.addCleanup(self.app.dependency_overrides.clear)

    def _bearer(self, role: MontyRole = MontyRole.DIRECTOR) -> dict[str, str]:
        token = create_access_token(
            subject_user_id=USER_ID,
            agency_id=AGENCY_ID,
            role=role.value,
            secret=self.settings.effective_jwt_secret,
            ttl_seconds=600,
        )
        return {"Authorization": f"Bearer {token}"}

    def test_jwt_only_tenant_resolver_no_longer_exists(self) -> None:
        self.assertFalse(hasattr(rnic_router_module, "_resolve_optional_tenant"))

    def test_active_membership_keeps_free_rnic_tier(self) -> None:
        with patch.object(PostgresAuthRepository, "validate_session", new=AsyncMock(return_value=True)):
            res = self.client.get("/api/v1/rnic/access-status", headers=self._bearer())
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertEqual(body["role"], "DIRECTOR")
        self.assertTrue(body["free_tier_eligible"])
        self.assertTrue(body["has_full_access"])

    def test_revoked_membership_loses_free_rnic_tier_despite_valid_jwt(self) -> None:
        with patch.object(PostgresAuthRepository, "validate_session", new=AsyncMock(return_value=False)):
            res = self.client.get("/api/v1/rnic/access-status", headers=self._bearer())
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertEqual(body["role"], "PUBLIC")
        self.assertFalse(body["free_tier_eligible"])
        self.assertFalse(body["has_full_access"])

    def test_rnic_search_treats_revoked_membership_as_public(self) -> None:
        with patch.object(
            PostgresAuthRepository, "validate_session", new=AsyncMock(return_value=False)
        ), patch.object(
            PostgresNotariesRnicRepository,
            "has_active_rnic_pass",
            new=AsyncMock(return_value=False),
        ), patch.object(
            rnic_router_module,
            "search_rnic_coproprietes",
            return_value={"count": 0, "coproprietes": []},
        ) as search:
            res = self.client.get(
                "/api/v1/rnic/search",
                params={"postal_code": "34000"},
                headers=self._bearer(),
            )
        self.assertEqual(res.status_code, 200, res.text)
        self.assertFalse(search.call_args.kwargs["has_full_access"])

    def test_rnic_search_keeps_full_access_for_active_membership(self) -> None:
        with patch.object(
            PostgresAuthRepository, "validate_session", new=AsyncMock(return_value=True)
        ), patch.object(
            rnic_router_module,
            "search_rnic_coproprietes",
            return_value={"count": 0, "coproprietes": []},
        ) as search:
            res = self.client.get(
                "/api/v1/rnic/search",
                params={"postal_code": "34000"},
                headers=self._bearer(),
            )
        self.assertEqual(res.status_code, 200, res.text)
        self.assertTrue(search.call_args.kwargs["has_full_access"])

    def test_billing_pass_lookup_ignores_revoked_jwt_identity(self) -> None:
        with patch.object(
            PostgresAuthRepository, "validate_session", new=AsyncMock(return_value=False)
        ), patch.object(
            PostgresNotariesRnicRepository,
            "has_active_rnic_pass",
            new=AsyncMock(return_value=False),
        ) as pass_check:
            res = self.client.get("/api/v1/billing/rnic-pass/verify", headers=self._bearer())
        self.assertEqual(res.status_code, 200, res.text)
        self.assertIsNone(pass_check.await_args.kwargs["user_id"])
        self.assertFalse(res.json()["active"])

    def test_billing_pass_lookup_keeps_identity_for_active_membership(self) -> None:
        with patch.object(
            PostgresAuthRepository, "validate_session", new=AsyncMock(return_value=True)
        ), patch.object(
            PostgresNotariesRnicRepository,
            "has_active_rnic_pass",
            new=AsyncMock(return_value=False),
        ) as pass_check:
            res = self.client.get("/api/v1/billing/rnic-pass/verify", headers=self._bearer())
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(pass_check.await_args.kwargs["user_id"], USER_ID)


if __name__ == "__main__":
    unittest.main()
