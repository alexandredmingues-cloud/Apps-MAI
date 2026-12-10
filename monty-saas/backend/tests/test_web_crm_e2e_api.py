from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import unittest
import uuid

import psycopg
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

_TEST_DB_URL = os.environ.get("TEST_DATABASE_URL", "").strip()
_TEST_DB_URL_SYNC = os.environ.get("TEST_DATABASE_URL_SYNC", "").strip() or _TEST_DB_URL
_TEST_RLS_SECRET = "monty-web-crm-e2e-rls-secret-0123456789abcdef"
_TEST_JWT_SECRET = "monty-web-crm-e2e-jwt-secret-0123456789abcdef"


def _sync_url() -> str:
    return (
        _TEST_DB_URL_SYNC.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1)
        .replace("postgres://", "postgresql+psycopg://", 1)
    )


@unittest.skipUnless(_TEST_DB_URL, "TEST_DATABASE_URL non défini : test web CRM réel ignoré.")
class WebCrmApiE2ETests(unittest.TestCase):
    """Parcours HTTP réel : inscription, login, création, relecture, modification, isolation."""

    _ENV_KEYS = ("ENVIRONMENT", "DATABASE_URL", "DATABASE_URL_SYNC", "RLS_CONTEXT_SECRET", "JWT_SECRET")

    @classmethod
    def setUpClass(cls) -> None:
        cls._previous_env = {key: os.environ.get(key) for key in cls._ENV_KEYS}
        os.environ["ENVIRONMENT"] = "development"
        os.environ["DATABASE_URL"] = _TEST_DB_URL
        os.environ["DATABASE_URL_SYNC"] = _sync_url()
        os.environ["RLS_CONTEXT_SECRET"] = _TEST_RLS_SECRET
        os.environ["JWT_SECRET"] = _TEST_JWT_SECRET
        env = {
            **os.environ,
            "DATABASE_URL_SYNC": _sync_url(),
            "PYTHONPATH": str(BACKEND_DIR),
        }
        result = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=str(BACKEND_DIR),
            env=env,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode != 0:
            raise RuntimeError(f"alembic upgrade head a échoué:\n{result.stdout}\n{result.stderr}")
        with psycopg.connect(_sync_url().replace("postgresql+psycopg://", "postgresql://", 1)) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT to_regprocedure('public.monty_set_rls_context_secret(text)')")
                if cur.fetchone()[0] is not None:
                    cur.execute("SELECT monty_set_rls_context_secret(%s)", (_TEST_RLS_SECRET,))
            conn.commit()

    @classmethod
    def tearDownClass(cls) -> None:
        from app.db.session import _cached_session_factory

        _cached_session_factory.cache_clear()
        previous_secret = cls._previous_env.get("RLS_CONTEXT_SECRET") or cls._previous_env.get("JWT_SECRET")
        if previous_secret:
            with psycopg.connect(
                _sync_url().replace("postgresql+psycopg://", "postgresql://", 1)
            ) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT to_regprocedure('public.monty_set_rls_context_secret(text)')")
                    if cur.fetchone()[0] is not None:
                        cur.execute("SELECT monty_set_rls_context_secret(%s)", (previous_secret,))
                conn.commit()
        for key, value in cls._previous_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def setUp(self) -> None:
        from app.db.session import _cached_session_factory
        from app.main import create_app

        # Chaque TestClient possède sa propre boucle asyncio : le pool SQLAlchemy
        # ne doit jamais être réutilisé d'un test à l'autre.
        _cached_session_factory.cache_clear()
        self.client = TestClient(create_app())
        self.client.__enter__()

    def tearDown(self) -> None:
        self.client.__exit__(None, None, None)

    def _register(self, label: str) -> dict:
        suffix = uuid.uuid4().hex[:10]
        response = self.client.post(
            "/api/v1/auth/register",
            json={
                "agency_name": f"Agence E2E {label} {suffix}",
                "email": f"e2e.{label.lower()}.{suffix}@monty-test.fr",
                "password": "MontySecurePassword2026!",
                "display_name": f"Directeur {label}",
                "city": "Lyon",
            },
        )
        self.assertEqual(response.status_code, 201, response.text)
        payload = response.json()
        payload["password"] = "MontySecurePassword2026!"
        return payload

    @staticmethod
    def _headers(token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def _login(self, email: str, password: str) -> dict:
        response = self.client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_public_lead_rejects_unknown_agency_and_keeps_neutral(self) -> None:
        from app.api.v1 import deps
        from app.core.security import SlidingWindowRateLimiter

        original_limiter = deps._rate_limiter
        deps._rate_limiter = SlidingWindowRateLimiter(clock=lambda: 1000.0)
        base = {
            "lead_kind": "BUYER_CONCIERGE",
            "full_name": "Prospect Public",
            "email": "prospect.public@monty-test.fr",
            "city": "Lyon",
            "rgpd_consent_granted": True,
        }
        try:
            malformed = self.client.post(
                "/api/v1/marketplace/public-leads",
                json={**base, "agency_id": "not-a-uuid"},
            )
            self.assertEqual(malformed.status_code, 400, malformed.text)

            unknown = self.client.post(
                "/api/v1/marketplace/public-leads",
                json={**base, "agency_id": str(uuid.uuid4())},
            )
            self.assertEqual(unknown.status_code, 400, unknown.text)

            neutral = self.client.post("/api/v1/marketplace/public-leads", json=base)
            self.assertEqual(neutral.status_code, 201, neutral.text)
            body = neutral.json()
            self.assertIsNone(body["agency_id"])
            self.assertIsNone(body["crm_contact_id"])
        finally:
            deps._rate_limiter = original_limiter

    def test_jwt_is_revoked_after_account_deactivation(self) -> None:
        payload = self._register("Revoke")
        headers = self._headers(payload["access_token"])
        self.assertEqual(self.client.get("/api/v1/auth/me", headers=headers).status_code, 200)

        with psycopg.connect(_sync_url().replace("postgresql+psycopg://", "postgresql://", 1)) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE users SET is_active = false WHERE id = %s",
                    (payload["user_id"],),
                )
            conn.commit()

        me = self.client.get("/api/v1/auth/me", headers=headers)
        self.assertEqual(me.status_code, 401, me.text)
        contacts = self.client.get("/api/v1/crm/contacts", headers=headers)
        self.assertEqual(contacts.status_code, 401, contacts.text)

    def test_portal_document_upload_stores_real_bytes(self) -> None:
        suffix = uuid.uuid4().hex[:10]
        reg = self.client.post(
            "/api/v1/auth/register-client",
            json={
                "email": f"portal.upload.{suffix}@monty-test.fr",
                "password": "MontySecurePassword2026!",
                "display_name": "Client Upload",
                "role": "BUYER",
            },
        )
        self.assertEqual(reg.status_code, 201, reg.text)
        headers = self._headers(reg.json()["access_token"])
        created = self.client.post(
            "/api/v1/portal/documents",
            json={
                "title": "Accord de principe",
                "doc_category": "FINANCEMENT",
                "file_name": "accord.pdf",
                "mime_type": "application/pdf",
                "file_size_bytes": 24,
                "notes": "Test de transfert réel",
            },
            headers=headers,
        )
        self.assertEqual(created.status_code, 201, created.text)
        doc = created.json()

        upload = self.client.post(
            f"/api/v1/portal/documents/{doc['id']}/content",
            files={"file": ("accord.pdf", b"%PDF-1.4\n% monty upload\n", "application/pdf")},
            headers=headers,
        )
        self.assertEqual(upload.status_code, 200, upload.text)
        self.assertTrue(upload.json()["stored"])
        self.assertEqual(upload.json()["size_bytes"], 24)

        from app.core.config import load_settings
        from app.core.storage import ObjectStorageAdapter

        adapter = ObjectStorageAdapter(load_settings())
        stored = adapter.issue_signed_url(
            object_key=f"portal/{doc['agency_id']}/{doc['id']}-accord.pdf"
        )
        self.assertTrue(Path(stored.local_path).read_bytes().startswith(b"%PDF-1.4"))

        deleted = self.client.delete(f"/api/v1/portal/documents/{doc['id']}", headers=headers)
        self.assertEqual(deleted.status_code, 200, deleted.text)
        self.assertFalse(Path(stored.local_path).exists())
        listed = self.client.get("/api/v1/portal/documents", headers=headers)
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertNotIn(doc["id"], [item["id"] for item in listed.json()["documents"]])

    def test_portal_document_upload_rejects_other_agency_document(self) -> None:
        suffix = uuid.uuid4().hex[:10]
        owner = self.client.post(
            "/api/v1/auth/register-client",
            json={
                "email": f"portal.owner.{suffix}@monty-test.fr",
                "password": "MontySecurePassword2026!",
                "display_name": "Client Owner",
                "role": "BUYER",
            },
        )
        other = self.client.post(
            "/api/v1/auth/register-client",
            json={
                "email": f"portal.other.{suffix}@monty-test.fr",
                "password": "MontySecurePassword2026!",
                "display_name": "Client Other",
                "role": "BUYER",
            },
        )
        self.assertEqual(owner.status_code, 201, owner.text)
        self.assertEqual(other.status_code, 201, other.text)
        owner_headers = self._headers(owner.json()["access_token"])
        other_headers = self._headers(other.json()["access_token"])
        created = self.client.post(
            "/api/v1/portal/documents",
            json={"title": "Pièce privée", "file_name": "prive.pdf", "mime_type": "application/pdf"},
            headers=owner_headers,
        )
        self.assertEqual(created.status_code, 201, created.text)
        denied = self.client.post(
            f"/api/v1/portal/documents/{created.json()['id']}/content",
            files={"file": ("prive.pdf", b"%PDF-1.4 private", "application/pdf")},
            headers=other_headers,
        )
        self.assertEqual(denied.status_code, 404, denied.text)

    def test_buyer_seller_criteria_persist_after_logout_and_tenant_isolation(self) -> None:
        agency_a = self._register("Alpha")
        agency_b = self._register("Beta")
        headers_a = self._headers(agency_a["access_token"])
        headers_b = self._headers(agency_b["access_token"])

        buyer_payload = {
            "full_name": "Acquéreur E2E",
            "email": "acquereur.e2e@monty-test.fr",
            "city": "Montpellier",
            "role": "BUYER",
            "budget_euro": 350000,
            "search_criteria": {
                "sectors": ["Montpellier", "Croix d'Argent"],
                "property_types": ["APPARTEMENT"],
                "min_rooms": 3,
                "max_rooms": 5,
                "min_bedrooms": 2,
                "max_bedrooms": 4,
                "min_surface_m2": 65,
                "max_surface_m2": 120,
                "min_budget_euro": 250000,
                "max_budget_euro": 350000,
                "essential_criteria": ["Terrasse", "Parking"],
                "secondary_criteria": ["Calme"],
            },
        }
        created = self.client.post("/api/v1/crm/contacts", json=buyer_payload, headers=headers_a)
        self.assertEqual(created.status_code, 201, created.text)
        buyer = created.json()
        self.assertEqual(buyer["search_criteria"]["essential_criteria"], ["Terrasse", "Parking"])
        self.assertEqual(buyer["search_criteria"]["min_bedrooms"], 2)
        self.assertEqual(buyer["budget_euro"], 350000)

        list_a = self.client.get("/api/v1/crm/contacts", headers=headers_a)
        self.assertEqual(list_a.status_code, 200, list_a.text)
        self.assertEqual(list_a.json()["count"], 1)
        list_b = self.client.get("/api/v1/crm/contacts", headers=headers_b)
        self.assertEqual(list_b.status_code, 200, list_b.text)
        self.assertEqual(list_b.json()["count"], 0)

        # P0-1 : en mode PostgreSQL, la création d'un acquéreur compatible avec un bien du
        # parc doit produire une notification BUYER_MATCH_FOUND persistée (HTTP -> RLS -> SQL).
        property_response = self.client.post(
            "/api/v1/portfolio/properties",
            json={
                "title": "T3 Port Marianne E2E",
                "sector": "Port Marianne",
                "property_type": "Appartement",
                "price": 330000,
                "surface": 74,
                "bedrooms": 3,
                "rooms": 4,
                "dpe": "C",
            },
            headers=headers_a,
        )
        self.assertEqual(property_response.status_code, 201, property_response.text)
        matching_buyer = self.client.post(
            "/api/v1/crm/contacts",
            json={
                "full_name": "Acquéreur Matching E2E",
                "city": "Montpellier",
                "role": "BUYER",
                "budget_euro": 340000,
                "search_criteria": {
                    "sectors": ["Port Marianne"],
                    "property_types": ["APPARTEMENT"],
                    "min_rooms": 3,
                    "min_bedrooms": 2,
                    "max_budget_euro": 340000,
                },
            },
            headers=headers_a,
        )
        self.assertEqual(matching_buyer.status_code, 201, matching_buyer.text)
        notifications = self.client.get("/api/v1/notifications", headers=headers_a)
        self.assertEqual(notifications.status_code, 200, notifications.text)
        matches = [
            n
            for n in notifications.json()["notifications"]
            if n["event_type"] == "BUYER_MATCH_FOUND"
            and n["target_id"] == matching_buyer.json()["id"]
        ]
        self.assertEqual(len(matches), 1, notifications.text)
        self.assertEqual(matches[0]["link_section"], "matching")
        self.assertIn("T3 Port Marianne E2E", matches[0]["detail"])

        # Déconnexion côté client : l'ancien JWT est abandonné, puis login réel et relecture.
        logged_in = self._login(agency_a["email"], agency_a["password"])
        headers_a = self._headers(logged_in["access_token"])

        persisted = self.client.get("/api/v1/crm/contacts", headers=headers_a)
        self.assertEqual(persisted.status_code, 200, persisted.text)
        self.assertEqual(persisted.json()["count"], 2)
        persisted_buyer = next(c for c in persisted.json()["contacts"] if c["id"] == buyer["id"])
        self.assertEqual(persisted_buyer["search_criteria"]["min_budget_euro"], 250000)
        self.assertEqual(persisted_buyer["search_criteria"]["secondary_criteria"], ["Calme"])

        patched = self.client.patch(
            f"/api/v1/crm/contacts/{buyer['id']}/search-criteria",
            json={
                "search_criteria": {
                    "sectors": ["Mas Drevon"],
                    "property_types": ["APPARTEMENT"],
                    "min_rooms": 4,
                    "min_bedrooms": 3,
                    "min_budget_euro": 260000,
                    "max_budget_euro": 375000,
                    "essential_criteria": ["Terrasse"],
                    "secondary_criteria": ["Ascenseur"],
                }
            },
            headers=headers_a,
        )
        self.assertEqual(patched.status_code, 200, patched.text)
        self.assertEqual(patched.json()["search_criteria"]["min_bedrooms"], 3)
        self.assertEqual(patched.json()["budget_euro"], 375000)

        forbidden = self.client.patch(
            f"/api/v1/crm/contacts/{buyer['id']}/search-criteria",
            json={"search_criteria": {"sectors": ["Paris"]}},
            headers=headers_b,
        )
        # Contrat uniforme : contact inconnu ou hors agence => 403 (existence jamais révélée).
        self.assertEqual(forbidden.status_code, 403, forbidden.text)
        unknown = self.client.patch(
            "/api/v1/crm/contacts/00000000-0000-4000-8000-000000000000/search-criteria",
            json={"search_criteria": {"sectors": ["Paris"]}},
            headers=headers_b,
        )
        self.assertEqual(unknown.status_code, 403, unknown.text)
        invalid_criteria = self.client.patch(
            f"/api/v1/crm/contacts/{buyer['id']}/search-criteria",
            json={"search_criteria": {"min_rooms": 5, "max_rooms": 2}},
            headers=headers_a,
        )
        self.assertEqual(invalid_criteria.status_code, 400, invalid_criteria.text)
        # Contrat des leads entrants : ressource absente => 404 (aucun lead n'existe pour ce tenant).
        missing_lead = self.client.patch(
            "/api/v1/crm/public-leads/00000000-0000-4000-8000-000000000000",
            json={"status": "CONTACTED"},
            headers=headers_a,
        )
        self.assertEqual(missing_lead.status_code, 404, missing_lead.text)
        self.assertEqual(
            self.client.get("/api/v1/crm/contacts", headers=headers_b).json()["count"],
            0,
        )
        forbidden_export = self.client.get(
            f"/api/v1/crm/contacts/{buyer['id']}/rgpd-export",
            headers=headers_b,
        )
        self.assertEqual(forbidden_export.status_code, 403, forbidden_export.text)
        forbidden_note = self.client.post(
            f"/api/v1/crm/contacts/{buyer['id']}/private-notes",
            json={"content": "Tentative inter-agences"},
            headers=headers_b,
        )
        self.assertEqual(forbidden_note.status_code, 403, forbidden_note.text)
        forbidden_notes_read = self.client.get(
            f"/api/v1/crm/contacts/{buyer['id']}/private-notes",
            headers=headers_b,
        )
        self.assertEqual(forbidden_notes_read.status_code, 403, forbidden_notes_read.text)
        forbidden_exchange = self.client.post(
            f"/api/v1/crm/contacts/{buyer['id']}/exchanges",
            json={"channel": "CALL", "summary": "Tentative inter-agences"},
            headers=headers_b,
        )
        self.assertEqual(forbidden_exchange.status_code, 403, forbidden_exchange.text)

        cross_agency_create = self.client.post(
            "/api/v1/crm/contacts",
            json={"full_name": "Contact Agence Beta", "role": "LEAD"},
            headers=headers_b,
        )
        self.assertEqual(cross_agency_create.status_code, 201, cross_agency_create.text)
        self.assertEqual(
            self.client.get("/api/v1/crm/contacts", headers=headers_a).json()["count"],
            2,
        )
        self.assertEqual(
            self.client.get("/api/v1/crm/contacts", headers=headers_b).json()["count"],
            1,
        )

        seller_payload = {
            "full_name": "Vendeur E2E",
            "role": "SELLER",
            "city": "Lyon",
            "search_criteria": {
                "sector": "Croix d'Argent",
                "property_type": "APPARTEMENT",
                "rooms": 4,
                "surface_m2": 82.5,
                "asking_price_euro": 289000,
                "property_address": "Avenue de Toulouse",
                "mandate_status": "EXCLUSIF",
                "property_condition": "Rénové en 2024",
            },
        }
        seller = self.client.post("/api/v1/crm/contacts", json=seller_payload, headers=headers_a)
        self.assertEqual(seller.status_code, 201, seller.text)
        self.assertEqual(seller.json()["search_criteria"]["mandate_status"], "EXCLUSIF")
        self.assertEqual(seller.json()["search_criteria"]["property_condition"], "Rénové en 2024")

        relogged = self._login(agency_a["email"], agency_a["password"])
        seller_after_login = self.client.get(
            "/api/v1/crm/contacts",
            params={"role": "SELLER"},
            headers=self._headers(relogged["access_token"]),
        )
        self.assertEqual(seller_after_login.status_code, 200, seller_after_login.text)
        self.assertEqual(seller_after_login.json()["count"], 1)
        self.assertEqual(
            seller_after_login.json()["contacts"][0]["search_criteria"]["mandate_status"],
            "EXCLUSIF",
        )

    def test_unknown_followup_completion_returns_403(self) -> None:
        agency = self._register("Followup")
        headers = self._headers(agency["access_token"])

        missing = self.client.post(
            "/api/v1/crm/followups/00000000-0000-4000-8000-000000000000/complete",
            headers=headers,
        )
        self.assertEqual(missing.status_code, 403, missing.text)

        unauthenticated = self.client.post(
            "/api/v1/crm/followups/00000000-0000-4000-8000-000000000000/complete"
        )
        self.assertEqual(unauthenticated.status_code, 401, unauthenticated.text)


if __name__ == "__main__":
    unittest.main()
