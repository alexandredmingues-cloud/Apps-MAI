from __future__ import annotations

import asyncio
import pathlib
import re
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi import HTTPException  # noqa: E402

from app.api.v1 import billing_router as billing_module  # noqa: E402
from app.api.v1 import router as api_router_module  # noqa: E402
from app.core.config import load_settings  # noqa: E402
from app.core.rbac import MontyRole, Permission, ROLE_AUTHORITY, TenantContext  # noqa: E402
from app.core.security import InputSanitizer, create_access_token  # noqa: E402
from app.core.storage import ObjectStorageAdapter  # noqa: E402
from app.domain.auth_and_billing import AuthService  # noqa: E402
from app.domain.interconnections_service import InterconnectionsService  # noqa: E402
from app.domain.mobile_releases_service import MobileReleasesService  # noqa: E402
from app.domain.monty_price_index_service import monty_price_engine  # noqa: E402
from app.api.v1 import price_index_router as price_index_module  # noqa: E402

MIGRATIONS_DIR = BACKEND_DIR / "alembic" / "versions"


def _settings():
    return load_settings()


def _ctx(role: MontyRole, *, user_id: str = "usr-1", agency_id: str = "agency-france-reseau") -> TenantContext:
    return TenantContext(user_id=user_id, agency_id=agency_id, role=role)


class RoleHierarchyAndInviteTests(unittest.TestCase):
    def test_role_authority_is_strictly_ordered(self) -> None:
        self.assertGreater(ROLE_AUTHORITY[MontyRole.SUPER_ADMIN], ROLE_AUTHORITY[MontyRole.DIRECTOR])
        self.assertGreater(ROLE_AUTHORITY[MontyRole.DIRECTOR], ROLE_AUTHORITY[MontyRole.ADMIN])
        self.assertGreater(ROLE_AUTHORITY[MontyRole.ADMIN], ROLE_AUTHORITY[MontyRole.AGENT])

    def test_admin_cannot_invite_director_but_director_can(self) -> None:
        svc = AuthService()
        admin = _ctx(MontyRole.ADMIN)
        director = _ctx(MontyRole.DIRECTOR)

        with self.assertRaises(PermissionError):
            svc.create_invite(admin, target_email="boss@example.com", target_name="Boss", role=MontyRole.DIRECTOR)

        inv = svc.create_invite(director, target_email="boss@example.com", target_name="Boss", role=MontyRole.DIRECTOR)
        self.assertEqual(inv.role, MontyRole.DIRECTOR)

        with self.assertRaises(PermissionError):
            svc.create_invite(director, target_email="root@example.com", target_name="Root", role=MontyRole.SUPER_ADMIN)

    def test_agent_cannot_invite_anyone(self) -> None:
        svc = AuthService()
        with self.assertRaises(PermissionError):
            svc.create_invite(_ctx(MontyRole.AGENT), target_email="x@example.com", target_name="X", role=MontyRole.AGENT)


class FirebaseExchangeTests(unittest.IsolatedAsyncioTestCase):
    async def _exchange(self, claims: dict, *, role: MontyRole, agency_id: str = "agency-other"):
        body = api_router_module.FirebaseExchangeRequest(
            id_token="a" * 32, preferred_role=role, agency_id=agency_id
        )
        request = SimpleNamespace(client=SimpleNamespace(host="203.0.113.7"), headers={})
        with patch.object(api_router_module, "_verify_firebase_token_via_google", return_value=claims):
            return await api_router_module.exchange_firebase_session(body, request, settings=_settings())

    async def test_staff_claim_does_not_crash_and_uses_claimed_agency(self) -> None:
        # Régression : `MontyRole.ADMIN_STAFF` n'existe pas -> AttributeError/500 avant correction.
        claims = {"sub": "fb-uid-1", "email": "advisor@example.com", "staff": True, "agency_id": "agency-owned"}
        for role in (MontyRole.AGENT, MontyRole.DIRECTOR, MontyRole.ADMIN):
            res = await self._exchange(claims, role=role)
            self.assertEqual(res.role, role)
            # L'agence provient du jeton signé, pas du corps de la requête.
            self.assertEqual(res.agency_id, "agency-owned")

    async def test_staff_claim_without_agency_is_refused(self) -> None:
        claims = {"sub": "fb-uid-2", "email": "advisor@example.com", "advisor": True}
        with self.assertRaises(HTTPException) as raised:
            await self._exchange(claims, role=MontyRole.DIRECTOR)
        self.assertEqual(raised.exception.status_code, 403)

    async def test_non_staff_user_cannot_escalate_to_pro_role(self) -> None:
        claims = {"sub": "fb-uid-3", "email": "buyer@example.com"}
        res = await self._exchange(claims, role=MontyRole.DIRECTOR, agency_id="agency-france-reseau")
        self.assertEqual(res.role, MontyRole.BUYER)

    async def test_invalid_agency_identifier_is_rejected(self) -> None:
        claims = {"sub": "fb-uid-4", "email": "buyer@example.com"}
        with self.assertRaises(HTTPException) as raised:
            await self._exchange(claims, role=MontyRole.BUYER, agency_id="agency; DROP TABLE users")
        self.assertEqual(raised.exception.status_code, 400)


class MobileReleaseAuthorizationTests(unittest.TestCase):
    def test_tenant_director_cannot_manage_global_apk(self) -> None:
        svc = MobileReleasesService()
        with self.assertRaises(PermissionError):
            svc.admin_list_releases(_ctx(MontyRole.DIRECTOR))
        with self.assertRaises(PermissionError):
            svc.admin_update_release(_ctx(MontyRole.DIRECTOR), release_id="rel-x", is_published=False)

    def test_platform_admin_permission_required(self) -> None:
        self.assertTrue(_ctx(MontyRole.SUPER_ADMIN).has_permission(Permission.PLATFORM_ADMIN))
        for role in (MontyRole.DIRECTOR, MontyRole.ADMIN, MontyRole.AGENT):
            self.assertFalse(_ctx(role).has_permission(Permission.PLATFORM_ADMIN))


class SellerPackOrderIsolationTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        billing_module._seller_pack_orders.clear()
        self.settings = _settings()

    def tearDown(self) -> None:
        billing_module._seller_pack_orders.clear()

    async def test_verify_hides_dossier_from_non_owner(self) -> None:
        billing_module._seller_pack_orders["sp_owner"] = {
            "order_id": "sp_owner",
            "dossier_id": "dossier-secret-42",
            "buyer_user_id": "usr-owner",
            "buyer_email": "owner@example.com",
            "status": "PAID",
            "stripe_session_id": "cs_test_owner",
        }
        res = await billing_module.verify_seller_pack_order(
            order_id="sp_owner", session_id="", authorization=None, settings=self.settings, sf=None
        )
        self.assertTrue(res["paid"])
        self.assertEqual(res["dossier_id"], "")

    async def test_verify_reveals_dossier_to_authenticated_owner(self) -> None:
        billing_module._seller_pack_orders["sp_owner2"] = {
            "order_id": "sp_owner2",
            "dossier_id": "dossier-secret-7",
            "buyer_user_id": "usr-owner2",
            "buyer_email": "owner2@example.com",
            "status": "PAID",
            "stripe_session_id": "cs_test_owner2",
        }
        token = create_access_token(
            subject_user_id="usr-owner2",
            agency_id="agency-france-reseau",
            role="BUYER",
            secret=self.settings.effective_jwt_secret,
        )
        res = await billing_module.verify_seller_pack_order(
            order_id="sp_owner2",
            session_id="",
            authorization=f"Bearer {token}",
            settings=self.settings,
            sf=None,
        )
        self.assertEqual(res["dossier_id"], "dossier-secret-7")

    async def test_verify_reveals_dossier_with_matching_stripe_session(self) -> None:
        billing_module._seller_pack_orders["sp_owner3"] = {
            "order_id": "sp_owner3",
            "dossier_id": "dossier-secret-9",
            "buyer_user_id": "",
            "buyer_email": "owner3@example.com",
            "status": "PAID",
            "stripe_session_id": "cs_test_owner3",
        }
        res = await billing_module.verify_seller_pack_order(
            order_id="sp_owner3", session_id="cs_test_owner3", authorization=None, settings=self.settings, sf=None
        )
        self.assertEqual(res["dossier_id"], "dossier-secret-9")

    async def test_checkout_refuses_to_reuse_another_buyers_order_id(self) -> None:
        billing_module._seller_pack_orders["sp_taken"] = {
            "order_id": "sp_taken",
            "dossier_id": "dossier-1",
            "buyer_user_id": "usr-victim",
            "buyer_email": "victim@example.com",
            "status": "PENDING_PAYMENT",
            "stripe_session_id": "cs_test_victim",
        }
        body = billing_module.SellerPackCheckoutRequest(
            dossier_id="dossier-2",
            property_id="prop-1",
            order_id="sp_taken",
            buyer_email="attacker@example.com",
            success_url="https://example.com/ok",
            cancel_url="https://example.com/cancel",
        )
        token = create_access_token(
            subject_user_id="usr-attacker",
            agency_id="agency-france-reseau",
            role="SELLER",
            secret=self.settings.effective_jwt_secret,
        )
        with self.assertRaises(HTTPException) as raised:
            await billing_module.create_seller_pack_checkout(
                body,
                authorization=f"Bearer {token}",
                settings=self.settings,
                sf=None,
            )
        self.assertEqual(raised.exception.status_code, 409)

    async def test_checkout_refuses_paid_order_id_even_for_same_buyer(self) -> None:
        billing_module._seller_pack_orders["sp_paid"] = {
            "order_id": "sp_paid",
            "dossier_id": "dossier-3",
            "buyer_user_id": "usr-same",
            "buyer_email": "same@example.com",
            "status": "PAID",
            "stripe_session_id": "cs_test_paid",
        }
        body = billing_module.SellerPackCheckoutRequest(
            dossier_id="dossier-3",
            property_id="prop-1",
            order_id="sp_paid",
            buyer_email="same@example.com",
            success_url="https://example.com/ok",
            cancel_url="https://example.com/cancel",
        )
        token = create_access_token(
            subject_user_id="usr-same",
            agency_id="agency-france-reseau",
            role="SELLER",
            secret=self.settings.effective_jwt_secret,
        )
        with self.assertRaises(HTTPException) as raised:
            await billing_module.create_seller_pack_checkout(
                body,
                authorization=f"Bearer {token}",
                settings=self.settings,
                sf=None,
            )
        self.assertEqual(raised.exception.status_code, 409)


class StoragePathTraversalTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name) / "uploads"
        self.root.mkdir(parents=True, exist_ok=True)
        self.adapter = ObjectStorageAdapter(_settings(), local_root=self.root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_traversal_into_sibling_prefix_dir_is_rejected(self) -> None:
        # L'ancien contrôle `str.startswith(root)` laissait passer `/…/uploads-vilain` (CWE-22).
        with self.assertRaises(ValueError):
            self.adapter.issue_signed_url(object_key="portal/a/doc-x/../../../../uploads-vilain/x")
        with self.assertRaises(ValueError):
            self.adapter.put_bytes(object_key="portal/a/../../../../uploads-vilain/x", raw_bytes=b"x")

    def test_absolute_and_dotdot_keys_are_rejected(self) -> None:
        for key in ("portal/../../etc/passwd", "..\\..\\windows\\x", "portal/.."):
            with self.assertRaises(ValueError, msg=key):
                self.adapter.issue_signed_url(object_key=key)
        # Une clé absolument préfixée d'un `/` est normalisée sous la racine, jamais hors de celle-ci.
        info = self.adapter.issue_signed_url(object_key="/etc/passwd")
        self.assertTrue(pathlib.Path(info.local_path).is_relative_to(self.root.resolve()))

    def test_legitimate_key_stays_inside_root(self) -> None:
        info = self.adapter.issue_signed_url(object_key="portal/agency-1/doc-1-bail.pdf")
        self.assertTrue(pathlib.Path(info.local_path).is_relative_to(self.root.resolve()))

    def test_file_name_sanitizer_strips_path_components(self) -> None:
        self.assertEqual(InputSanitizer.safe_file_name("../../etc/passwd"), "passwd")
        self.assertEqual(InputSanitizer.safe_file_name("C:\\temp\\bail signé.pdf"), "bail_signe.pdf")
        self.assertEqual(InputSanitizer.safe_file_name(".."), "document")
        self.assertNotIn("/", InputSanitizer.safe_file_name("a/b/c.pdf"))

    def test_client_document_creation_sanitizes_file_name(self) -> None:
        svc = InterconnectionsService()
        doc = svc.add_client_document(
            _ctx(MontyRole.BUYER, user_id="usr-buyer"),
            title="Bail",
            doc_category="BAIL",
            file_name="../../../../etc/passwd",
        )
        self.assertNotIn("..", doc.file_name)
        self.assertNotIn("/", doc.file_name)
        self.assertEqual(doc.file_name, "passwd")


class PriceIndexWriteIsolationTests(unittest.IsolatedAsyncioTestCase):
    """`POST /price-index/evaluate` acceptait un `agency_id` arbitraire sans authentification :
    écriture d'historique, et lecture de seuils, dans l'agence d'un tiers."""

    AGENCY_A = "aaaaaaaa-1111-4111-8111-111111111111"
    AGENCY_B = "bbbbbbbb-2222-4222-8222-222222222222"

    def setUp(self) -> None:
        self.settings = _settings()
        monty_price_engine._history.clear()

    def tearDown(self) -> None:
        monty_price_engine._history.clear()

    def _body(self, agency_id: str):
        return price_index_module.PriceIndexEvaluateRequest(
            agency_id=agency_id, city="Lyon", asking_price_euro=250000, surface_m2=60
        )

    def _token(self, user_id: str, agency_id: str, role: str) -> str:
        return create_access_token(
            subject_user_id=user_id,
            agency_id=agency_id,
            role=role,
            secret=self.settings.effective_jwt_secret,
        )

    def _history_count(self, agency_id: str) -> int:
        return len(monty_price_engine.list_history(_ctx(MontyRole.DIRECTOR, agency_id=agency_id)))

    async def test_anonymous_caller_cannot_write_agency_history(self) -> None:
        await price_index_module.evaluate_monty_price_index(
            self._body(self.AGENCY_A), authorization=None, settings=self.settings, sf=None
        )
        self.assertEqual(self._history_count(self.AGENCY_A), 0)

    async def test_authenticated_agent_of_the_agency_can_record_history(self) -> None:
        token = self._token("usr-agent", self.AGENCY_A, "AGENT")
        await price_index_module.evaluate_monty_price_index(
            self._body(self.AGENCY_A), authorization=f"Bearer {token}", settings=self.settings, sf=None
        )
        self.assertEqual(self._history_count(self.AGENCY_A), 1)

    async def test_cross_agency_token_cannot_write_other_agency_history(self) -> None:
        token = self._token("usr-agent-b", self.AGENCY_B, "AGENT")
        await price_index_module.evaluate_monty_price_index(
            self._body(self.AGENCY_A), authorization=f"Bearer {token}", settings=self.settings, sf=None
        )
        self.assertEqual(self._history_count(self.AGENCY_A), 0)
        self.assertEqual(self._history_count(self.AGENCY_B), 0)

    async def test_buyer_role_does_not_write_history(self) -> None:
        token = self._token("usr-buyer", self.AGENCY_A, "BUYER")
        await price_index_module.evaluate_monty_price_index(
            self._body(self.AGENCY_A), authorization=f"Bearer {token}", settings=self.settings, sf=None
        )
        self.assertEqual(self._history_count(self.AGENCY_A), 0)


class MigrationRlsCoverageTests(unittest.TestCase):
    @staticmethod
    def _all_sql() -> str:
        return "\n".join(p.read_text(encoding="utf-8") for p in sorted(MIGRATIONS_DIR.glob("*.sql")))

    def test_every_tenant_scoped_table_has_forced_rls(self) -> None:
        sql = self._all_sql()
        tenant_tables = [
            "agencies",
            "agency_memberships",
            "agency_invites",
            "crm_contacts",
            "advisor_private_notes",
            "contact_exchanges",
            "follow_up_tasks",
            "buyer_dossiers",
            "properties",
            "dvf_valuations",
            "visits",
            "offers",
            "seller_dossiers",
            "seller_documents",
            "ai_usage_logs",
            "audit_logs",
            "agent_execution_logs",
            "scout_proposals",
            "pre_etat_date_dossiers",
            "authorized_listing_feeds",
            "authorized_feed_items",
            "public_inbound_leads",
            "agency_notary_contacts",
            "notary_transmissions",
            "agency_notifications",
            "agency_feature_flags",
            "client_portal_favorites",
            "client_documents",
            "monty_ai_memories",
            "monty_ai_conversations",
            "monty_ai_pending_actions",
            "monty_ai_audit_events",
            "agency_module_flags",
            "lead_keyword_rules",
            "monty_price_index_configs",
            "monty_price_index_history",
            "user_news_preferences",
            "user_news_bookmarks",
            "news_sources",
            "news_articles",
            "rnic_access_passes",
            "seller_pack_orders",
        ]
        for table in tenant_tables:
            self.assertIn(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;", sql, table)
            self.assertIn(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY;", sql, table)

    def test_payment_and_pass_tables_are_not_left_unprotected(self) -> None:
        sql = (MIGRATIONS_DIR / "0013_rls_hardening_service_sessions.sql").read_text(encoding="utf-8")
        for table in ("rnic_access_passes", "seller_pack_orders"):
            self.assertIn(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;", sql)
            self.assertIn(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY;", sql)
            self.assertIn(f"CREATE POLICY tenant_isolation_", sql)
        self.assertIn("'SERVICE'", sql)

    def test_uuid_context_helpers_are_defensive(self) -> None:
        sql = (MIGRATIONS_DIR / "0013_rls_hardening_service_sessions.sql").read_text(encoding="utf-8")
        self.assertIn("CREATE OR REPLACE FUNCTION monty_current_agency_id()", sql)
        self.assertIn("CREATE OR REPLACE FUNCTION monty_current_user_id()", sql)
        self.assertNotIn("NULLIF(current_setting('app.current_agency_id', true), '')::uuid", sql)
        self.assertIn("~* '^[0-9a-f]{8}", sql)


if __name__ == "__main__":
    unittest.main()


class ApkUploadGuardTests(unittest.TestCase):
    """Un upload non borné saturait la mémoire du worker (corps complet bufferisé)."""

    def test_size_guard_rejects_oversized_payload(self) -> None:
        from app.api.v1 import mobile_releases_router as apk_module

        import dataclasses

        settings = dataclasses.replace(_settings(), max_apk_bytes=1024)
        apk_module._assert_apk_size(1024, settings)  # limite exacte acceptée
        with self.assertRaises(HTTPException) as raised:
            apk_module._assert_apk_size(1025, settings)
        self.assertEqual(raised.exception.status_code, 413)

    def test_base64_field_is_bounded(self) -> None:
        from app.api.v1 import mobile_releases_router as apk_module

        metadata = apk_module.UploadApkBase64Request.model_fields["content_base64"].metadata
        limits = {getattr(item, "max_length", None) for item in metadata if hasattr(item, "max_length")}
        self.assertEqual(limits, {apk_module.APK_BASE64_MAX_LENGTH})

    def test_apk_file_name_is_sanitized(self) -> None:
        from app.domain.mobile_releases_service import MobileReleasesService

        self.assertEqual(
            InputSanitizer.safe_file_name("C:\\temp\\monty apk final.apk"),
            "monty_apk_final.apk",
        )
        self.assertNotIn("..", InputSanitizer.safe_file_name("../../monty.apk"))
        self.assertIsNotNone(MobileReleasesService)
