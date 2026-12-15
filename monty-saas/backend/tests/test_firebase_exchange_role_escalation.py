"""Régression : échange de session Firebase — pas de 500, pas d'escalade, pas de spoof d'agence.

Le endpoint `/api/v1/auth/firebase-exchange` référençait `MontyRole.ADMIN_STAFF` (inexistant → 500),
accordait DIRECTOR/ADMIN sur simple claim `advisor` et faisait confiance à `body.agency_id`.
Ces tests verrouillent le contrat fail-closed (revue SECURITY §11).
"""

from __future__ import annotations

import asyncio
import pathlib
import sys
import time
import unittest

import httpx

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.v1.router import (  # noqa: E402
    _cap_firebase_role_to_membership,
    _resolve_firebase_agency,
    _resolve_firebase_role,
    _verify_firebase_token_via_google,
)
from app.core.config import Settings  # noqa: E402
from app.core.rbac import MontyRole, Permission  # noqa: E402

TEST_SECRET = "firebase-exchange-test-secret-0123456789"
PROJECT_ID = "monty-test-project"


def _settings(**overrides) -> Settings:
    values = {
        "environment": "test",
        "database_url": "",
        "redis_url": "",
        "jwt_secret": TEST_SECRET,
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
        "firebase_project_id": PROJECT_ID,
    }
    values.update(overrides)
    return Settings(**values)


def _claims(**extra) -> dict:
    base = {
        "sub": "fb-uid-1",
        "email": "staff@monty.fr",
        "email_verified": "true",
        "name": "Staff Monty",
        "aud": PROJECT_ID,
        "iss": f"https://securetoken.google.com/{PROJECT_ID}",
        "iat": str(int(time.time()) - 60),
        "exp": str(int(time.time()) + 3540),
    }
    base.update(extra)
    return base


class FirebaseRoleResolutionTests(unittest.TestCase):
    def test_advisor_is_capped_to_agent(self) -> None:
        for requested in (MontyRole.DIRECTOR, MontyRole.ADMIN, MontyRole.SUPER_ADMIN, MontyRole.ASSISTANT):
            with self.subTest(requested=requested):
                self.assertEqual(_resolve_firebase_role({"advisor": True}, requested), MontyRole.AGENT)

    def test_advisor_keeps_client_roles(self) -> None:
        self.assertEqual(_resolve_firebase_role({"advisor": True}, MontyRole.SELLER), MontyRole.SELLER)
        self.assertEqual(_resolve_firebase_role({"advisor": True}, MontyRole.BUYER), MontyRole.BUYER)

    def test_absent_claim_never_grants_pro_role(self) -> None:
        self.assertEqual(_resolve_firebase_role({}, MontyRole.DIRECTOR), MontyRole.BUYER)
        self.assertEqual(_resolve_firebase_role({}, MontyRole.ADMIN), MontyRole.BUYER)
        self.assertEqual(_resolve_firebase_role({}, MontyRole.SUPER_ADMIN), MontyRole.BUYER)

    def test_non_boolean_claims_are_not_trusted(self) -> None:
        self.assertEqual(_resolve_firebase_role({"advisor": "true"}, MontyRole.DIRECTOR), MontyRole.BUYER)
        self.assertEqual(_resolve_firebase_role({"staff": 1}, MontyRole.ADMIN), MontyRole.BUYER)

    def test_staff_can_take_requested_pro_role_but_never_super_admin(self) -> None:
        self.assertEqual(_resolve_firebase_role({"staff": True}, MontyRole.DIRECTOR), MontyRole.DIRECTOR)
        self.assertEqual(_resolve_firebase_role({"staff": True}, MontyRole.ADMIN), MontyRole.ADMIN)
        self.assertEqual(_resolve_firebase_role({"staff": True}, MontyRole.AGENT), MontyRole.AGENT)
        self.assertEqual(_resolve_firebase_role({"staff": True}, MontyRole.SUPER_ADMIN), MontyRole.BUYER)

    def test_staff_role_is_capped_by_persisted_membership(self) -> None:
        self.assertEqual(_cap_firebase_role_to_membership(MontyRole.DIRECTOR, "AGENT"), MontyRole.AGENT)
        self.assertEqual(_cap_firebase_role_to_membership(MontyRole.DIRECTOR, "ADMIN"), MontyRole.ADMIN)
        self.assertEqual(_cap_firebase_role_to_membership(MontyRole.AGENT, "DIRECTOR"), MontyRole.AGENT)

    def test_staff_claim_cannot_create_professional_membership(self) -> None:
        with self.assertRaises(PermissionError):
            _cap_firebase_role_to_membership(MontyRole.DIRECTOR, "BUYER")

    def test_invalid_membership_role_fails_closed(self) -> None:
        with self.assertRaises(PermissionError):
            _cap_firebase_role_to_membership(MontyRole.DIRECTOR, "UNKNOWN")

    def test_seller_is_available_without_staff_claim(self) -> None:
        self.assertEqual(_resolve_firebase_role({}, MontyRole.SELLER), MontyRole.SELLER)


class FirebaseAgencyResolutionTests(unittest.TestCase):
    AGENCY_A = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
    AGENCY_B = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"

    def test_membership_agency_is_used_when_requested_matches(self) -> None:
        memberships = [{"agency_id": self.AGENCY_A, "role": "DIRECTOR"}]
        self.assertEqual(_resolve_firebase_agency(MontyRole.DIRECTOR, self.AGENCY_A, memberships), self.AGENCY_A)

    def test_membership_agency_is_used_when_nothing_requested(self) -> None:
        memberships = [{"agency_id": self.AGENCY_A, "role": "AGENT"}]
        self.assertEqual(_resolve_firebase_agency(MontyRole.AGENT, "", memberships), self.AGENCY_A)

    def test_spoofed_agency_is_refused(self) -> None:
        memberships = [{"agency_id": self.AGENCY_A, "role": "DIRECTOR"}]
        with self.assertRaises(PermissionError):
            _resolve_firebase_agency(MontyRole.DIRECTOR, self.AGENCY_B, memberships)

    def test_pro_role_without_membership_is_refused(self) -> None:
        with self.assertRaises(PermissionError):
            _resolve_firebase_agency(MontyRole.DIRECTOR, "", [])

    def test_client_without_membership_is_confined_to_public_agency(self) -> None:
        self.assertEqual(_resolve_firebase_agency(MontyRole.BUYER, "", []), "agency-france-reseau")
        with self.assertRaises(PermissionError):
            _resolve_firebase_agency(MontyRole.BUYER, self.AGENCY_B, [])

    def test_client_with_membership_keeps_its_agency_over_public_default(self) -> None:
        memberships = [{"agency_id": self.AGENCY_A, "role": "BUYER"}]
        self.assertEqual(
            _resolve_firebase_agency(MontyRole.BUYER, "agency-france-reseau", memberships), self.AGENCY_A
        )


class FirebaseTokenVerificationTests(unittest.TestCase):
    def _verify(self, claims: dict, **settings_overrides) -> dict:
        return _verify_firebase_token_via_google(
            "header.payload.sig",
            settings=_settings(**settings_overrides),
            transport=lambda _url, _timeout: (200, claims),
        )

    def test_valid_token_is_accepted(self) -> None:
        self.assertEqual(self._verify(_claims())["sub"], "fb-uid-1")

    def test_missing_project_configuration_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self._verify(_claims(), firebase_project_id="")

    def test_foreign_audience_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self._verify(_claims(aud="attacker-project"))

    def test_foreign_issuer_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self._verify(_claims(iss="https://securetoken.google.com/attacker-project"))

    def test_missing_issuer_is_rejected(self) -> None:
        claims = _claims()
        claims.pop("iss")
        with self.assertRaises(ValueError):
            self._verify(claims)

    def test_expired_token_is_rejected(self) -> None:
        now = int(time.time())
        with self.assertRaises(ValueError):
            self._verify(_claims(iat=str(now - 3600), exp=str(now - 60)))

    def test_missing_exp_is_rejected(self) -> None:
        claims = _claims()
        claims.pop("exp")
        with self.assertRaises(ValueError):
            self._verify(claims)

    def test_missing_iat_is_rejected(self) -> None:
        claims = _claims()
        claims.pop("iat")
        with self.assertRaises(ValueError):
            self._verify(claims)

    def test_future_iat_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self._verify(_claims(iat=str(int(time.time()) + 120)))

    def test_excessive_token_lifetime_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self._verify(_claims(iat=str(int(time.time()) - 5000)))

    def test_non_numeric_time_claim_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self._verify(_claims(exp="not-a-timestamp"))


class FirebaseExchangeEndpointTests(unittest.TestCase):
    def setUp(self) -> None:
        from app.api.v1 import router as router_module
        from app.api.v1.deps import get_settings
        from app.main import app

        self.router_module = router_module
        self.app = app
        self._original_verify = router_module._verify_firebase_token_via_google
        self.app.dependency_overrides[get_settings] = lambda: _settings()
        self.addCleanup(self.app.dependency_overrides.pop, get_settings, None)
        self.addCleanup(self._restore)

    def _restore(self) -> None:
        self.router_module._verify_firebase_token_via_google = self._original_verify

    def _post(self, payload: dict) -> httpx.Response:
        transport = httpx.ASGITransport(app=self.app)

        async def _run() -> httpx.Response:
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                return await client.post("/api/v1/auth/firebase-exchange", json=payload)

        return asyncio.run(_run())

    def test_unverified_email_is_rejected(self) -> None:
        self.router_module._verify_firebase_token_via_google = lambda *_a, **_k: _claims(email_verified=False)
        response = self._post({"id_token": "x" * 40, "preferred_role": "BUYER"})
        self.assertEqual(response.status_code, 403, response.text)

    def test_missing_database_fails_closed(self) -> None:
        self.router_module._verify_firebase_token_via_google = lambda *_a, **_k: _claims()
        response = self._post({"id_token": "x" * 40, "preferred_role": "BUYER"})
        self.assertEqual(response.status_code, 503, response.text)

    def test_missing_project_configuration_returns_503(self) -> None:
        from app.api.v1.deps import get_settings

        self.app.dependency_overrides[get_settings] = lambda: _settings(firebase_project_id="")
        response = self._post({"id_token": "x" * 40, "preferred_role": "BUYER"})
        self.assertEqual(response.status_code, 503, response.text)

    def test_invalid_token_returns_401(self) -> None:
        def _raise(*_args, **_kwargs):
            raise ValueError("Jeton émis pour un autre projet Firebase (aud).")

        self.router_module._verify_firebase_token_via_google = _raise
        response = self._post({"id_token": "x" * 40, "preferred_role": "BUYER"})
        self.assertEqual(response.status_code, 401, response.text)
        self.assertNotIn(Permission.PLATFORM_ADMIN.value, response.text)


class SingleRoleResolverTests(unittest.TestCase):
    """Un seul résolveur de rôle Firebase doit subsister (réserve A-11 de la revue #100)."""

    def test_core_security_no_longer_exposes_a_second_resolver(self) -> None:
        from app.core import security

        self.assertFalse(hasattr(security, "resolve_firebase_role"))

    def test_production_resolver_never_grants_a_pro_role_to_super_admin_claim(self) -> None:
        # L'ancien doublon accordait AGENT à un claim `staff` demandant SUPER_ADMIN.
        self.assertEqual(_resolve_firebase_role({"staff": True}, MontyRole.SUPER_ADMIN), MontyRole.BUYER)

    def test_non_dict_claims_are_fail_closed(self) -> None:
        self.assertEqual(_resolve_firebase_role(None, MontyRole.SUPER_ADMIN), MontyRole.BUYER)  # type: ignore[arg-type]
        self.assertEqual(_resolve_firebase_role("nope", MontyRole.DIRECTOR), MontyRole.BUYER)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
