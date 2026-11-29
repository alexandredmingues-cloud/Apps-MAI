"""Échange Firebase → JWT Monty : vérification du jeton et garde anti-élévation de rôle.

Ces assertions vivaient dans `test_v3_orchestrator_ademe_storage_redis.py` derrière un
`self.skipTest(...)` : elles importaient `_resolve_firebase_role`, supprimé lors d'une
refonte, et le test se contentait d'ignorer l'ImportError. La garde d'élévation de rôle
de l'échange Firebase n'était donc vérifiée par rien. Ce fichier teste le comportement
réel, sans aucun skip.

Seule la frontière réseau (l'appel à Google) est remplacée, par le `transport`
injectable prévu par le code de production.
"""
from __future__ import annotations

import pathlib
import sys
import unittest
from dataclasses import replace

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.v1.router import (  # noqa: E402
    FirebaseRoleDenied,
    _resolve_firebase_role,
    _verify_firebase_token_via_google,
)
from app.core.config import load_settings  # noqa: E402
from app.core.rbac import MontyRole  # noqa: E402

VALID_TOKEN = "header.payload.signature"


def _claims(**overrides) -> dict:
    base = {
        "sub": "firebase-uid-999",
        "email": "claire@monty.fr",
        "aud": "monty-prod-123",
        "exp": "9999999999",
    }
    base.update(overrides)
    return base


class FirebaseTokenVerificationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.settings = replace(load_settings(), firebase_project_id="monty-prod-123")

    def test_valid_token_returns_claims(self) -> None:
        claims = _verify_firebase_token_via_google(
            VALID_TOKEN,
            settings=self.settings,
            transport=lambda _url, _timeout: (200, _claims()),
        )
        self.assertEqual(claims["sub"], "firebase-uid-999")

    def test_token_from_another_project_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _verify_firebase_token_via_google(
                VALID_TOKEN,
                settings=self.settings,
                transport=lambda _url, _timeout: (200, _claims(aud="autre-projet")),
            )

    def test_expired_token_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _verify_firebase_token_via_google(
                VALID_TOKEN,
                settings=self.settings,
                transport=lambda _url, _timeout: (200, _claims(exp="1000000000")),
            )

    def test_token_without_subject_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _verify_firebase_token_via_google(
                VALID_TOKEN,
                settings=self.settings,
                transport=lambda _url, _timeout: (200, _claims(sub="")),
            )

    def test_http_error_from_google_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _verify_firebase_token_via_google(
                VALID_TOKEN,
                settings=self.settings,
                transport=lambda _url, _timeout: (401, {}),
            )

    def test_production_without_project_id_fails_closed(self) -> None:
        settings = replace(self.settings, environment="production", firebase_project_id="")
        with self.assertRaises(ValueError):
            _verify_firebase_token_via_google(
                VALID_TOKEN,
                settings=settings,
                transport=lambda _url, _timeout: (200, _claims()),
            )


class FireboseRoleResolutionTests(unittest.TestCase):
    def test_unprivileged_user_requesting_director_gets_buyer(self) -> None:
        role, agency = _resolve_firebase_role(_claims(), MontyRole.DIRECTOR, "agency-libre")
        self.assertEqual(role, MontyRole.BUYER)
        self.assertEqual(agency, "agency-libre")

    def test_staff_claim_with_agency_claim_unlocks_pro_role(self) -> None:
        role, agency = _resolve_firebase_role(
            _claims(advisor=True, agency_id="agency-france-reseau"),
            MontyRole.DIRECTOR,
            "agency-usurpee",
        )
        self.assertEqual(role, MontyRole.DIRECTOR)
        # L'agence vient du jeton signé, jamais du corps de la requête.
        self.assertEqual(agency, "agency-france-reseau")

    def test_staff_claim_without_agency_claim_is_refused(self) -> None:
        with self.assertRaises(FirebaseRoleDenied):
            _resolve_firebase_role(_claims(staff=True), MontyRole.ADMIN, "agency-libre")

    def test_staff_claim_does_not_grant_pro_role_when_not_requested(self) -> None:
        role, _agency = _resolve_firebase_role(_claims(staff=True), MontyRole.BUYER, "")
        self.assertEqual(role, MontyRole.BUYER)

    def test_seller_role_uses_requested_agency(self) -> None:
        role, agency = _resolve_firebase_role(_claims(), MontyRole.SELLER, "agency-vendeur")
        self.assertEqual(role, MontyRole.SELLER)
        self.assertEqual(agency, "agency-vendeur")

    def test_seller_without_agency_falls_back_to_default(self) -> None:
        role, agency = _resolve_firebase_role(_claims(), MontyRole.SELLER, "")
        self.assertEqual(role, MontyRole.SELLER)
        self.assertEqual(agency, "agency-france-reseau")


class FirebaseExchangeEndpointTests(unittest.TestCase):
    """Le parcours HTTP complet, à la frontière Google près."""

    def setUp(self) -> None:
        import os

        from fastapi.testclient import TestClient

        from app.main import create_app

        self._saved_env = dict(os.environ)
        os.environ.update(
            {
                "FIREBASE_PROJECT_ID": "monty-prod-123",
                "PLATFORM_ADMIN_USER_IDS": "",
            }
        )
        os.environ.pop("DATABASE_URL", None)
        self.client = TestClient(create_app())

    def tearDown(self) -> None:
        import os

        os.environ.clear()
        os.environ.update(self._saved_env)

    def _post(self, payload: dict, claims: dict):
        from unittest import mock

        with mock.patch(
            "app.api.v1.router._verify_firebase_token_via_google",
            return_value=claims,
        ):
            return self.client.post("/api/v1/auth/firebase-exchange", json=payload)

    def test_unprivileged_request_for_director_is_downgraded(self) -> None:
        response = self._post(
            {"id_token": VALID_TOKEN, "preferred_role": "DIRECTOR", "agency_id": "agency-libre"},
            _claims(),
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["role"], "BUYER")

    def test_staff_without_agency_claim_gets_403(self) -> None:
        response = self._post(
            {"id_token": VALID_TOKEN, "preferred_role": "DIRECTOR", "agency_id": "agency-libre"},
            _claims(staff=True),
        )
        self.assertEqual(response.status_code, 403, response.text)

    def test_staff_with_agency_claim_gets_director_and_token_is_usable(self) -> None:
        response = self._post(
            {"id_token": VALID_TOKEN, "preferred_role": "DIRECTOR", "agency_id": "agency-usurpee"},
            _claims(advisor=True, agency_id="agency-france-reseau"),
        )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["role"], "DIRECTOR")
        self.assertEqual(body["agency_id"], "agency-france-reseau")

        me = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
        self.assertEqual(me.status_code, 200, me.text)
        self.assertEqual(me.json()["role"], "DIRECTOR")
        self.assertEqual(me.json()["agency_id"], "agency-france-reseau")

    def test_invalid_agency_identifier_is_rejected(self) -> None:
        response = self._post(
            {"id_token": VALID_TOKEN, "preferred_role": "SELLER", "agency_id": "../etc/passwd"},
            _claims(),
        )
        self.assertEqual(response.status_code, 400, response.text)

    def test_rejected_token_yields_401(self) -> None:
        from unittest import mock

        with mock.patch(
            "app.api.v1.router._verify_firebase_token_via_google",
            side_effect=ValueError("Jeton Firebase/Google rejeté lors de la vérification."),
        ):
            response = self.client.post(
                "/api/v1/auth/firebase-exchange",
                json={"id_token": VALID_TOKEN, "preferred_role": "BUYER"},
            )
        self.assertEqual(response.status_code, 401, response.text)


if __name__ == "__main__":
    unittest.main()
