from __future__ import annotations

import dataclasses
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
from app.api.v1 import billing_router as billing_module  # noqa: E402
from app.db.postgres_notaries_rnic_repository import PostgresNotariesRnicRepository  # noqa: E402
from app.db.postgres_repositories import PostgresAuthRepository  # noqa: E402
from app.db.postgres_v3_orchestrator_repository import PostgresV3OrchestratorRepository  # noqa: E402
from app.main import create_app  # noqa: E402

USER_ID = "3f1c2d44-1111-4a2b-9c3d-000000000001"
AGENCY_ID = "3f1c2d44-2222-4a2b-9c3d-000000000002"

STRIPE_PAYLOADS: list[dict] = []


class _FakeStripeResponse:
    status_code = 200

    def json(self) -> dict:
        return {"id": "cs_test_123", "url": "https://checkout.stripe.test/cs_test_123"}


class _FakeStripeClient:
    def __init__(self, *args, **kwargs) -> None:
        pass

    async def __aenter__(self) -> "_FakeStripeClient":
        return self

    async def __aexit__(self, *exc_info) -> bool:
        return False

    async def post(self, url, headers=None, data=None):
        STRIPE_PAYLOADS.append(dict(data or {}))
        return _FakeStripeResponse()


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

    def _stripe_settings(self):
        self.app.dependency_overrides[get_settings] = lambda: dataclasses.replace(
            self.settings, stripe_secret_key="sk_test_fake"
        )

    def test_rnic_pass_checkout_drops_identity_of_revoked_membership(self) -> None:
        self._stripe_settings()
        STRIPE_PAYLOADS.clear()
        body = {
            "buyer_email": "particulier@example.com",
            "success_url": "https://monty.example/succes",
            "cancel_url": "https://monty.example/annule",
        }
        with patch.object(
            PostgresAuthRepository, "validate_session", new=AsyncMock(return_value=False)
        ), patch.object(billing_module.httpx, "AsyncClient", _FakeStripeClient):
            res = self.client.post("/api/v1/billing/rnic-pass", json=body, headers=self._bearer())
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(STRIPE_PAYLOADS[0]["metadata[user_id]"], "")

    def test_rnic_pass_checkout_keeps_identity_for_active_membership(self) -> None:
        self._stripe_settings()
        STRIPE_PAYLOADS.clear()
        body = {
            "buyer_email": "particulier@example.com",
            "success_url": "https://monty.example/succes",
            "cancel_url": "https://monty.example/annule",
        }
        with patch.object(
            PostgresAuthRepository, "validate_session", new=AsyncMock(return_value=True)
        ), patch.object(billing_module.httpx, "AsyncClient", _FakeStripeClient):
            res = self.client.post("/api/v1/billing/rnic-pass", json=body, headers=self._bearer())
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(STRIPE_PAYLOADS[0]["metadata[user_id]"], USER_ID)

    def _seller_pack_body(self) -> dict:
        return {
            "dossier_id": "dossier-1",
            "buyer_email": "vendeur@example.com",
            "success_url": "https://monty.example/succes",
            "cancel_url": "https://monty.example/annule",
        }

    def test_seller_pack_checkout_drops_identity_of_revoked_membership(self) -> None:
        self._stripe_settings()
        with patch.object(
            PostgresAuthRepository, "validate_session", new=AsyncMock(return_value=False)
        ), patch.object(billing_module.httpx, "AsyncClient", _FakeStripeClient), patch.object(
            PostgresV3OrchestratorRepository,
            "create_seller_pack_order",
            new=AsyncMock(return_value=None),
        ) as create_order:
            res = self.client.post(
                "/api/v1/billing/seller-pack/checkout", json=self._seller_pack_body(), headers=self._bearer()
            )
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(create_order.await_args.kwargs["buyer_user_id"], "")

    def test_seller_pack_checkout_keeps_identity_for_active_membership(self) -> None:
        self._stripe_settings()
        with patch.object(
            PostgresAuthRepository, "validate_session", new=AsyncMock(return_value=True)
        ), patch.object(billing_module.httpx, "AsyncClient", _FakeStripeClient), patch.object(
            PostgresV3OrchestratorRepository,
            "create_seller_pack_order",
            new=AsyncMock(return_value=None),
        ) as create_order:
            res = self.client.post(
                "/api/v1/billing/seller-pack/checkout", json=self._seller_pack_body(), headers=self._bearer()
            )
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(create_order.await_args.kwargs["buyer_user_id"], USER_ID)


    def test_revalidation_exception_degrades_to_public_without_granting_access(self) -> None:
        with patch.object(
            PostgresAuthRepository,
            "validate_session",
            new=AsyncMock(side_effect=RuntimeError("database unavailable")),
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

    def test_firebase_identity_is_revalidated_by_verified_email(self) -> None:
        token = create_access_token(
            subject_user_id="fb:firebase-user-123",
            agency_id=AGENCY_ID,
            role=MontyRole.DIRECTOR.value,
            secret=self.settings.effective_jwt_secret,
            ttl_seconds=600,
            email="agent@example.com",
        )
        with patch.object(
            PostgresAuthRepository,
            "validate_firebase_session",
            new=AsyncMock(return_value=False),
        ) as validate_firebase:
            res = self.client.get(
                "/api/v1/rnic/access-status",
                headers={"Authorization": f"Bearer {token}"},
            )
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(validate_firebase.await_args.kwargs, {
            "email": "agent@example.com",
            "agency_id": AGENCY_ID,
            "role": "DIRECTOR",
        })
        self.assertEqual(res.json()["role"], "PUBLIC")
        self.assertFalse(res.json()["free_tier_eligible"])
        self.assertFalse(res.json()["has_full_access"])


if __name__ == "__main__":
    unittest.main()
