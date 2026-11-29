"""Tests d'intégration PostgreSQL : chaîne Alembic, fonctions SECURITY DEFINER, workers RLS.

Les tests s'exécutent automatiquement si une base de test locale est joignable
(`MONTY_TEST_DATABASE_URL_SYNC`, sinon la base locale `monty_test`). Ils sont ignorés
sinon. Par sécurité, le nom de la base doit se terminer par `_test` ou contenir `_ci`.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import pathlib
import subprocess
import sys
import time
import unittest
import uuid

import httpx

import psycopg
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.workers.redis_tasks import _discover_agency_ids, _first_active_actor  # noqa: E402

STRIPE_WEBHOOK_SECRET = "whsec_integration_test_secret"


def _stripe_signature(payload: bytes, secret: str = STRIPE_WEBHOOK_SECRET) -> str:
    timestamp = int(time.time())
    digest = hmac.new(secret.encode("utf-8"), f"{timestamp}.".encode("ascii") + payload, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={digest}"

DEFAULT_SYNC_DSN = "postgresql+psycopg://monty:monty@127.0.0.1:5432/monty_test"
HEAD_REVISION = "0020_rls_service_policies"

AGENCY_A = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
AGENCY_B = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
USER_A = "cccccccc-cccc-cccc-cccc-cccccccccccc"
USER_B = "dddddddd-dddd-dddd-dddd-dddddddddddd"


def _sync_dsn() -> str:
    return os.environ.get("MONTY_TEST_DATABASE_URL_SYNC", DEFAULT_SYNC_DSN).strip()


def _psycopg_dsn() -> str:
    return _sync_dsn().replace("postgresql+psycopg://", "postgresql://").replace(
        "postgresql+asyncpg://", "postgresql://"
    )


def _async_dsn() -> str:
    dsn = _sync_dsn()
    if "+asyncpg" in dsn:
        return dsn
    return dsn.replace("postgresql+psycopg://", "postgresql+asyncpg://").replace(
        "postgresql://", "postgresql+asyncpg://", 1
    )


def _database_name() -> str:
    return _psycopg_dsn().rsplit("/", 1)[-1].split("?", 1)[0]


def _is_safe_test_target() -> bool:
    name = _database_name()
    return name.endswith("_test") or "_ci" in name or name.endswith("_test_db")


def _postgres_available() -> bool:
    if not _is_safe_test_target():
        return False
    try:
        with psycopg.connect(_psycopg_dsn(), connect_timeout=2):
            return True
    except Exception:
        return False


PG_AVAILABLE = _postgres_available()
PG_SKIP_REASON = (
    "PostgreSQL de test injoignable ou cible refusée (définir MONTY_TEST_DATABASE_URL_SYNC "
    "vers une base dont le nom finit par _test)"
)


@unittest.skipUnless(PG_AVAILABLE, PG_SKIP_REASON)
class PostgresIntegrationBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not PG_AVAILABLE:
            raise unittest.SkipTest(PG_SKIP_REASON)

    def setUp(self) -> None:
        with psycopg.connect(_psycopg_dsn(), autocommit=True) as conn:
            with conn.cursor() as cur:
                cur.execute("DROP SCHEMA IF EXISTS public CASCADE")
                cur.execute("CREATE SCHEMA public")
                cur.execute("GRANT ALL ON SCHEMA public TO PUBLIC")

    # --- helpers -----------------------------------------------------------
    def _alembic(self, *args: str) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ)
        env["DATABASE_URL_SYNC"] = _sync_dsn()
        result = subprocess.run(
            [sys.executable, "-m", "alembic", *args],
            cwd=BACKEND_DIR,
            env=env,
            capture_output=True,
            text=True,
            timeout=240,
        )
        if result.returncode != 0:
            self.fail(f"alembic {' '.join(args)} a échoué:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}")
        return result

    def _fetchall(self, sql: str, params: dict | None = None, *, as_super_admin: bool = False):
        with psycopg.connect(_psycopg_dsn()) as conn:
            with conn.cursor() as cur:
                if as_super_admin:
                    cur.execute("SELECT set_config('app.current_role', 'SUPER_ADMIN', true)")
                cur.execute(sql, params)
                rows = cur.fetchall()
            conn.commit()
            return rows

    def _execute(self, sql: str, params: dict | None = None, *, as_super_admin: bool = False):
        with psycopg.connect(_psycopg_dsn()) as conn:
            with conn.cursor() as cur:
                if as_super_admin:
                    cur.execute("SELECT set_config('app.current_role', 'SUPER_ADMIN', true)")
                cur.execute(sql, params)
                if cur.description is not None:
                    rows = cur.fetchall()
                else:
                    rows = []
            conn.commit()
            return rows

    def _seed_two_agencies(self) -> None:
        self._execute(
            """
            INSERT INTO agencies (id, name, slug, city, plan_code, subscription_status, seat_limit)
            VALUES (%(a)s, 'Agence A', 'agence-a', 'Lyon', 'AGENCY', 'ACTIVE', 10),
                   (%(b)s, 'Agence B', 'agence-b', 'Lyon', 'AGENCY', 'ACTIVE', 10)
            """,
            {"a": AGENCY_A, "b": AGENCY_B},
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO users (id, email, password_hash, display_name)
            VALUES (%(ua)s, 'directeur.a@test.fr', 'hash', 'Directeur A'),
                   (%(ub)s, 'agent.b@test.fr', 'hash', 'Agent B')
            """,
            {"ua": USER_A, "ub": USER_B},
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO agency_memberships (agency_id, user_id, role, status)
            VALUES (%(a)s, %(ua)s, 'DIRECTOR', 'ACTIVE'),
                   (%(b)s, %(ub)s, 'AGENT', 'ACTIVE')
            """,
            {"a": AGENCY_A, "ua": USER_A, "b": AGENCY_B, "ub": USER_B},
            as_super_admin=True,
        )


class AlembicUpgradePathTests(PostgresIntegrationBase):
    def test_upgrade_from_empty_database_reaches_head(self) -> None:
        self._alembic("upgrade", "head")
        (version,) = self._fetchall("SELECT version_num FROM alembic_version")[0]
        self.assertEqual(version, HEAD_REVISION)
        self.assertLessEqual(len(version), 32)

        tables = {
            row[0]
            for row in self._fetchall("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
        }
        for expected in (
            "agencies",
            "agency_memberships",
            "properties",
            "public_inbound_leads",
            "mobile_app_releases",
            "seller_pack_orders",
            "rnic_access_passes",
            "client_documents",
            "stripe_webhook_events",
        ):
            self.assertIn(expected, tables)

    def test_upgrade_from_existing_database_at_0007(self) -> None:
        self._alembic("upgrade", "0007_v2_dedup_and_kill_switch")
        self._seed_two_agencies()
        self._alembic("upgrade", "head")
        (version,) = self._fetchall("SELECT version_num FROM alembic_version")[0]
        self.assertEqual(version, HEAD_REVISION)
        (agencies,) = self._fetchall("SELECT count(*) FROM agencies", as_super_admin=True)[0]
        self.assertEqual(agencies, 2, "les données existantes doivent survivre à la migration")

    def test_upgrade_from_legacy_database_at_0004_keeps_its_version_row(self) -> None:
        self._alembic("upgrade", "0004_v2_crm_marketplace_sync")
        (version,) = self._fetchall("SELECT version_num FROM alembic_version")[0]
        self.assertEqual(version, "0004_v2_crm_marketplace_sync")
        self._alembic("upgrade", "head")
        (version,) = self._fetchall("SELECT version_num FROM alembic_version")[0]
        self.assertEqual(version, HEAD_REVISION)

    def test_downgrade_0009_restores_0008_contract_then_upgrades_back(self) -> None:
        self._alembic("upgrade", "head")
        self._seed_two_agencies()
        self._execute(
            """
            INSERT INTO public_inbound_leads (agency_id, lead_kind, email, rgpd_consent_granted)
            VALUES (%(a)s, 'VISIT_REQUEST', 'visite@test.fr', true)
            """,
            {"a": AGENCY_A},
            as_super_admin=True,
        )

        self._alembic("downgrade", "0008_portfolio_leads")

        (kind,) = self._fetchall("SELECT lead_kind FROM public_inbound_leads")[0]
        self.assertEqual(kind, "BUYER_CONCIERGE", "les lignes VISIT_REQUEST doivent être conservées et requalifiées")
        (constraint_def,) = self._fetchall(
            "SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conname = 'public_inbound_leads_lead_kind_check'"
        )[0]
        self.assertNotIn("VISIT_REQUEST", constraint_def)
        (function_body,) = self._fetchall(
            "SELECT prosrc FROM pg_proc WHERE proname = 'monty_submit_public_lead'"
        )[0]
        self.assertNotIn("agency_notifications", function_body)

        self._alembic("upgrade", "head")
        (constraint_def,) = self._fetchall(
            "SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conname = 'public_inbound_leads_lead_kind_check'"
        )[0]
        self.assertIn("VISIT_REQUEST", constraint_def)
        (function_body,) = self._fetchall(
            "SELECT prosrc FROM pg_proc WHERE proname = 'monty_submit_public_lead'"
        )[0]
        self.assertIn("agency_notifications", function_body)


class SecurityDefinerFunctionTests(PostgresIntegrationBase):
    def setUp(self) -> None:
        super().setUp()
        self._alembic("upgrade", "head")

    def test_agency_signup_creates_agency_user_and_membership(self) -> None:
        rows = self._execute(
            "SELECT user_id, agency_id FROM monty_auth_register_agency("
            "'Agence Signup', 'agence-signup', 'Lyon', 'FR', 'boss@signup.fr', 'hash', 'Boss')"
        )
        self.assertEqual(len(rows), 1)
        user_id, agency_id = rows[0]
        counts = self._fetchall(
            "SELECT (SELECT count(*) FROM agencies WHERE id = %(a)s),"
            "       (SELECT count(*) FROM agency_memberships WHERE user_id = %(u)s)",
            {"a": agency_id, "u": user_id},
            as_super_admin=True,
        )[0]
        self.assertEqual(counts, (1, 1))

    def test_public_lead_ingestion_creates_lead_contact_task_and_notification(self) -> None:
        self._execute(
            "SELECT user_id FROM monty_auth_register_agency("
            "'Agence Lead', 'agence-lead', 'Lyon', 'FR', 'boss@lead.fr', 'hash', 'Boss')"
        )
        rows = self._execute(
            "SELECT lead_id, agency_id FROM monty_submit_public_lead("
            "NULL, 'SELLER_VALUATION', 'FR', 'Marie Vendeur', 'marie@test.fr', '0600000000',"
            " 'Lyon', 250000, 2, 'TRAM', 30, '', '', '', true)"
        )
        self.assertEqual(len(rows), 1)
        counts = self._fetchall(
            """
            SELECT (SELECT count(*) FROM public_inbound_leads),
                   (SELECT count(*) FROM crm_contacts),
                   (SELECT count(*) FROM follow_up_tasks),
                   (SELECT count(*) FROM agency_notifications)
            """,
            as_super_admin=True,
        )[0]
        self.assertEqual(counts, (1, 1, 1, 1))

    def test_public_lead_supports_visit_request_kind(self) -> None:
        self._execute(
            "SELECT user_id FROM monty_auth_register_agency("
            "'Agence Visite', 'agence-visite', 'Lyon', 'FR', 'boss@visite.fr', 'hash', 'Boss')"
        )
        rows = self._execute(
            "SELECT lead_id FROM monty_submit_public_lead("
            "NULL, 'VISIT_REQUEST', 'FR', 'Paul Visite', 'paul@test.fr', '', 'Lyon',"
            " 200000, 1, 'TRAM', 30, '', 'Appartement Bellecour', '', true)"
        )
        self.assertEqual(len(rows), 1)

    def test_public_lead_requires_explicit_consent(self) -> None:
        with self.assertRaises(psycopg.errors.RaiseException):
            self._execute(
                "SELECT lead_id FROM monty_submit_public_lead("
                "NULL, 'BUYER_CONCIERGE', 'FR', 'Sans Consentement', 'no@test.fr', '', 'Lyon',"
                " 1, 1, 'TRAM', 30, '', '', '', false)"
            )

    def test_client_signup_attaches_to_existing_agency(self) -> None:
        self._execute(
            "SELECT user_id FROM monty_auth_register_agency("
            "'Agence Client', 'agence-client', 'Lyon', 'FR', 'boss@client.fr', 'hash', 'Boss')"
        )
        rows = self._execute(
            "SELECT user_id, agency_id FROM monty_auth_register_client("
            "'client@test.fr', 'hash', 'Client Test', 'BUYER', 'FR')"
        )
        self.assertEqual(len(rows), 1)
        (count,) = self._fetchall("SELECT count(*) FROM agencies", as_super_admin=True)[0]
        self.assertEqual(count, 1, "l'inscription client ne doit pas créer une agence en double")


class WorkerRlsContextTests(PostgresIntegrationBase):
    def setUp(self) -> None:
        super().setUp()
        self._alembic("upgrade", "head")
        self._seed_two_agencies()

    def _run_async(self, coro):
        engine = create_async_engine(_async_dsn())
        factory = async_sessionmaker(engine, expire_on_commit=False)

        async def wrapper():
            try:
                return await coro(factory)
            finally:
                await engine.dispose()

        return asyncio.run(wrapper())

    def test_agency_discovery_returns_all_agencies(self) -> None:
        discovered = self._run_async(lambda factory: _discover_agency_ids(factory))
        self.assertEqual(sorted(discovered), sorted([AGENCY_A, AGENCY_B]))

    def test_first_active_actor_prefers_director(self) -> None:
        actor = self._run_async(lambda factory: _first_active_actor(factory, AGENCY_A))
        self.assertIsNotNone(actor)
        assert actor is not None
        self.assertEqual(actor[1], "DIRECTOR")


class StripeWebhookContractTests(PostgresIntegrationBase):
    """Contrat du webhook Stripe : effet métier appliqué avant l'idempotence, rejeu sans double effet."""

    def setUp(self) -> None:
        super().setUp()
        self._alembic("upgrade", "head")
        os.environ["STRIPE_WEBHOOK_SECRET"] = STRIPE_WEBHOOK_SECRET
        self.addCleanup(os.environ.pop, "STRIPE_WEBHOOK_SECRET", None)

    def test_seller_pack_webhook_marks_order_paid_then_ignores_replay(self) -> None:
        from app.api.v1.deps import get_db_session_factory
        from app.db.postgres_v3_orchestrator_repository import PostgresV3OrchestratorRepository
        from app.main import app

        payload = json.dumps(
            {
                "id": "evt_seller_1",
                "type": "checkout.session.completed",
                "data": {
                    "object": {
                        "id": "cs_test_seller_1",
                        "metadata": {"order_type": "SELLER_PACK", "order_id": "ord-it-1"},
                    }
                },
            }
        ).encode("utf-8")
        signature = _stripe_signature(payload)

        async def scenario():
            engine = create_async_engine(_async_dsn())
            factory = async_sessionmaker(engine, expire_on_commit=False)
            app.dependency_overrides[get_db_session_factory] = lambda: factory
            try:
                await PostgresV3OrchestratorRepository(factory).create_seller_pack_order(
                    order_id="ord-it-1",
                    dossier_id="dos-it-1",
                    property_id="prop-it-1",
                    buyer_user_id="",
                    buyer_email="acheteur@test.fr",
                    amount_euro=29,
                    stripe_session_id="cs_test_seller_1",
                )
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                    first = await client.post(
                        "/api/v1/billing/webhooks/stripe",
                        content=payload,
                        headers={"Stripe-Signature": signature},
                    )
                    replay = await client.post(
                        "/api/v1/billing/webhooks/stripe",
                        content=payload,
                        headers={"Stripe-Signature": signature},
                    )
                return first, replay
            finally:
                app.dependency_overrides.pop(get_db_session_factory, None)
                await engine.dispose()

        first, replay = asyncio.run(scenario())
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(first.json()["status"], "processed")
        self.assertEqual(replay.status_code, 200, replay.text)
        self.assertEqual(replay.json()["status"], "duplicate_ignored")

        (order_status, events) = self._fetchall(
            "SELECT (SELECT status FROM seller_pack_orders WHERE order_id = 'ord-it-1'),"
            "       (SELECT count(*) FROM stripe_webhook_events WHERE event_id = 'evt_seller_1')"
        )[0]
        self.assertEqual(order_status, "PAID")
        self.assertEqual(events, 1)

    def test_invalid_signature_is_rejected_with_400(self) -> None:
        from app.main import app

        payload = json.dumps({"id": "evt_bad", "type": "checkout.session.completed"}).encode("utf-8")
        transport = httpx.ASGITransport(app=app)
        response = asyncio.run(_post_async(transport, payload, "t=1,v1=deadbeef"))
        self.assertEqual(response.status_code, 400)


class RlsTenantIsolationTests(PostgresIntegrationBase):
    """RLS 0020 : isolation stricte, exception de service, échec fermé sans contexte tenant."""

    APP_ROLE = "monty_app"
    RLS_TABLES = (
        "seller_pack_orders",
        "agency_memberships",
        "agency_invites",
        "rnic_access_passes",
        "stripe_webhook_events",
    )

    def setUp(self) -> None:
        super().setUp()
        self._alembic("upgrade", "head")
        self._seed_two_agencies()
        self._seed_cross_tenant_rows()
        self._grant_app_role()

    # --- helpers -----------------------------------------------------------
    def _grant_app_role(self) -> None:
        self._execute(
            f"""
            DO $$ BEGIN
              IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{self.APP_ROLE}') THEN
                CREATE ROLE {self.APP_ROLE} NOLOGIN NOSUPERUSER NOBYPASSRLS;
              END IF;
            END $$;
            """
        )
        self._execute(f"GRANT USAGE ON SCHEMA public TO {self.APP_ROLE}")
        self._execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {', '.join(self.RLS_TABLES)} TO {self.APP_ROLE}")

    def _seed_cross_tenant_rows(self) -> None:
        self._execute(
            """
            INSERT INTO agency_invites (
                agency_id, invite_code, target_email, target_name, role, invited_by_user_id, expires_at
            ) VALUES (%(b)s, 'INV-B-1', 'invite.b@test.fr', 'Invité B', 'AGENT', %(ub)s, now() + interval '7 days')
            """,
            {"b": AGENCY_B, "ub": USER_B},
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO seller_pack_orders (
                order_id, dossier_id, property_id, buyer_user_id, buyer_email, amount_euro, status, agency_id
            ) VALUES ('ord-b-1', 'dos-b-1', 'prop-b-1', %(ub)s, 'agent.b@test.fr', 29, 'PAID', %(b)s)
            """,
            {"ub": USER_B, "b": AGENCY_B},
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO rnic_access_passes (user_id, buyer_email, pass_token, stripe_session_id, amount_euro, status, expires_at)
            VALUES (%(ub)s, 'agent.b@test.fr', 'pass-b-1', 'cs_b_1', 19, 'ACTIVE', now() + interval '30 days')
            """,
            {"ub": USER_B},
            as_super_admin=True,
        )
        self._execute(
            "INSERT INTO stripe_webhook_events (event_id, event_type, agency_id) VALUES ('evt-b-1', 'invoice.paid', %(b)s)",
            {"b": AGENCY_B},
            as_super_admin=True,
        )

    def _tenant_connect(self):
        conn = psycopg.connect(_psycopg_dsn())
        cur = conn.cursor()
        cur.execute(f"SET ROLE {self.APP_ROLE}")
        return conn, cur

    def _tenant_count(self, table: str, *, agency: str = "", role: str = "AGENT", user: str = "") -> int:
        conn, cur = self._tenant_connect()
        try:
            cur.execute("SELECT set_config('app.current_agency_id', %s, true)", (agency,))
            cur.execute("SELECT set_config('app.current_user_id', %s, true)", (user,))
            cur.execute("SELECT set_config('app.current_role', %s, true)", (role,))
            cur.execute(f"SELECT count(*) FROM {table}")
            return int(cur.fetchone()[0])
        finally:
            conn.rollback()
            conn.close()

    def _tenant_insert(self, sql: str, params: dict) -> None:
        conn, cur = self._tenant_connect()
        try:
            cur.execute("SELECT set_config('app.current_agency_id', %s, true)", (AGENCY_A,))
            cur.execute("SELECT set_config('app.current_role', 'AGENT', true)")
            cur.execute(sql, params)
            conn.commit()
        finally:
            conn.close()

    # --- tests -------------------------------------------------------------
    def test_force_rls_is_enabled_on_the_five_tables(self) -> None:
        rows = dict(
            (name, (enabled, forced))
            for name, enabled, forced in self._fetchall(
                "SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class WHERE relname = ANY(%(t)s)",
                {"t": list(self.RLS_TABLES)},
            )
        )
        self.assertEqual(set(rows), set(self.RLS_TABLES))
        for table, (enabled, forced) in rows.items():
            self.assertTrue(enabled, f"{table}: RLS non activée")
            self.assertTrue(forced, f"{table}: FORCE RLS absente")

    def test_each_table_has_one_policy_per_command_with_check(self) -> None:
        rows = self._fetchall(
            "SELECT tablename, cmd, with_check FROM pg_policies WHERE tablename = ANY(%(t)s)",
            {"t": list(self.RLS_TABLES)},
        )
        for table in self.RLS_TABLES:
            cmds = {cmd for name, cmd, _ in rows if name == table}
            self.assertEqual(cmds, {"SELECT", "INSERT", "UPDATE", "DELETE"}, table)
        for table, cmd, with_check in rows:
            if cmd in ("INSERT", "UPDATE", "ALL"):
                self.assertTrue(with_check, f"{table}/{cmd}: WITH CHECK absent")

    def test_tenant_a_does_not_see_tenant_b_rows(self) -> None:
        self.assertEqual(self._tenant_count("agency_memberships", agency=AGENCY_A), 1)
        self.assertEqual(self._tenant_count("agency_invites", agency=AGENCY_A), 0)
        self.assertEqual(self._tenant_count("seller_pack_orders", agency=AGENCY_A), 0)
        self.assertEqual(self._tenant_count("rnic_access_passes", agency=AGENCY_A), 0)
        self.assertEqual(self._tenant_count("stripe_webhook_events", agency=AGENCY_A, role="DIRECTOR"), 0)

    def test_tenant_b_sees_its_own_rows(self) -> None:
        self.assertEqual(self._tenant_count("agency_invites", agency=AGENCY_B), 1)
        self.assertEqual(self._tenant_count("seller_pack_orders", agency=AGENCY_B), 1)
        self.assertEqual(self._tenant_count("rnic_access_passes", agency=AGENCY_B, user=USER_B), 1)

    def test_buyer_reads_only_its_own_seller_pack_order(self) -> None:
        self.assertEqual(self._tenant_count("seller_pack_orders", agency=AGENCY_A, user=USER_B), 1)
        self.assertEqual(self._tenant_count("seller_pack_orders", agency=AGENCY_A, user=USER_A), 0)

    def test_tenant_a_cannot_insert_rows_for_tenant_b(self) -> None:
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self._tenant_insert(
                """
                INSERT INTO agency_invites (
                    agency_id, invite_code, target_email, target_name, role, invited_by_user_id, expires_at
                ) VALUES (%(b)s, 'INV-FORGED', 'forged@test.fr', 'Forgé', 'DIRECTOR', %(ub)s, now() + interval '7 days')
                """,
                {"b": AGENCY_B, "ub": USER_B},
            )

    def test_service_role_can_write_webhook_events_and_seller_pack_orders(self) -> None:
        conn, cur = self._tenant_connect()
        try:
            cur.execute("SELECT set_config('app.current_role', 'SERVICE', true)")
            cur.execute(
                "INSERT INTO stripe_webhook_events (event_id, event_type) VALUES ('evt-service-1', 'checkout.session.completed')"
            )
            cur.execute(
                """
                INSERT INTO seller_pack_orders (order_id, dossier_id, buyer_email, status)
                VALUES ('ord-service-1', 'dos-s-1', 'acheteur@test.fr', 'PENDING_PAYMENT')
                """
            )
            cur.execute("UPDATE seller_pack_orders SET status = 'PAID' WHERE order_id = 'ord-service-1'")
            cur.execute("SELECT count(*) FROM seller_pack_orders WHERE order_id = 'ord-service-1' AND status = 'PAID'")
            self.assertEqual(int(cur.fetchone()[0]), 1)
            conn.commit()
        finally:
            conn.close()

        self.assertEqual(
            self._fetchall("SELECT status FROM seller_pack_orders WHERE order_id = 'ord-service-1'")[0][0], "PAID"
        )

    def test_without_tenant_context_reads_return_nothing(self) -> None:
        for table in self.RLS_TABLES:
            self.assertEqual(self._tenant_count(table, agency="", role=""), 0, table)

    def test_without_tenant_context_writes_are_refused(self) -> None:
        conn, cur = self._tenant_connect()
        try:
            cur.execute("SELECT set_config('app.current_role', '', true)")
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                cur.execute(
                    "INSERT INTO seller_pack_orders (order_id, dossier_id) VALUES ('ord-anon', 'dos-anon')"
                )
        finally:
            conn.rollback()
            conn.close()


class AuthFunctionsUnderForceRlsTests(PostgresIntegrationBase):
    """Les RPC SECURITY DEFINER restent fonctionnelles sous FORCE RLS, même détenues
    par un rôle non-superuser : c'est l'élévation de contexte qui les autorise."""

    APP_ROLE = "monty_app"

    def setUp(self) -> None:
        super().setUp()
        self._alembic("upgrade", "head")
        self._seed_two_agencies()
        self._execute(
            f"""
            DO $$ BEGIN
              IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{self.APP_ROLE}') THEN
                CREATE ROLE {self.APP_ROLE} NOLOGIN NOSUPERUSER NOBYPASSRLS;
              END IF;
            END $$;
            """
        )
        self._execute(f"GRANT USAGE ON SCHEMA public TO {self.APP_ROLE}")
        self._execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {self.APP_ROLE}")
        self._execute(f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {self.APP_ROLE}")

    def _run_rpc(self, sql: str, params: dict) -> list[tuple]:
        conn = psycopg.connect(_psycopg_dsn())
        try:
            with conn.cursor() as cur:
                cur.execute(f"SET ROLE {self.APP_ROLE}")
                cur.execute(sql, params)
                rows = cur.fetchall() if cur.description else []
            conn.commit()
            return rows
        finally:
            conn.close()

    def test_lookup_login_reads_memberships_as_non_superuser_owner(self) -> None:
        self._execute(f"ALTER FUNCTION monty_auth_lookup_login(citext) OWNER TO {self.APP_ROLE}")
        rows = self._run_rpc(
            "SELECT * FROM monty_auth_lookup_login(%(e)s)", {"e": "directeur.a@test.fr"}
        )
        self.assertEqual(len(rows), 1, "login : appartenance invisible sous FORCE RLS")
        self.assertEqual(str(rows[0][0]), USER_A)
        self.assertEqual(str(rows[0][6]), AGENCY_A)

    def test_claim_invite_writes_memberships_as_non_superuser_owner(self) -> None:
        self._execute(
            """
            INSERT INTO agency_invites (
                agency_id, invite_code, target_email, target_name, role, invited_by_user_id, expires_at
            ) VALUES (%(b)s, 'INV-CLAIM-1', 'nouveau.b@test.fr', 'Nouveau B', 'AGENT', %(ub)s, now() + interval '7 days')
            """,
            {"b": AGENCY_B, "ub": USER_B},
            as_super_admin=True,
        )
        self._execute(
            f"ALTER FUNCTION monty_auth_claim_invite(varchar, text, varchar) OWNER TO {self.APP_ROLE}"
        )
        rows = self._run_rpc(
            "SELECT * FROM monty_auth_claim_invite(%(c)s, %(p)s, %(n)s)",
            {"c": "INV-CLAIM-1", "p": "hash", "n": "Nouveau B"},
        )
        self.assertEqual(len(rows), 1, "claim_invite : invitation invisible sous FORCE RLS")
        self.assertEqual(str(rows[0][1]), AGENCY_B)
        (count,) = self._fetchall(
            "SELECT count(*) FROM agency_memberships WHERE agency_id = %(b)s AND user_id = %(u)s",
            {"b": AGENCY_B, "u": str(rows[0][0])},
        )[0]
        self.assertEqual(int(count), 1)

    def test_register_agency_creates_membership_as_non_superuser_owner(self) -> None:
        self._execute(
            f"ALTER FUNCTION monty_auth_register_agency(varchar, varchar, varchar, varchar, citext, text, varchar)"
            f" OWNER TO {self.APP_ROLE}"
        )
        rows = self._run_rpc(
            "SELECT * FROM monty_auth_register_agency(%(n)s, %(s)s, %(c)s, %(cc)s, %(e)s, %(p)s, %(d)s)",
            {
                "n": "Agence RLS",
                "s": "agence-rls",
                "c": "Lyon",
                "cc": "FR",
                "e": "directeur.rls@test.fr",
                "p": "hash",
                "d": "Directeur RLS",
            },
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(str(rows[0][2]), "DIRECTOR")
        (count,) = self._fetchall(
            "SELECT count(*) FROM agency_memberships WHERE agency_id = %(a)s", {"a": str(rows[0][1])}
        )[0]
        self.assertEqual(int(count), 1)


class FirebaseExchangeMembershipTests(PostgresIntegrationBase):
    """Échange Firebase : l'agence du JWT vient d'une appartenance ACTIVE, jamais du client."""

    JWT_SECRET = "firebase-membership-test-secret-0123456789"
    PROJECT_ID = "monty-it-project"

    def setUp(self) -> None:
        super().setUp()
        self._alembic("upgrade", "head")
        self._seed_two_agencies()
        from app.api.v1 import router as router_module
        from app.api.v1.deps import get_db_session_factory, get_settings
        from app.core.config import Settings
        from app.main import app

        self.router_module = router_module
        self.app = app
        self._original_verify = router_module._verify_firebase_token_via_google
        self.addCleanup(self._restore_verify)
        settings = Settings(
            environment="test",
            database_url="",
            redis_url="",
            jwt_secret=self.JWT_SECRET,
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
            firebase_project_id=self.PROJECT_ID,
        )
        app.dependency_overrides[get_settings] = lambda: settings
        self.addCleanup(app.dependency_overrides.pop, get_settings, None)

    def _restore_verify(self) -> None:
        self.router_module._verify_firebase_token_via_google = self._original_verify

    def _claims(self, email: str, **extra) -> dict:
        base = {
            "sub": f"fb-{email}",
            "email": email,
            "email_verified": "true",
            "name": email.split("@")[0],
            "aud": self.PROJECT_ID,
            "iss": f"https://securetoken.google.com/{self.PROJECT_ID}",
            "exp": str(int(time.time()) + 3600),
        }
        base.update(extra)
        return base

    def _exchange(self, claims: dict, preferred_role: str, agency_id: str) -> httpx.Response:
        self.router_module._verify_firebase_token_via_google = lambda *_a, **_k: claims
        payload = {
            "id_token": "firebase-id-token-placeholder-value",
            "preferred_role": preferred_role,
            "agency_id": agency_id,
        }
        from app.api.v1.deps import get_db_session_factory

        transport = httpx.ASGITransport(app=self.app)

        async def _post() -> httpx.Response:
            engine = create_async_engine(_async_dsn())
            factory = async_sessionmaker(engine, expire_on_commit=False)
            self.app.dependency_overrides[get_db_session_factory] = lambda: factory
            try:
                async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                    return await client.post("/api/v1/auth/firebase-exchange", json=payload)
            finally:
                self.app.dependency_overrides.pop(get_db_session_factory, None)
                await engine.dispose()

        return asyncio.run(_post())

    def _assert_token_matches(self, response: httpx.Response, *, role: str, agency: str) -> None:
        from app.core.security import decode_access_token

        body = response.json()
        self.assertEqual(body["role"], role, response.text)
        self.assertEqual(body["agency_id"], agency, response.text)
        claims = decode_access_token(body["access_token"], self.JWT_SECRET)
        self.assertEqual(claims["role"], role)
        self.assertEqual(claims["aid"], agency)

    def test_member_receives_jwt_for_its_own_agency(self) -> None:
        response = self._exchange(self._claims("directeur.a@test.fr", staff=True), "DIRECTOR", AGENCY_A)
        self.assertEqual(response.status_code, 200, response.text)
        self._assert_token_matches(response, role="DIRECTOR", agency=AGENCY_A)

    def test_advisor_member_is_capped_to_agent(self) -> None:
        response = self._exchange(self._claims("directeur.a@test.fr", advisor=True), "DIRECTOR", AGENCY_A)
        self.assertEqual(response.status_code, 200, response.text)
        self._assert_token_matches(response, role="AGENT", agency=AGENCY_A)
        self.assertNotIn("billing:manage", response.json()["permissions"])
        self.assertNotIn("agency:manage", response.json()["permissions"])

    def test_agency_spoof_by_member_is_refused(self) -> None:
        response = self._exchange(self._claims("directeur.a@test.fr", staff=True), "DIRECTOR", AGENCY_B)
        self.assertEqual(response.status_code, 403, response.text)

    def test_pro_role_without_membership_is_refused(self) -> None:
        response = self._exchange(self._claims("inconnu@test.fr", staff=True), "DIRECTOR", AGENCY_A)
        self.assertEqual(response.status_code, 403, response.text)

    def test_client_cannot_choose_another_agency(self) -> None:
        response = self._exchange(self._claims("inconnu@test.fr"), "BUYER", AGENCY_A)
        self.assertEqual(response.status_code, 403, response.text)

    def test_client_without_membership_is_confined_to_public_agency(self) -> None:
        response = self._exchange(self._claims("inconnu@test.fr"), "BUYER", "agency-france-reseau")
        self.assertEqual(response.status_code, 200, response.text)
        self._assert_token_matches(response, role="BUYER", agency="agency-france-reseau")

    def test_client_member_cannot_request_foreign_agency(self) -> None:
        response = self._exchange(self._claims("agent.b@test.fr"), "BUYER", AGENCY_A)
        self.assertEqual(response.status_code, 403, response.text)


async def _post_async(transport: httpx.ASGITransport, payload: bytes, signature: str) -> httpx.Response:
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.post(
            "/api/v1/billing/webhooks/stripe",
            content=payload,
            headers={"Stripe-Signature": signature},
        )


if __name__ == "__main__":
    unittest.main()
