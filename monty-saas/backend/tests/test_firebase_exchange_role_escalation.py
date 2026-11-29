"""Régression : échange de session Firebase sans 500 et sans escalade de rôle.

Le endpoint `/api/v1/auth/firebase-exchange` référençait `MontyRole.ADMIN_STAFF`
(inexistant) : toute demande avec un claim staff et un rôle pro levait un AttributeError
donc un HTTP 500. Ces tests verrouillent le contrat fail-closed.
"""

from __future__ import annotations

import asyncio
import pathlib
import sys
import unittest

import httpx

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings  # noqa: E402
from app.core.rbac import MontyRole, Permission  # noqa: E402
from app.core.security import decode_access_token  # noqa: E402

TEST_SECRET = "firebase-exchange-test-secret-0123456789"


def _settings() -> Settings:
    return Settings(
        environment="test",
        database_url="",
        redis_url="",
        jwt_secret=TEST_SECRET,
        jwt_ttl_minutes=60,
        allowed_origins=["http://localhost:3000"],
        openai_api_key="",
        openai_model_fast="gpt-4.1-mini",
        openai_model_complex="gpt-4.1",
        stripe_secret_key="",
        stripe_webhook_secret="",
        s3_endpoint="",
        s3_bucket="",
        s3_access_key="",
        s3_secret_key="",
        firebase_project_id="monty-test-project",
    )


class FirebaseExchangeRoleEscalationTests(unittest.TestCase):
    def setUp(self) -> None:
        from app.api.v1 import router as router_module
        from app.api.v1.deps import get_settings
        from app.main import app

        self.router_module = router_module
        self.app = app
        self._original_verify = router_module._verify_firebase_token_via_google
        app.dependency_overrides[get_settings] = _settings
        self.addCleanup(app.dependency_overrides.pop, get_settings, None)
        self.addCleanup(self._restore_verify)

    def _restore_verify(self) -> None:
        self.router_module._verify_firebase_token_via_google = self._original_verify

    def _exchange(self, claims: dict, preferred_role: str) -> dict:
        self.router_module._verify_firebase_token_via_google = lambda *_args, **_kwargs: claims
        payload = {
            "id_token": "firebase-id-token-placeholder-value",
            "preferred_role": preferred_role,
            "agency_id": "agency-france-reseau",
        }
        transport = httpx.ASGITransport(app=self.app)

        async def _post() -> httpx.Response:
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                return await client.post("/api/v1/auth/firebase-exchange", json=payload)

        response = asyncio.run(_post())
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        token_claims = decode_access_token(body["access_token"], TEST_SECRET)
        self.assertEqual(token_claims["role"], body["role"], "le JWT doit porter le rôle effectif")
        return body

    def _claims(self, **extra) -> dict:
        base = {"sub": "fb-uid-1", "email": "staff@monty.fr", "name": "Staff Monty", "aud": "monty-test-project"}
        base.update(extra)
        return base

    def test_staff_claim_can_take_admin_role_without_server_error(self) -> None:
        body = self._exchange(self._claims(staff=True), "ADMIN")
        self.assertEqual(body["role"], "ADMIN")
        self.assertNotIn(Permission.PLATFORM_ADMIN.value, body["permissions"])

    def test_advisor_claim_can_take_director_role(self) -> None:
        body = self._exchange(self._claims(advisor=True), "DIRECTOR")
        self.assertEqual(body["role"], "DIRECTOR")
        self.assertNotIn(Permission.PLATFORM_ADMIN.value, body["permissions"])

    def test_staff_claim_can_take_agent_role(self) -> None:
        self.assertEqual(self._exchange(self._claims(staff=True), "AGENT")["role"], "AGENT")

    def test_staff_claim_cannot_escalate_to_super_admin(self) -> None:
        body = self._exchange(self._claims(staff=True), "SUPER_ADMIN")
        self.assertEqual(body["role"], MontyRole.BUYER.value)
        self.assertNotIn(Permission.PLATFORM_ADMIN.value, body["permissions"])

    def test_staff_claim_cannot_take_assistant_role(self) -> None:
        self.assertEqual(self._exchange(self._claims(staff=True), "ASSISTANT")["role"], "BUYER")

    def test_absent_staff_claim_cannot_take_pro_role(self) -> None:
        self.assertEqual(self._exchange(self._claims(), "DIRECTOR")["role"], "BUYER")

    def test_non_boolean_staff_claim_is_not_trusted(self) -> None:
        self.assertEqual(self._exchange(self._claims(staff="true"), "ADMIN")["role"], "BUYER")

    def test_seller_role_is_available_without_staff_claim(self) -> None:
        self.assertEqual(self._exchange(self._claims(), "SELLER")["role"], "SELLER")


if __name__ == "__main__":
    unittest.main()
