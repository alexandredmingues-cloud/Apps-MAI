"""Tests de non-régression sécurité (RBAC, isolation multi-tenant, SSRF, JWT).

Ces tests couvrent des failles reproduites AVANT correction :
- escalade de privilèges via invitation (ADMIN -> DIRECTOR) ;
- lecture de la facturation agence sans la permission BILLING_MANAGE ;
- prise de contrôle d'un compte existant via un code d'invitation ;
- contournement anti-SSRF par formes d'adresses IP ambiguës ;
- validation laxiste des jetons JWT.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import sys
import time
import unittest
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import load_settings  # noqa: E402
from app.core.rbac import MontyRole, Permission, TenantContext  # noqa: E402
from app.db.session import tenant_db_session  # noqa: E402
from app.core.security import (  # noqa: E402
    InputSanitizer,
    create_access_token,
    decode_access_token,
    resolve_firebase_role,
    verify_stripe_webhook_signature,
)
from app.domain.auth_and_billing import AuthService, BillingService  # noqa: E402


def _settings():
    return load_settings()


def _director_ctx() -> TenantContext:
    # Agence seedée de 10 sièges (forfait AGENCY) : permet plusieurs invitations.
    return TenantContext(user_id="usr-dir-seed", agency_id="agency-france-reseau", role=MontyRole.DIRECTOR)


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _forge_token(secret: str, payload: dict) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    h = _b64url(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p = _b64url(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(secret.encode("utf-8"), f"{h}.{p}".encode("ascii"), hashlib.sha256).digest()
    return f"{h}.{p}.{_b64url(sig)}"


class InvitePrivilegeEscalationTests(unittest.TestCase):
    def _auth_with_admin(self):
        auth = AuthService()
        settings = _settings()
        director_ctx = _director_ctx()
        admin_invite = auth.create_invite(
            director_ctx,
            target_email="admin@escalade.fr",
            target_name="Admin Escalade",
            role=MontyRole.ADMIN,
        )
        admin = auth.claim_invite(
            invite_code=admin_invite.invite_code,
            password="AdminPassword2026!",
            email="admin@escalade.fr",
            display_name="Admin Escalade",
            settings=settings,
        )
        admin_ctx = TenantContext(user_id=admin.user_id, agency_id=admin.agency_id, role=MontyRole.ADMIN)
        return auth, settings, director_ctx, admin_ctx

    def test_admin_cannot_invite_equal_or_higher_privilege_roles(self) -> None:
        auth, _settings_obj, _director_ctx_obj, admin_ctx = self._auth_with_admin()
        # ADMIN ne doit jamais pouvoir fabriquer un DIRECTOR (élévation vers
        # BILLING_MANAGE / AGENCY_MANAGE) ni un autre ADMIN.
        with self.assertRaises(PermissionError):
            auth.create_invite(
                admin_ctx,
                target_email="nouveau.dir@escalade.fr",
                target_name="Nouveau Directeur",
                role=MontyRole.DIRECTOR,
            )
        with self.assertRaises(PermissionError):
            auth.create_invite(
                admin_ctx,
                target_email="autre.admin@esclamade.fr",
                target_name="Autre Admin",
                role=MontyRole.ADMIN,
            )
        # Un rôle inférieur reste autorisé.
        invite = auth.create_invite(
            admin_ctx,
            target_email="agent.ok@escalade.fr",
            target_name="Agent OK",
            role=MontyRole.AGENT,
        )
        self.assertEqual(invite.role, MontyRole.AGENT)

    def test_director_can_invite_admin_but_never_super_admin(self) -> None:
        auth = AuthService()
        director_ctx = _director_ctx()
        invite = auth.create_invite(
            director_ctx,
            target_email="admin.legit@escalade.fr",
            target_name="Admin Légitime",
            role=MontyRole.ADMIN,
        )
        self.assertEqual(invite.role, MontyRole.ADMIN)
        with self.assertRaises(PermissionError):
            auth.create_invite(
                director_ctx,
                target_email="super@escalade.fr",
                target_name="Super",
                role=MontyRole.SUPER_ADMIN,
            )

    def test_client_roles_cannot_invite(self) -> None:
        auth = AuthService()
        for role in (MontyRole.BUYER, MontyRole.SELLER):
            ctx = TenantContext(user_id="client-1", agency_id="agency-france-reseau", role=role)
            with self.assertRaises(PermissionError):
                auth.create_invite(ctx, target_email="x@y.fr", target_name="X", role=MontyRole.AGENT)


class InviteAccountTakeoverTests(unittest.TestCase):
    def test_claim_for_existing_account_requires_that_account_password(self) -> None:
        auth = AuthService()
        settings = _settings()
        director_ctx = _director_ctx()

        first = auth.create_invite(
            director_ctx,
            target_email="victime@monty.fr",
            target_name="Victime",
            role=MontyRole.AGENT,
        )
        auth.claim_invite(
            invite_code=first.invite_code,
            password="VictimeMotDePasse2026!",
            email="victime@monty.fr",
            display_name="Victime",
            settings=settings,
        )

        second = auth.create_invite(
            director_ctx,
            target_email="victime@monty.fr",
            target_name="Victime",
            role=MontyRole.AGENT,
        )
        # Un attaquant qui obtient le code ne doit pas pouvoir s'approprier le
        # compte existant avec un mot de passe arbitraire.
        with self.assertRaises(ValueError):
            auth.claim_invite(
                invite_code=second.invite_code,
                password="MotDePasseAttaquant2026!",
                email="victime@monty.fr",
                display_name="Attaquant",
                settings=settings,
            )


class BillingAuthorizationTests(unittest.TestCase):
    def test_billing_state_requires_billing_manage_permission(self) -> None:
        billing = BillingService()
        for role in (
            MontyRole.BUYER,
            MontyRole.SELLER,
            MontyRole.AGENT,
            MontyRole.ASSISTANT,
            MontyRole.ADMIN,
        ):
            ctx = TenantContext(user_id=f"u-{role.value}", agency_id="agency-france-reseau", role=role)
            with self.assertRaises(PermissionError):
                billing.get_agency_billing(ctx)

        # DIRECTOR et SUPER_ADMIN conservent l'accès.
        billing.get_agency_billing(
            TenantContext(user_id="dir", agency_id="agency-france-reseau", role=MontyRole.DIRECTOR)
        )
        billing.get_agency_billing(
            TenantContext(user_id="root", agency_id="agency-france-reseau", role=MontyRole.SUPER_ADMIN)
        )


class FirebaseExchangeRoleTests(unittest.TestCase):
    def test_unverified_token_cannot_obtain_professional_role(self) -> None:
        for preferred in (
            MontyRole.DIRECTOR,
            MontyRole.ADMIN,
            MontyRole.AGENT,
            MontyRole.ASSISTANT,
        ):
            self.assertEqual(resolve_firebase_role({}, preferred), MontyRole.BUYER)
        self.assertEqual(resolve_firebase_role({"advisor": False}, MontyRole.DIRECTOR), MontyRole.BUYER)
        # Un client qui demande BUYER/SELLER conserve son rôle client.
        self.assertEqual(resolve_firebase_role({}, MontyRole.SELLER), MontyRole.SELLER)

    def test_advisor_claim_is_capped_at_agent(self) -> None:
        self.assertEqual(resolve_firebase_role({"advisor": True}, MontyRole.DIRECTOR), MontyRole.AGENT)
        self.assertEqual(resolve_firebase_role({"advisor": True}, MontyRole.ADMIN), MontyRole.AGENT)
        self.assertEqual(resolve_firebase_role({"advisor": True}, MontyRole.AGENT), MontyRole.AGENT)
        self.assertEqual(resolve_firebase_role({"advisor": True}, MontyRole.SELLER), MontyRole.SELLER)
        self.assertEqual(resolve_firebase_role({"advisor": True}, MontyRole.BUYER), MontyRole.BUYER)

    def test_staff_claim_never_yields_super_admin(self) -> None:
        self.assertEqual(resolve_firebase_role({"staff": True}, MontyRole.DIRECTOR), MontyRole.DIRECTOR)
        self.assertEqual(resolve_firebase_role({"staff": True}, MontyRole.SUPER_ADMIN), MontyRole.AGENT)
        self.assertEqual(resolve_firebase_role({"staff": True}, MontyRole.SELLER), MontyRole.SELLER)

    def test_non_dict_claims_are_fail_closed(self) -> None:
        self.assertEqual(resolve_firebase_role(None, MontyRole.DIRECTOR), MontyRole.BUYER)  # type: ignore[arg-type]
        self.assertEqual(resolve_firebase_role("nope", MontyRole.SUPER_ADMIN), MontyRole.BUYER)  # type: ignore[arg-type]


class TenantIsolationTests(unittest.TestCase):
    def test_tenant_context_rejects_cross_agency_access(self) -> None:
        director = TenantContext(user_id="u1", agency_id="agency-A", role=MontyRole.DIRECTOR)
        director.assert_same_agency("agency-A")
        with self.assertRaises(PermissionError):
            director.assert_same_agency("agency-B")

        buyer = TenantContext(user_id="u2", agency_id="agency-A", role=MontyRole.BUYER)
        buyer.assert_same_agency("agency-A")  # même tenant : autorisé
        with self.assertRaises(PermissionError):
            buyer.assert_same_agency("agency-B")  # autre tenant : interdit

        anonymous_agency = TenantContext(user_id="u3", agency_id="", role=MontyRole.DIRECTOR)
        with self.assertRaises(PermissionError):
            anonymous_agency.assert_same_agency("")

    def test_only_super_admin_reads_other_agency_private_notes(self) -> None:
        director_a = TenantContext(user_id="uA", agency_id="agency-A", role=MontyRole.DIRECTOR)
        director_b = TenantContext(user_id="uB", agency_id="agency-B", role=MontyRole.DIRECTOR)
        super_admin = TenantContext(user_id="root", agency_id="agency-A", role=MontyRole.SUPER_ADMIN)

        self.assertTrue(director_a.can_read_private_note("uA", "agency-A"))
        self.assertFalse(director_a.can_read_private_note("uB", "agency-B"))
        self.assertFalse(director_b.can_read_private_note("uA", "agency-A"))
        self.assertTrue(super_admin.can_read_private_note("uB", "agency-B"))


class SsrfHardeningTests(unittest.TestCase):
    def test_ambiguous_and_internal_hosts_are_rejected(self) -> None:
        blocked = [
            "http://2130706433/",
            "http://0x7f.0.0.1/",
            "http://017700000001/",
            "http://127.1/",
            "http://127.0.0.1./",
            "http://localhost./",
            "http://metadata.google.internal/",
            "http://service.local/",
            "http://service.internal/",
            "http://[::1]/",
            "http://[::ffff:127.0.0.1]/",
            "http://169.254.169.254/latest/meta-data/",
            "http://10.0.0.5/",
            "http://192.168.1.10/",
            "ftp://example.com/",
            "javascript:alert(1)",
            "",
        ]
        for url in blocked:
            self.assertEqual(
                InputSanitizer.sanitize_public_http_url(url),
                "",
                f"URL dangereuse acceptée : {url!r}",
            )

    def test_public_urls_are_preserved(self) -> None:
        for url in ("https://example.com/checkout?x=1", "http://93.184.216.34/return"):
            self.assertEqual(InputSanitizer.sanitize_public_http_url(url), url)

    def test_dns_resolution_rejects_hostname_pointing_to_private_ip(self) -> None:
        def fake_resolver(host: str) -> list[str]:
            return ["93.184.216.34"] if host == "public.example.com" else ["10.0.0.7"]

        self.assertEqual(
            InputSanitizer.sanitize_public_http_url("https://public.example.com/x", resolver=fake_resolver),
            "https://public.example.com/x",
        )
        self.assertEqual(
            InputSanitizer.sanitize_public_http_url("https://rebind.example.com/x", resolver=fake_resolver),
            "",
        )


class StripeWebhookHardeningTests(unittest.TestCase):
    def test_empty_and_oversized_payloads_are_rejected(self) -> None:
        secret = "whsec_test_secret"
        with self.assertRaises(ValueError):
            verify_stripe_webhook_signature(b"", "t=1,v1=abc", secret)
        with self.assertRaises(ValueError):
            verify_stripe_webhook_signature(b"x" * 1_000_001, "t=1,v1=abc", secret)

    def test_tampered_signature_is_rejected(self) -> None:
        now = int(time.time())
        with self.assertRaises(ValueError):
            verify_stripe_webhook_signature(
                b'{"id":"evt_1","type":"invoice.payment_succeeded"}',
                f"t={now},v1=deadbeef",
                "whsec_test_secret",
                now_fn=lambda: now,
            )


class JwtStrictnessTests(unittest.TestCase):
    def test_token_roundtrip_still_works(self) -> None:
        secret = "x" * 40
        token = create_access_token("usr-1", "agency-1", "DIRECTOR", secret)
        payload = decode_access_token(token, secret)
        self.assertEqual(payload["sub"], "usr-1")
        self.assertEqual(payload["aid"], "agency-1")

    def test_missing_identity_claims_are_rejected(self) -> None:
        secret = "x" * 40
        now = int(time.time())
        for payload in (
            {"aid": "agency-1", "role": "DIRECTOR", "iat": now, "exp": now + 3600},
            {"sub": "", "aid": "agency-1", "role": "DIRECTOR", "iat": now, "exp": now + 3600},
            {"sub": "usr-1", "aid": "", "role": "DIRECTOR", "iat": now, "exp": now + 3600},
            {"sub": "usr-1", "role": "DIRECTOR", "iat": now, "exp": now + 3600},
        ):
            with self.assertRaises(ValueError):
                decode_access_token(_forge_token(secret, payload), secret)

    def test_oversized_token_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            decode_access_token("a" * 20000, "x" * 40)


if __name__ == "__main__":
    unittest.main()


class UnprivilegedTenantRlsTests(unittest.TestCase):
    """Un rôle non privilégié ne doit jamais obtenir de capacité back-office."""

    def _ctx(self, role: MontyRole) -> TenantContext:
        return TenantContext(user_id="u-1", agency_id="agency-A", role=role)

    def test_client_roles_have_no_backoffice_permission(self) -> None:
        forbidden = [
            Permission.CRM_READ,
            Permission.CRM_WRITE,
            Permission.CRM_DELETE_RGPD,
            Permission.PRIVATE_NOTES_READ,
            Permission.PRIVATE_NOTES_WRITE,
            Permission.PROPERTY_READ,
            Permission.PROPERTY_WRITE,
            Permission.PROPERTY_MODERATE,
            Permission.MATCHING_RUN,
            Permission.ESTIMATION_RUN,
            Permission.AI_ASSISTANT_PRO,
            Permission.NEWS_PRO_READ,
            Permission.NEWS_ADMIN,
            Permission.TEAM_MANAGE,
            Permission.AUDIT_LOGS_READ,
            Permission.BILLING_MANAGE,
            Permission.AGENCY_MANAGE,
            Permission.PLATFORM_ADMIN,
        ]
        for role in (MontyRole.BUYER, MontyRole.SELLER):
            ctx = self._ctx(role)
            for permission in forbidden:
                with self.subTest(role=role.value, permission=permission.value):
                    self.assertFalse(ctx.has_permission(permission))
                    with self.assertRaises(PermissionError):
                        ctx.require_permission(permission)

    def test_assistant_cannot_access_private_notes_or_admin_capabilities(self) -> None:
        ctx = self._ctx(MontyRole.ASSISTANT)
        for permission in (
            Permission.PRIVATE_NOTES_READ,
            Permission.PRIVATE_NOTES_WRITE,
            Permission.AUDIT_LOGS_READ,
            Permission.TEAM_MANAGE,
            Permission.BILLING_MANAGE,
            Permission.AGENCY_MANAGE,
            Permission.CRM_DELETE_RGPD,
            Permission.PROPERTY_MODERATE,
            Permission.PLATFORM_ADMIN,
        ):
            with self.subTest(permission=permission.value):
                self.assertFalse(ctx.has_permission(permission))
        for permission in (
            Permission.CRM_READ,
            Permission.CRM_WRITE,
            Permission.PROPERTY_READ,
            Permission.PROPERTY_WRITE,
        ):
            self.assertTrue(ctx.has_permission(permission))

    def test_agent_admin_director_ceiling(self) -> None:
        expectations = {
            MontyRole.AGENT: {
                "forbidden": [
                    Permission.TEAM_MANAGE,
                    Permission.BILLING_MANAGE,
                    Permission.AGENCY_MANAGE,
                    Permission.AUDIT_LOGS_READ,
                    Permission.CRM_DELETE_RGPD,
                ],
                "allowed": [Permission.CRM_READ, Permission.CRM_WRITE, Permission.PRIVATE_NOTES_READ],
            },
            MontyRole.ADMIN: {
                "forbidden": [Permission.BILLING_MANAGE, Permission.AGENCY_MANAGE, Permission.PLATFORM_ADMIN],
                "allowed": [Permission.TEAM_MANAGE, Permission.AUDIT_LOGS_READ],
            },
            MontyRole.DIRECTOR: {
                "forbidden": [Permission.PLATFORM_ADMIN],
                "allowed": [
                    Permission.BILLING_MANAGE,
                    Permission.AGENCY_MANAGE,
                    Permission.TEAM_MANAGE,
                    Permission.AUDIT_LOGS_READ,
                ],
            },
        }
        for role, spec in expectations.items():
            ctx = self._ctx(role)
            for permission in spec["forbidden"]:
                with self.subTest(role=role.value, permission=permission.value):
                    self.assertFalse(ctx.has_permission(permission))
            for permission in spec["allowed"]:
                self.assertTrue(ctx.has_permission(permission))

    def test_super_admin_has_every_permission(self) -> None:
        ctx = self._ctx(MontyRole.SUPER_ADMIN)
        for permission in Permission:
            self.assertTrue(ctx.has_permission(permission))

    def test_cross_agency_context_is_rejected_for_unprivileged_roles(self) -> None:
        for role in (
            MontyRole.BUYER,
            MontyRole.SELLER,
            MontyRole.ASSISTANT,
            MontyRole.AGENT,
            MontyRole.ADMIN,
            MontyRole.DIRECTOR,
        ):
            ctx = self._ctx(role)
            ctx.assert_same_agency("agency-A")
            with self.assertRaises(PermissionError):
                ctx.assert_same_agency("agency-B")
            with self.assertRaises(PermissionError):
                TenantContext("u-2", "", role).assert_same_agency("")

    def test_private_notes_are_scoped_by_agency_and_role(self) -> None:
        self.assertFalse(self._ctx(MontyRole.BUYER).can_read_private_note("u-1", "agency-A"))
        self.assertFalse(self._ctx(MontyRole.ASSISTANT).can_read_private_note("u-1", "agency-A"))
        self.assertTrue(self._ctx(MontyRole.AGENT).can_read_private_note("u-1", "agency-A"))
        self.assertFalse(self._ctx(MontyRole.AGENT).can_read_private_note("u-2", "agency-A"))
        self.assertFalse(self._ctx(MontyRole.AGENT).can_read_private_note("u-1", "agency-B"))
        self.assertTrue(self._ctx(MontyRole.DIRECTOR).can_read_private_note("u-2", "agency-A"))
        self.assertTrue(self._ctx(MontyRole.SUPER_ADMIN).can_read_private_note("u-2", "agency-B"))


class _FakeRlsSession:
    def __init__(self, sink):
        self._sink = sink

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    def begin(self):
        outer = self

        class _Tx:
            async def __aenter__(self):
                return outer

            async def __aexit__(self, *exc):
                return False

        return _Tx()

    async def execute(self, statement, params=None):
        self._sink.append((str(statement), dict(params or {})))


class RlsContextInjectionTests(unittest.TestCase):
    def _capture(self, ctx: TenantContext):
        sink = []

        async def run():
            async with tenant_db_session(lambda: _FakeRlsSession(sink), ctx):
                pass

        asyncio.run(run())
        return sink

    def test_unprivileged_role_context_is_injected_as_signed_token(self) -> None:
        for role in (MontyRole.BUYER, MontyRole.SELLER, MontyRole.ASSISTANT):
            sink = self._capture(TenantContext("user-A", "agency-A", role))
            with self.subTest(role=role.value):
                self.assertEqual(len(sink), 1)
                statement, params = sink[0]
                self.assertIn("app.rls_context_token", statement)
                token = params["token"]
                self.assertTrue(token)
                payload = json.loads(
                    base64.urlsafe_b64decode(token.split(".")[1] + "==")
                )
                self.assertEqual(payload["sub"], "user-A")
                self.assertEqual(payload["aid"], "agency-A")
                self.assertEqual(payload["role"], role.value)
