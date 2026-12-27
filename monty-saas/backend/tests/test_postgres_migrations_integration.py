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
import re
import subprocess
import sys
import time
import unittest
import urllib.parse
import uuid

import httpx

import psycopg
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import load_settings  # noqa: E402
from app.core.security import create_access_token  # noqa: E402
from app.db.postgres_v2_ops_repository import PostgresV2OpsRepository  # noqa: E402
from app.workers.redis_tasks import _discover_agency_ids, _first_active_actor  # noqa: E402

STRIPE_WEBHOOK_SECRET = "whsec_integration_test_secret"


def _stripe_signature(payload: bytes, secret: str = STRIPE_WEBHOOK_SECRET) -> str:
    timestamp = int(time.time())
    digest = hmac.new(secret.encode("utf-8"), f"{timestamp}.".encode("ascii") + payload, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={digest}"

DEFAULT_SYNC_DSN = "postgresql+psycopg://monty:monty@127.0.0.1:5432/monty_test"
HEAD_REVISION = "0044_monty_ai_identity_gate"
PUBLIC_AGENCY_FR = "00000000-0000-0000-0000-0000000000c1"
PUBLIC_AGENCY_PT = "00000000-0000-0000-0000-0000000000c2"

AGENCY_A = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
AGENCY_B = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
USER_A = "cccccccc-cccc-cccc-cccc-cccccccccccc"
USER_B = "dddddddd-dddd-dddd-dddd-dddddddddddd"
USER_ADMIN = "eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee"
USER_AGENT = "f0f0f0f0-f0f0-f0f0-f0f0-f0f0f0f0f0f0"
USER_BUYER = "b1b1b1b1-b1b1-b1b1-b1b1-b1b1b1b1b1b1"
USER_BUYER2 = "b2b2b2b2-b2b2-b2b2-b2b2-b2b2b2b2b2b2"
USER_SELLER = "b3b3b3b3-b3b3-b3b3-b3b3-b3b3b3b3b3b3"
USER_ASSISTANT = "c3c3c3c3-c3c3-c3c3-c3c3-c3c3c3c3c3c3"

TEST_RLS_SECRET = "monty-test-rls-context-secret-0123456789abcdef"
os.environ["RLS_CONTEXT_SECRET"] = TEST_RLS_SECRET
os.environ["JWT_SECRET"] = "monty-test-jwt-secret-0123456789abcdefghij"

INVITE_B_CODE = "INV-B-1-plaintext-code"
INVITE_DIRECTOR_CODE = "INV-DIR-A-1-plaintext-code"
INVITE_SELF_CODE = "INV-SELF-A-1-plaintext-code"


def _code_hash(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def _run_async(coro):
    """Exécute une coroutine dans une boucle neuve (les moteurs SQLAlchemy sont mis en cache)."""
    from app.db.session import _cached_session_factory

    _cached_session_factory.cache_clear()
    return asyncio.run(coro)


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
        if args and args[0] == "upgrade":
            self._provision_rls_secret()
        return result

    def _provision_rls_secret(self) -> None:
        """Provisionne le secret HMAC sous le rôle propriétaire dédié."""
        with psycopg.connect(_psycopg_dsn()) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT to_regprocedure('public.monty_set_rls_context_secret(text)')")
                if cur.fetchone()[0] is None:
                    return
                cur.execute("SET ROLE monty_auth")
                cur.execute("SELECT current_user, session_user")
                effective_role, login_role = cur.fetchone()
                self.assertEqual(effective_role, "monty_auth")
                self.assertEqual(login_role, conn.info.user)
                cur.execute("SELECT monty_set_rls_context_secret(%s)", (TEST_RLS_SECRET,))
            conn.commit()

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


class DvfGeospatialRepositoryTests(PostgresIntegrationBase):
    def setUp(self) -> None:
        super().setUp()
        self._alembic("upgrade", "head")

    def test_near_query_uses_real_distance_and_filters(self) -> None:
        self._execute(
            """
            INSERT INTO dvf_mutations_cache
              (mutation_id, sector_code, date_mutation, year, price_euro, surface_m2, property_type,
               distance_meters, latitude, longitude, source)
            VALUES
              ('near-1', '69003', '2026-06-01', 2026, 400000, 80, 'Appartement', 0, 45.7649, 4.8357, 'dvf_cache_geo'),
              ('near-2', '69003', '2026-05-01', 2026, 320000, 70, 'Appartement', 0, 45.7685, 4.8357, 'dvf_cache_geo'),
              ('far-1', '69003', '2026-04-01', 2026, 400000, 80, 'Appartement', 0, 45.9000, 4.8357, 'dvf_cache_geo'),
              ('old-1', '69003', '2020-01-01', 2020, 300000, 80, 'Appartement', 0, 45.7649, 4.8357, 'dvf_cache_geo'),
              ('terrain-1', '69003', '2026-06-01', 2026, 200000, 500, 'Terrain', 0, 45.7649, 4.8357, 'dvf_cache_geo'),
              ('house-1', '69003', '2026-06-01', 2026, 500000, 120, 'Maison', 0, 45.7649, 4.8357, 'dvf_cache_geo')
            """
        )

        async def scenario() -> tuple[list, list]:
            engine = create_async_engine(_async_dsn(), pool_pre_ping=True)
            sf = async_sessionmaker(engine, expire_on_commit=False)
            repo = PostgresV2OpsRepository(sf)
            try:
                near = await repo.list_dvf_comparables_near(
                    latitude=45.7640,
                    longitude=4.8357,
                    radius_m=2500,
                    max_age_months=24,
                    property_type="Appartement",
                    surface_min_m2=60,
                    surface_max_m2=110,
                )
                sector = await repo.list_dvf_comparables_by_sector(
                    sector_code="69003",
                    max_age_months=24,
                    property_type="Appartement",
                    surface_min_m2=60,
                    surface_max_m2=110,
                )
                return near, sector
            finally:
                await engine.dispose()

        near, sector = asyncio.run(scenario())
        self.assertEqual({c.mutation_id for c in near}, {"near-1", "near-2"})
        self.assertTrue(all(c.distance_meters <= 2500 for c in near))
        self.assertEqual(near[0].source, "dvf_cache_geo")
        self.assertGreater(near[0].distance_meters, 0)
        self.assertEqual({c.mutation_id for c in sector}, {"near-1", "near-2", "far-1"})
        self.assertTrue(all(c.source == "dvf_cache_geo" for c in sector))


class SignedRlsResidualPolicyTests(PostgresIntegrationBase):
    """Les policies historiques ne doivent plus accepter un GUC agence falsifié."""

    def setUp(self) -> None:
        super().setUp()
        self._alembic("upgrade", "head")
        self._seed_two_agencies()
        self._execute(
            """
            INSERT INTO monty_price_index_configs (agency_id)
            VALUES (%(a)s), (%(b)s)
            """,
            {"a": AGENCY_A, "b": AGENCY_B},
            as_super_admin=True,
        )

    def test_raw_agency_guc_cannot_switch_signed_tenant(self) -> None:
        token = create_access_token(
            subject_user_id=USER_A,
            agency_id=AGENCY_A,
            role="DIRECTOR",
            secret=TEST_RLS_SECRET,
            ttl_seconds=300,
        )
        with psycopg.connect(_psycopg_dsn()) as conn:
            with conn.cursor() as cur:
                cur.execute("SET ROLE monty_app")
                cur.execute(
                    "SELECT set_config('app.rls_context_token', %s, true)",
                    (token,),
                )
                # Tentative de falsification vers l'agence B : la policy doit ignorer ce GUC.
                cur.execute(
                    "SELECT set_config('app.current_agency_id', %s, true)",
                    (AGENCY_B,),
                )
                cur.execute(
                    "SELECT agency_id::text FROM monty_price_index_configs ORDER BY agency_id"
                )
                self.assertEqual(cur.fetchall(), [(AGENCY_A,)])

                # Sans jeton HMAC, le GUC brut seul doit échouer en mode fermé.
                cur.execute("SELECT set_config('app.rls_context_token', '', true)")
                cur.execute("SELECT agency_id::text FROM monty_price_index_configs")
                self.assertEqual(cur.fetchall(), [])


class AlembicUpgradePathTests(PostgresIntegrationBase):
    def test_rls_secret_is_owned_and_provisioned_only_by_monty_auth(self) -> None:
        self._alembic("upgrade", "head")
        with psycopg.connect(_psycopg_dsn(), autocommit=True) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT pg_get_userbyid(p.proowner),
                           has_function_privilege('monty_app', p.oid, 'EXECUTE'),
                           has_function_privilege('monty_service', p.oid, 'EXECUTE')
                    FROM pg_proc p
                    WHERE p.oid = to_regprocedure('public.monty_set_rls_context_secret(text)')
                    """
                )
                owner, app_can_execute, service_can_execute = cur.fetchone()
                self.assertEqual(owner, "monty_auth")
                self.assertFalse(app_can_execute)
                self.assertFalse(service_can_execute)

                # Le rôle d'administration doit assumer explicitement le propriétaire.
                cur.execute("SET ROLE monty_auth")
                cur.execute("SELECT monty_set_rls_context_secret(%s)", (TEST_RLS_SECRET,))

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

        columns = {
            row[0]
            for row in self._fetchall(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = 'public' AND table_name = 'crm_contacts'"
            )
        }
        self.assertIn("search_criteria", columns)

    def test_upgrade_from_existing_database_at_0007(self) -> None:
        self._alembic("upgrade", "0007_v2_dedup_and_kill_switch")
        self._seed_two_agencies()
        self._alembic("upgrade", "head")
        (version,) = self._fetchall("SELECT version_num FROM alembic_version")[0]
        self.assertEqual(version, HEAD_REVISION)
        agencies = self._fetchall(
            "SELECT count(*) FROM agencies WHERE is_public_client_tenant = false",
            as_super_admin=True,
        )[0][0]
        self.assertEqual(agencies, 2, "les données existantes doivent survivre à la migration")
        public_tenants = self._fetchall(
            "SELECT count(*) FROM agencies WHERE is_public_client_tenant = true",
            as_super_admin=True,
        )[0][0]
        self.assertEqual(public_tenants, 2, "les deux tenants publics doivent être provisionnés")

    def test_upgrade_from_existing_database_at_short_0012_reaches_head(self) -> None:
        self._alembic("upgrade", "0012_v3_seller_orders")
        (version,) = self._fetchall("SELECT version_num FROM alembic_version")[0]
        self.assertEqual(version, "0012_v3_seller_orders")
        self._alembic("upgrade", "head")
        (version,) = self._fetchall("SELECT version_num FROM alembic_version")[0]
        self.assertEqual(version, HEAD_REVISION)

    def test_upgrade_from_legacy_database_at_0004_keeps_its_version_row(self) -> None:
        self._alembic("upgrade", "0004_v2_crm_marketplace_sync")
        (version,) = self._fetchall("SELECT version_num FROM alembic_version")[0]
        self.assertEqual(version, "0004_v2_crm_marketplace_sync")
        self._alembic("upgrade", "head")
        (version,) = self._fetchall("SELECT version_num FROM alembic_version")[0]
        self.assertEqual(version, HEAD_REVISION)

    def test_downgrade_0009_restores_0008_contract_then_upgrades_back(self) -> None:
        # Scénario historique isolé : ne pas traverser 0023/0024, forward-only.
        self._alembic("upgrade", "0009_notaries_rnic")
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

        self._alembic("upgrade", "0009_notaries_rnic")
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
        agency_rows = self._execute(
            "SELECT user_id, agency_id FROM monty_auth_register_agency("
            "'Agence Lead', 'agence-lead', 'Lyon', 'FR', 'boss@lead.fr', 'hash', 'Boss')"
        )
        agency_id = agency_rows[0][1]
        self._execute(
            "UPDATE agencies SET accepts_public_leads = true WHERE id = %(a)s",
            {"a": agency_id},
            as_super_admin=True,
        )
        rows = self._execute(
            "SELECT lead_id, agency_id FROM monty_submit_public_lead("
            "%(a)s, 'SELLER_VALUATION', 'FR', 'Marie Vendeur', 'marie@test.fr', '0600000000',"
            " 'Lyon', 250000, 2, 'TRAM', 30, '', '', '', true)",
            {"a": agency_id},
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
        agency_rows = self._execute(
            "SELECT user_id, agency_id FROM monty_auth_register_agency("
            "'Agence Visite', 'agence-visite', 'Lyon', 'FR', 'boss@visite.fr', 'hash', 'Boss')"
        )
        agency_id = agency_rows[0][1]
        self._execute(
            "UPDATE agencies SET accepts_public_leads = true WHERE id = %(a)s",
            {"a": agency_id},
            as_super_admin=True,
        )
        rows = self._execute(
            "SELECT lead_id FROM monty_submit_public_lead("
            "%(a)s, 'VISIT_REQUEST', 'FR', 'Paul Visite', 'paul@test.fr', '', 'Lyon',"
            " 200000, 1, 'TRAM', 30, '', 'Appartement Bellecour', '', true)",
            {"a": agency_id},
        )
        self.assertEqual(len(rows), 1)

    def test_public_lead_without_target_stays_unassigned(self) -> None:
        self._execute(
            "SELECT user_id FROM monty_auth_register_agency("
            "'Agence Non Ciblee', 'agence-non-ciblee', 'Lyon', 'FR', 'boss@neutral.fr', 'hash', 'Boss')"
        )
        rows = self._execute(
            "SELECT lead_id, agency_id, crm_contact_id FROM monty_submit_public_lead("
            "NULL, 'BUYER_CONCIERGE', 'FR', 'Prospect Neutre', 'neutral@test.fr', '', 'Lyon',"
            " 200000, 2, 'TRAM', 30, '', '', '', true)"
        )
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0][1])
        self.assertIsNone(rows[0][2])

    def test_public_lead_rejects_non_opted_in_agency(self) -> None:
        agency_rows = self._execute(
            "SELECT agency_id FROM monty_auth_register_agency("
            "'Agence Refus', 'agence-refus', 'Lyon', 'FR', 'boss@refus.fr', 'hash', 'Boss')"
        )
        with self.assertRaises(psycopg.errors.InvalidParameterValue):
            self._execute(
                "SELECT lead_id FROM monty_submit_public_lead("
                "%(a)s, 'BUYER_CONCIERGE', 'FR', 'Prospect', 'refus@test.fr', '', 'Lyon',"
                " 200000, 2, 'TRAM', 30, '', '', '', true)",
                {"a": agency_rows[0][0]},
            )

    def test_public_lead_rejects_canceled_agency(self) -> None:
        agency_rows = self._execute(
            "SELECT agency_id FROM monty_auth_register_agency("
            "'Agence Annulee', 'agence-annulee', 'Lyon', 'FR', 'boss@annulee.fr', 'hash', 'Boss')"
        )
        agency_id = agency_rows[0][0]
        self._execute(
            "UPDATE agencies SET accepts_public_leads = true, subscription_status = 'CANCELED' "
            "WHERE id = %(a)s",
            {"a": agency_id},
            as_super_admin=True,
        )
        with self.assertRaises(psycopg.errors.InvalidParameterValue):
            self._execute(
                "SELECT lead_id FROM monty_submit_public_lead("
                "%(a)s, 'BUYER_CONCIERGE', 'FR', 'Prospect Annule', 'annule@test.fr', '', 'Lyon',"
                " 200000, 2, 'TRAM', 30, '', '', '', true)",
                {"a": agency_id},
            )

    def test_public_lead_requires_explicit_consent(self) -> None:
        with self.assertRaises((psycopg.errors.RaiseException, psycopg.errors.InvalidParameterValue)):
            self._execute(
                "SELECT lead_id FROM monty_submit_public_lead("
                "NULL, 'BUYER_CONCIERGE', 'FR', 'Sans Consentement', 'no@test.fr', '', 'Lyon',"
                " 1, 1, 'TRAM', 30, '', '', '', false)"
            )

    def test_client_signup_uses_public_tenant_without_joining_business_agency(self) -> None:
        self._execute(
            "SELECT user_id FROM monty_auth_register_agency("
            "'Agence Client', 'agence-client', 'Lyon', 'FR', 'boss@client.fr', 'hash', 'Boss')"
        )
        rows = self._execute(
            "SELECT user_id, agency_id FROM monty_auth_register_client("
            "'client@test.fr', 'hash', 'Client Test', 'BUYER', 'FR')"
        )
        self.assertEqual(len(rows), 1)
        user_id, agency_id = rows[0]
        self.assertEqual(str(agency_id), PUBLIC_AGENCY_FR)
        memberships = self._fetchall(
            "SELECT agency_id::text FROM agency_memberships WHERE user_id = %(u)s",
            {"u": user_id},
            as_super_admin=True,
        )
        self.assertEqual(memberships, [(PUBLIC_AGENCY_FR,)])
        business_count = self._fetchall(
            "SELECT count(*) FROM agencies WHERE is_public_client_tenant = false",
            as_super_admin=True,
        )[0][0]
        self.assertEqual(business_count, 1, "l'inscription client ne doit pas créer une agence métier")

    def test_portugal_client_uses_the_portugal_public_tenant(self) -> None:
        rows = self._execute(
            "SELECT agency_id FROM monty_auth_register_client("
            "'client.pt@test.fr', 'hash', 'Client PT', 'SELLER', 'PT')"
        )
        self.assertEqual(str(rows[0][0]), PUBLIC_AGENCY_PT)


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


RLS_TABLES = (
    "seller_pack_orders",
    "agency_memberships",
    "agency_invites",
    "rnic_access_passes",
    "stripe_webhook_events",
)
APP_ROLE = "monty_app"


def _app_dsn_password() -> str:
    """Mot de passe du rôle applicatif tel que configuré pour les tests, si présent.

    `RuntimeRoleGuardTests` change temporairement ce mot de passe ; restaurer la valeur
    du DSN évite de casser les tests suivants qui se connectent avec `TEST_DATABASE_URL`.
    """
    dsn = os.environ.get("TEST_DATABASE_URL", "").strip()
    if not dsn:
        return ""
    try:
        parsed = urllib.parse.urlsplit(dsn.replace("+asyncpg", "").replace("+psycopg", ""))
    except ValueError:
        return ""
    if parsed.username != APP_ROLE or not parsed.password:
        return ""
    return parsed.password


SERVICE_ROLE = "monty_service"
AUTH_ROLE = "monty_auth"


class RlsHarness(PostgresIntegrationBase):
    """Schéma migré + deux agences + données croisées + exécution sous rôle réel."""

    def setUp(self) -> None:
        super().setUp()
        self._alembic("upgrade", "head")
        self._seed_two_agencies()
        self._seed_rls_extra_members()
        self._seed_cross_tenant_rows()

    def _seed_rls_extra_members(self) -> None:
        self._execute(
            """
            INSERT INTO users (id, email, password_hash, display_name)
            VALUES (%(admin)s, 'admin.a@test.fr', 'hash', 'Admin A'),
                   (%(agent)s, 'agent.a@test.fr', 'hash', 'Agent A'),
                   (%(buyer)s, 'acheteur1.a@test.fr', 'hash', 'Acheteur 1'),
                   (%(buyer2)s, 'acheteur2.a@test.fr', 'hash', 'Acheteur 2')
            """,
            {"admin": USER_ADMIN, "agent": USER_AGENT, "buyer": USER_BUYER, "buyer2": USER_BUYER2},
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO agency_memberships (agency_id, user_id, role, status)
            VALUES (%(a)s, %(admin)s, 'ADMIN', 'ACTIVE'),
                   (%(a)s, %(agent)s, 'AGENT', 'ACTIVE'),
                   (%(a)s, %(buyer)s, 'BUYER', 'ACTIVE'),
                   (%(a)s, %(buyer2)s, 'BUYER', 'ACTIVE')
            """,
            {"a": AGENCY_A, "admin": USER_ADMIN, "agent": USER_AGENT, "buyer": USER_BUYER, "buyer2": USER_BUYER2},
            as_super_admin=True,
        )

    def _seed_cross_tenant_rows(self) -> None:
        # Les codes ne sont persistés que hachés (0022) : le clair n'existe qu'à la création.
        self._execute(
            """
            INSERT INTO agency_invites (
                agency_id, invite_code_hash, target_email, target_name, role, invited_by_user_id, expires_at
            ) VALUES
                (%(b)s, %(h_b)s, 'invite.b@test.fr', 'Invité B', 'AGENT', %(ub)s, now() + interval '7 days'),
                (%(a)s, %(h_dir)s, 'nouveau.dir@test.fr', 'Nouveau directeur', 'DIRECTOR', %(ua)s, now() + interval '7 days'),
                (%(a)s, %(h_self)s, 'agent.a@test.fr', 'Agent déjà membre', 'DIRECTOR', %(ua)s, now() + interval '7 days')
            """,
            {
                "a": AGENCY_A,
                "b": AGENCY_B,
                "ua": USER_A,
                "ub": USER_B,
                "h_b": _code_hash(INVITE_B_CODE),
                "h_dir": _code_hash(INVITE_DIRECTOR_CODE),
                "h_self": _code_hash(INVITE_SELF_CODE),
            },
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO seller_pack_orders (
                order_id, dossier_id, property_id, buyer_user_id, buyer_email, amount_euro, status, agency_id
            ) VALUES
                ('ord-b-1', 'dos-b-1', 'prop-b-1', %(ub)s, 'agent.b@test.fr', 29, 'PAID', %(b)s),
                ('ord-a-buyer1', 'dos-a-1', 'prop-a-1', %(b1)s, 'acheteur1.a@test.fr', 29, 'PAID', %(a)s),
                ('ord-a-buyer2', 'dos-a-2', 'prop-a-2', %(b2)s, 'acheteur2.a@test.fr', 29, 'PAID', %(a)s)
            """,
            {"ub": USER_B, "b": AGENCY_B, "a": AGENCY_A, "b1": USER_BUYER, "b2": USER_BUYER2},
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

    # --- exécution sous rôle réel ------------------------------------------
    def _run_as(
        self,
        as_role: str,
        sql: str,
        params: dict | None = None,
        *,
        agency: str = "",
        user: str = "",
        role: str = "",
        token: str | None = None,
        raw_gucs: dict | None = None,
        commit: bool = False,
    ):
        """Exécute sous `as_role` (session_user réel) et retourne (rows, rowcount).

        `SET SESSION AUTHORIZATION` rend le contrôle de `SET ROLE` identique à une vraie
        connexion : un rôle non membre ne peut pas usurper `monty_service`.

        Le contexte d'autorisation est un jeton HMAC (`app.rls_context_token`) signé avec
        le même secret que celui provisionné en base. `raw_gucs` permet de simuler une
        injection SQL sur les anciens GUC (`app.current_user_id`, ...).
        """
        assert as_role in (APP_ROLE, SERVICE_ROLE), as_role
        with psycopg.connect(_psycopg_dsn()) as conn:
            try:
                with conn.cursor() as cur:
                    cur.execute(f"SET SESSION AUTHORIZATION {as_role}")
                    if token is None and user and agency and role:
                        token = self._sign_context(user_id=user, agency_id=agency, role=role)
                    cur.execute("SELECT set_config('app.rls_context_token', %s, true)", (token or "",))
                    for key, value in (raw_gucs or {}).items():
                        cur.execute("SELECT set_config(%s, %s, true)", (key, value))
                    if params:
                        cur.execute(sql, params)
                    else:
                        cur.execute(sql)
                    rows = cur.fetchall() if cur.description is not None else []
                    rowcount = cur.rowcount
                if commit:
                    conn.commit()
                else:
                    conn.rollback()
                return rows, rowcount
            finally:
                conn.close()

    @staticmethod
    def _sign_context(user_id: str, agency_id: str, role: str, ttl_seconds: int = 300) -> str:
        from app.core.security import create_access_token

        return create_access_token(
            subject_user_id=user_id,
            agency_id=agency_id,
            role=role,
            secret=TEST_RLS_SECRET,
            ttl_seconds=ttl_seconds,
        )

    def _count_as(
        self,
        table: str,
        *,
        agency: str = "",
        role: str = "",
        user: str = "",
        where: str = "",
        params: dict | None = None,
        token: str | None = None,
    ) -> int:
        sql = f"SELECT count(*) FROM {table}" + (f" WHERE {where}" if where else "")
        rows, _ = self._run_as(APP_ROLE, sql, params, agency=agency, role=role, user=user, token=token)
        return int(rows[0][0])

    def _denied_as(self, sql: str, params: dict, **kwargs) -> None:
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self._run_as(APP_ROLE, sql, params, **kwargs)


class RlsReadIsolationTests(RlsHarness):
    """Lecture : isolation inter-agences, acheteur nominatif, fail-closed sans contexte."""

    def test_force_rls_is_enabled_on_the_five_tables(self) -> None:
        rows = dict(
            (name, (enabled, forced))
            for name, enabled, forced in self._fetchall(
                "SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class WHERE relname = ANY(%(t)s)",
                {"t": list(RLS_TABLES)},
            )
        )
        self.assertEqual(set(rows), set(RLS_TABLES))
        for table, (enabled, forced) in rows.items():
            self.assertTrue(enabled, f"{table}: RLS non activée")
            self.assertTrue(forced, f"{table}: FORCE RLS absente")

    def test_each_table_has_one_policy_per_command(self) -> None:
        rows = self._fetchall(
            "SELECT tablename, cmd FROM pg_policies WHERE tablename = ANY(%(t)s)", {"t": list(RLS_TABLES)}
        )
        for table in RLS_TABLES:
            cmds = {cmd for name, cmd in rows if name == table}
            self.assertEqual(cmds, {"SELECT", "INSERT", "UPDATE", "DELETE"}, table)

    def test_no_policy_uses_a_spoofable_guc(self) -> None:
        rows = self._fetchall(
            "SELECT tablename, policyname, COALESCE(qual, '') || ' ' || COALESCE(with_check, '') "
            "FROM pg_policies WHERE tablename = ANY(%(t)s)",
            {"t": list(RLS_TABLES)},
        )
        for table, policy, expression in rows:
            self.assertNotIn("monty_is_super_admin", expression, f"{table}/{policy}")
            self.assertNotIn("monty_current_role()", expression, f"{table}/{policy}")
            self.assertNotIn("app.current_", expression, f"{table}/{policy}")
            self.assertNotIn("USING (true)", expression, f"{table}/{policy}")

    def test_tenant_a_does_not_see_tenant_b_rows(self) -> None:
        for table in ("agency_memberships", "agency_invites", "seller_pack_orders", "stripe_webhook_events"):
            self.assertEqual(
                self._count_as(
                    table, agency=AGENCY_A, role="DIRECTOR", user=USER_A, where="agency_id = %(b)s", params={"b": AGENCY_B}
                ),
                0,
                table,
            )
        self.assertEqual(
            self._count_as(
                "rnic_access_passes",
                agency=AGENCY_A,
                role="DIRECTOR",
                user=USER_A,
                where="user_id = %(ub)s",
                params={"ub": USER_B},
            ),
            0,
        )

    def test_tenant_b_sees_its_own_rows(self) -> None:
        # AGENT : voit l'invitation qu'il a lui-même créée, et ses propres objets.
        self.assertEqual(
            self._count_as("agency_invites", agency=AGENCY_B, role="AGENT", user=USER_B), 1
        )
        self.assertEqual(
            self._count_as("seller_pack_orders", agency=AGENCY_B, role="AGENT", user=USER_B), 1
        )
        self.assertEqual(
            self._count_as("rnic_access_passes", agency=AGENCY_B, role="AGENT", user=USER_B), 1
        )

    def test_buyer_reads_only_its_own_seller_pack_order(self) -> None:
        self.assertEqual(
            self._count_as("seller_pack_orders", agency=AGENCY_A, role="BUYER", user=USER_BUYER), 1
        )
        self.assertEqual(
            self._count_as(
                "seller_pack_orders",
                agency=AGENCY_A,
                role="BUYER",
                user=USER_BUYER,
                where="buyer_user_id = %(other)s",
                params={"other": USER_BUYER2},
            ),
            0,
        )

    def test_staff_reads_agency_orders_but_not_other_agencies(self) -> None:
        self.assertEqual(
            self._count_as("seller_pack_orders", agency=AGENCY_A, role="AGENT", user=USER_AGENT), 2
        )
        self.assertEqual(
            self._count_as("seller_pack_orders", agency=AGENCY_A, role="DIRECTOR", user=USER_A), 2
        )

    def test_memberships_are_readable_by_staff_or_self_only(self) -> None:
        self.assertEqual(
            self._count_as("agency_memberships", agency=AGENCY_A, role="DIRECTOR", user=USER_A), 5
        )
        self.assertEqual(
            self._count_as("agency_memberships", agency=AGENCY_A, role="ADMIN", user=USER_ADMIN), 5
        )
        self.assertEqual(
            self._count_as("agency_memberships", agency=AGENCY_A, role="AGENT", user=USER_AGENT), 1
        )
        self.assertEqual(
            self._count_as("agency_memberships", agency=AGENCY_A, role="BUYER", user=USER_BUYER), 1
        )

    def test_without_tenant_context_reads_return_nothing(self) -> None:
        for table in RLS_TABLES:
            self.assertEqual(self._count_as(table, agency="", role=""), 0, table)


class InviteCodeConfidentialityTests(RlsHarness):
    """[P0-1] Un code d'invitation n'est jamais lisible par un rôle tenant."""

    def test_agent_and_buyer_cannot_read_any_invite(self) -> None:
        for role, user in (("AGENT", USER_AGENT), ("BUYER", USER_BUYER), ("ASSISTANT", USER_AGENT)):
            self.assertEqual(self._count_as("agency_invites", agency=AGENCY_A, role=role, user=user), 0, role)

    def test_director_sees_invites_without_any_plaintext_code(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT invite_code, invite_code_hash FROM agency_invites",
            agency=AGENCY_A,
            user=USER_A,
            role="DIRECTOR",
        )
        self.assertEqual(len(rows), 2)
        for code, code_hash in rows:
            self.assertIsNone(code, "aucun code en clair ne doit subsister au repos")
            self.assertEqual(len(code_hash), 64)

    def test_agent_cannot_claim_a_director_invite_on_its_own_email(self) -> None:
        # Même en possession du code, un membre actif ne peut pas s'auto-promouvoir.
        with self.assertRaises(psycopg.errors.RaiseException) as ctx:
            self._run_as(
                APP_ROLE,
                "SELECT * FROM monty_auth_claim_invite(%(c)s, %(p)s, %(n)s, %(e)s)",
                {"c": INVITE_SELF_CODE, "p": "hash", "n": "Agent A", "e": "agent.a@test.fr"},
            )
        self.assertIn("authentifiez-vous", str(ctx.exception))
        role = self._fetchall(
            "SELECT role FROM agency_memberships WHERE user_id = %(u)s AND agency_id = %(a)s",
            {"u": USER_AGENT, "a": AGENCY_A},
        )[0][0]
        self.assertEqual(role, "AGENT")

    def test_claim_requires_the_invited_identity(self) -> None:
        with self.assertRaises(psycopg.errors.RaiseException) as ctx:
            self._run_as(
                APP_ROLE,
                "SELECT * FROM monty_auth_claim_invite(%(c)s, %(p)s, %(n)s, %(e)s)",
                {"c": INVITE_DIRECTOR_CODE, "p": "hash", "n": "X", "e": "autre@test.fr"},
            )
        self.assertIn("autre adresse e-mail", str(ctx.exception))

    def test_claim_with_the_right_identity_creates_the_membership(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT user_id, agency_id, role FROM monty_auth_claim_invite(%(c)s, %(p)s, %(n)s, %(e)s)",
            {"c": INVITE_DIRECTOR_CODE, "p": "hash", "n": "Nouveau", "e": "nouveau.dir@test.fr"},
        )
        self.assertEqual(str(rows[0][1]), AGENCY_A)
        self.assertEqual(rows[0][2], "DIRECTOR")

    def test_claim_is_single_use(self) -> None:
        self._run_as(
            APP_ROLE,
            "SELECT * FROM monty_auth_claim_invite(%(c)s, %(p)s, %(n)s, %(e)s)",
            {"c": INVITE_DIRECTOR_CODE, "p": "hash", "n": "Nouveau", "e": "nouveau.dir@test.fr"},
            commit=True,
        )
        with self.assertRaises((psycopg.errors.RaiseException, psycopg.errors.InvalidParameterValue)):
            self._run_as(
                APP_ROLE,
                "SELECT * FROM monty_auth_claim_invite(%(c)s, %(p)s, %(n)s, %(e)s)",
                {"c": INVITE_DIRECTOR_CODE, "p": "hash", "n": "Nouveau", "e": "nouveau.dir@test.fr"},
            )

    def test_claim_rejects_an_expired_invite(self) -> None:
        self._execute(
            """
            INSERT INTO agency_invites (
                agency_id, invite_code_hash, target_email, target_name, role, invited_by_user_id, expires_at
            ) VALUES (%(a)s, %(h)s, 'expire@test.fr', 'Expiré', 'AGENT', %(ua)s, now() - interval '1 day')
            """,
            {"a": AGENCY_A, "h": _code_hash("INV-EXPIRE"), "ua": USER_A},
            as_super_admin=True,
        )
        with self.assertRaises((psycopg.errors.RaiseException, psycopg.errors.InvalidParameterValue)):
            self._run_as(
                APP_ROLE,
                "SELECT * FROM monty_auth_claim_invite(%(c)s, %(p)s, %(n)s, %(e)s)",
                {"c": "INV-EXPIRE", "p": "hash", "n": "X", "e": "expire@test.fr"},
            )

    def test_claim_rejects_the_hash_as_a_code(self) -> None:
        with self.assertRaises((psycopg.errors.RaiseException, psycopg.errors.InvalidParameterValue)):
            self._run_as(
                APP_ROLE,
                "SELECT * FROM monty_auth_claim_invite(%(c)s, %(p)s, %(n)s, %(e)s)",
                {"c": _code_hash(INVITE_DIRECTOR_CODE), "p": "hash", "n": "X", "e": "nouveau.dir@test.fr"},
            )

    def test_repository_stores_only_the_hash_and_returns_the_plaintext_once(self) -> None:
        from app.core.rbac import MontyRole, TenantContext
        from app.db.postgres_repositories import PostgresAuthRepository
        from app.db.session import get_session_factory

        async def scenario():
            repo = PostgresAuthRepository(get_session_factory(_async_dsn()))
            director_ctx = TenantContext(user_id=USER_A, agency_id=AGENCY_A, role=MontyRole.DIRECTOR)
            invite = await repo.create_invite(
                director_ctx, target_email="hache@test.fr", target_name="Haché", role=MontyRole.AGENT
            )
            stored = self._fetchall(
                "SELECT invite_code, invite_code_hash FROM agency_invites WHERE target_email = 'hache@test.fr'"
            )
            claimed = await repo.claim_invite(
                invite_code=invite.invite_code,
                password="MotDePasse2026!",
                display_name="Haché",
                email="hache@test.fr",
                settings=load_settings(),
            )
            return invite, stored, claimed

        invite, stored, claimed = _run_async(scenario())
        self.assertTrue(invite.invite_code)
        self.assertEqual(stored[0][0], None)
        self.assertEqual(stored[0][1], _code_hash(invite.invite_code))
        self.assertEqual(claimed.role, MontyRole.AGENT)


class RoleRankSpoofingTests(RlsHarness):
    """[P0-2/P0-3] Le rang vient du contexte signé + appartenance persistée, jamais d'un GUC."""

    def test_raw_identity_guc_does_not_grant_a_director_rank(self) -> None:
        # Injection SQL : l'attaquant AGENT se déclare DIRECTOR via les GUC bruts.
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT monty_current_user_id(), monty_current_role(), monty_role_rank_for_policy()",
            agency=AGENCY_A,
            user=USER_AGENT,
            role="AGENT",
            raw_gucs={"app.current_user_id": USER_A, "app.current_role": "DIRECTOR"},
        )
        self.assertEqual(str(rows[0][0]), USER_AGENT)
        self.assertEqual(rows[0][1], "AGENT")
        self.assertEqual(rows[0][2], 20)

    def test_raw_identity_guc_cannot_insert_an_admin_invite(self) -> None:
        self._denied_as(
            """
            INSERT INTO agency_invites (agency_id, invite_code_hash, target_email, target_name, role, invited_by_user_id, expires_at)
            VALUES (%(a)s, 'guc-spoof', 'spoof@test.fr', 'Spoof', 'ADMIN', %(u)s, now() + interval '7 days')
            """,
            {"a": AGENCY_A, "u": USER_A},
            agency=AGENCY_A,
            user=USER_AGENT,
            role="AGENT",
            raw_gucs={"app.current_user_id": USER_A, "app.current_role": "DIRECTOR"},
        )

    def test_forged_token_yields_no_identity(self) -> None:
        from app.core.security import create_access_token

        forged = create_access_token(
            subject_user_id=USER_A,
            agency_id=AGENCY_A,
            role="DIRECTOR",
            secret="not-the-provisioned-secret-0123456789abcdef",
            ttl_seconds=300,
        )
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT monty_current_user_id(), monty_current_role(), monty_role_rank_for_policy()",
            token=forged,
        )
        self.assertIsNone(rows[0][0])
        self.assertEqual(rows[0][1], "ANONYMOUS")
        self.assertEqual(rows[0][2], 0)
        self.assertEqual(self._count_as("agency_invites", token=forged), 0)

    def test_expired_token_yields_no_identity(self) -> None:
        expired = self._sign_context(USER_A, AGENCY_A, "DIRECTOR", ttl_seconds=-120)
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT monty_current_user_id(), monty_role_rank_for_policy()",
            token=expired,
        )
        self.assertIsNone(rows[0][0])
        self.assertEqual(rows[0][1], 0)

    def test_tampered_payload_is_rejected(self) -> None:
        valid = self._sign_context(USER_AGENT, AGENCY_A, "AGENT")
        head, payload, sig = valid.split(".")
        forged_payload = self._b64url(
            b'{"sub":"' + USER_A.encode() + b'","aid":"' + AGENCY_A.encode() + b'","role":"DIRECTOR","iat":1,"exp":9999999999,"scopes":[]}'
        )
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT monty_current_user_id(), monty_role_rank_for_policy()",
            token=f"{head}.{forged_payload}.{sig}",
        )
        self.assertIsNone(rows[0][0])
        self.assertEqual(rows[0][1], 0)

    @staticmethod
    def _b64url(raw: bytes) -> str:
        import base64

        return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

    def test_signed_director_token_yields_rank_40(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT monty_role_rank_for_policy()",
            agency=AGENCY_A,
            user=USER_A,
            role="DIRECTOR",
        )
        self.assertEqual(rows[0][0], 40)

    def test_signed_super_admin_token_has_platform_rank(self) -> None:
        # Jeton émis par l'API pour un administrateur plateforme : rang 100.
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT monty_role_rank_for_policy()",
            agency=AGENCY_A,
            user=USER_AGENT,
            role="SUPER_ADMIN",
        )
        self.assertEqual(rows[0][0], 100)

    def test_unsigned_super_admin_role_never_grants_platform_rank(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT monty_role_rank_for_policy(), monty_is_super_admin()",
            agency=AGENCY_A,
            user=USER_AGENT,
            role="AGENT",
            raw_gucs={"app.current_role": "SUPER_ADMIN"},
        )
        self.assertEqual(rows[0][0], 20)
        self.assertFalse(rows[0][1])

    def test_signed_agent_token_caps_a_director_membership(self) -> None:
        # Audit §17 P0 : jeton signé AGENT + membership DIRECTOR (USER_A) -> rang 20, pas 40.
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT monty_current_role(), monty_role_rank_for_policy()",
            agency=AGENCY_A,
            user=USER_A,
            role="AGENT",
        )
        self.assertEqual(rows[0][0], "AGENT")
        self.assertEqual(rows[0][1], 20)

    def test_capped_rank_cannot_insert_an_admin_invite(self) -> None:
        # Contournement du « cap advisor » : membership DIRECTOR, jeton signé AGENT.
        self._denied_as(
            """
            INSERT INTO agency_invites (agency_id, invite_code_hash, target_email, target_name, role, invited_by_user_id, expires_at)
            VALUES (%(a)s, 'cap-advisor', 'cap@test.fr', 'Cap', 'ADMIN', %(u)s, now() + interval '7 days')
            """,
            {"a": AGENCY_A, "u": USER_A},
            agency=AGENCY_A,
            user=USER_A,
            role="AGENT",
        )

    def test_capped_rank_keeps_the_director_delete_capability(self) -> None:
        # Un DIRECTOR signé conserve son rang 40 : la fonction DELETE reste utilisable.
        self._execute(
            """
            INSERT INTO agency_invites (agency_id, invite_code_hash, target_email, target_name, role, invited_by_user_id, expires_at)
            VALUES (%(a)s, 'cap-delete', 'del@test.fr', 'Del', 'ADMIN', %(u)s, now() + interval '7 days')
            """,
            {"a": AGENCY_A, "u": USER_A},
            as_super_admin=True,
        )
        rows, _ = self._run_as(
            APP_ROLE,
            "DELETE FROM agency_invites WHERE invite_code_hash = 'cap-delete' RETURNING 1",
            agency=AGENCY_A,
            user=USER_A,
            role="DIRECTOR",
        )
        self.assertEqual(len(rows), 1)

    def test_secret_is_not_readable_by_the_app_role(self) -> None:
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self._run_as(APP_ROLE, "SELECT secret FROM monty_private.rls_context_secrets")
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self._run_as(APP_ROLE, "SELECT monty_set_rls_context_secret(%s)", ("x" * 40,))


class DemotionRankRevocationTests(RlsHarness):
    """[A-33] Un JWT DIRECTOR antérieur ne survit pas à une rétrogradation persistée.

    Les policies `tenant_isolation_client_favorites` (0009) et `tenant_isolation_ai_usage`
    (0001) ne consultaient que le rôle SIGNÉ (`monty_current_role()`). La migration 0040
    les fait dépendre du rang effectif persisté (`monty_role_rank_for_policy()`, 0024),
    plafonné par le rôle signé. Un jeton DIRECTOR émis avant une rétrogradation doit donc
    perdre immédiatement les privilèges de partage, sans attendre son expiration.
    """

    def setUp(self) -> None:
        super().setUp()
        self._seed_favorites_and_ai_usage()

    def _seed_favorites_and_ai_usage(self) -> None:
        self._execute(
            """
            INSERT INTO client_portal_favorites (agency_id, user_id, listing_id) VALUES
                (%(a)s, %(agent)s, 'listing-agent-a'),
                (%(a)s, %(b1)s, 'listing-buyer1-a'),
                (%(a)s, %(b2)s, 'listing-buyer2-a'),
                (%(b)s, %(ub)s, 'listing-agent-b')
            """,
            {"a": AGENCY_A, "b": AGENCY_B, "agent": USER_AGENT, "b1": USER_BUYER, "b2": USER_BUYER2, "ub": USER_B},
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO ai_usage_logs (agency_id, user_id, assistant_name, model_name) VALUES
                (%(a)s, %(agent)s, 'assistant', 'gpt'),
                (%(a)s, %(ua)s, 'assistant', 'gpt'),
                (%(b)s, %(ub)s, 'assistant', 'gpt')
            """,
            {"a": AGENCY_A, "b": AGENCY_B, "agent": USER_AGENT, "ua": USER_A, "ub": USER_B},
            as_super_admin=True,
        )

    # --- verrou de schéma : les policies ne dépendent plus du seul claim signé ----
    def test_policies_depend_on_effective_rank_not_signed_role_only(self) -> None:
        rows = dict(
            (name, f"{qual or ''} {check or ''}")
            for name, qual, check in self._fetchall(
                "SELECT policyname, qual, with_check FROM pg_policies "
                "WHERE schemaname = 'public' "
                "AND tablename IN ('client_portal_favorites', 'ai_usage_logs')"
            )
        )
        for policy in ("tenant_isolation_client_favorites", "tenant_isolation_ai_usage"):
            self.assertIn(policy, rows, policy)
            self.assertIn("monty_role_rank_for_policy", rows[policy], policy)
            self.assertNotIn("monty_current_role()", rows[policy], policy)

    # --- client_portal_favorites : partage intra-agence réservé au staff ---------
    def test_demoted_director_token_sees_only_own_favorite(self) -> None:
        # Jeton DIRECTOR émis avant rétrogradation ; adhésion persistée désormais AGENT.
        self.assertEqual(
            self._count_as("client_portal_favorites", agency=AGENCY_A, user=USER_AGENT, role="DIRECTOR"),
            1,
        )

    def test_fresh_agent_token_sees_only_own_favorite(self) -> None:
        self.assertEqual(
            self._count_as("client_portal_favorites", agency=AGENCY_A, user=USER_AGENT, role="AGENT"),
            1,
        )

    def test_director_and_admin_keep_shared_favorites(self) -> None:
        self.assertEqual(
            self._count_as("client_portal_favorites", agency=AGENCY_A, user=USER_A, role="DIRECTOR"), 3
        )
        self.assertEqual(
            self._count_as("client_portal_favorites", agency=AGENCY_A, user=USER_ADMIN, role="ADMIN"), 3
        )

    def test_other_agency_favorites_are_invisible(self) -> None:
        self.assertEqual(
            self._count_as(
                "client_portal_favorites",
                agency=AGENCY_A,
                user=USER_A,
                role="DIRECTOR",
                where="agency_id = %(b)s",
                params={"b": AGENCY_B},
            ),
            0,
        )

    def test_demoted_director_token_cannot_delete_a_colleagues_favorite(self) -> None:
        # Jeton DIRECTOR antérieur, adhésion AGENT : le favori d'autrui n'est plus visible.
        rows, _ = self._run_as(
            APP_ROLE,
            "DELETE FROM client_portal_favorites WHERE user_id = %(b1)s RETURNING 1",
            {"b1": USER_BUYER},
            agency=AGENCY_A,
            user=USER_AGENT,
            role="DIRECTOR",
        )
        self.assertEqual(len(rows), 0)

    def test_buyer_can_manage_its_own_favorites(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "INSERT INTO client_portal_favorites (agency_id, user_id, listing_id) "
            "VALUES (%(a)s, %(b1)s, 'listing-buyer1-new') RETURNING 1",
            {"a": AGENCY_A, "b1": USER_BUYER},
            agency=AGENCY_A,
            user=USER_BUYER,
            role="BUYER",
            commit=True,
        )
        self.assertEqual(len(rows), 1)
        _, rowcount = self._run_as(
            APP_ROLE,
            "DELETE FROM client_portal_favorites WHERE listing_id = 'listing-buyer1-new'",
            agency=AGENCY_A,
            user=USER_BUYER,
            role="BUYER",
            commit=True,
        )
        self.assertEqual(rowcount, 1)

    # --- ai_usage_logs : accès réservé aux membres opérationnels (rang >= AGENT) --
    def test_demoted_director_token_loses_ai_usage_below_agent(self) -> None:
        # Jeton DIRECTOR antérieur ; adhésion persistée désormais BUYER (rang 10 < 20).
        self.assertEqual(
            self._count_as("ai_usage_logs", agency=AGENCY_A, user=USER_BUYER, role="DIRECTOR"),
            0,
        )

    def test_deactivated_membership_revokes_ai_usage(self) -> None:
        self._execute(
            "UPDATE agency_memberships SET status = 'SUSPENDED' WHERE agency_id = %(a)s AND user_id = %(u)s",
            {"a": AGENCY_A, "u": USER_AGENT},
            as_super_admin=True,
        )
        self.assertEqual(
            self._count_as("ai_usage_logs", agency=AGENCY_A, user=USER_AGENT, role="DIRECTOR"),
            0,
        )

    def test_agent_and_director_keep_ai_usage_access(self) -> None:
        self.assertEqual(
            self._count_as("ai_usage_logs", agency=AGENCY_A, user=USER_AGENT, role="AGENT"), 2
        )
        self.assertEqual(
            self._count_as("ai_usage_logs", agency=AGENCY_A, user=USER_A, role="DIRECTOR"), 2
        )

    def test_ai_usage_of_other_agency_is_invisible(self) -> None:
        self.assertEqual(
            self._count_as(
                "ai_usage_logs",
                agency=AGENCY_A,
                user=USER_A,
                role="DIRECTOR",
                where="agency_id = %(b)s",
                params={"b": AGENCY_B},
            ),
            0,
        )

    def test_signed_super_admin_keeps_platform_visibility(self) -> None:
        self.assertEqual(
            self._count_as(
                "client_portal_favorites",
                agency=AGENCY_A,
                user=USER_AGENT,
                role="SUPER_ADMIN",
                where="agency_id = %(a)s",
                params={"a": AGENCY_A},
            ),
            3,
        )
        self.assertEqual(
            self._count_as(
                "ai_usage_logs",
                agency=AGENCY_A,
                user=USER_AGENT,
                role="SUPER_ADMIN",
                where="agency_id = %(a)s",
                params={"a": AGENCY_A},
            ),
            2,
        )


PERSISTED_ROLE_TENANT_POLICIES = {
    "advisor_private_notes": "tenant_isolation_private_notes",
    "agency_feature_flags": "tenant_isolation_agency_feature_flags",
    "agency_notary_contacts": "tenant_isolation_agency_notary_contacts",
    "agency_notifications": "tenant_isolation_agency_notifications",
    "audit_logs": "tenant_isolation_audit_logs",
    "buyer_dossiers": "tenant_isolation_buyer_dossiers",
    "client_documents": "tenant_isolation_client_documents",
    "contact_exchanges": "tenant_isolation_exchanges",
    "crm_contacts": "tenant_isolation_crm_contacts",
    "dvf_valuations": "tenant_isolation_dvf",
    "follow_up_tasks": "tenant_isolation_tasks",
    "notary_transmissions": "tenant_isolation_notary_transmissions",
    "offers": "tenant_isolation_offers",
    "properties": "tenant_isolation_properties",
    "public_inbound_leads": "tenant_isolation_public_inbound_leads",
    "seller_documents": "tenant_isolation_seller_docs",
    "seller_dossiers": "tenant_isolation_seller_dossiers",
    "visits": "tenant_isolation_visits",
}

# [A-37] Les 10 tables restées agence-large jusqu'à 0043 sont resserrées par une porte de
# rôle et verrouillées par leur propre suite (tests/test_postgres_a37_agency_scope.py).
# Elles sortent donc de l'inventaire A-35 ci-dessus, qui garde son périmètre de 18 tables.
A37_AGENCY_GATED_TABLES = (
    "agency_module_flags",
    "agent_execution_logs",
    "authorized_feed_items",
    "authorized_listing_feeds",
    "lead_keyword_rules",
    "monty_ai_pending_actions",
    "monty_price_index_configs",
    "monty_price_index_history",
    "pre_etat_date_dossiers",
    "scout_proposals",
)

# [A-28] Policies utilisateur-scopées de 0042 : le partage exige le rôle signé ET persisté.
# Elles ne relèvent pas de l'inventaire A-35 ci-dessus (autre forme, autres tables).
A28_USER_SCOPED_POLICIES = {
    "monty_ai_conversations": ("monty_ai_conversations_tenant_rls",),
    "monty_ai_memories": (
        "monty_ai_memories_tenant_select",
        "monty_ai_memories_tenant_insert",
        "monty_ai_memories_tenant_update",
        "monty_ai_memories_tenant_delete",
    ),
    "monty_ai_audit_events": (
        "monty_ai_audit_events_tenant_select",
        "monty_ai_audit_events_tenant_insert",
    ),
}

# Listes de rôles EXACTES attendues dans les portes des policies A-28 (migration 0042),
# dans l'ordre d'apparition. Toute addition ou retrait de rôle (SELLER, ASSISTANT, BUYER…)
# doit faire rougir la suite : c'est le verrou que les mutations M5/M6 de la revue QA
# contournaient (elles ne changeaient que `persisted == signed`).
A28_EXPECTED_ROLE_GATES = {
    ("monty_ai_conversations", "monty_ai_conversations_tenant_rls", "qual"): (
        ("current", ("DIRECTOR", "ADMIN")),
        ("persisted", ("DIRECTOR", "ADMIN")),
    ),
    ("monty_ai_conversations", "monty_ai_conversations_tenant_rls", "with_check"): (
        ("current", ("DIRECTOR", "ADMIN")),
        ("persisted", ("DIRECTOR", "ADMIN")),
    ),
    ("monty_ai_memories", "monty_ai_memories_tenant_select", "qual"): (
        ("current", ("DIRECTOR", "ADMIN", "AGENT")),
        ("persisted", ("DIRECTOR", "ADMIN", "AGENT")),
    ),
    ("monty_ai_memories", "monty_ai_memories_tenant_select", "with_check"): (),
    ("monty_ai_memories", "monty_ai_memories_tenant_insert", "qual"): (),
    ("monty_ai_memories", "monty_ai_memories_tenant_insert", "with_check"): (
        ("current", ("DIRECTOR", "ADMIN", "AGENT")),
        ("persisted", ("DIRECTOR", "ADMIN", "AGENT")),
    ),
    ("monty_ai_memories", "monty_ai_memories_tenant_update", "qual"): (
        ("current", ("DIRECTOR", "ADMIN", "AGENT")),
        ("persisted", ("DIRECTOR", "ADMIN", "AGENT")),
    ),
    ("monty_ai_memories", "monty_ai_memories_tenant_update", "with_check"): (
        ("current", ("DIRECTOR", "ADMIN", "AGENT")),
        ("persisted", ("DIRECTOR", "ADMIN", "AGENT")),
    ),
    ("monty_ai_memories", "monty_ai_memories_tenant_delete", "qual"): (
        ("current", ("DIRECTOR", "ADMIN", "AGENT")),
        ("persisted", ("DIRECTOR", "ADMIN", "AGENT")),
        ("current", ("DIRECTOR", "ADMIN")),
        ("persisted", ("DIRECTOR", "ADMIN")),
    ),
    ("monty_ai_memories", "monty_ai_memories_tenant_delete", "with_check"): (),
    ("monty_ai_audit_events", "monty_ai_audit_events_tenant_select", "qual"): (
        ("current", ("DIRECTOR", "ADMIN")),
        ("persisted", ("DIRECTOR", "ADMIN")),
    ),
    ("monty_ai_audit_events", "monty_ai_audit_events_tenant_select", "with_check"): (),
    ("monty_ai_audit_events", "monty_ai_audit_events_tenant_insert", "qual"): (),
    ("monty_ai_audit_events", "monty_ai_audit_events_tenant_insert", "with_check"): (),
}

_ROLE_GATE_RE = re.compile(r"monty_(current|persisted)_role\(\) = ANY \(ARRAY\[([^\]]*)\]\)")


def _role_gates(expression: str) -> list[tuple[str, tuple[str, ...]]]:
    """Portes de rôle `monty_<kind>_role() = ANY (ARRAY[...])` restituées par `pg_policies`, dans l'ordre."""
    return [
        (kind, tuple(re.findall(r"'([A-Z_]+)'", roles)))
        for kind, roles in _ROLE_GATE_RE.findall(expression)
    ]


# Policies hors agence qui restent adossées au rôle signé (périmètre 0041 explicite).
SIGNED_ROLE_ONLY_POLICIES = {
    ("properties", "public_marketplace_read_published"),
    ("news_articles", "news_articles_read_policy"),
    ("news_articles", "news_articles_admin_write"),
    ("news_sources", "news_sources_read_policy"),
    ("news_sources", "news_sources_admin_write"),
}


class PersistedRoleTenantPolicyTests(RlsHarness):
    """[A-35] Le partage agence-large exige un rôle staff PERSISTÉ et ACTIF.

    Les 18 policies tenant gateaient le partage sur `monty_current_role()` (rôle signé).
    Un jeton DIRECTOR émis avant une rétrogradation persistée (DIRECTOR -> BUYER,
    adhésion SUSPENDED) gardait la lecture agence-large jusqu'à expiration (TTL 3600 s).
    La migration 0041 ajoute un CONJONCTIF `monty_persisted_role() = ANY (<même liste>)`
    à chaque porte staff : le privilège est l'intersection du rôle signé et du rôle
    persisté. Les branches portail (BUYER/SELLER, adossées à l'identité) sont inchangées.
    """

    PROP_A = "a1000000-0000-4000-8000-000000000001"
    PROP_B = "a1000000-0000-4000-8000-000000000002"
    CONTACT_A = "a1000000-0000-4000-8000-000000000011"
    CONTACT_B = "a1000000-0000-4000-8000-000000000012"
    BUYER_DOSSIER_A = "a1000000-0000-4000-8000-000000000021"
    BUYER_DOSSIER_B = "a1000000-0000-4000-8000-000000000022"
    SELLER_DOSSIER_A = "a1000000-0000-4000-8000-000000000031"
    SELLER_DOSSIER_B = "a1000000-0000-4000-8000-000000000032"
    NOTARY_A = "a1000000-0000-4000-8000-000000000041"
    NOTARY_B = "a1000000-0000-4000-8000-000000000042"
    OFFER_A = "a1000000-0000-4000-8000-000000000051"
    OFFER_B = "a1000000-0000-4000-8000-000000000052"

    def setUp(self) -> None:
        super().setUp()
        self._seed_tenant_rows()

    def _seed_tenant_rows(self) -> None:
        """Une ligne par table et par agence, propriété d'un membre de cette agence."""
        p = {
            "a": AGENCY_A, "b": AGENCY_B, "ua": USER_A, "ub": USER_B,
            "pa": self.PROP_A, "pb": self.PROP_B,
            "ca": self.CONTACT_A, "cb": self.CONTACT_B,
            "bda": self.BUYER_DOSSIER_A, "bdb": self.BUYER_DOSSIER_B,
            "sda": self.SELLER_DOSSIER_A, "sdb": self.SELLER_DOSSIER_B,
            "na": self.NOTARY_A, "nb": self.NOTARY_B,
            "oa": self.OFFER_A, "ob": self.OFFER_B,
        }
        statements = [
            """
            INSERT INTO properties
              (id, agency_id, assigned_agent_id, seller_user_id, title, sector, property_type,
               price_euro, surface_m2, publication_status, country_code)
            VALUES (%(pa)s, %(a)s, %(ua)s, %(ua)s, 'Bien A', 'Lyon 3', 'Appartement', 300000, 70, 'BROUILLON', 'FR'),
                   (%(pb)s, %(b)s, %(ub)s, %(ub)s, 'Bien B', 'Lyon 6', 'Appartement', 400000, 80, 'BROUILLON', 'FR')
            """,
            """
            INSERT INTO crm_contacts
              (id, agency_id, created_by_user_id, assigned_to_user_id, full_name, contact_type, country_code)
            VALUES (%(ca)s, %(a)s, %(ua)s, %(ua)s, 'Contact A', 'BUYER', 'FR'),
                   (%(cb)s, %(b)s, %(ub)s, %(ub)s, 'Contact B', 'BUYER', 'FR')
            """,
            """
            INSERT INTO agency_notary_contacts (id, agency_id, office_name, created_by_user_id)
            VALUES (%(na)s, %(a)s, 'Notaire A', %(ua)s),
                   (%(nb)s, %(b)s, 'Notaire B', %(ub)s)
            """,
            """
            INSERT INTO buyer_dossiers
              (id, agency_id, assigned_agent_id, display_name, budget_max, portal_user_id, crm_contact_id)
            VALUES (%(bda)s, %(a)s, %(ua)s, 'Dossier A', 250000, %(ua)s, %(ca)s),
                   (%(bdb)s, %(b)s, %(ub)s, 'Dossier B', 250000, %(ub)s, %(cb)s)
            """,
            """
            INSERT INTO seller_dossiers
              (id, agency_id, property_id, property_kind, residence_type, seller_user_id)
            VALUES (%(sda)s, %(a)s, %(pa)s, 'Appartement', 'Résidence / Copropriété', %(ua)s),
                   (%(sdb)s, %(b)s, %(pb)s, 'Appartement', 'Résidence / Copropriété', %(ub)s)
            """,
            """
            INSERT INTO contact_exchanges (agency_id, contact_id, author_user_id, channel, summary)
            VALUES (%(a)s, %(ca)s, %(ua)s, 'CALL', 'Echange A'),
                   (%(b)s, %(cb)s, %(ub)s, 'CALL', 'Echange B')
            """,
            """
            INSERT INTO offers
              (id, agency_id, property_id, advisor_user_id, asking_price, offered_price,
               buyer_dossier_id, stage)
            VALUES (%(oa)s, %(a)s, %(pa)s, %(ua)s, 300000, 290000, %(bda)s, 'OFFRE'),
                   (%(ob)s, %(b)s, %(pb)s, %(ub)s, 400000, 390000, %(bdb)s, 'OFFRE')
            """,
            """
            INSERT INTO visits (agency_id, property_id, advisor_user_id, buyer_dossier_id, shared_with_client)
            VALUES (%(a)s, %(pa)s, %(ua)s, %(bda)s, false),
                   (%(b)s, %(pb)s, %(ub)s, %(bdb)s, false)
            """,
            """
            INSERT INTO notary_transmissions
              (agency_id, dossier_ref, transmission_type, recipient_office, subject, eml_content,
               delivery_status, notary_contact_id, property_id)
            VALUES (%(a)s, 'DOS-A', 'OUVERTURE_DOSSIER', 'Notaire A', 'Sujet A', '<eml>A</eml>',
                    'READY_EML_DOWNLOAD', %(na)s, %(pa)s),
                   (%(b)s, 'DOS-B', 'OUVERTURE_DOSSIER', 'Notaire B', 'Sujet B', '<eml>B</eml>',
                    'READY_EML_DOWNLOAD', %(nb)s, %(pb)s)
            """,
            """
            INSERT INTO seller_documents (agency_id, seller_dossier_id, code, title, category)
            VALUES (%(a)s, %(sda)s, 'DOC-A', 'Document A', 'IDENTITE'),
                   (%(b)s, %(sdb)s, 'DOC-B', 'Document B', 'IDENTITE')
            """,
            """
            INSERT INTO dvf_valuations
              (agency_id, created_by_user_id, resolved_address, estimated_low_euro, estimated_mid_euro,
               estimated_high_euro, raw_dvf_price_m2, adjusted_price_m2, total_adjustment_percent,
               valuation_score, data_source, property_id)
            VALUES (%(a)s, %(ua)s, '1 rue A, Lyon', 250000, 280000, 310000, 4000, 4100, 2, 80, 'DVF', %(pa)s),
                   (%(b)s, %(ub)s, '2 rue B, Lyon', 350000, 380000, 410000, 4500, 4600, 2, 80, 'DVF', %(pb)s)
            """,
            """
            INSERT INTO follow_up_tasks
              (agency_id, created_by_user_id, assigned_to_user_id, title, channel, due_at, contact_id)
            VALUES (%(a)s, %(ua)s, %(ua)s, 'Tache A', 'CALL', now() + interval '1 day', %(ca)s),
                   (%(b)s, %(ub)s, %(ub)s, 'Tache B', 'CALL', now() + interval '1 day', %(cb)s)
            """,
            """
            INSERT INTO advisor_private_notes (agency_id, entity_type, entity_id, author_user_id)
            VALUES (%(a)s, 'CRM_CONTACT', %(ca)s, %(ua)s),
                   (%(b)s, 'CRM_CONTACT', %(cb)s, %(ub)s)
            """,
            """
            INSERT INTO agency_feature_flags (agency_id, updated_by_user_id)
            VALUES (%(a)s, %(ua)s), (%(b)s, %(ub)s)
            """,
            """
            INSERT INTO agency_notifications (agency_id, event_type, title)
            VALUES (%(a)s, 'TEST', 'Notification A'), (%(b)s, 'TEST', 'Notification B')
            """,
            """
            INSERT INTO audit_logs (agency_id, actor_role, action_type, actor_user_id)
            VALUES (%(a)s, 'DIRECTOR', 'TEST_A', %(ua)s), (%(b)s, 'AGENT', 'TEST_B', %(ub)s)
            """,
            """
            INSERT INTO client_documents (agency_id, owner_user_id, title, file_name)
            VALUES (%(a)s, %(ua)s, 'Document A', 'doc-a.pdf'), (%(b)s, %(ub)s, 'Document B', 'doc-b.pdf')
            """,
            """
            INSERT INTO public_inbound_leads (agency_id, lead_kind, email, rgpd_consent_granted, country_code)
            VALUES (%(a)s, 'BUYER_CONCIERGE', 'lead.a@test.fr', true, 'FR'),
                   (%(b)s, 'BUYER_CONCIERGE', 'lead.b@test.fr', true, 'FR')
            """,
        ]
        for sql in statements:
            self._execute(sql, p, as_super_admin=True)

    # --- verrou de schéma ---------------------------------------------------
    def test_inventory_of_hardened_policies_is_locked(self) -> None:
        rows = self._fetchall(
            "SELECT tablename, policyname FROM pg_policies WHERE schemaname = 'public' "
            "AND (COALESCE(qual, '') || ' ' || COALESCE(with_check, '')) LIKE %(needle)s "
            "AND tablename <> ALL(%(a28)s) AND tablename <> ALL(%(a37)s)",
            {
                "needle": "%monty_persisted_role%",
                "a28": list(A28_USER_SCOPED_POLICIES),
                "a37": list(A37_AGENCY_GATED_TABLES),
            },
        )
        self.assertEqual({(table, policy) for table, policy in rows}, set(PERSISTED_ROLE_TENANT_POLICIES.items()))

    def test_each_staff_gate_also_requires_the_persisted_role(self) -> None:
        rows = self._fetchall(
            "SELECT tablename, policyname, COALESCE(qual, '') || ' ' || COALESCE(with_check, '') "
            "FROM pg_policies WHERE schemaname = 'public' AND policyname = ANY(%(p)s)",
            {"p": list(PERSISTED_ROLE_TENANT_POLICIES.values())},
        )
        by_policy = {(table, policy): expr for table, policy, expr in rows}
        for table, policy in PERSISTED_ROLE_TENANT_POLICIES.items():
            expr = by_policy[(table, policy)]
            self.assertIn("monty_persisted_role() = ANY", expr, f"{table}/{policy}")
            self.assertEqual(
                expr.count("monty_current_role() = ANY"),
                expr.count("monty_persisted_role() = ANY"),
                f"{table}/{policy} : toute porte de rôle staff doit porter le conjonctif persisté",
            )

    def test_persisted_gate_roles_match_the_signed_gate_roles(self) -> None:
        """Un rétrécissement de la liste persistée doit être détecté.

        Compter les conjonctifs ne suffit pas : retirer un rôle de la seule liste
        persistée (typo) révoquerait un accès légitime sans aucun test rouge.
        """
        rows = self._fetchall(
            "SELECT tablename, policyname, COALESCE(qual, ''), COALESCE(with_check, '') "
            "FROM pg_policies WHERE schemaname = 'public' AND policyname = ANY(%(p)s)",
            {"p": list(PERSISTED_ROLE_TENANT_POLICIES.values())},
        )
        self.assertEqual(len(rows), len(PERSISTED_ROLE_TENANT_POLICIES))
        for table, policy, qual, with_check in rows:
            signed_gates = 0
            for field, expression in (("qual", qual), ("with_check", with_check)):
                gates = _role_gates(expression)
                signed = [roles for kind, roles in gates if kind == "current"]
                persisted = [roles for kind, roles in gates if kind == "persisted"]
                signed_gates += len(signed)
                self.assertEqual(
                    persisted,
                    signed,
                    f"{table}/{policy}.{field} : chaque liste persistée doit être identique à la liste signée",
                )
            self.assertGreater(signed_gates, 0, f"{table}/{policy} : aucune porte de rôle signé")

    def test_each_gated_table_has_one_row_per_agency(self) -> None:
        """Sans ligne dans l'agence B, le test d'isolation inter-agences devient vrai à vide."""
        for table in PERSISTED_ROLE_TENANT_POLICIES:
            (total, in_a, in_b) = self._fetchall(
                f"SELECT count(*), count(*) FILTER (WHERE agency_id = %(a)s), "
                f"count(*) FILTER (WHERE agency_id = %(b)s) FROM {table}",
                {"a": AGENCY_A, "b": AGENCY_B},
            )[0]
            self.assertEqual((total, in_a, in_b), (2, 1, 1), f"{table} : une ligne attendue par agence")

    def test_policies_left_on_the_signed_role_are_the_documented_ones(self) -> None:
        rows = self._fetchall(
            "SELECT tablename, policyname FROM pg_policies WHERE schemaname = 'public' "
            "AND (COALESCE(qual, '') || ' ' || COALESCE(with_check, '')) LIKE %(needle)s "
            "AND (COALESCE(qual, '') || ' ' || COALESCE(with_check, '')) NOT LIKE %(harden)s",
            {"needle": "%monty_current_role()%", "harden": "%monty_persisted_role%"},
        )
        self.assertEqual({(table, policy) for table, policy in rows}, SIGNED_ROLE_ONLY_POLICIES)

    # --- accès réels, une assertion par table -------------------------------
    def test_fresh_director_reads_exactly_its_agency_row(self) -> None:
        for table in PERSISTED_ROLE_TENANT_POLICIES:
            self.assertEqual(
                self._count_as(table, agency=AGENCY_A, user=USER_A, role="DIRECTOR"),
                1,
                f"{table} : le directeur de l'agence A doit voir sa ligne",
            )

    def test_demoted_director_token_loses_agency_wide_read(self) -> None:
        # Jeton DIRECTOR antérieur ; adhésion persistée désormais BUYER (rang 10).
        for table in PERSISTED_ROLE_TENANT_POLICIES:
            self.assertEqual(
                self._count_as(table, agency=AGENCY_A, user=USER_BUYER, role="DIRECTOR"),
                0,
                f"{table} : un jeton DIRECTOR rétrogradé ne doit plus lire la ligne d'un collègue",
            )

    def test_director_cannot_read_the_other_agency(self) -> None:
        for table in PERSISTED_ROLE_TENANT_POLICIES:
            self.assertEqual(
                self._count_as(
                    table,
                    agency=AGENCY_A,
                    user=USER_A,
                    role="DIRECTOR",
                    where="agency_id = %(b)s",
                    params={"b": AGENCY_B},
                ),
                0,
                f"{table} : isolation inter-agences",
            )

    def test_demoted_director_token_cannot_write_through_the_policy(self) -> None:
        # Le USING d'une policy FOR ALL sert aussi de WITH CHECK.
        _, rowcount = self._run_as(
            APP_ROLE,
            "UPDATE crm_contacts SET full_name = 'pirate' WHERE agency_id = %(a)s RETURNING 1",
            {"a": AGENCY_A},
            agency=AGENCY_A,
            user=USER_BUYER,
            role="DIRECTOR",
        )
        self.assertEqual(rowcount, 0)
        _, rowcount = self._run_as(
            APP_ROLE,
            "DELETE FROM audit_logs WHERE agency_id = %(a)s RETURNING 1",
            {"a": AGENCY_A},
            agency=AGENCY_A,
            user=USER_BUYER,
            role="DIRECTOR",
        )
        self.assertEqual(rowcount, 0)

    def test_agent_keeps_agency_read_where_the_staff_list_includes_agents(self) -> None:
        self.assertEqual(self._count_as("crm_contacts", agency=AGENCY_A, user=USER_AGENT, role="AGENT"), 1)
        self.assertEqual(self._count_as("properties", agency=AGENCY_A, user=USER_AGENT, role="AGENT"), 1)
        # audit_logs est réservé à DIRECTOR/ADMIN : un agent n'y voit rien, avant comme après.
        self.assertEqual(self._count_as("audit_logs", agency=AGENCY_A, user=USER_AGENT, role="AGENT"), 0)

    def test_a35_residue_is_closed_on_audit_logs(self) -> None:
        # Mesure A-35 : jeton DIRECTOR porté par une adhésion persistée AGENT.
        self.assertEqual(self._count_as("audit_logs", agency=AGENCY_A, user=USER_AGENT, role="DIRECTOR"), 0)

    def test_suspended_membership_revokes_agency_wide_read(self) -> None:
        self._execute(
            "UPDATE agency_memberships SET status = 'SUSPENDED' WHERE agency_id = %(a)s AND user_id = %(u)s",
            {"a": AGENCY_A, "u": USER_AGENT},
            as_super_admin=True,
        )
        self.assertEqual(self._count_as("crm_contacts", agency=AGENCY_A, user=USER_AGENT, role="DIRECTOR"), 0)
        self.assertEqual(self._count_as("properties", agency=AGENCY_A, user=USER_AGENT, role="DIRECTOR"), 0)

    def test_portal_buyer_keeps_its_own_visibility(self) -> None:
        # La branche portail reste adossée à l'identité, pas au rôle persisté.
        self.assertEqual(self._count_as("buyer_dossiers", agency=AGENCY_A, user=USER_A, role="BUYER"), 1)
        self.assertEqual(self._count_as("buyer_dossiers", agency=AGENCY_A, user=USER_BUYER, role="BUYER"), 0)
        self.assertEqual(self._count_as("client_documents", agency=AGENCY_A, user=USER_A, role="BUYER"), 1)

    def test_signed_super_admin_keeps_platform_visibility(self) -> None:
        self.assertEqual(self._count_as("crm_contacts", agency=AGENCY_A, user=USER_A, role="SUPER_ADMIN"), 2)
        self.assertEqual(self._count_as("audit_logs", agency=AGENCY_A, user=USER_A, role="SUPER_ADMIN"), 2)

    def test_persisted_role_helper_reads_only_active_membership(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE, "SELECT monty_persisted_role()", agency=AGENCY_A, user=USER_A, role="DIRECTOR"
        )
        self.assertEqual(rows[0][0], "DIRECTOR")
        rows, _ = self._run_as(
            APP_ROLE, "SELECT monty_persisted_role()", agency=AGENCY_A, user=USER_BUYER, role="DIRECTOR"
        )
        self.assertEqual(rows[0][0], "BUYER")
        # Aucune adhésion dans l'agence B pour l'utilisateur A.
        rows, _ = self._run_as(
            APP_ROLE, "SELECT monty_persisted_role()", agency=AGENCY_B, user=USER_A, role="DIRECTOR"
        )
        self.assertIsNone(rows[0][0])
        self._execute(
            "UPDATE agency_memberships SET status = 'SUSPENDED' WHERE agency_id = %(a)s AND user_id = %(u)s",
            {"a": AGENCY_A, "u": USER_A},
            as_super_admin=True,
        )
        rows, _ = self._run_as(
            APP_ROLE, "SELECT monty_persisted_role()", agency=AGENCY_A, user=USER_A, role="DIRECTOR"
        )
        self.assertIsNone(rows[0][0])

    def test_helper_is_owned_by_monty_auth_and_not_public(self) -> None:
        (owner, app_can_execute, public_can_execute) = self._fetchall(
            "SELECT pg_get_userbyid(p.proowner), "
            "has_function_privilege('monty_app', p.oid, 'EXECUTE'), "
            "has_function_privilege('public', p.oid, 'EXECUTE') "
            "FROM pg_proc p WHERE p.oid = to_regprocedure('public.monty_persisted_role()')"
        )[0]
        self.assertEqual(owner, "monty_auth")
        self.assertTrue(app_can_execute)
        self.assertFalse(public_can_execute)

    def test_downgrade_restores_signed_role_only_policies_then_upgrades_back(self) -> None:
        self._alembic("downgrade", "0040_demotion_rank_revocation")
        rows = self._fetchall(
            "SELECT count(*) FROM pg_policies WHERE schemaname = 'public' "
            "AND (COALESCE(qual, '') || ' ' || COALESCE(with_check, '')) LIKE %(needle)s",
            {"needle": "%monty_persisted_role%"},
        )
        self.assertEqual(rows[0][0], 0)
        self.assertIsNone(self._fetchall("SELECT to_regprocedure('public.monty_persisted_role()')")[0][0])
        self.assertEqual(
            self._count_as("crm_contacts", agency=AGENCY_A, user=USER_BUYER, role="DIRECTOR"),
            1,
            "sans 0041, le jeton rétrogradé retrouve l'accès agence-large (défaut d'origine)",
        )
        self._alembic("upgrade", "head")
        self.assertEqual(
            self._count_as("crm_contacts", agency=AGENCY_A, user=USER_BUYER, role="DIRECTOR"), 0
        )


class MontyAiUserScopePolicyTests(RlsHarness):
    """[A-28] Conversations, mémoires et événements Monty AI utilisateur-scopés.

    La migration 0042 remplace les trois policies agence-large de 0031. Le partage (lire
    la ligne d'un autre utilisateur) exige le rôle signé ET l'adhésion ACTIVE persistée ;
    le journal IA devient append-only. Cinq utilisateurs distincts dans l'agence A : un
    directeur, un agent, un acheteur, un vendeur et un assistant (les deux derniers sans
    `AI_ASSISTANT_PRO`), plus un agent dans l'agence B — de sorte qu'aucun test d'isolation
    ne puisse être vrai à vide et qu'aucune porte de rôle ne puisse être élargie sans rouge.
    """

    CONV_DIRECTOR_A = "a2800000-0000-4000-8000-000000000001"
    CONV_AGENT_A = "a2800000-0000-4000-8000-000000000002"
    CONV_BUYER_A = "a2800000-0000-4000-8000-000000000003"
    CONV_B = "a2800000-0000-4000-8000-000000000004"
    CONV_SELLER_A = "a2800000-0000-4000-8000-000000000005"
    CONV_ASSISTANT_A = "a2800000-0000-4000-8000-000000000006"

    MEM_AGENCY_A = "a2800000-0000-4000-8000-000000000011"
    MEM_AGENT_A = "a2800000-0000-4000-8000-000000000012"
    MEM_BUYER_A = "a2800000-0000-4000-8000-000000000013"
    MEM_AGENCY_B = "a2800000-0000-4000-8000-000000000014"
    MEM_AGENT_B = "a2800000-0000-4000-8000-000000000015"
    MEM_SELLER_A = "a2800000-0000-4000-8000-000000000016"
    MEM_ASSISTANT_A = "a2800000-0000-4000-8000-000000000017"

    EVT_DIRECTOR_A = "a2800000-0000-4000-8000-000000000021"
    EVT_AGENT_A = "a2800000-0000-4000-8000-000000000022"
    EVT_BUYER_A = "a2800000-0000-4000-8000-000000000023"
    EVT_B = "a2800000-0000-4000-8000-000000000024"

    def setUp(self) -> None:
        super().setUp()
        self._seed_a28_client_and_assistant_members()
        self._seed_ai_rows()

    def _seed_a28_client_and_assistant_members(self) -> None:
        """Un vendeur et un assistant ACTIFS : deux rôles sans `AI_ASSISTANT_PRO`.

        Le vendeur représente le client du portail ; l'assistant, un membre du staff qui
        n'a pas la permission Monty AI Pro. Les deux partagent l'`agency_id` de l'agence A :
        seule la policy peut les distinguer d'un agent.
        """
        self._execute(
            """
            INSERT INTO users (id, email, password_hash, display_name)
            VALUES (%(seller)s, 'vendeur.a@test.fr', 'hash', 'Vendeur A'),
                   (%(assistant)s, 'assistant.a@test.fr', 'hash', 'Assistant A')
            """,
            {"seller": USER_SELLER, "assistant": USER_ASSISTANT},
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO agency_memberships (agency_id, user_id, role, status)
            VALUES (%(a)s, %(seller)s, 'SELLER', 'ACTIVE'),
                   (%(a)s, %(assistant)s, 'ASSISTANT', 'ACTIVE')
            """,
            {"a": AGENCY_A, "seller": USER_SELLER, "assistant": USER_ASSISTANT},
            as_super_admin=True,
        )

    def _seed_ai_rows(self) -> None:
        p = {
            "a": AGENCY_A, "b": AGENCY_B,
            "ua": USER_A, "ub": USER_B, "ug": USER_AGENT, "ubuy": USER_BUYER,
            "usell": USER_SELLER, "uasst": USER_ASSISTANT,
            "cd": self.CONV_DIRECTOR_A, "cg": self.CONV_AGENT_A,
            "cb": self.CONV_BUYER_A, "cb2": self.CONV_B,
            "cs": self.CONV_SELLER_A, "ca": self.CONV_ASSISTANT_A,
            "ma": self.MEM_AGENCY_A, "mg": self.MEM_AGENT_A, "mb": self.MEM_BUYER_A,
            "mb_agency": self.MEM_AGENCY_B, "mb_agent": self.MEM_AGENT_B,
            "ms": self.MEM_SELLER_A, "masst": self.MEM_ASSISTANT_A,
            "ed": self.EVT_DIRECTOR_A, "eg": self.EVT_AGENT_A,
            "eb": self.EVT_BUYER_A, "eb2": self.EVT_B,
        }
        self._execute(
            """
            INSERT INTO monty_ai_conversations
              (id, agency_id, user_id, task_type, engine_used, execution_mode, sanitized_prompt, response_text)
            VALUES
              (%(cd)s, %(a)s, %(ua)s, 'ESTIMATION', 'local', 'SYNC', 'prompt directeur A', 'reponse directeur A'),
              (%(cg)s, %(a)s, %(ug)s, 'ESTIMATION', 'local', 'SYNC', 'prompt agent A', 'reponse agent A'),
              (%(cb)s, %(a)s, %(ubuy)s, 'ESTIMATION', 'local', 'SYNC', 'prompt acheteur A', 'reponse acheteur A'),
              (%(cb2)s, %(b)s, %(ub)s, 'ESTIMATION', 'local', 'SYNC', 'prompt agent B', 'reponse agent B'),
              (%(cs)s, %(a)s, %(usell)s, 'ESTIMATION', 'local', 'SYNC', 'prompt vendeur A', 'reponse vendeur A'),
              (%(ca)s, %(a)s, %(uasst)s, 'ESTIMATION', 'local', 'SYNC', 'prompt assistant A', 'reponse assistant A')
            """,
            p,
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO monty_ai_memories (id, agency_id, user_id, scope, title, content)
            VALUES
              (%(ma)s, %(a)s, %(ug)s, 'AGENCY', 'Connaissance agence A', 'contenu agence A'),
              (%(mg)s, %(a)s, %(ug)s, 'USER', 'Memoire agent A', 'contenu agent A'),
              (%(mb)s, %(a)s, %(ubuy)s, 'USER', 'Memoire acheteur A', 'contenu acheteur A'),
              (%(mb_agency)s, %(b)s, %(ub)s, 'AGENCY', 'Connaissance agence B', 'contenu agence B'),
              (%(mb_agent)s, %(b)s, %(ub)s, 'USER', 'Memoire agent B', 'contenu agent B B'),
              (%(ms)s, %(a)s, %(usell)s, 'USER', 'Memoire vendeur A', 'contenu vendeur A'),
              (%(masst)s, %(a)s, %(uasst)s, 'USER', 'Memoire assistant A', 'contenu assistant A')
            """,
            p,
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO monty_ai_audit_events (id, agency_id, user_id, engine_id, task_type, status)
            VALUES
              (%(ed)s, %(a)s, %(ua)s, 'local', 'ESTIMATION', 'OK'),
              (%(eg)s, %(a)s, %(ug)s, 'local', 'ESTIMATION', 'OK'),
              (%(eb)s, %(a)s, %(ubuy)s, 'local', 'ESTIMATION', 'OK'),
              (%(eb2)s, %(b)s, %(ub)s, 'local', 'ESTIMATION', 'OK')
            """,
            p,
            as_super_admin=True,
        )

    # --- verrou de schéma ---------------------------------------------------
    def test_inventory_of_a28_policies_is_locked(self) -> None:
        rows = self._fetchall(
            "SELECT tablename, policyname, cmd FROM pg_policies "
            "WHERE schemaname = 'public' AND tablename = ANY(%(t)s)",
            {"t": list(A28_USER_SCOPED_POLICIES)},
        )
        self.assertEqual(
            {(table, policy) for table, policy, _ in rows},
            {(table, policy) for table, policies in A28_USER_SCOPED_POLICIES.items() for policy in policies},
        )
        commands = {(table, policy): command for table, policy, command in rows}
        self.assertEqual(commands[("monty_ai_conversations", "monty_ai_conversations_tenant_rls")], "ALL")
        self.assertEqual(commands[("monty_ai_memories", "monty_ai_memories_tenant_select")], "SELECT")
        self.assertEqual(commands[("monty_ai_memories", "monty_ai_memories_tenant_delete")], "DELETE")
        self.assertEqual(commands[("monty_ai_audit_events", "monty_ai_audit_events_tenant_insert")], "INSERT")

    def test_each_a28_policy_anchors_on_identity_and_persisted_role(self) -> None:
        rows = self._fetchall(
            "SELECT tablename, policyname, COALESCE(qual, ''), COALESCE(with_check, '') "
            "FROM pg_policies WHERE schemaname = 'public' AND tablename = ANY(%(t)s)",
            {"t": list(A28_USER_SCOPED_POLICIES)},
        )
        self.assertEqual(len(rows), sum(len(v) for v in A28_USER_SCOPED_POLICIES.values()))
        for table, policy, qual, with_check in rows:
            for field, expression in (("qual", qual), ("with_check", with_check)):
                if not expression:
                    continue
                self.assertIn(
                    "monty_current_user_id()",
                    expression,
                    f"{table}/{policy}.{field} : la porte d'identité est obligatoire",
                )
                gates = _role_gates(expression)
                signed = [roles for kind, roles in gates if kind == "current"]
                persisted = [roles for kind, roles in gates if kind == "persisted"]
                self.assertEqual(
                    persisted,
                    signed,
                    f"{table}/{policy}.{field} : chaque liste persistée doit être identique à la liste signée",
                )

    def test_a28_role_gate_lists_are_locked_exactly(self) -> None:
        """Les listes de rôles sont verrouillées à l'identique, rôle par rôle et dans l'ordre.

        `persisted == signed` ne suffit pas : ajouter SELLER (conversations) ou ASSISTANT
        (mémoires AGENCY) aux deux portes laissait la suite verte (mutations M5/M6 de la
        revue QA). Ici la comparaison porte sur la liste littérale attendue.
        """
        rows = self._fetchall(
            "SELECT tablename, policyname, COALESCE(qual, ''), COALESCE(with_check, '') "
            "FROM pg_policies WHERE schemaname = 'public' AND tablename = ANY(%(t)s)",
            {"t": list(A28_USER_SCOPED_POLICIES)},
        )
        observed: dict[tuple[str, str, str], tuple] = {}
        for table, policy, qual, with_check in rows:
            for field, expression in (("qual", qual), ("with_check", with_check)):
                observed[(table, policy, field)] = tuple(_role_gates(expression))
        self.assertEqual(observed, A28_EXPECTED_ROLE_GATES)
        for table, policies in A28_USER_SCOPED_POLICIES.items():
            for policy in policies:
                for field in ("qual", "with_check"):
                    self.assertIn(
                        (table, policy, field),
                        A28_EXPECTED_ROLE_GATES,
                        f"{table}/{policy}.{field} : porte de rôle non verrouillée",
                    )

    def test_audit_events_have_no_update_nor_delete_policy(self) -> None:
        rows = self._fetchall(
            "SELECT DISTINCT cmd FROM pg_policies WHERE schemaname = 'public' "
            "AND tablename = 'monty_ai_audit_events'"
        )
        self.assertEqual({command for (command,) in rows}, {"SELECT", "INSERT"})

    def test_user_id_is_varchar_and_compared_as_text(self) -> None:
        """La comparaison uuid/varchar casse la policy : le type doit être posé explicitement."""
        columns = self._fetchall(
            "SELECT table_name, udt_name FROM information_schema.columns "
            "WHERE table_schema = 'public' AND column_name = 'user_id' AND table_name = ANY(%(t)s)",
            {"t": list(A28_USER_SCOPED_POLICIES)},
        )
        self.assertEqual(len(columns), 3)
        for table, udt in columns:
            self.assertEqual(udt, "varchar", f"{table}.user_id doit rester un varchar")
        rows = self._fetchall(
            "SELECT tablename, policyname, COALESCE(qual, '') || ' ' || COALESCE(with_check, '') "
            "FROM pg_policies WHERE schemaname = 'public' AND tablename = ANY(%(t)s)",
            {"t": list(A28_USER_SCOPED_POLICIES)},
        )
        for table, policy, expression in rows:
            casts = re.findall(
                r"\(?user_id\)?(::text)? = \(?monty_current_user_id\(\)\)?(::text)?", expression
            )
            self.assertTrue(casts, f"{table}/{policy} : aucune comparaison d'identité")
            self.assertTrue(
                all("::text" in pair for pair in casts),
                f"{table}/{policy} : comparaison varchar/uuid sans cast ::text",
            )

    def test_seed_is_not_vacuous(self) -> None:
        for table, (total_expected, in_a_expected, in_b_expected, owners_a_expected) in (
            ("monty_ai_conversations", (6, 5, 1, 5)),
            ("monty_ai_memories", (7, 5, 2, 4)),
            ("monty_ai_audit_events", (4, 3, 1, 3)),
        ):
            (total, in_a, in_b, owners_a) = self._fetchall(
                f"SELECT count(*), count(*) FILTER (WHERE agency_id = %(a)s), "
                f"count(*) FILTER (WHERE agency_id = %(b)s), "
                f"count(DISTINCT user_id) FILTER (WHERE agency_id = %(a)s) FROM {table}",
                {"a": AGENCY_A, "b": AGENCY_B},
            )[0]
            self.assertEqual((total, in_a, in_b), (total_expected, in_a_expected, in_b_expected), table)
            self.assertEqual(owners_a, owners_a_expected, f"{table} : propriétaires attendus dans l'agence A")

    # --- lecture réelle -----------------------------------------------------
    def test_buyer_reads_only_its_own_conversation(self) -> None:
        self.assertEqual(
            self._count_as("monty_ai_conversations", agency=AGENCY_A, user=USER_BUYER, role="BUYER"), 1
        )
        self.assertEqual(
            self._count_as(
                "monty_ai_conversations",
                where="id = %(i)s",
                params={"i": self.CONV_AGENT_A},
                agency=AGENCY_A,
                user=USER_BUYER,
                role="BUYER",
            ),
            0,
        )

    def test_agent_cannot_read_a_colleagues_conversation(self) -> None:
        """Le défaut A-28 mesuré : un agent lisait la conversation d'un collègue."""
        self.assertEqual(
            self._count_as("monty_ai_conversations", agency=AGENCY_A, user=USER_AGENT, role="AGENT"), 1
        )
        for colleague in (self.CONV_DIRECTOR_A, self.CONV_BUYER_A):
            self.assertEqual(
                self._count_as(
                    "monty_ai_conversations",
                    where="id = %(i)s",
                    params={"i": colleague},
                    agency=AGENCY_A,
                    user=USER_AGENT,
                    role="AGENT",
                ),
                0,
            )

    def test_director_reads_the_agency_conversations(self) -> None:
        self.assertEqual(
            self._count_as("monty_ai_conversations", agency=AGENCY_A, user=USER_A, role="DIRECTOR"), 5
        )
        self.assertEqual(
            self._count_as(
                "monty_ai_conversations",
                where="agency_id = %(b)s",
                params={"b": AGENCY_B},
                agency=AGENCY_A,
                user=USER_A,
                role="DIRECTOR",
            ),
            0,
        )

    def test_buyer_reads_only_its_own_memory_and_not_the_agency_scope(self) -> None:
        self.assertEqual(
            self._count_as("monty_ai_memories", agency=AGENCY_A, user=USER_BUYER, role="BUYER"), 1
        )
        self.assertEqual(
            self._count_as(
                "monty_ai_memories",
                where="scope = 'AGENCY'",
                agency=AGENCY_A,
                user=USER_BUYER,
                role="BUYER",
            ),
            0,
        )

    def test_seller_reads_only_its_own_conversation(self) -> None:
        """Le vendeur du portail est un client : il ne voit ni l'agence ni ses collègues."""
        self.assertEqual(
            self._count_as("monty_ai_conversations", agency=AGENCY_A, user=USER_SELLER, role="SELLER"), 1
        )
        for colleague in (self.CONV_DIRECTOR_A, self.CONV_AGENT_A, self.CONV_BUYER_A, self.CONV_ASSISTANT_A):
            self.assertEqual(
                self._count_as(
                    "monty_ai_conversations",
                    where="id = %(i)s",
                    params={"i": colleague},
                    agency=AGENCY_A,
                    user=USER_SELLER,
                    role="SELLER",
                ),
                0,
                "un vendeur ne doit lire aucune conversation de l'agence",
            )

    def test_seller_reads_only_its_own_memory_and_not_the_agency_scope(self) -> None:
        self.assertEqual(
            self._count_as("monty_ai_memories", agency=AGENCY_A, user=USER_SELLER, role="SELLER"), 1
        )
        self.assertEqual(
            self._count_as(
                "monty_ai_memories",
                where="scope = 'AGENCY'",
                agency=AGENCY_A,
                user=USER_SELLER,
                role="SELLER",
            ),
            0,
            "un vendeur ne lit jamais la connaissance interne de l'agence",
        )
        for colleague in (self.MEM_AGENT_A, self.MEM_BUYER_A, self.MEM_ASSISTANT_A):
            self.assertEqual(
                self._count_as(
                    "monty_ai_memories",
                    where="id = %(i)s",
                    params={"i": colleague},
                    agency=AGENCY_A,
                    user=USER_SELLER,
                    role="SELLER",
                ),
                0,
            )

    def test_assistant_reads_its_own_rows_but_no_agency_memory(self) -> None:
        """L'assistant est du staff, mais sans `AI_ASSISTANT_PRO` : pas de partage d'agence."""
        self.assertEqual(
            self._count_as("monty_ai_conversations", agency=AGENCY_A, user=USER_ASSISTANT, role="ASSISTANT"), 1
        )
        self.assertEqual(
            self._count_as(
                "monty_ai_conversations",
                where="id = %(i)s",
                params={"i": self.CONV_DIRECTOR_A},
                agency=AGENCY_A,
                user=USER_ASSISTANT,
                role="ASSISTANT",
            ),
            0,
        )
        self.assertEqual(
            self._count_as("monty_ai_memories", agency=AGENCY_A, user=USER_ASSISTANT, role="ASSISTANT"), 1
        )
        self.assertEqual(
            self._count_as(
                "monty_ai_memories",
                where="scope = 'AGENCY'",
                agency=AGENCY_A,
                user=USER_ASSISTANT,
                role="ASSISTANT",
            ),
            0,
            "un assistant ne lit pas les mémoires AGENCY",
        )
        self.assertEqual(
            self._count_as(
                "monty_ai_memories",
                where="id = %(i)s",
                params={"i": self.MEM_AGENT_A},
                agency=AGENCY_A,
                user=USER_ASSISTANT,
                role="ASSISTANT",
            ),
            0,
            "un assistant ne lit pas la mémoire personnelle d'un collègue",
        )

    def test_agent_reads_agency_memory_but_not_a_colleagues_user_memory(self) -> None:
        self.assertEqual(
            self._count_as("monty_ai_memories", agency=AGENCY_A, user=USER_AGENT, role="AGENT"), 2
        )
        self.assertEqual(
            self._count_as(
                "monty_ai_memories",
                where="scope = 'AGENCY'",
                agency=AGENCY_A,
                user=USER_AGENT,
                role="AGENT",
            ),
            1,
        )
        self.assertEqual(
            self._count_as(
                "monty_ai_memories",
                where="id = %(i)s",
                params={"i": self.MEM_BUYER_A},
                agency=AGENCY_A,
                user=USER_AGENT,
                role="AGENT",
            ),
            0,
        )

    def test_director_does_not_read_a_colleagues_personal_memory(self) -> None:
        self.assertEqual(
            self._count_as("monty_ai_memories", agency=AGENCY_A, user=USER_A, role="DIRECTOR"), 1
        )
        self.assertEqual(
            self._count_as(
                "monty_ai_memories",
                where="scope = 'USER'",
                agency=AGENCY_A,
                user=USER_A,
                role="DIRECTOR",
            ),
            0,
        )

    def test_other_agency_ai_rows_stay_invisible(self) -> None:
        db_ctx = {"agency": AGENCY_B, "user": USER_B, "role": "AGENT"}
        self.assertEqual(self._count_as("monty_ai_conversations", **db_ctx), 1)
        self.assertEqual(self._count_as("monty_ai_audit_events", **db_ctx), 1)
        self.assertEqual(self._count_as("monty_ai_memories", **db_ctx), 2)
        for table in A28_USER_SCOPED_POLICIES:
            self.assertEqual(
                self._count_as(
                    table,
                    where="agency_id = %(a)s",
                    params={"a": AGENCY_A},
                    **db_ctx,
                ),
                0,
                f"{table} : aucune ligne de l'agence A ne doit être lisible depuis l'agence B",
            )

    def _set_membership(self, sql: str) -> None:
        self._execute(
            sql,
            {"a": AGENCY_A, "u": USER_A},
            as_super_admin=True,
        )

    def test_suspended_membership_revokes_own_rows_and_the_shared_ai_read(self) -> None:
        """0044 / A-43 : la branche d'identité exige une adhésion ACTIVE, pas seulement le claim."""
        self._set_membership(
            "UPDATE agency_memberships SET status = 'SUSPENDED' WHERE agency_id = %(a)s AND user_id = %(u)s"
        )
        self.assertEqual(
            self._count_as("monty_ai_conversations", agency=AGENCY_A, user=USER_A, role="DIRECTOR"), 0,
            "ses propres conversations ne survivent pas à la suspension",
        )
        self.assertEqual(
            self._count_as("monty_ai_audit_events", agency=AGENCY_A, user=USER_A, role="DIRECTOR"), 0,
            "son propre journal ne survit pas à la suspension",
        )
        self.assertEqual(
            self._count_as(
                "monty_ai_memories",
                where="scope = 'AGENCY'",
                agency=AGENCY_A,
                user=USER_A,
                role="DIRECTOR",
            ),
            0,
        )

    def test_deleted_membership_revokes_own_rows_and_the_shared_ai_read(self) -> None:
        self._set_membership("DELETE FROM agency_memberships WHERE agency_id = %(a)s AND user_id = %(u)s")
        self.assertEqual(
            self._count_as("monty_ai_conversations", agency=AGENCY_A, user=USER_A, role="DIRECTOR"), 0,
            "un membre supprimé ne lit plus ses propres conversations",
        )
        self.assertEqual(
            self._count_as("monty_ai_audit_events", agency=AGENCY_A, user=USER_A, role="DIRECTOR"), 0,
            "un membre supprimé ne lit plus son propre journal",
        )

    def test_demoted_director_token_loses_the_agency_wide_audit_read(self) -> None:
        self._set_membership(
            "UPDATE agency_memberships SET role = 'AGENT' WHERE agency_id = %(a)s AND user_id = %(u)s"
        )
        self.assertEqual(
            self._count_as("monty_ai_audit_events", agency=AGENCY_A, user=USER_A, role="DIRECTOR"), 1,
            "un jeton DIRECTOR porté par une adhésion AGENT ne lit plus le journal de l'agence",
        )
        self.assertEqual(
            self._count_as("monty_ai_conversations", agency=AGENCY_A, user=USER_A, role="DIRECTOR"), 1,
        )

    # --- écriture réelle ----------------------------------------------------
    def test_buyer_can_insert_its_own_conversation(self) -> None:
        _, rowcount = self._run_as(
            APP_ROLE,
            """
            INSERT INTO monty_ai_conversations
              (id, agency_id, user_id, task_type, engine_used, execution_mode, sanitized_prompt, response_text)
            VALUES
              ('a2800000-0000-4000-8000-000000000099', %(a)s, %(u)s, 'ESTIMATION', 'local', 'SYNC', 'p', 'r')
            """,
            {"a": AGENCY_A, "u": USER_BUYER},
            agency=AGENCY_A,
            user=USER_BUYER,
            role="BUYER",
            commit=True,
        )
        self.assertEqual(rowcount, 1)
        self.assertEqual(
            self._fetchall(
                "SELECT count(*) FROM monty_ai_conversations WHERE id = 'a2800000-0000-4000-8000-000000000099'"
            )[0][0],
            1,
        )

    def test_buyer_cannot_insert_a_conversation_for_a_colleague(self) -> None:
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self._run_as(
                APP_ROLE,
                """
                INSERT INTO monty_ai_conversations
                  (agency_id, user_id, task_type, engine_used, execution_mode, sanitized_prompt, response_text)
                VALUES (%(a)s, %(u)s, 'ESTIMATION', 'local', 'SYNC', 'p', 'r')
                """,
                {"a": AGENCY_A, "u": USER_AGENT},
                agency=AGENCY_A,
                user=USER_BUYER,
                role="BUYER",
            )

    def test_buyer_cannot_write_an_agency_memory(self) -> None:
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self._run_as(
                APP_ROLE,
                """
                INSERT INTO monty_ai_memories (agency_id, user_id, scope, title, content)
                VALUES (%(a)s, %(u)s, 'AGENCY', 'Titre', 'Contenu')
                """,
                {"a": AGENCY_A, "u": USER_BUYER},
                agency=AGENCY_A,
                user=USER_BUYER,
                role="BUYER",
            )

    def test_seller_cannot_write_nor_update_an_agency_memory(self) -> None:
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self._run_as(
                APP_ROLE,
                """
                INSERT INTO monty_ai_memories (agency_id, user_id, scope, title, content)
                VALUES (%(a)s, %(u)s, 'AGENCY', 'Titre vendeur', 'Contenu vendeur')
                """,
                {"a": AGENCY_A, "u": USER_SELLER},
                agency=AGENCY_A,
                user=USER_SELLER,
                role="SELLER",
            )
        _, updated = self._run_as(
            APP_ROLE,
            "UPDATE monty_ai_memories SET content = 'corrige' WHERE id = %(i)s",
            {"i": self.MEM_AGENCY_A},
            agency=AGENCY_A,
            user=USER_SELLER,
            role="SELLER",
        )
        self.assertEqual(updated, 0)
        self.assertEqual(
            self._fetchall(
                "SELECT content FROM monty_ai_memories WHERE id = %(i)s", {"i": self.MEM_AGENCY_A}
            )[0][0],
            "contenu agence A",
        )

    def test_assistant_cannot_write_nor_update_an_agency_memory(self) -> None:
        """Sans `AI_ASSISTANT_PRO`, l'assistant ne partage pas la connaissance de l'agence."""
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self._run_as(
                APP_ROLE,
                """
                INSERT INTO monty_ai_memories (agency_id, user_id, scope, title, content)
                VALUES (%(a)s, %(u)s, 'AGENCY', 'Titre assistant', 'Contenu assistant')
                """,
                {"a": AGENCY_A, "u": USER_ASSISTANT},
                agency=AGENCY_A,
                user=USER_ASSISTANT,
                role="ASSISTANT",
            )
        _, updated = self._run_as(
            APP_ROLE,
            "UPDATE monty_ai_memories SET content = 'corrige' WHERE id = %(i)s",
            {"i": self.MEM_AGENCY_A},
            agency=AGENCY_A,
            user=USER_ASSISTANT,
            role="ASSISTANT",
        )
        self.assertEqual(updated, 0)
        self.assertEqual(
            self._fetchall(
                "SELECT content FROM monty_ai_memories WHERE id = %(i)s", {"i": self.MEM_AGENCY_A}
            )[0][0],
            "contenu agence A",
        )

    def test_seller_and_assistant_can_write_their_own_user_memory(self) -> None:
        for user, role in ((USER_SELLER, "SELLER"), (USER_ASSISTANT, "ASSISTANT")):
            _, rowcount = self._run_as(
                APP_ROLE,
                """
                INSERT INTO monty_ai_memories (agency_id, user_id, scope, title, content)
                VALUES (%(a)s, %(u)s, 'USER', 'Titre personnel', 'Contenu personnel')
                """,
                {"a": AGENCY_A, "u": user},
                agency=AGENCY_A,
                user=user,
                role=role,
                commit=True,
            )
            self.assertEqual(rowcount, 1, f"{role} doit pouvoir écrire sa mémoire personnelle")

    def test_agent_can_write_an_agency_memory(self) -> None:
        _, rowcount = self._run_as(
            APP_ROLE,
            """
            INSERT INTO monty_ai_memories (agency_id, user_id, scope, title, content)
            VALUES (%(a)s, %(u)s, 'AGENCY', 'Titre agent', 'Contenu agent')
            """,
            {"a": AGENCY_A, "u": USER_AGENT},
            agency=AGENCY_A,
            user=USER_AGENT,
            role="AGENT",
            commit=True,
        )
        self.assertEqual(rowcount, 1)

    def test_colleagues_rows_cannot_be_updated_nor_deleted(self) -> None:
        _, updated = self._run_as(
            APP_ROLE,
            "UPDATE monty_ai_conversations SET response_text = 'corrige' WHERE id = %(i)s",
            {"i": self.CONV_AGENT_A},
            agency=AGENCY_A,
            user=USER_BUYER,
            role="BUYER",
        )
        _, deleted = self._run_as(
            APP_ROLE,
            "DELETE FROM monty_ai_conversations WHERE id = %(i)s",
            {"i": self.CONV_AGENT_A},
            agency=AGENCY_A,
            user=USER_BUYER,
            role="BUYER",
        )
        self.assertEqual((updated, deleted), (0, 0))
        _, memory_updated = self._run_as(
            APP_ROLE,
            "UPDATE monty_ai_memories SET content = 'corrige' WHERE id = %(i)s",
            {"i": self.MEM_AGENT_A},
            agency=AGENCY_A,
            user=USER_BUYER,
            role="BUYER",
        )
        self.assertEqual(memory_updated, 0)
        self.assertEqual(
            self._fetchall(
                "SELECT response_text FROM monty_ai_conversations WHERE id = %(i)s",
                {"i": self.CONV_AGENT_A},
            )[0][0],
            "reponse agent A",
        )

    def test_audit_events_cannot_be_rewritten_nor_deleted(self) -> None:
        for user, role in ((USER_A, "DIRECTOR"), (USER_BUYER, "BUYER")):
            for statement in (
                "UPDATE monty_ai_audit_events SET status = 'OK' WHERE agency_id = %(a)s",
                "DELETE FROM monty_ai_audit_events WHERE agency_id = %(a)s",
            ):
                _, rowcount = self._run_as(
                    APP_ROLE, statement, {"a": AGENCY_A}, agency=AGENCY_A, user=user, role=role
                )
                self.assertEqual(rowcount, 0, f"{role} : {statement.split()[0]} doit toucher 0 ligne")
        self.assertEqual(
            self._fetchall("SELECT count(*) FROM monty_ai_audit_events WHERE agency_id = %(a)s", {"a": AGENCY_A})[0][0],
            3,
        )

    def test_audit_event_insert_requires_the_actor_identity(self) -> None:
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self._run_as(
                APP_ROLE,
                """
                INSERT INTO monty_ai_audit_events (agency_id, user_id, engine_id, task_type, status)
                VALUES (%(a)s, %(u)s, 'local', 'ESTIMATION', 'OK')
                """,
                {"a": AGENCY_A, "u": USER_AGENT},
                agency=AGENCY_A,
                user=USER_BUYER,
                role="BUYER",
            )
        _, rowcount = self._run_as(
            APP_ROLE,
            """
            INSERT INTO monty_ai_audit_events (agency_id, user_id, engine_id, task_type, status)
            VALUES (%(a)s, %(u)s, 'local', 'ESTIMATION', 'OK')
            """,
            {"a": AGENCY_A, "u": USER_BUYER},
            agency=AGENCY_A,
            user=USER_BUYER,
            role="BUYER",
            commit=True,
        )
        self.assertEqual(rowcount, 1)

    # --- cohérence application / RLS ----------------------------------------
    def test_the_application_query_cannot_widen_the_rls_scope(self) -> None:
        """La requête exacte de `list_memories`, sous un jeton acheteur, reste bornée par la RLS."""
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT id FROM monty_ai_memories WHERE scope = 'AGENCY' OR user_id = %(uid)s",
            {"uid": USER_BUYER},
            agency=AGENCY_A,
            user=USER_BUYER,
            role="BUYER",
        )
        self.assertEqual({str(row[0]) for row in rows}, {self.MEM_BUYER_A})

    def test_the_application_query_cannot_reach_a_colleague_nor_the_other_agency(self) -> None:
        """Sans le filtre applicatif de `list_conversations` (hypothèse `AGENCY_MANAGE`), la RLS tient."""
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT id FROM monty_ai_conversations ORDER BY created_at DESC LIMIT 25",
            agency=AGENCY_A,
            user=USER_BUYER,
            role="BUYER",
        )
        self.assertEqual({str(row[0]) for row in rows}, {self.CONV_BUYER_A})


class RlsWriteHardeningTests(RlsHarness):
    """Preuves négatives SECURITY §14/§15 : toutes les écritures doivent être refusées."""

    def test_guc_service_does_not_open_anything(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT count(*) FROM agency_invites",
            raw_gucs={"app.current_role": "SERVICE", "app.current_agency_id": AGENCY_A},
        )
        self.assertEqual(int(rows[0][0]), 0)
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT count(*) FROM stripe_webhook_events",
            raw_gucs={"app.current_role": "SERVICE", "app.current_agency_id": AGENCY_A},
        )
        self.assertEqual(int(rows[0][0]), 0)

    def test_guc_super_admin_does_not_open_anything(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT count(*) FROM agency_invites",
            raw_gucs={"app.current_role": "SUPER_ADMIN", "app.current_agency_id": AGENCY_A},
        )
        self.assertEqual(int(rows[0][0]), 0)
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT monty_current_role(), monty_role_rank_for_policy(), monty_current_user_id()",
            raw_gucs={
                "app.current_role": "SUPER_ADMIN",
                "app.current_user_id": USER_A,
                "app.current_agency_id": AGENCY_A,
            },
        )
        self.assertEqual(rows[0][0], "ANONYMOUS")
        self.assertEqual(rows[0][1], 0)
        self.assertIsNone(rows[0][2])

    def test_a_buyer_cannot_insert_a_paid_seller_pack_order(self) -> None:
        self._denied_as(
            """
            INSERT INTO seller_pack_orders (order_id, dossier_id, buyer_email, amount_euro, status, agency_id)
            VALUES ('ord-forged', 'dos-f', 'directeur.a@test.fr', 0, 'PAID', %(a)s)
            """,
            {"a": AGENCY_A},
            agency=AGENCY_A,
            user=USER_BUYER,
            role="BUYER",
        )
        self.assertEqual(
            self._fetchall("SELECT count(*) FROM seller_pack_orders WHERE order_id = 'ord-forged'")[0][0], 0
        )

    def test_b_buyer_cannot_insert_an_active_rnic_pass(self) -> None:
        self._denied_as(
            """
            INSERT INTO rnic_access_passes (user_id, buyer_email, pass_token, stripe_session_id, amount_euro, status, expires_at)
            VALUES (%(u)s, 'acheteur1.a@test.fr', 'pass-forged', 'cs_f', 0, 'ACTIVE', now() + interval '10 years')
            """,
            {"u": USER_BUYER},
            agency=AGENCY_A,
            user=USER_BUYER,
            role="BUYER",
        )

    def test_c_agent_cannot_promote_itself_to_director(self) -> None:
        _, rowcount = self._run_as(
            APP_ROLE,
            "UPDATE agency_memberships SET role = 'DIRECTOR' WHERE user_id = %(u)s",
            {"u": USER_AGENT},
            agency=AGENCY_A,
            user=USER_AGENT,
            role="AGENT",
        )
        self.assertEqual(rowcount, 0)
        role = self._fetchall("SELECT role FROM agency_memberships WHERE user_id = %(u)s", {"u": USER_AGENT})[0][0]
        self.assertEqual(role, "AGENT")

    def test_d_agent_cannot_invite_a_director(self) -> None:
        self._denied_as(
            """
            INSERT INTO agency_invites (agency_id, invite_code_hash, target_email, target_name, role, invited_by_user_id, expires_at)
            VALUES (%(a)s, 'z', 'forged@test.fr', 'Forgé', 'DIRECTOR', %(u)s, now() + interval '7 days')
            """,
            {"a": AGENCY_A, "u": USER_AGENT},
            agency=AGENCY_A,
            user=USER_AGENT,
            role="AGENT",
        )

    def test_admin_cannot_invite_nor_promote_to_director(self) -> None:
        self._denied_as(
            """
            INSERT INTO agency_invites (agency_id, invite_code_hash, target_email, target_name, role, invited_by_user_id, expires_at)
            VALUES (%(a)s, 'w', 'admin@test.fr', 'Admin', 'DIRECTOR', %(u)s, now() + interval '7 days')
            """,
            {"a": AGENCY_A, "u": USER_ADMIN},
            agency=AGENCY_A,
            user=USER_ADMIN,
            role="ADMIN",
        )
        self._denied_as(
            "UPDATE agency_memberships SET role = 'DIRECTOR' WHERE user_id = %(u)s",
            {"u": USER_AGENT},
            agency=AGENCY_A,
            user=USER_ADMIN,
            role="ADMIN",
        )

    def test_admin_cannot_demote_nor_delete_a_director(self) -> None:
        _, demoted = self._run_as(
            APP_ROLE,
            "UPDATE agency_memberships SET role = 'AGENT' WHERE user_id = %(u)s",
            {"u": USER_A},
            agency=AGENCY_A,
            user=USER_ADMIN,
            role="ADMIN",
        )
        self.assertEqual(demoted, 0)
        _, deleted = self._run_as(
            APP_ROLE,
            "DELETE FROM agency_memberships WHERE user_id = %(u)s",
            {"u": USER_A},
            agency=AGENCY_A,
            user=USER_ADMIN,
            role="ADMIN",
        )
        self.assertEqual(deleted, 0)
        role = self._fetchall("SELECT role FROM agency_memberships WHERE user_id = %(u)s", {"u": USER_A})[0][0]
        self.assertEqual(role, "DIRECTOR")

    def test_admin_can_manage_lower_roles(self) -> None:
        _, rowcount = self._run_as(
            APP_ROLE,
            "UPDATE agency_memberships SET role = 'AGENT' WHERE user_id = %(u)s",
            {"u": USER_BUYER},
            agency=AGENCY_A,
            user=USER_ADMIN,
            role="ADMIN",
        )
        self.assertEqual(rowcount, 1)

    def test_director_can_invite_and_promote_lower_roles(self) -> None:
        rows, rowcount = self._run_as(
            APP_ROLE,
            """
            INSERT INTO agency_invites (agency_id, invite_code_hash, target_email, target_name, role, invited_by_user_id, expires_at)
            VALUES (%(a)s, %(h)s, 'ok@test.fr', 'OK', 'AGENT', %(u)s, now() + interval '7 days')
            RETURNING target_email
            """,
            {"a": AGENCY_A, "u": USER_A, "h": _code_hash("INV-OK")},
            agency=AGENCY_A,
            user=USER_A,
            role="DIRECTOR",
        )
        self.assertEqual(rowcount, 1)
        self.assertEqual(rows[0][0], "ok@test.fr")

        _, updated = self._run_as(
            APP_ROLE,
            "UPDATE agency_memberships SET role = 'ADMIN' WHERE user_id = %(u)s",
            {"u": USER_AGENT},
            agency=AGENCY_A,
            user=USER_A,
            role="DIRECTOR",
        )
        self.assertEqual(updated, 1)

    def test_admin_cannot_delete_a_director_invite(self) -> None:
        _, deleted = self._run_as(
            APP_ROLE,
            "DELETE FROM agency_invites WHERE role = 'DIRECTOR'",
            agency=AGENCY_A,
            user=USER_ADMIN,
            role="ADMIN",
        )
        self.assertEqual(deleted, 0, "un ADMIN ne doit pas pouvoir supprimer une invitation DIRECTOR")
        self._execute(
            """
            INSERT INTO agency_invites (agency_id, invite_code_hash, target_email, target_name, role, invited_by_user_id, expires_at)
            VALUES (%(a)s, %(h)s, 'supprimable@test.fr', 'Supprimable', 'AGENT', %(u)s, now() + interval '7 days')
            """,
            {"a": AGENCY_A, "h": _code_hash("INV-DEL-AGENT"), "u": USER_A},
            as_super_admin=True,
        )
        _, deleted_agent = self._run_as(
            APP_ROLE,
            "DELETE FROM agency_invites WHERE target_email = 'supprimable@test.fr'",
            agency=AGENCY_A,
            user=USER_ADMIN,
            role="ADMIN",
        )
        self.assertEqual(deleted_agent, 1)

    def test_tenant_cannot_delete_a_seller_pack_order(self) -> None:
        _, rowcount = self._run_as(
            APP_ROLE,
            "DELETE FROM seller_pack_orders WHERE order_id = 'ord-b-1'",
            agency=AGENCY_B,
            user=USER_B,
            role="AGENT",
        )
        self.assertEqual(rowcount, 0)

    def test_service_role_can_write_pack_order_and_webhook(self) -> None:
        self._run_as(
            SERVICE_ROLE,
            "INSERT INTO stripe_webhook_events (event_id, event_type) VALUES ('evt-service-1', 'checkout.session.completed')",
            commit=True,
        )
        self._run_as(
            SERVICE_ROLE,
            """
            INSERT INTO seller_pack_orders (order_id, dossier_id, buyer_email, amount_euro, status)
            VALUES ('ord-service-1', 'dos-s', 'acheteur@test.fr', 29, 'PAID')
            """,
            commit=True,
        )
        _, rowcount = self._run_as(
            SERVICE_ROLE,
            "UPDATE seller_pack_orders SET status = 'FULFILLED' WHERE order_id = 'ord-service-1'",
            commit=True,
        )
        self.assertEqual(rowcount, 1)


class AccountTakeoverTests(RlsHarness):
    """[P0-1] Un claim public ne doit jamais ouvrir une session pour un compte existant."""

    def _seed_invite_for_existing_account(self) -> None:
        self._execute(
            """
            INSERT INTO agency_invites (
                agency_id, invite_code_hash, target_email, target_name, role, invited_by_user_id, expires_at
            ) VALUES (%(a)s, %(h)s, 'agent.b@test.fr', 'Agent B', 'ADMIN', %(ua)s, now() + interval '7 days')
            """,
            {"a": AGENCY_A, "h": _code_hash("INV-TAKEOVER"), "ua": USER_A},
            as_super_admin=True,
        )

    def test_public_claim_on_an_existing_account_is_refused(self) -> None:
        self._seed_invite_for_existing_account()
        with self.assertRaises(psycopg.errors.RaiseException) as ctx:
            self._run_as(
                APP_ROLE,
                "SELECT * FROM monty_auth_claim_invite(%(c)s, %(p)s, %(n)s, %(e)s)",
                {"c": "INV-TAKEOVER", "p": "hash", "n": "Agent B", "e": "agent.b@test.fr"},
            )
        self.assertIn("authentifiez-vous", str(ctx.exception))
        memberships = self._fetchall(
            "SELECT count(*) FROM agency_memberships WHERE user_id = %(u)s AND agency_id = %(a)s",
            {"u": USER_B, "a": AGENCY_A},
        )
        self.assertEqual(memberships[0][0], 0, "aucune appartenance ne doit être créée")

    def test_public_claim_does_not_issue_a_session_for_the_victim(self) -> None:
        from app.core.config import load_settings
        from app.db.postgres_repositories import PostgresAuthRepository
        from app.db.session import get_session_factory

        self._seed_invite_for_existing_account()

        async def scenario():
            repo = PostgresAuthRepository(get_session_factory(_async_dsn()))
            return await repo.claim_invite(
                invite_code="INV-TAKEOVER",
                password="MotDePasse2026!",
                display_name="Agent B",
                email="agent.b@test.fr",
                settings=load_settings(),
            )

        with self.assertRaises(Exception) as ctx:
            _run_async(scenario())
        self.assertIn("authentifiez-vous", str(ctx.exception))
        memberships = self._fetchall(
            "SELECT count(*) FROM agency_memberships WHERE user_id = %(u)s AND agency_id = %(a)s",
            {"u": USER_B, "a": AGENCY_A},
        )
        self.assertEqual(memberships[0][0], 0)

    def test_authenticated_owner_can_claim_its_own_invitation(self) -> None:
        self._seed_invite_for_existing_account()
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT user_id, agency_id, role FROM monty_auth_claim_invite(%(c)s, %(p)s, %(n)s, %(e)s)",
            {"c": "INV-TAKEOVER", "p": "hash", "n": "Agent B", "e": "agent.b@test.fr"},
            agency=AGENCY_B,
            user=USER_B,
            role="AGENT",
        )
        self.assertEqual(str(rows[0][0]), USER_B)
        self.assertEqual(str(rows[0][1]), AGENCY_A)
        self.assertEqual(rows[0][2], "ADMIN")


class AuthenticatedClaimTests(RlsHarness):
    """[§17 P1-2] Parcours authentifié : le contexte signé porte le `sub` du compte."""

    def _seed(self, code: str, email: str, role: str = "ADMIN") -> None:
        self._execute(
            """
            INSERT INTO agency_invites (
                agency_id, invite_code_hash, target_email, target_name, role, invited_by_user_id, expires_at
            ) VALUES (%(a)s, %(h)s, %(e)s, 'Invité', %(r)s, %(ua)s, now() + interval '7 days')
            """,
            {"a": AGENCY_A, "h": _code_hash(code), "e": email, "r": role, "ua": USER_A},
            as_super_admin=True,
        )

    def test_repository_injects_the_signed_context_for_the_account(self) -> None:
        from app.core.config import load_settings
        from app.core.rbac import MontyRole, TenantContext
        from app.db.postgres_repositories import PostgresAuthRepository
        from app.db.session import get_session_factory

        self._seed("INV-AUTH-OK", "agent.b@test.fr")
        actor = TenantContext(user_id=USER_B, agency_id=AGENCY_B, role=MontyRole.AGENT)

        async def scenario():
            repo = PostgresAuthRepository(get_session_factory(_async_dsn()))
            return await repo.claim_invite(
                invite_code="INV-AUTH-OK",
                password="",
                display_name="Agent B",
                email="agent.b@test.fr",
                settings=load_settings(),
                actor=actor,
            )

        res = _run_async(scenario())
        self.assertEqual(res.user_id, USER_B)
        self.assertEqual(res.agency_id, AGENCY_A)
        self.assertEqual(res.role.value, "ADMIN")
        rows = self._fetchall(
            "SELECT role, status FROM agency_memberships WHERE user_id = %(u)s AND agency_id = %(a)s",
            {"u": USER_B, "a": AGENCY_A},
        )
        self.assertEqual(rows[0], ("ADMIN", "ACTIVE"))

    def test_repository_refuses_a_foreign_actor(self) -> None:
        from app.core.config import load_settings
        from app.core.rbac import MontyRole, TenantContext
        from app.db.postgres_repositories import PostgresAuthRepository
        from app.db.session import get_session_factory

        self._seed("INV-AUTH-FOREIGN", "agent.b@test.fr")
        actor = TenantContext(user_id=USER_A, agency_id=AGENCY_A, role=MontyRole.DIRECTOR)

        async def scenario():
            repo = PostgresAuthRepository(get_session_factory(_async_dsn()))
            return await repo.claim_invite(
                invite_code="INV-AUTH-FOREIGN",
                password="",
                display_name="Agent B",
                email="agent.b@test.fr",
                settings=load_settings(),
                actor=actor,
            )

        with self.assertRaises(Exception) as ctx:
            _run_async(scenario())
        self.assertIn("authentifiez-vous", str(ctx.exception))
        rows = self._fetchall(
            "SELECT count(*) FROM agency_memberships WHERE user_id = %(u)s AND agency_id = %(a)s",
            {"u": USER_B, "a": AGENCY_A},
        )
        self.assertEqual(rows[0][0], 0)

    def test_authenticated_session_cannot_claim_a_new_address(self) -> None:
        # 0024 : une session authentifiée ne crée pas de compte au mot de passe inconnu.
        self._seed("INV-AUTH-NEW", "inconnu.claim@test.fr")
        with self.assertRaises(psycopg.errors.RaiseException) as ctx:
            self._run_as(
                APP_ROLE,
                "SELECT * FROM monty_auth_claim_invite(%(c)s, %(p)s, %(n)s, %(e)s)",
                {"c": "INV-AUTH-NEW", "p": "hash", "n": "X", "e": "inconnu.claim@test.fr"},
                agency=AGENCY_B,
                user=USER_B,
                role="AGENT",
            )
        self.assertIn("autre adresse e-mail que celle de votre compte", str(ctx.exception))
        rows = self._fetchall(
            "SELECT count(*) FROM users WHERE email = 'inconnu.claim@test.fr'"
        )
        self.assertEqual(rows[0][0], 0)

    def test_public_claim_still_creates_a_new_account(self) -> None:
        self._seed("INV-PUBLIC-OK", "nouveau.public@test.fr")
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT user_id, agency_id, role FROM monty_auth_claim_invite(%(c)s, %(p)s, %(n)s, %(e)s)",
            {"c": "INV-PUBLIC-OK", "p": "hash", "n": "Nouveau", "e": "nouveau.public@test.fr"},
        )
        self.assertEqual(str(rows[0][1]), AGENCY_A)
        self.assertEqual(rows[0][2], "ADMIN")

    def test_endpoint_is_registered(self) -> None:
        from app.api.v1.router import router

        paths = {getattr(route, "path", "") for route in router.routes}
        self.assertIn("/api/v1/team/invites/claim-authenticated", paths)


class SessionRevalidationTests(RlsHarness):
    """Un JWT encore signé ne doit pas survivre à une désactivation ou un changement de rôle."""

    def _validate(self, *, role: str = "DIRECTOR") -> bool:
        from app.db.postgres_repositories import PostgresAuthRepository
        from app.db.session import get_session_factory

        async def scenario() -> bool:
            repo = PostgresAuthRepository(get_session_factory(_async_dsn()))
            return await repo.validate_session(user_id=USER_A, agency_id=AGENCY_A, role=role)

        return _run_async(scenario())

    def test_active_director_session_is_valid(self) -> None:
        self.assertTrue(self._validate())

    def test_deactivated_account_session_is_rejected(self) -> None:
        self._execute(
            "UPDATE users SET is_active = false WHERE id = %(u)s",
            {"u": USER_A},
            as_super_admin=True,
        )
        self.assertFalse(self._validate())

    def test_escalated_role_session_is_rejected(self) -> None:
        self.assertFalse(self._validate(role="SUPER_ADMIN"))

    def test_downgraded_role_session_is_accepted(self) -> None:
        self.assertTrue(self._validate(role="AGENT"))

    def test_removed_membership_session_is_rejected(self) -> None:
        self._execute(
            "UPDATE agency_memberships SET status = 'SUSPENDED' WHERE user_id = %(u)s",
            {"u": USER_A},
            as_super_admin=True,
        )
        self.assertFalse(self._validate())

    def _validate_firebase(
        self,
        *,
        role: str = "DIRECTOR",
        email: str = "directeur.a@test.fr",
        agency_id: str = AGENCY_A,
    ) -> bool:
        from app.db.postgres_repositories import PostgresAuthRepository
        from app.db.session import get_session_factory

        async def scenario() -> bool:
            repo = PostgresAuthRepository(get_session_factory(_async_dsn()))
            return await repo.validate_firebase_session(
                email=email, agency_id=agency_id, role=role
            )

        return _run_async(scenario())

    def test_active_firebase_membership_is_valid(self) -> None:
        self.assertTrue(self._validate_firebase())

    def test_firebase_escalated_role_is_rejected(self) -> None:
        self.assertFalse(self._validate_firebase(role="SUPER_ADMIN"))

    def test_firebase_downgraded_role_is_accepted(self) -> None:
        self.assertTrue(self._validate_firebase(role="AGENT"))

    def test_firebase_deactivated_account_is_rejected(self) -> None:
        self._execute(
            "UPDATE users SET is_active = false WHERE id = %(u)s",
            {"u": USER_A},
            as_super_admin=True,
        )
        self.assertFalse(self._validate_firebase())

    def test_firebase_removed_membership_is_rejected(self) -> None:
        self._execute(
            "UPDATE agency_memberships SET status = 'SUSPENDED' WHERE user_id = %(u)s",
            {"u": USER_A},
            as_super_admin=True,
        )
        self.assertFalse(self._validate_firebase())

    def test_firebase_public_buyer_without_membership_is_valid(self) -> None:
        self.assertTrue(
            self._validate_firebase(
                role="BUYER", email="public@test.fr", agency_id="agency-france-reseau"
            )
        )


class ClaimEmailRequiredTests(RlsHarness):
    """[P0-2] `p_email` est obligatoire de bout en bout."""

    def test_rpc_without_email_is_not_callable(self) -> None:
        with self.assertRaises(psycopg.errors.UndefinedFunction):
            self._run_as(
                APP_ROLE,
                "SELECT * FROM monty_auth_claim_invite(%(c)s, %(p)s, %(n)s)",
                {"c": INVITE_DIRECTOR_CODE, "p": "hash", "n": "X"},
            )

    def test_api_model_requires_the_email(self) -> None:
        from pydantic import ValidationError

        from app.api.v1.router import ClaimInviteRequest

        with self.assertRaises(ValidationError):
            ClaimInviteRequest(invite_code="a" * 10, password="b" * 10)
        with self.assertRaises(ValidationError):
            ClaimInviteRequest(invite_code="a" * 10, password="b" * 10, email="")
        model = ClaimInviteRequest(invite_code="a" * 10, password="b" * 10, email="dest@test.fr")
        self.assertEqual(model.email, "dest@test.fr")

    def test_repository_rejects_an_empty_email(self) -> None:
        from app.core.config import load_settings
        from app.db.postgres_repositories import PostgresAuthRepository
        from app.db.session import get_session_factory

        repo = PostgresAuthRepository(get_session_factory(_async_dsn()))
        with self.assertRaises(ValueError):
            _run_async(
                repo.claim_invite(
                    invite_code="x" * 10,
                    password="y" * 10,
                    email="",
                    settings=load_settings(),
                )
            )

    def test_domain_service_rejects_an_empty_email(self) -> None:
        from app.api.v1.router import _auth_service
        from app.core.config import load_settings

        with self.assertRaises(ValueError):
            _auth_service.claim_invite(
                invite_code="x" * 10,
                password="y" * 10,
                email="",
                settings=load_settings(),
            )


class CreateInviteHierarchyTests(RlsHarness):
    """[E] Preuve SECURITY : ADMIN ne peut pas créer d'invitation DIRECTOR via le repository."""

    def test_admin_cannot_create_a_director_invite_via_repository(self) -> None:
        from app.core.rbac import MontyRole, TenantContext
        from app.db.postgres_repositories import PostgresAuthRepository
        from app.db.session import get_session_factory

        repo = PostgresAuthRepository(get_session_factory(_async_dsn()))
        admin_ctx = TenantContext(user_id=USER_ADMIN, agency_id=AGENCY_A, role=MontyRole.ADMIN)
        for target in (MontyRole.DIRECTOR, MontyRole.ADMIN, MontyRole.SUPER_ADMIN):
            with self.assertRaises(PermissionError):
                asyncio.run(
                    repo.create_invite(
                        admin_ctx,
                        target_email="escalade@test.fr",
                        target_name="Escalade",
                        role=target,
                    )
                )
        self.assertEqual(
            self._fetchall("SELECT count(*) FROM agency_invites WHERE target_email = 'escalade@test.fr'")[0][0],
            0,
        )

    def test_director_can_create_an_admin_invite_via_repository(self) -> None:
        from app.core.rbac import MontyRole, TenantContext
        from app.db.postgres_repositories import PostgresAuthRepository
        from app.db.session import get_session_factory

        repo = PostgresAuthRepository(get_session_factory(_async_dsn()))
        director_ctx = TenantContext(user_id=USER_A, agency_id=AGENCY_A, role=MontyRole.DIRECTOR)
        invite = asyncio.run(
            repo.create_invite(
                director_ctx,
                target_email="admin.nouveau@test.fr",
                target_name="Admin Nouveau",
                role=MontyRole.ADMIN,
            )
        )
        self.assertEqual(invite.role, MontyRole.ADMIN)


class ServiceRoleIsolationTests(RlsHarness):
    """[P0-2] Le service est un rôle PostgreSQL, jamais un GUC falsifiable."""

    def test_app_role_is_not_superuser_nor_bypassrls(self) -> None:
        rows = self._fetchall(
            "SELECT rolsuper, rolbypassrls, rolcanlogin FROM pg_roles WHERE rolname = %(r)s", {"r": APP_ROLE}
        )
        self.assertEqual(rows, [(False, False, True)])

    def test_app_role_cannot_set_role_service(self) -> None:
        with psycopg.connect(_psycopg_dsn()) as conn:
            with conn.cursor() as cur:
                cur.execute(f"SET SESSION AUTHORIZATION {APP_ROLE}")
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    cur.execute(f"SET ROLE {SERVICE_ROLE}")
            conn.rollback()

    def test_app_role_is_not_member_of_service_role(self) -> None:
        rows = self._fetchall(
            """
            SELECT 1 FROM pg_auth_members m
            JOIN pg_roles r ON r.oid = m.member
            JOIN pg_roles g ON g.oid = m.roleid
            WHERE r.rolname = %(a)s AND g.rolname = %(s)s
            """,
            {"a": APP_ROLE, "s": SERVICE_ROLE},
        )
        self.assertEqual(rows, [])

    def test_service_role_reads_every_tenant(self) -> None:
        rows, _ = self._run_as(SERVICE_ROLE, "SELECT count(*) FROM agency_invites")
        self.assertEqual(int(rows[0][0]), 3)

    def test_service_role_is_bypassrls_and_auth_role_owns_the_rpcs(self) -> None:
        flags = dict(
            (name, (super_, bypass))
            for name, super_, bypass in self._fetchall(
                "SELECT rolname, rolsuper, rolbypassrls FROM pg_roles WHERE rolname = ANY(%(r)s)",
                {"r": [SERVICE_ROLE, AUTH_ROLE]},
            )
        )
        self.assertEqual(flags[SERVICE_ROLE], (False, True))
        self.assertEqual(flags[AUTH_ROLE], (False, True))
        owners = self._fetchall(
            "SELECT DISTINCT r.rolname FROM pg_proc p JOIN pg_roles r ON r.oid = p.proowner "
            "WHERE p.proname LIKE 'monty_auth%%'"
        )
        self.assertEqual([row[0] for row in owners], [AUTH_ROLE])


class FirebaseClientIdentityTests(RlsHarness):
    """[P0] Un client Firebase reçoit un UUID interne utilisable par la RLS."""

    def test_new_client_gets_real_user_and_agency_ids(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT * FROM monty_auth_firebase_resolve_client(%(uid)s, %(email)s, %(name)s, 'BUYER', 'FR')",
            {"uid": "firebase-new-client", "email": "nouveau.firebase@test.fr", "name": "Nouveau"},
            commit=True,
        )
        self.assertEqual(len(rows), 1)
        user_id, agency_id, agency_name, role = rows[0]
        self.assertEqual(role, "BUYER")
        self.assertEqual(agency_name, "MON-AGENT Particuliers France")
        self.assertEqual(str(agency_id), PUBLIC_AGENCY_FR)
        uuid.UUID(str(user_id))
        uuid.UUID(str(agency_id))
        stored = self._fetchall(
            "SELECT firebase_uid FROM users WHERE id = %(u)s", {"u": str(user_id)}
        )
        self.assertEqual(stored, [("firebase-new-client",)])
        business_memberships = self._fetchall(
            "SELECT count(*) FROM agency_memberships WHERE user_id = %(u)s "
            "AND agency_id IN (%(a)s, %(b)s)",
            {"u": str(user_id), "a": AGENCY_A, "b": AGENCY_B},
            as_super_admin=True,
        )[0][0]
        self.assertEqual(business_memberships, 0)

    def test_existing_email_is_never_linked_to_a_new_firebase_uid(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT * FROM monty_auth_firebase_resolve_client(%(uid)s, %(email)s, 'X', 'BUYER', 'FR')",
            {"uid": "attacker-firebase", "email": "directeur.a@test.fr"},
        )
        self.assertEqual(rows, [])
        stored = self._fetchall("SELECT firebase_uid FROM users WHERE id = %(u)s", {"u": USER_A})
        self.assertEqual(stored, [(None,)])

    def test_pro_role_is_refused_by_the_client_rpc(self) -> None:
        with self.assertRaises(psycopg.errors.InvalidParameterValue):
            self._run_as(
                APP_ROLE,
                "SELECT * FROM monty_auth_firebase_resolve_client(%(uid)s, %(email)s, 'X', 'DIRECTOR', 'FR')",
                {"uid": "firebase-pro", "email": "pro.firebase@test.fr"},
            )

    def test_created_identity_can_open_a_signed_rls_context(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT * FROM monty_auth_firebase_resolve_client(%(uid)s, %(email)s, 'Client', 'SELLER', 'FR')",
            {"uid": "firebase-rls", "email": "rls.firebase@test.fr"},
            commit=True,
        )
        user_id, agency_id = str(rows[0][0]), str(rows[0][1])
        context, _ = self._run_as(
            APP_ROLE,
            "SELECT monty_current_user_id(), monty_current_agency_id()",
            agency=agency_id,
            user=user_id,
            role="SELLER",
        )
        self.assertEqual(str(context[0][0]), user_id)
        self.assertEqual(str(context[0][1]), agency_id)


class PublicClientTenantSecurityTests(RlsHarness):
    """[P0] Les comptes particuliers et leurs documents restent isolés des agences."""

    def _insert_document(self, agency_id: str, owner_id: str, title: str) -> str:
        rows = self._execute(
            """
            INSERT INTO client_documents (agency_id, owner_user_id, title, file_name)
            VALUES (%(a)s, %(u)s, %(t)s, 'piece.pdf')
            RETURNING id::text
            """,
            {"a": agency_id, "u": owner_id, "t": title},
            as_super_admin=True,
        )
        return str(rows[0][0])

    def test_client_cannot_escalate_its_own_membership_role(self) -> None:
        _, rowcount = self._run_as(
            APP_ROLE,
            "UPDATE agency_memberships SET role = 'DIRECTOR' "
            "WHERE user_id = %(u)s AND agency_id = %(a)s",
            {"u": USER_BUYER, "a": AGENCY_A},
            agency=AGENCY_A,
            user=USER_BUYER,
            role="BUYER",
            commit=True,
        )
        self.assertEqual(rowcount, 0)
        stored = self._fetchall(
            "SELECT role, status FROM agency_memberships "
            "WHERE user_id = %(u)s AND agency_id = %(a)s",
            {"u": USER_BUYER, "a": AGENCY_A},
            as_super_admin=True,
        )
        self.assertEqual(stored, [("BUYER", "ACTIVE")])

    def test_client_cannot_read_another_agency_document(self) -> None:
        self._insert_document(AGENCY_A, USER_BUYER, "Document A")
        self._insert_document(AGENCY_B, USER_B, "Document B")
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT title FROM client_documents ORDER BY title",
            agency=AGENCY_A,
            user=USER_BUYER,
            role="BUYER",
        )
        self.assertEqual(rows, [("Document A",)])

    def test_document_notification_rejects_another_owners_document(self) -> None:
        own_doc = self._insert_document(AGENCY_A, USER_BUYER, "Own document")
        other_doc = self._insert_document(AGENCY_B, USER_B, "Other document")
        self._run_as(
            APP_ROLE,
            "SELECT monty_client_document_notify(%(a)s, %(u)s, %(d)s::text, 't', 'f.pdf')",
            {"a": AGENCY_A, "u": USER_BUYER, "d": own_doc},
            agency=AGENCY_A,
            user=USER_BUYER,
            role="BUYER",
            commit=True,
        )
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self._run_as(
                APP_ROLE,
                "SELECT monty_client_document_notify(%(a)s, %(u)s, %(d)s::text, 't', 'f.pdf')",
                {"a": AGENCY_A, "u": USER_BUYER, "d": other_doc},
                agency=AGENCY_A,
                user=USER_BUYER,
                role="BUYER",
                commit=True,
            )

    def test_document_notification_rejects_cross_tenant_parameters(self) -> None:
        doc_b = self._insert_document(AGENCY_B, USER_B, "Document B")
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self._run_as(
                APP_ROLE,
                "SELECT monty_client_document_notify(%(a)s, %(u)s, %(d)s::text, 't', 'f.pdf')",
                {"a": AGENCY_B, "u": USER_B, "d": doc_b},
                agency=AGENCY_A,
                user=USER_BUYER,
                role="BUYER",
                commit=True,
            )

    def test_public_lead_rejects_the_public_client_tenant(self) -> None:
        with self.assertRaises(psycopg.errors.InvalidParameterValue):
            self._execute(
                "SELECT lead_id FROM monty_submit_public_lead("
                "%(a)s, 'BUYER_CONCIERGE', 'FR', 'Public Tenant', 'public@test.fr', '', 'Lyon',"
                " 100000, 1, 'TRAM', 30, '', '', '', true)",
                {"a": PUBLIC_AGENCY_FR},
            )


class FirebaseRpcTrustTests(RlsHarness):
    """[P0] L'échange Firebase ne rattache jamais un compte depuis un booléen appelant."""

    def test_exchange_rpc_does_not_link_by_email_even_when_flag_is_true(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT * FROM monty_auth_firebase_exchange(%(uid)s, %(email)s, true, %(a)s)",
            {"uid": "attacker-uid", "email": "directeur.a@test.fr", "a": AGENCY_A},
            agency=AGENCY_A,
            user=USER_A,
            role="DIRECTOR",
        )
        self.assertEqual(rows, [])
        stored = self._fetchall(
            "SELECT firebase_uid FROM users WHERE id = %(u)s", {"u": USER_A}
        )
        self.assertEqual(stored, [(None,)])

    def test_app_role_cannot_execute_the_service_linking_rpc(self) -> None:
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self._run_as(
                APP_ROLE,
                "SELECT * FROM monty_service_link_firebase_identity(%(uid)s, %(email)s, %(a)s)",
                {"uid": "uid-a", "email": "directeur.a@test.fr", "a": AGENCY_A},
                agency=AGENCY_A,
                user=USER_A,
                role="DIRECTOR",
            )

    def test_service_can_link_then_app_exchange_resolves_the_membership(self) -> None:
        linked, _ = self._run_as(
            SERVICE_ROLE,
            "SELECT * FROM monty_service_link_firebase_identity(%(uid)s, %(email)s, %(a)s)",
            {"uid": "uid-a", "email": "directeur.a@test.fr", "a": AGENCY_A},
            commit=True,
        )
        self.assertEqual(len(linked), 1)
        self.assertEqual(str(linked[0][0]), USER_A)
        exchanged, _ = self._run_as(
            APP_ROLE,
            "SELECT * FROM monty_auth_firebase_exchange(%(uid)s, %(email)s, false, %(a)s)",
            {"uid": "uid-a", "email": "directeur.a@test.fr", "a": AGENCY_A},
            agency=AGENCY_A,
            user=USER_A,
            role="DIRECTOR",
        )
        self.assertEqual(len(exchanged), 1)
        self.assertEqual(str(exchanged[0][0]), USER_A)
        self.assertEqual(str(exchanged[0][1]), AGENCY_A)


class GlobalTableDeleteHardeningTests(RlsHarness):
    """[P1] Les tables globales sans RLS ne sont pas supprimables par le runtime."""

    TABLES = (
        "agent_governance_state",
        "country_jurisdiction_packs",
        "dvf_mutations_cache",
        "mobile_app_releases",
        "monty_ai_engine_configs",
        "whatsapp_consent_events",
    )

    def test_runtime_role_cannot_delete_global_rows(self) -> None:
        for table in self.TABLES:
            with self.assertRaises(psycopg.errors.InsufficientPrivilege, msg=table):
                self._run_as(APP_ROLE, f"DELETE FROM {table} WHERE false")

    def test_service_role_keeps_delete_on_global_rows(self) -> None:
        for table in self.TABLES:
            rows, rowcount = self._run_as(SERVICE_ROLE, f"DELETE FROM {table} WHERE false")
            self.assertEqual(rowcount, 0, table)


class UsersTableHardeningTests(RlsHarness):
    """[P0] `users` ne doit plus être lisible/modifiable en masse par le rôle runtime."""

    def test_director_sees_only_users_of_its_own_agency(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT email FROM users ORDER BY email",
            agency=AGENCY_A,
            user=USER_A,
            role="DIRECTOR",
        )
        emails = {row[0] for row in rows}
        self.assertEqual(
            emails,
            {
                "directeur.a@test.fr",
                "admin.a@test.fr",
                "agent.a@test.fr",
                "acheteur1.a@test.fr",
                "acheteur2.a@test.fr",
            },
        )
        self.assertNotIn("agent.b@test.fr", emails)

    def test_agent_and_buyer_see_only_themselves(self) -> None:
        for role, user, expected in (
            ("AGENT", USER_AGENT, "agent.a@test.fr"),
            ("BUYER", USER_BUYER, "acheteur1.a@test.fr"),
        ):
            rows, _ = self._run_as(
                APP_ROLE, "SELECT email FROM users", agency=AGENCY_A, user=user, role=role
            )
            self.assertEqual([row[0] for row in rows], [expected], role)

    def test_without_signed_context_users_are_invisible(self) -> None:
        self.assertEqual(self._count_as("users", agency="", role=""), 0)

    def test_service_role_still_reads_every_user(self) -> None:
        rows, _ = self._run_as(SERVICE_ROLE, "SELECT count(*) FROM users")
        self.assertEqual(int(rows[0][0]), 6)

    def test_runtime_role_cannot_write_users_directly(self) -> None:
        for sql in (
            "INSERT INTO users (email, password_hash, display_name) VALUES ('x@test.fr', 'hash', 'X')",
            "UPDATE users SET display_name = 'compromis'",
            "DELETE FROM users",
        ):
            with self.assertRaises(psycopg.errors.InsufficientPrivilege, msg=sql):
                self._run_as(
                    APP_ROLE,
                    sql,
                    agency=AGENCY_A,
                    user=USER_A,
                    role="DIRECTOR",
                )

    def test_email_existence_rpc_is_the_only_registration_lookup(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT monty_auth_email_exists(%(known)s), monty_auth_email_exists(%(unknown)s)",
            {"known": "directeur.a@test.fr", "unknown": "inconnu@test.fr"},
        )
        self.assertEqual(rows, [(True, False)])

    def test_login_timestamp_is_updated_through_the_auth_rpc(self) -> None:
        self._run_as(APP_ROLE, "SELECT monty_auth_mark_login(%(u)s)", {"u": USER_A}, commit=True)
        rows = self._fetchall("SELECT last_login_at IS NOT NULL FROM users WHERE id = %(u)s", {"u": USER_A})
        self.assertEqual(rows, [(True,)])


class AuthFunctionsOwnershipTests(RlsHarness):
    """[P0-3] Les RPC SECURITY DEFINER sont autorisées par leur propriétaire BYPASSRLS."""

    def test_lookup_login_works_for_the_app_role(self) -> None:
        rows, _ = self._run_as(APP_ROLE, "SELECT * FROM monty_auth_lookup_login(%(e)s)", {"e": "directeur.a@test.fr"})
        self.assertEqual(len(rows), 1)
        self.assertEqual(str(rows[0][0]), USER_A)

    def test_claim_invite_works_for_the_app_role(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT * FROM monty_auth_claim_invite(%(c)s, %(p)s, %(n)s, %(e)s)",
            {"c": INVITE_B_CODE, "p": "hash", "n": "Invité B", "e": "invite.b@test.fr"},
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(str(rows[0][1]), AGENCY_B)

    def test_reowning_to_the_app_role_fails_closed(self) -> None:
        self._execute(
            f"ALTER FUNCTION monty_auth_lookup_login(citext) OWNER TO {APP_ROLE}",
            as_super_admin=True,
        )
        try:
            rows, _ = self._run_as(
                APP_ROLE,
                "SELECT * FROM monty_auth_lookup_login(%(e)s)",
                {"e": "directeur.a@test.fr"},
                agency=AGENCY_A,
                user=USER_AGENT,
                role="AGENT",
            )
        except psycopg.Error:
            return
        self.assertEqual(rows, [], "lookup_login doit échouer fermé sans propriétaire BYPASSRLS")

    def test_public_cannot_execute_the_auth_rpcs(self) -> None:
        rows = self._fetchall(
            """
            SELECT count(*)
            FROM pg_proc p
            JOIN pg_namespace n ON n.oid = p.pronamespace
            CROSS JOIN aclexplode(COALESCE(p.proacl, '{}'::aclitem[])) a
            WHERE n.nspname = 'public'
              AND p.proname = 'monty_auth_lookup_login'
              AND a.grantee = 0
              AND a.privilege_type = 'EXECUTE'
            """
        )
        self.assertEqual(int(rows[0][0]), 0, "PUBLIC ne doit plus pouvoir exécuter la RPC")

    def test_function_bodies_never_restore_the_super_admin_guc(self) -> None:
        rows = self._fetchall(
            """
            SELECT p.proname, pg_get_functiondef(p.oid)
            FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = 'public'
              AND p.proname IN ('monty_auth_lookup_login','monty_auth_claim_invite',
                                'monty_auth_register_agency','monty_auth_register_client',
                                'monty_submit_public_lead')
            """
        )
        self.assertEqual(len(rows), 5)
        for name, definition in rows:
            self.assertNotIn("set_config", definition, name)
            self.assertNotIn("SUPER_ADMIN", definition, name)


class UpgradeFunctionBodyTests(PostgresIntegrationBase):
    """[P0-3] Une base migrée depuis 0020 doit perdre l'élévation GUC des RPC."""

    LEGACY_BODY = """
        CREATE OR REPLACE FUNCTION monty_auth_lookup_login(p_email citext)
        RETURNS TABLE(
          user_id uuid, email text, display_name varchar(120), password_hash text,
          is_active boolean, is_super_admin boolean, agency_id uuid, role varchar(30)
        ) AS $$
        DECLARE
          v_previous_role text;
        BEGIN
          v_previous_role := current_setting('app.current_role', true);
          PERFORM set_config('app.current_role', 'SUPER_ADMIN', true);
          RETURN QUERY
          SELECT u.id, u.email::text, u.display_name, u.password_hash, u.is_active,
                 u.is_super_admin, m.agency_id, m.role
          FROM users u
          JOIN agency_memberships m ON m.user_id = u.id AND m.status = 'ACTIVE'
          WHERE u.email = p_email
          ORDER BY m.created_at ASC
          LIMIT 1;
        END;
        $$ LANGUAGE plpgsql SECURITY DEFINER;
    """

    def test_upgrade_from_0020_removes_the_guc_elevation(self) -> None:
        self._alembic("upgrade", "0020_rls_service_policies")
        # Simule une base créée par l'ancien corps 0004 (élévation GUC).
        self._execute(self.LEGACY_BODY)
        before = self._fetchall(
            """
            SELECT p.proname, pg_get_functiondef(p.oid)
            FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = 'public' AND p.proname = 'monty_auth_lookup_login'
            """
        )
        self.assertEqual(len(before), 1)
        self.assertIn("set_config", before[0][1], "la base 0020 doit bien porter l'élévation (preuve du test)")

        self._alembic("upgrade", "head")
        after = self._fetchall(
            """
            SELECT p.proname, pg_get_functiondef(p.oid)
            FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = 'public'
              AND p.proname IN ('monty_auth_lookup_login','monty_auth_claim_invite',
                                'monty_auth_register_agency','monty_auth_register_client',
                                'monty_submit_public_lead')
            """
        )
        self.assertEqual(len(after), 5)
        for name, definition in after:
            self.assertNotIn("set_config", definition, name)
            self.assertNotIn("SUPER_ADMIN", definition, name)

    def test_upgrade_from_0020_keeps_invite_codes_hashed(self) -> None:
        self._alembic("upgrade", "0020_rls_service_policies")
        self._seed_two_agencies()
        self._execute(
            """
            INSERT INTO agency_invites (agency_id, invite_code, target_email, target_name, role, invited_by_user_id, expires_at)
            VALUES (%(a)s, 'LEGACY-CODE', 'legacy@test.fr', 'Legacy', 'AGENT', %(u)s, now() + interval '7 days')
            """,
            {"a": AGENCY_A, "u": USER_A},
            as_super_admin=True,
        )
        self._alembic("upgrade", "head")
        rows = self._fetchall(
            "SELECT invite_code, invite_code_hash FROM agency_invites WHERE target_email = 'legacy@test.fr'"
        )
        self.assertIsNone(rows[0][0], "le code en clair doit être effacé par 0022")
        self.assertEqual(rows[0][1], _code_hash("LEGACY-CODE"))


class RlsSecretProvisioningTests(PostgresIntegrationBase):
    """[§16 P0-3] `scripts/provision_rls_context_secret.py` aligne API et base."""

    def setUp(self) -> None:
        super().setUp()
        self._alembic("upgrade", "head")
        self._execute("DELETE FROM monty_private.rls_context_secrets", as_super_admin=True)

    def _run_script(self, secret: str):
        env = dict(os.environ)
        env["DATABASE_URL_SYNC"] = _sync_dsn()
        env["RLS_CONTEXT_SECRET"] = secret
        env.pop("ENVIRONMENT", None)
        return subprocess.run(
            [sys.executable, "scripts/provision_rls_context_secret.py"],
            cwd=BACKEND_DIR,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )

    def test_provisions_the_secret_used_by_the_api(self) -> None:
        result = self._run_script(TEST_RLS_SECRET)
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = self._fetchall("SELECT secret FROM monty_private.rls_context_secrets")
        self.assertEqual(rows[0][0], TEST_RLS_SECRET)
        # La valeur provisionnée est bien celle qu'utilise l'application.
        from app.core.config import load_settings

        self.assertEqual(load_settings().effective_rls_context_secret, TEST_RLS_SECRET)

    def test_is_idempotent(self) -> None:
        self.assertEqual(self._run_script(TEST_RLS_SECRET).returncode, 0)
        self.assertEqual(self._run_script(TEST_RLS_SECRET).returncode, 0)
        rows = self._fetchall("SELECT count(*) FROM monty_private.rls_context_secrets")
        self.assertEqual(rows[0][0], 1)

    def test_rejects_a_short_secret(self) -> None:
        result = self._run_script("too-short")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("32", result.stderr)
        rows = self._fetchall("SELECT count(*) FROM monty_private.rls_context_secrets")
        self.assertEqual(rows[0][0], 0)

    def test_never_uses_an_ephemeral_secret(self) -> None:
        from app.core.config import Settings

        settings = Settings(
            environment="development",
            database_url="",
            redis_url="",
            jwt_secret="",
            jwt_ttl_minutes=60,
            allowed_origins=[],
            openai_api_key="",
            openai_model_fast="",
            openai_model_complex="",
            stripe_secret_key="",
            stripe_webhook_secret="",
            s3_endpoint="",
            s3_bucket="",
            s3_access_key="",
            s3_secret_key="",
        )
        with self.assertRaises(RuntimeError):
            settings.effective_rls_context_secret


class RlsContextSecretGuardTests(PostgresIntegrationBase):
    """[§16 P0-3] Sans secret HMAC, le démarrage production est refusé."""

    def test_production_without_rls_secret_fails_fast(self) -> None:
        from app.core.config import Settings
        from app.db.runtime_guard import UnsafeRuntimeRoleError, verify_runtime_role

        settings = Settings(
            environment="production",
            database_url=_async_dsn(),
            redis_url="",
            jwt_secret="x" * 40,
            jwt_ttl_minutes=60,
            allowed_origins=[],
            openai_api_key="",
            openai_model_fast="",
            openai_model_complex="",
            stripe_secret_key="",
            stripe_webhook_secret="",
            s3_endpoint="",
            s3_bucket="",
            s3_access_key="",
            s3_secret_key="",
            service_database_url=_async_dsn(),
        )
        with self.assertRaises(UnsafeRuntimeRoleError):
            asyncio.run(verify_runtime_role(settings))


class RlsSecretMismatchTests(PostgresIntegrationBase):
    """[§17 P1-3] Un secret API différent du secret base est détecté au démarrage."""

    def setUp(self) -> None:
        super().setUp()
        self._alembic("upgrade", "head")
        self.addCleanup(self._provision_rls_secret)
        with psycopg.connect(_psycopg_dsn()) as conn:
            conn.execute(
                "SELECT monty_set_rls_context_secret(%s)",
                ("un-autre-secret-de-base-0123456789abcdef",),
            )

    def _settings(self, environment: str):
        from app.core.config import Settings

        return Settings(
            environment=environment,
            database_url=_async_dsn(),
            redis_url="",
            jwt_secret="x" * 40,
            rls_context_secret=TEST_RLS_SECRET,
            jwt_ttl_minutes=60,
            allowed_origins=[],
            openai_api_key="",
            openai_model_fast="",
            openai_model_complex="",
            stripe_secret_key="",
            stripe_webhook_secret="",
            s3_endpoint="",
            s3_bucket="",
            s3_access_key="",
            s3_secret_key="",
            service_database_url=_async_dsn(),
        )

    def test_mismatch_fails_fast_in_production(self) -> None:
        from app.db.runtime_guard import UnsafeRuntimeRoleError, verify_runtime_role

        with self.assertRaises(UnsafeRuntimeRoleError) as ctx:
            asyncio.run(verify_runtime_role(self._settings("production")))
        self.assertIn("ne correspond pas", str(ctx.exception))

    def test_mismatch_is_reported_outside_production(self) -> None:
        from app.db.runtime_guard import verify_runtime_role

        report = asyncio.run(verify_runtime_role(self._settings("development")))
        self.assertFalse(report["signed_context"])

    def test_matching_secret_is_reported_as_valid(self) -> None:
        from app.db.runtime_guard import verify_runtime_role

        self._provision_rls_secret()
        # Hors production : le rôle superuser du DSN de test est toléré, on ne teste que la sonde.
        report = asyncio.run(verify_runtime_role(self._settings("development")))
        self.assertTrue(report["signed_context"])


class RuntimeRoleGuardTests(PostgresIntegrationBase):
    """[P0-1] Garde de démarrage : refus d'un rôle runtime qui contourne la RLS."""

    def setUp(self) -> None:
        super().setUp()
        self._alembic("upgrade", "head")
        self._execute(f"ALTER ROLE {APP_ROLE} PASSWORD 'monty_app_test'")

    def tearDown(self) -> None:
        restore = os.environ.get("MONTY_APP_PASSWORD", "").strip() or _app_dsn_password()
        if restore:
            escaped = restore.replace("'", "''")
            self._execute(f"ALTER ROLE {APP_ROLE} PASSWORD '{escaped}'")
        super().tearDown()

    def _settings(self, **overrides):
        from app.core.config import Settings

        base = dict(
            environment="production",
            database_url=_async_dsn(),
            redis_url="",
            jwt_secret="x" * 40,
            rls_context_secret=TEST_RLS_SECRET,
            jwt_ttl_minutes=60,
            allowed_origins=[],
            openai_api_key="",
            openai_model_fast="",
            openai_model_complex="",
            stripe_secret_key="",
            stripe_webhook_secret="",
            s3_endpoint="",
            s3_bucket="",
            s3_access_key="",
            s3_secret_key="",
        )
        base.update(overrides)
        return Settings(**base)

    def _app_dsn(self) -> str:
        from urllib.parse import urlsplit, urlunsplit

        parts = urlsplit(_async_dsn())
        netloc = f"{APP_ROLE}:monty_app_test@{parts.hostname}:{parts.port or 5432}"
        return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))

    def test_superuser_runtime_role_is_refused_in_production(self) -> None:
        from app.db.runtime_guard import UnsafeRuntimeRoleError, verify_runtime_role

        with self.assertRaises(UnsafeRuntimeRoleError):
            asyncio.run(verify_runtime_role(self._settings(service_database_url=_async_dsn())))

    def test_superuser_runtime_role_is_tolerated_outside_production(self) -> None:
        from app.db.runtime_guard import verify_runtime_role

        report = asyncio.run(verify_runtime_role(self._settings(environment="development")))
        self.assertTrue(report["checked"])
        self.assertTrue(report["superuser"])

    def test_non_superuser_runtime_role_is_accepted(self) -> None:
        from app.db.runtime_guard import verify_runtime_role

        report = asyncio.run(
            verify_runtime_role(
                self._settings(database_url=self._app_dsn(), service_database_url=self._app_dsn())
            )
        )
        self.assertEqual(report["role"], APP_ROLE)
        self.assertFalse(report["superuser"])
        self.assertFalse(report["bypassrls"])

    def test_production_requires_a_dedicated_service_pool(self) -> None:
        from app.db.runtime_guard import UnsafeRuntimeRoleError, verify_runtime_role

        with self.assertRaises(UnsafeRuntimeRoleError):
            asyncio.run(
                verify_runtime_role(self._settings(database_url=self._app_dsn(), service_database_url=""))
            )


class PolicyMutationTests(RlsHarness):
    """Mutation automatisée : une policy permissive doit faire échouer la preuve négative."""

    def test_permissive_insert_policy_reopens_the_invite_hole(self) -> None:
        with psycopg.connect(_psycopg_dsn()) as conn:
            try:
                with conn.cursor() as cur:
                    cur.execute("DROP POLICY tenant_insert_agency_invites ON agency_invites")
                    cur.execute(
                        "CREATE POLICY tenant_insert_agency_invites ON agency_invites "
                        "FOR INSERT WITH CHECK (true)"
                    )
                    cur.execute(f"SET SESSION AUTHORIZATION {APP_ROLE}")
                    cur.execute("SELECT set_config('app.current_agency_id', %s, true)", (AGENCY_A,))
                    cur.execute("SELECT set_config('app.current_user_id', %s, true)", (USER_A,))
                    cur.execute("SELECT set_config('app.current_role', 'AGENT', true)")
                    cur.execute(
                        """
                        INSERT INTO agency_invites (agency_id, invite_code, target_email, target_name, role, invited_by_user_id, expires_at)
                        VALUES (%s, 'INV-MUT', 'mut@test.fr', 'Mut', 'DIRECTOR', %s, now() + interval '7 days')
                        """,
                        (AGENCY_A, USER_A),
                    )
                    self.assertEqual(cur.rowcount, 1)
            finally:
                conn.rollback()
                conn.close()

    def test_dropping_the_select_policy_fails_closed(self) -> None:
        with psycopg.connect(_psycopg_dsn()) as conn:
            try:
                with conn.cursor() as cur:
                    cur.execute("DROP POLICY tenant_select_agency_invites ON agency_invites")
                    cur.execute(f"SET SESSION AUTHORIZATION {APP_ROLE}")
                    cur.execute("SELECT set_config('app.current_agency_id', %s, true)", (AGENCY_B,))
                    cur.execute("SELECT set_config('app.current_role', 'AGENT', true)")
                    cur.execute("SELECT count(*) FROM agency_invites")
                    self.assertEqual(int(cur.fetchone()[0]), 0)
            finally:
                conn.rollback()
                conn.close()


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

    def test_staff_claim_cannot_exceed_persisted_membership_role(self) -> None:
        self._execute(
            "UPDATE agency_memberships SET role = 'AGENT' WHERE agency_id = %(a)s AND user_id = %(u)s",
            {"a": AGENCY_A, "u": USER_A},
            as_super_admin=True,
        )
        response = self._exchange(self._claims("directeur.a@test.fr", staff=True), "DIRECTOR", AGENCY_A)
        self.assertEqual(response.status_code, 200, response.text)
        self._assert_token_matches(response, role="AGENT", agency=AGENCY_A)
        self.assertNotIn("billing:manage", response.json()["permissions"])
        self.assertNotIn("agency:manage", response.json()["permissions"])

    def test_staff_claim_without_professional_membership_is_refused(self) -> None:
        self._execute(
            "UPDATE agency_memberships SET role = 'BUYER' WHERE agency_id = %(a)s AND user_id = %(u)s",
            {"a": AGENCY_A, "u": USER_A},
            as_super_admin=True,
        )
        response = self._exchange(self._claims("directeur.a@test.fr", staff=True), "DIRECTOR", AGENCY_A)
        self.assertEqual(response.status_code, 403, response.text)

    def test_agency_spoof_by_member_is_refused(self) -> None:
        response = self._exchange(self._claims("directeur.a@test.fr", staff=True), "DIRECTOR", AGENCY_B)
        self.assertEqual(response.status_code, 403, response.text)

    def test_pro_role_without_membership_is_refused(self) -> None:
        response = self._exchange(self._claims("inconnu@test.fr", staff=True), "DIRECTOR", AGENCY_A)
        self.assertEqual(response.status_code, 403, response.text)

    def test_client_cannot_choose_another_agency(self) -> None:
        response = self._exchange(self._claims("inconnu@test.fr"), "BUYER", AGENCY_A)
        self.assertEqual(response.status_code, 403, response.text)

    def test_client_without_membership_gets_a_real_uuid_identity(self) -> None:
        response = self._exchange(self._claims("inconnu@test.fr"), "BUYER", "agency-france-reseau")
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["role"], "BUYER")
        self.assertNotEqual(body["agency_id"], "agency-france-reseau")
        uuid.UUID(body["agency_id"])
        uuid.UUID(body["user_id"])
        from app.core.security import decode_access_token

        claims = decode_access_token(body["access_token"], self.JWT_SECRET)
        self.assertEqual(claims["sub"], body["user_id"])
        self.assertEqual(claims["aid"], body["agency_id"])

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
