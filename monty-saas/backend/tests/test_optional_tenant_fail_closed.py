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
from app.db.postgres_repositories import PostgresAuthRepository  # noqa: E402
from app.main import create_app  # noqa: E402

USER_ID = "3f1c2d44-1111-4a2b-9c3d-000000000010"
AGENCY_ID = "3f1c2d44-2222-4a2b-9c3d-000000000020"

# Routes publiques consommant `get_optional_tenant` : (méthode, chemin, corps éventuel).
PUBLIC_ROUTES = [
    ("GET", "/api/v1/rnic/access-status", None),
    ("GET", "/api/v1/rnic/search", None),
    ("GET", "/api/v1/billing/rnic-pass/verify", None),
    ("GET", "/api/v1/module-flags/active", None),
    (
        "POST",
        "/api/v1/price-index/evaluate",
        {
            "agency_id": "agency-france-reseau",
            "target_ref": "t-fail-closed",
            "title": "T2 Test",
            "country_code": "FR",
            "city": "Lyon",
            "sector_label": "Lyon 3e",
            "property_kind": "Appartement",
            "asking_price_euro": 300000,
            "surface_m2": 55,
            "dpe": "C",
            "condition_label": "Bon état",
            "comparables": [],
        },
    ),
]


class OptionalTenantFailClosedTests(unittest.TestCase):
    """Un en-tête Authorization inexploitable ne doit jamais valoir anonymat."""

    def setUp(self) -> None:
        self.settings = load_settings()
        self.app = create_app()
        self.app.dependency_overrides[get_settings] = lambda: self.settings
        self.client = TestClient(self.app)
        self.addCleanup(self.app.dependency_overrides.clear)
        # Le routeur RNIC ne doit jamais atteindre la recherche si l'auth échoue.
        patcher = patch.object(
            rnic_router_module,
            "search_rnic_coproprietes",
            return_value={"count": 0, "coproprietes": []},
        )
        self.search = patcher.start()
        self.addCleanup(patcher.stop)

    def _use_session_factory(self) -> None:
        """Force la revalidation en base, comme en production avec PostgreSQL."""
        self.app.dependency_overrides[get_db_session_factory] = lambda: object()

    def _call(self, route, headers=None):
        method, path, body = route
        if method == "POST":
            return self.client.post(path, json=body, headers=headers)
        return self.client.get(path, headers=headers)

    def _token(self, *, ttl_seconds: int = 600, role: MontyRole = MontyRole.DIRECTOR) -> str:
        return create_access_token(
            subject_user_id=USER_ID,
            agency_id=AGENCY_ID,
            role=role.value,
            secret=self.settings.effective_jwt_secret,
            ttl_seconds=ttl_seconds,
        )

    def test_absence_of_header_keeps_public_access(self) -> None:
        for route in PUBLIC_ROUTES:
            with self.subTest(route=route[1]):
                res = self._call(route)
                self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(
            self.client.get("/api/v1/rnic/access-status").json()["role"], "PUBLIC"
        )
        self.assertEqual(
            self.client.get("/api/v1/module-flags/active").json()["agency_id"],
            "agency-france-reseau",
        )

    def test_non_bearer_scheme_is_rejected(self) -> None:
        for route in PUBLIC_ROUTES:
            with self.subTest(route=route[1]):
                res = self._call(route, headers={"Authorization": "Basic dXNlcjpwYXNz"})
                self.assertEqual(res.status_code, 401, res.text)
                self.assertEqual(res.headers.get("www-authenticate"), "Bearer")

    def test_empty_bearer_token_is_rejected(self) -> None:
        for value in ("Bearer", "Bearer ", "Bearer    "):
            with self.subTest(value=value):
                res = self._call(PUBLIC_ROUTES[0], headers={"Authorization": value})
                self.assertEqual(res.status_code, 401, res.text)

    def test_invalid_and_expired_tokens_are_rejected(self) -> None:
        for token in ("not-a-jwt", self._token(ttl_seconds=-60)):
            with self.subTest(token=token[:12]):
                res = self._call(
                    PUBLIC_ROUTES[0], headers={"Authorization": f"Bearer {token}"}
                )
                self.assertEqual(res.status_code, 401, res.text)
                self.assertNotIn("role", res.json())

    def test_error_payload_never_leaks_the_token(self) -> None:
        secret_looking = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ4In0.signature"
        res = self._call(
            PUBLIC_ROUTES[0], headers={"Authorization": f"Bearer {secret_looking}"}
        )
        self.assertEqual(res.status_code, 401, res.text)
        self.assertNotIn(secret_looking, res.text)
        self.assertNotIn("signature", res.text)

    def test_valid_token_still_resolves_the_tenant(self) -> None:
        self._use_session_factory()
        with patch.object(
            PostgresAuthRepository, "validate_session", new=AsyncMock(return_value=True)
        ):
            res = self._call(
                PUBLIC_ROUTES[0], headers={"Authorization": f"Bearer {self._token()}"}
            )
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["role"], "DIRECTOR")
        self.assertTrue(res.json()["free_tier_eligible"])

    def test_revoked_session_is_401_not_anonymous(self) -> None:
        self._use_session_factory()
        with patch.object(
            PostgresAuthRepository, "validate_session", new=AsyncMock(return_value=False)
        ):
            res = self._call(
                PUBLIC_ROUTES[0], headers={"Authorization": f"Bearer {self._token()}"}
            )
        self.assertEqual(res.status_code, 401, res.text)
        self.assertNotIn("role", res.json())

    def test_revalidation_error_is_503_not_anonymous(self) -> None:
        self._use_session_factory()
        with patch.object(
            PostgresAuthRepository,
            "validate_session",
            new=AsyncMock(side_effect=RuntimeError("database unavailable")),
        ):
            res = self._call(
                PUBLIC_ROUTES[0], headers={"Authorization": f"Bearer {self._token()}"}
            )
        self.assertEqual(res.status_code, 503, res.text)
        self.assertNotIn("role", res.json())

    def test_unknown_role_in_token_is_rejected(self) -> None:
        token = create_access_token(
            subject_user_id=USER_ID,
            agency_id=AGENCY_ID,
            role="ROOT",
            secret=self.settings.effective_jwt_secret,
            ttl_seconds=600,
        )
        res = self._call(PUBLIC_ROUTES[0], headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(res.status_code, 401, res.text)

    def test_production_without_database_is_503_even_with_valid_token(self) -> None:
        # Seule la configuration est substituée : `get_db_session_factory` reste la
        # vraie dépendance et doit refuser le repli mémoire en production.
        production = dataclasses.replace(
            self.settings, environment="production", jwt_secret="p" * 48
        )
        self.app.dependency_overrides[get_settings] = lambda: production
        token = create_access_token(
            subject_user_id=USER_ID,
            agency_id=AGENCY_ID,
            role=MontyRole.DIRECTOR.value,
            secret=production.effective_jwt_secret,
            ttl_seconds=600,
        )
        res = self.client.get(
            "/api/v1/rnic/access-status", headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(res.status_code, 503, res.text)


if __name__ == "__main__":
    unittest.main()
