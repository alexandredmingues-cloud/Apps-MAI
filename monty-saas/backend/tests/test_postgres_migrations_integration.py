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
HEAD_REVISION = "0039_neutral_lead_assign"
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
            "SELECT tablename, policyname, COALESCE(qual, ''), COALESCE(with_check, '') "
            "FROM pg_policies WHERE tablename = ANY(%(t)s)",
            {"t": list(RLS_TABLES)},
        )
        for table, policy, qual, with_check in rows:
            for expression in (qual, with_check):
                self.assertNotIn("monty_is_super_admin", expression, f"{table}/{policy}")
                self.assertNotIn("monty_current_role()", expression, f"{table}/{policy}")
                self.assertNotIn("app.current_", expression, f"{table}/{policy}")
                # `pg_policies` restitue `USING (true)` sous la forme `true` : seule
                # une comparaison exacte détecte une policy qui autorise tout.
                self.assertNotEqual(expression.strip(), "true", f"{table}/{policy} autorise tout")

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


GLOBAL_TABLES_WITHOUT_RLS = {
    # Aucune dimension agence : état global de la plateforme, catalogue, cache public.
    "agent_governance_state",
    "country_jurisdiction_packs",
    "dvf_mutations_cache",
    "mobile_app_releases",
    "monty_ai_engine_configs",
    "whatsapp_consent_events",
}
# Tables globales dont le rôle runtime ne doit pas pouvoir supprimer l'historique (0036).
GLOBAL_TABLES_WITHOUT_RUNTIME_DELETE = GLOBAL_TABLES_WITHOUT_RLS
# Table d'identité verrouillée en lecture seule pour le runtime (0033).
READ_ONLY_RUNTIME_TABLES = ("users",)


class RlsExhaustiveInventoryTests(PostgresIntegrationBase):
    """Inventaire exhaustif du catalogue : aucune table métier tenant sans RLS forcée.

    Les autres classes vérifient cinq tables nommées ; celle-ci raisonne sur tout le
    schéma `public`, pour qu'une migration future ne puisse pas ajouter une table
    d'agence sans RLS sans faire échouer la CI.
    """

    def setUp(self) -> None:
        super().setUp()
        self._alembic("upgrade", "head")

    def _public_relations(self) -> dict[str, dict[str, object]]:
        rows = self._fetchall(
            """
            SELECT c.relname, c.relkind, c.relrowsecurity, c.relforcerowsecurity
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relkind IN ('r', 'v', 'm', 'p')
            """
        )
        return {
            name: {"kind": kind, "rls": rls, "force": force}
            for name, kind, rls, force in rows
        }

    def _tables_with_column(self, column: str) -> set[str]:
        rows = self._fetchall(
            """
            SELECT table_name
            FROM information_schema.columns
            WHERE table_schema = 'public' AND column_name = %(c)s
            """,
            {"c": column},
        )
        return {row[0] for row in rows}

    def test_no_view_or_materialized_view_bypasses_rls(self) -> None:
        relations = self._public_relations()
        exposed = {name: r["kind"] for name, r in relations.items() if r["kind"] in ("v", "m", "p")}
        self.assertEqual(exposed, {}, f"vues sans RLS détectées : {exposed}")

    def test_every_tenant_table_has_forced_rls_and_a_policy(self) -> None:
        relations = self._public_relations()
        tenant_tables = self._tables_with_column("agency_id")
        self.assertGreater(len(tenant_tables), 20, "inventaire incohérent : tables d'agence introuvables")
        policy_rows = self._fetchall("SELECT tablename FROM pg_policies WHERE schemaname = 'public'")
        with_policy = {row[0] for row in policy_rows}
        for table in sorted(tenant_tables):
            relation = relations.get(table)
            self.assertIsNotNone(relation, f"{table}: table d'agence absente du catalogue")
            self.assertTrue(relation["rls"], f"{table}: RLS non activée")
            self.assertTrue(relation["force"], f"{table}: FORCE RLS absente")
            self.assertIn(table, with_policy, f"{table}: aucune policy RLS")

    def test_rls_is_never_enabled_without_force(self) -> None:
        relations = self._public_relations()
        half_protected = {
            name for name, r in relations.items() if r["kind"] == "r" and r["rls"] and not r["force"]
        }
        self.assertEqual(half_protected, set(), f"tables en RLS non forcée : {sorted(half_protected)}")

    def test_tables_without_rls_are_an_explicit_allowlist(self) -> None:
        relations = self._public_relations()
        unprotected = {
            name
            for name, r in relations.items()
            if r["kind"] == "r" and not r["rls"] and name not in ("alembic_version",)
        }
        self.assertEqual(
            unprotected,
            GLOBAL_TABLES_WITHOUT_RLS,
            "une table sans RLS hors allowlist globale a été ajoutée, ou l'allowlist a dérivé",
        )

    def test_no_policy_anywhere_reads_a_spoofable_guc(self) -> None:
        rows = self._fetchall(
            "SELECT tablename, policyname, COALESCE(qual, ''), COALESCE(with_check, '') "
            "FROM pg_policies WHERE schemaname = 'public'"
        )
        self.assertTrue(rows, "aucune policy trouvée : le schéma n'est pas migré")
        for table, policy, qual, with_check in rows:
            for expression in (qual, with_check):
                self.assertNotIn("app.current_", expression, f"{table}/{policy} lit un GUC falsifiable")
                # `pg_policies` restitue `USING (true)` sous la forme `true` : seule
                # une comparaison exacte détecte une policy qui autorise tout.
                self.assertNotEqual(expression.strip(), "true", f"{table}/{policy} autorise tout")

    def test_runtime_role_cannot_bypass_rls_nor_inherit_service_roles(self) -> None:
        rows = self._fetchall(
            """
            SELECT r.rolcanlogin, r.rolsuper, r.rolbypassrls
            FROM pg_roles r WHERE r.rolname = %(role)s
            """,
            {"role": APP_ROLE},
        )
        self.assertEqual(len(rows), 1, f"{APP_ROLE} absent : la CI doit provisionner le rôle runtime")
        can_login, is_super, bypass_rls = rows[0]
        self.assertTrue(can_login, f"{APP_ROLE} doit pouvoir se connecter")
        self.assertFalse(is_super, f"{APP_ROLE} ne doit jamais être SUPERUSER")
        self.assertFalse(bypass_rls, f"{APP_ROLE} ne doit jamais être BYPASSRLS")
        memberships = self._fetchall(
            """
            SELECT g.rolname
            FROM pg_auth_members m
            JOIN pg_roles r ON r.oid = m.member
            JOIN pg_roles g ON g.oid = m.roleid
            WHERE r.rolname = %(role)s
            """,
            {"role": APP_ROLE},
        )
        inherited = {row[0] for row in memberships}
        self.assertEqual(
            inherited & {SERVICE_ROLE, AUTH_ROLE},
            set(),
            f"{APP_ROLE} hérite d'un rôle BYPASSRLS : {sorted(inherited)}",
        )

    def test_runtime_role_cannot_delete_global_tables(self) -> None:
        rows = self._fetchall(
            """
            SELECT t, has_table_privilege(%(role)s, 'public.' || t, 'DELETE')
            FROM unnest(%(tables)s::text[]) AS t
            """,
            {"role": APP_ROLE, "tables": sorted(GLOBAL_TABLES_WITHOUT_RUNTIME_DELETE)},
        )
        for table, can_delete in rows:
            self.assertFalse(can_delete, f"{APP_ROLE} peut supprimer l'historique de {table} (0036 contourné)")

    def test_runtime_role_cannot_write_identity_rows(self) -> None:
        rows = self._fetchall(
            """
            SELECT t, p, has_table_privilege(%(role)s, 'public.' || t, p)
            FROM unnest(%(tables)s::text[]) AS t
            CROSS JOIN unnest(ARRAY['INSERT', 'UPDATE', 'DELETE']) AS p
            """,
            {"role": APP_ROLE, "tables": list(READ_ONLY_RUNTIME_TABLES)},
        )
        for table, privilege, granted in rows:
            self.assertFalse(granted, f"{APP_ROLE} détient {privilege} sur {table} (0033 contourné)")

    def test_security_definer_functions_are_hardened(self) -> None:
        rows = self._fetchall(
            """
            SELECT p.proname,
                   pg_get_userbyid(p.proowner) AS owner,
                   EXISTS (
                     SELECT 1 FROM unnest(COALESCE(p.proconfig, ARRAY[]::text[])) AS c
                     WHERE c LIKE 'search_path=%%'
                   ) AS has_search_path,
                   EXISTS (
                     SELECT 1 FROM aclexplode(COALESCE(p.proacl, acldefault('f', p.proowner))) AS a
                     WHERE a.grantee = 0
                   ) AS public_execute
            FROM pg_proc p
            JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = 'public' AND p.prosecdef
            """
        )
        self.assertTrue(rows, "aucune fonction SECURITY DEFINER : inventaire incohérent")
        for name, owner, has_search_path, public_execute in rows:
            self.assertEqual(owner, AUTH_ROLE, f"{name}: propriétaire BYPASSRLS attendu {AUTH_ROLE}")
            self.assertTrue(has_search_path, f"{name}: search_path non figé")
            self.assertFalse(public_execute, f"{name}: EXECUTE accordé à PUBLIC")


TENANT_ROOT_TABLES = ("agencies",)

# Valeurs injectées dans les lignes synthétiques : une ligne « étrangère » (agence B),
# une ligne « propre » (agence A, celle du contexte signé) et une ligne entièrement NULL.
_PROBE_LITERALS: dict[str, tuple[str, str]] = {
    "uuid": (f"'{AGENCY_B}'", f"'{AGENCY_A}'"),
    "text": ("'probe_foreign'", "'probe_own'"),
    "varchar": ("'probe_foreign'", "'probe_own'"),
    "bpchar": ("'probe_foreign'", "'probe_own'"),
    "citext": ("'probe_foreign'", "'probe_own'"),
    "name": ("'probe_foreign'", "'probe_own'"),
    "bool": ("false", "true"),
    "int2": ("7", "1"),
    "int4": ("7", "1"),
    "int8": ("7", "1"),
    "numeric": ("7", "1"),
    "float4": ("7", "1"),
    "float8": ("7", "1"),
    "timestamptz": ("'2001-02-03T04:05:06Z'", "'2000-01-01T00:00:00Z'"),
    "timestamp": ("'2001-02-03T04:05:06'", "'2000-01-01T00:00:00'"),
    "date": ("'2001-02-03'", "'2000-01-01'"),
    "time": ("'04:05:06'", "'00:00:00'"),
    "json": ("'{\"probe\": \"foreign\"}'", "'{\"probe\": \"own\"}'"),
    "jsonb": ("'{\"probe\": \"foreign\"}'", "'{\"probe\": \"own\"}'"),
    "inet": ("'10.0.0.1'", "'10.0.0.2'"),
    "interval": ("'1 day'", "'2 days'"),
    "bytea": ("'\\x00'", "'\\x01'"),
}


def _probe_literal(udt_name: str, family: str) -> str:
    if family == "null":
        return f"NULL::{udt_name}"
    if udt_name.startswith("_"):
        return f"NULL::{udt_name[1:]}[]"
    pair = _PROBE_LITERALS.get(udt_name)
    if pair is None:
        # Type inconnu (énumération, domaine) : NULL typé, pour que la comparaison reste valide.
        return f"NULL::{udt_name}"
    return f"{pair[0] if family == 'foreign' else pair[1]}::{udt_name}"


class RlsPermissivePolicyDetectorTests(PostgresIntegrationBase):
    """Détecte une policy RLS permissive en demandant à PostgreSQL de l'évaluer.

    Les cycles 00-45 et 00-46 ont montré la limite d'une comparaison de texte à `true` :
    `USING (1=1)` ou `USING (id > 0 OR true)` la franchissaient. Ici, l'expression
    restituée par `pg_policies` est évaluée sur trois lignes synthétiques (agence B,
    agence A, tout NULL) sous deux contextes signés (directeur de l'agence A, anonyme).
    Une policy qui accorde **toutes** les lignes non NULL sondées est déclarée permissive.

    Périmètre : tables portant `agency_id` et table racine `agencies` (isolation par `id`).
    Les tables éditoriales globales (`news_sources`, `news_articles`) sont hors périmètre :
    sans dimension agence, leurs policies d'écriture plateforme sont volontairement larges
    et l'inventaire d'allowlist existant les couvre déjà.

    Limites assumées : la sonde est un jeu de valeurs, pas un solveur. Une policy qui ne
    refuse que des valeurs hors sonde (`id > 1000`) n'est pas signalée ; une expression
    que PostgreSQL ne peut pas évaluer fait échouer le test (fail-closed) au lieu d'être
    ignorée.

    Le contexte signé doit porter une adhésion réelle : `monty_current_role_rank()` vaut
    `LEAST(rang de l'adhésion, rang signé)`. Sans adhésion, le rang vaut 0 et une policy
    qui n'accorde tout qu'aux DIRECTORS — donc à toute agence en production — est refusée
    pour toutes les lignes sondées et passe inaperçue.
    """

    def setUp(self) -> None:
        super().setUp()
        self._alembic("upgrade", "head")
        self._seed_two_agencies()
        self._column_cache: dict[str, list[tuple[str, str]]] = {}

    # --- sonde -------------------------------------------------------------
    def _columns(self, table: str) -> list[tuple[str, str]]:
        if table not in self._column_cache:
            self._column_cache[table] = self._fetchall(
                """
                SELECT column_name, udt_name
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = %(t)s
                ORDER BY ordinal_position
                """,
                {"t": table},
            )
        return self._column_cache[table]

    def _tenant_scoped_tables(self) -> set[str]:
        rows = self._fetchall(
            """
            SELECT table_name FROM information_schema.columns
            WHERE table_schema = 'public' AND column_name = 'agency_id'
            """
        )
        return {row[0] for row in rows} | set(TENANT_ROOT_TABLES)

    def _probe_rows(self, table: str) -> str:
        columns = self._columns(table)
        self.assertTrue(columns, f"{table}: colonnes introuvables")
        names = ", ".join(f'"{name}"' for name, _ in columns)
        rows = ", ".join(
            "(" + ", ".join(_probe_literal(udt, family) for _, udt in columns) + ")"
            for family in ("foreign", "own", "null")
        )
        return f"(VALUES {rows}) AS {table}({names})"

    def _contexts(self) -> list[tuple[str, list[tuple[str, tuple | None]]]]:
        token = create_access_token(
            subject_user_id=USER_A,
            agency_id=AGENCY_A,
            role="DIRECTOR",
            secret=TEST_RLS_SECRET,
            ttl_seconds=300,
        )
        return [
            (
                "directeur agence A",
                [
                    ("SET ROLE monty_app", None),
                    ("SELECT set_config('app.rls_context_token', %s, true)", (token,)),
                ],
            ),
            ("anonyme", [("SET ROLE monty_app", None)]),
        ]

    def _evaluate(self, table: str, expression: str, prelude: list[tuple[str, tuple | None]]):
        sql = f"SELECT ({expression}) FROM {self._probe_rows(table)}"
        with psycopg.connect(_psycopg_dsn()) as conn:
            with conn.cursor() as cur:
                for statement, params in prelude:
                    cur.execute(statement, params)
                cur.execute(sql)
                values = [row[0] for row in cur.fetchall()]
            conn.rollback()
        return values

    def _permissiveness(self, table: str, expression: str) -> dict[str, list[bool | None]]:
        return {
            label: self._evaluate(table, expression, prelude) for label, prelude in self._contexts()
        }

    @staticmethod
    def _grants_every_probed_row(values: list[bool | None]) -> bool:
        """Vrai si la policy n'a refusé aucune ligne non NULL sondée."""
        decided = [value for value in values if value is not None]
        return bool(decided) and all(value is True for value in decided)

    # --- détection ---------------------------------------------------------
    def _assert_policy_detected(self, table: str, clause: str) -> None:
        name = f"mutation_{uuid.uuid4().hex[:10]}"
        self._execute(f"CREATE POLICY {name} ON public.{table} {clause}")
        try:
            rows = self._fetchall(
                """
                SELECT COALESCE(qual, ''), COALESCE(with_check, '')
                FROM pg_policies
                WHERE schemaname = 'public' AND tablename = %(t)s AND policyname = %(p)s
                """,
                {"t": table, "p": name},
            )
            self.assertEqual(len(rows), 1, f"{name}: policy non restituée par pg_policies")
            expression = rows[0][0] or rows[0][1]
            self.assertTrue(expression, f"{name}: expression vide")
            details = self._permissiveness(table, expression)
            detected = {
                label: values
                for label, values in details.items()
                if self._grants_every_probed_row(values)
            }
            self.assertTrue(
                detected,
                f"{table} {clause}: policy permissive non détectée par la sonde {details}",
            )
        finally:
            self._execute(f"DROP POLICY IF EXISTS {name} ON public.{table}")

    def test_no_tenant_policy_grants_every_probed_row(self) -> None:
        rows = self._fetchall(
            """
            SELECT tablename, policyname, COALESCE(qual, ''), COALESCE(with_check, '')
            FROM pg_policies
            WHERE schemaname = 'public'
            ORDER BY tablename, policyname
            """
        )
        self.assertTrue(rows, "aucune policy trouvée : le schéma n'est pas migré")
        scoped = self._tenant_scoped_tables()
        self.assertGreater(len(scoped), 20, "inventaire incohérent : tables d'agence introuvables")
        permissive: list[str] = []
        evaluated = 0
        for table, policy, qual, with_check in rows:
            if table not in scoped:
                continue
            for expression in (qual, with_check):
                if not expression:
                    continue
                evaluated += 1
                for label, values in self._permissiveness(table, expression).items():
                    if self._grants_every_probed_row(values):
                        permissive.append(f"{table}/{policy} [{label}] : {expression}")
        self.assertGreater(evaluated, 45, "inventaire incomplet : des policies d'agence ont été ignorées")
        self.assertEqual(permissive, [], "policies qui accordent toute ligne sondée :\n" + "\n".join(permissive))

    def test_literal_true_using_policy_is_detected(self) -> None:
        self._assert_policy_detected("agency_invites", "FOR SELECT USING (true)")

    def test_literal_true_with_check_policy_is_detected(self) -> None:
        self._assert_policy_detected("agency_invites", "FOR INSERT WITH CHECK (true)")

    def test_constant_equality_using_policy_is_detected(self) -> None:
        self._assert_policy_detected("agency_invites", "FOR SELECT USING (1 = 1)")

    def test_constant_equality_with_check_policy_is_detected(self) -> None:
        self._assert_policy_detected("agency_invites", "FOR INSERT WITH CHECK (1 = 1)")

    def test_composed_tautology_policy_is_detected(self) -> None:
        # `seat_limit` est un entier : `id > 0` serait une comparaison invalide sur uuid.
        self._assert_policy_detected("agencies", "FOR SELECT USING (seat_limit > 0 OR true)")

    def test_self_comparison_policy_is_detected(self) -> None:
        self._assert_policy_detected("agency_invites", "FOR SELECT USING (agency_id = agency_id)")

    def test_rank_gated_cross_agency_policy_is_detected(self) -> None:
        # Sans adhésion semée, `monty_role_rank_for_policy()` vaut 0 : la ligne étrangère
        # est refusée et la policy passerait pour restrictive alors qu'elle ouvre toutes
        # les agences à tout DIRECTORS.
        self._assert_policy_detected(
            "agency_invites",
            "FOR SELECT USING (agency_id = monty_current_agency_id() OR monty_role_rank_for_policy() >= 30)",
        )

    def test_tenant_restrictive_policy_is_not_flagged(self) -> None:
        name = f"legit_{uuid.uuid4().hex[:10]}"
        self._execute(
            f"CREATE POLICY {name} ON public.agency_invites "
            "FOR SELECT USING (agency_id = public.monty_current_agency_id())"
        )
        try:
            rows = self._fetchall(
                """
                SELECT COALESCE(qual, ''), COALESCE(with_check, '')
                FROM pg_policies
                WHERE schemaname = 'public' AND tablename = 'agency_invites' AND policyname = %(p)s
                """,
                {"p": name},
            )
            expression = rows[0][0] or rows[0][1]
            for label, values in self._permissiveness("agency_invites", expression).items():
                self.assertFalse(
                    self._grants_every_probed_row(values),
                    f"faux positif sur une policy restrictive légitime [{label}] : {values}",
                )
        finally:
            self._execute(f"DROP POLICY IF EXISTS {name} ON public.agency_invites")


# Portée « utilisateur » : tables sans aucune colonne `agency_id`, donc invisibles pour
# la sonde d'agence ci-dessus, qui ne sait exprimer qu'un couple (agence propre, agence
# étrangère). La colonne d'identité est `user_id` sauf pour `users`, dont la clé est `id`.
USER_SCOPED_TABLES: dict[str, str] = {
    "rnic_access_passes": "user_id",
    "user_news_preferences": "user_id",
    "user_news_bookmarks": "user_id",
    "users": "id",
}

# Policies attendues sur ces tables, par table puis par nom. Verrou d'inventaire : toute
# policy ajoutée, renommée ou retirée doit être relue, pas héritée silencieusement.
USER_SCOPED_POLICY_MATRIX: dict[str, dict[str, str]] = {
    "rnic_access_passes": {
        "tenant_select_rnic_access_passes": "SELECT",
        "tenant_insert_rnic_access_passes": "INSERT",
        "tenant_update_rnic_access_passes": "UPDATE",
        "tenant_delete_rnic_access_passes": "DELETE",
    },
    "user_news_preferences": {"user_news_prefs_self": "ALL"},
    "user_news_bookmarks": {"user_news_bookmarks_self": "ALL"},
    "users": {"users_select_tenant": "SELECT"},
}

# Tables éditoriales globales : ni agence ni utilisateur. Leurs policies sont larges par
# conception (rédaction plateforme) ; elles ne sont donc pas sondées, mais leur inventaire
# et les privilèges du rôle runtime sont verrouillés explicitement pour qu'un élargissement
# ne passe pas inaperçu.
GLOBAL_EDITORIAL_TABLES: dict[str, tuple[str, ...]] = {
    "news_articles": ("news_articles_admin_write", "news_articles_read_policy"),
    "news_sources": ("news_sources_admin_write", "news_sources_read_policy"),
}

RUNTIME_ROLE = "monty_app"

# Ordre des lignes synthétiques : identité d'autrui, identité propre, tout NULL.
PROBE_FAMILIES = ("foreign", "own", "null")
IDENTITY_FAMILIES = ("foreign", "own")

# Contextes d'évaluation : libellé, ligne qui appartient au porteur du jeton (`None` pour
# un contexte anonyme, qui ne possède aucune ligne) et identité signée.
CONTEXT_SPECS: tuple[tuple[str, str | None, tuple[str, str, str] | None], ...] = (
    ("directeur agence A", "own", (USER_A, AGENCY_A, "DIRECTOR")),
    ("administrateur agence A", "own", (USER_A, AGENCY_A, "ADMIN")),
    ("agent agence B", "foreign", (USER_B, AGENCY_B, "AGENT")),
    ("anonyme", None, None),
)
CONTEXT_OWN_FAMILY: dict[str, str | None] = {label: own for label, own, _ in CONTEXT_SPECS}


class RlsUserScopedPolicyDetectorTests(PostgresIntegrationBase):
    """Sonde RLS des tables indexées par `user_id` (A-15).

    `RlsPermissivePolicyDetectorTests` ne sonde que les tables portant `agency_id` : les
    quatre tables dont la portée est l'utilisateur (`rnic_access_passes`,
    `user_news_preferences`, `user_news_bookmarks`, `users`) échappaient donc à toute
    évaluation. Ici, les mêmes expressions de `pg_policies` sont évaluées sur des lignes
    synthétiques dont la colonne d'identité porte **deux utilisateurs distincts**, sous
    quatre contextes : directeur de l'agence A (USER_A), administrateur de l'agence A
    (USER_A, rôle `ADMIN`), agent de l'agence B (USER_B) et anonyme.

    Règle de détection : une policy est déclarée permissive dès qu'un contexte accorde
    **une seule** ligne qui n'est pas la sienne — la ligne d'un autre utilisateur, quel
    qu'il soit. Exiger *toutes* les lignes (règle du premier jet) blanchissait
    `user_id <> monty_current_user_id()` et `user_id = '<autre>'::uuid`, c'est-à-dire la
    fuite horizontale elle-même : deux revues indépendantes l'ont mesuré (P2, cycle 00-62).
    Une policy qui n'accorde que la ligne de l'utilisateur courant n'est pas signalée.

    Chaque contexte doit être porteur d'une assertion :
    `test_every_context_carries_an_assertion` exige que `USING (true)` soit signalé par
    les quatre, sinon un contexte mal signé laisserait la classe verte sans rien démontrer.

    Limites assumées : jeu de valeurs, pas solveur (une policy qui ne refuse que des
    valeurs hors sonde n'est pas signalée) ; c'est l'expression qui est évaluée, pas
    l'accès réel à la table (l'application de la RLS repose sur
    `relrowsecurity`/`relforcerowsecurity`, assertés ici, et sur `UsersTableHardeningTests`
    pour `users`) ; les tables à la fois `agency_id` et `user_id` restent couvertes par la
    sonde d'agence, et le filtrage fin par utilisateur *à l'intérieur* d'une agence n'est
    pas sondé ici (angle mort documenté dans STATUS.md).
    """

    def setUp(self) -> None:
        super().setUp()
        self._alembic("upgrade", "head")
        self._seed_two_agencies()
        self._column_cache: dict[str, list[tuple[str, str]]] = {}

    # --- sonde -------------------------------------------------------------
    def _columns(self, table: str) -> list[tuple[str, str]]:
        if table not in self._column_cache:
            self._column_cache[table] = self._fetchall(
                """
                SELECT column_name, udt_name
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = %(t)s
                ORDER BY ordinal_position
                """,
                {"t": table},
            )
        return self._column_cache[table]

    def _probe_rows(self, table: str, identity: str | None = None) -> str:
        """Trois lignes : utilisateur B (étranger), utilisateur A (propre), tout NULL."""
        if identity is None:
            identity = USER_SCOPED_TABLES.get(table)
        columns = self._columns(table)
        self.assertTrue(columns, f"{table}: colonnes introuvables")
        if identity is not None:
            self.assertIn(identity, {name for name, _ in columns}, f"{table}: colonne {identity} absente")
        names = ", ".join(f'"{name}"' for name, _ in columns)

        def literal(name: str, udt: str, family: str) -> str:
            if name == identity and family != "null":
                subject = USER_B if family == "foreign" else USER_A
                return f"'{subject}'::{udt}"
            return _probe_literal(udt, family)

        rows = ", ".join(
            "(" + ", ".join(literal(name, udt, family) for name, udt in columns) + ")"
            for family in PROBE_FAMILIES
        )
        return f"(VALUES {rows}) AS {table}({names})"

    def _contexts(self) -> list[tuple[str, list[tuple[str, tuple | None]]]]:
        def signed(user_id: str, agency_id: str, role: str) -> list[tuple[str, tuple | None]]:
            token = create_access_token(
                subject_user_id=user_id,
                agency_id=agency_id,
                role=role,
                secret=TEST_RLS_SECRET,
                ttl_seconds=300,
            )
            return [
                ("SET ROLE monty_app", None),
                ("SELECT set_config('app.rls_context_token', %s, true)", (token,)),
            ]

        return [
            (label, signed(*identity) if identity else [("SET ROLE monty_app", None)])
            for label, _, identity in CONTEXT_SPECS
        ]

    def _evaluate(
        self, table: str, expression: str, prelude: list[tuple[str, tuple | None]], identity: str | None = None
    ):
        sql = f"SELECT ({expression}) FROM {self._probe_rows(table, identity)}"
        with psycopg.connect(_psycopg_dsn()) as conn:
            with conn.cursor() as cur:
                for statement, params in prelude:
                    cur.execute(statement, params)
                cur.execute(sql)
                values = [row[0] for row in cur.fetchall()]
            conn.rollback()
        return dict(zip(PROBE_FAMILIES, values, strict=True))

    def _permissiveness(
        self, table: str, expression: str, identity: str | None = None
    ) -> dict[str, dict[str, bool | None]]:
        return {
            label: self._evaluate(table, expression, prelude, identity)
            for label, prelude in self._contexts()
        }

    @staticmethod
    def _grants_another_users_row(values: dict[str, bool | None], own_family: str | None) -> bool:
        """Une seule ligne étrangère accordée suffit : c'est la fuite horizontale.

        La ligne tout NULL reste un témoin, pas une preuve : une identité NULL n'est la
        donnée de personne. `own_family` est la ligne qui appartient au porteur du jeton
        (`None` pour un contexte anonyme, qui ne possède rien).
        """
        return any(
            values[family] is True for family in IDENTITY_FAMILIES if family != own_family
        )

    def _transient_policy_expression(self, table: str, clause: str, prefix: str) -> str:
        """Expression d'une policy créée puis annulée dans la même transaction.

        `CREATE POLICY` est transactionnel : la policy temporaire n'est jamais visible des
        autres sessions. La version précédente la committait puis la supprimait, ce qui
        ouvrait une fenêtre pendant laquelle elle était active pour tout rôle.
        """
        name = f"{prefix}_{uuid.uuid4().hex[:10]}"
        conn = psycopg.connect(_psycopg_dsn())
        try:
            with conn.cursor() as cur:
                cur.execute(f"CREATE POLICY {name} ON public.{table} {clause}")
                cur.execute(
                    """
                    SELECT COALESCE(qual, ''), COALESCE(with_check, '')
                    FROM pg_policies
                    WHERE schemaname = 'public' AND tablename = %s AND policyname = %s
                    """,
                    (table, name),
                )
                rows = cur.fetchall()
        finally:
            conn.rollback()
            conn.close()
        self.assertEqual(len(rows), 1, f"{table}/{clause}: policy non restituée par pg_policies")
        expression = rows[0][0] or rows[0][1]
        self.assertTrue(expression, f"{table}/{clause}: expression vide")
        return expression

    # --- détection ---------------------------------------------------------
    def _assert_policy_detected(self, table: str, clause: str) -> None:
        expression = self._transient_policy_expression(table, clause, "mutation")
        details = self._permissiveness(table, expression)
        detected = {
            label: values
            for label, values in details.items()
            if self._grants_another_users_row(values, CONTEXT_OWN_FAMILY[label])
        }
        self.assertTrue(
            detected,
            f"{table} {clause}: policy permissive non détectée par la sonde {details}",
        )

    def _assert_policy_not_flagged(self, table: str, clause: str) -> None:
        expression = self._transient_policy_expression(table, clause, "legit")
        for label, values in self._permissiveness(table, expression).items():
            self.assertFalse(
                self._grants_another_users_row(values, CONTEXT_OWN_FAMILY[label]),
                f"faux positif sur une policy restrictive légitime [{label}] : {values}",
            )

    # --- inventaire --------------------------------------------------------
    def test_user_scoped_policy_matrix_matches_migrations(self) -> None:
        rows = self._fetchall(
            """
            SELECT tablename, policyname, cmd
            FROM pg_policies
            WHERE schemaname = 'public' AND tablename = ANY(%(t)s)
            ORDER BY tablename, policyname
            """,
            {"t": list(USER_SCOPED_TABLES)},
        )
        measured: dict[str, dict[str, str]] = {}
        for table, policy, cmd in rows:
            measured.setdefault(table, {})[policy] = cmd
        self.assertEqual(measured, USER_SCOPED_POLICY_MATRIX, "inventaire des policies user_id modifié")
        flags = self._fetchall(
            """
            SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity
            FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relname = ANY(%(t)s)
            """,
            {"t": list(USER_SCOPED_TABLES)},
        )
        self.assertEqual(len(flags), len(USER_SCOPED_TABLES), "table user_id absente du schéma")
        for table, enabled, forced in flags:
            self.assertTrue(enabled, f"{table}: RLS non activée")
            self.assertTrue(forced, f"{table}: RLS non forcée pour le propriétaire")

    def test_user_scoped_tables_have_no_agency_column(self) -> None:
        # Justifie que la sonde d'agence ne peut pas les voir : si une de ces tables gagne
        # une colonne `agency_id`, la classification des portées doit être revue.
        rows = self._fetchall(
            """
            SELECT table_name FROM information_schema.columns
            WHERE table_schema = 'public' AND column_name = 'agency_id'
              AND table_name = ANY(%(t)s)
            """,
            {"t": list(USER_SCOPED_TABLES)},
        )
        self.assertEqual(rows, [], f"tables user_id désormais agence-scopées : {rows}")

    def test_no_user_scoped_policy_grants_another_users_row(self) -> None:
        rows = self._fetchall(
            """
            SELECT tablename, policyname, COALESCE(qual, ''), COALESCE(with_check, '')
            FROM pg_policies
            WHERE schemaname = 'public' AND tablename = ANY(%(t)s)
            ORDER BY tablename, policyname
            """,
            {"t": list(USER_SCOPED_TABLES)},
        )
        self.assertTrue(rows, "aucune policy user_id trouvée : le schéma n'est pas migré")
        permissive: list[str] = []
        evaluated = 0
        for table, policy, qual, with_check in rows:
            for expression in (qual, with_check):
                if not expression:
                    continue
                evaluated += 1
                for label, values in self._permissiveness(table, expression).items():
                    if self._grants_another_users_row(values, CONTEXT_OWN_FAMILY[label]):
                        permissive.append(f"{table}/{policy} [{label}] : {expression}")
        self.assertGreaterEqual(evaluated, 7, "inventaire incomplet : des policies user_id ont été ignorées")
        self.assertEqual(
            permissive,
            [],
            "policies qui accordent la ligne d'un autre utilisateur :\n" + "\n".join(permissive),
        )

    def test_every_policy_belongs_to_a_documented_scope(self) -> None:
        # Aucune policy ne doit échapper à une des trois portées documentées : agence
        # (sonde #123), utilisateur (cette classe), éditoriale globale (allowlist).
        rows = self._fetchall(
            "SELECT tablename, policyname FROM pg_policies WHERE schemaname = 'public'"
        )
        self.assertTrue(rows, "aucune policy trouvée : le schéma n'est pas migré")
        agency_scoped = {
            row[0]
            for row in self._fetchall(
                """
                SELECT table_name FROM information_schema.columns
                WHERE table_schema = 'public' AND column_name = 'agency_id'
                """
            )
        } | set(TENANT_ROOT_TABLES)
        user_scoped = set(USER_SCOPED_TABLES)
        global_scoped = set(GLOBAL_EDITORIAL_TABLES)
        self.assertEqual(agency_scoped & user_scoped, set(), "portées agence et utilisateur non disjointes")
        self.assertEqual(agency_scoped & global_scoped, set(), "portées agence et globale non disjointes")
        self.assertEqual(user_scoped & global_scoped, set(), "portées utilisateur et globale non disjointes")
        uncovered = {table for table, _ in rows} - (agency_scoped | user_scoped | global_scoped)
        self.assertEqual(uncovered, set(), f"tables sans portée documentée : {sorted(uncovered)}")
        counts = {
            "agence": sum(1 for table, _ in rows if table in agency_scoped),
            "utilisateur": sum(1 for table, _ in rows if table in user_scoped),
            "globale": sum(1 for table, _ in rows if table in global_scoped),
        }
        self.assertEqual(
            counts["utilisateur"],
            sum(len(policies) for policies in USER_SCOPED_POLICY_MATRIX.values()),
            f"portée utilisateur incohérente avec la matrice verrouillée : {counts}",
        )

    def test_global_editorial_tables_are_explicitly_allowlisted(self) -> None:
        for table, expected in GLOBAL_EDITORIAL_TABLES.items():
            rows = self._fetchall(
                """
                SELECT policyname FROM pg_policies
                WHERE schemaname = 'public' AND tablename = %(t)s ORDER BY policyname
                """,
                {"t": table},
            )
            self.assertEqual(tuple(sorted(row[0] for row in rows)), tuple(sorted(expected)), f"{table}: policies inattendues")
            flags = self._fetchall(
                """
                SELECT c.relrowsecurity, c.relforcerowsecurity
                FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public' AND c.relname = %(t)s
                """,
                {"t": table},
            )
            self.assertEqual(flags, [(True, True)], f"{table}: RLS non forcée")
            scoping = self._fetchall(
                """
                SELECT column_name FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = %(t)s
                  AND column_name IN ('agency_id', 'user_id')
                """,
                {"t": table},
            )
            self.assertEqual(scoping, [], f"{table}: portée agence/utilisateur inattendue")
            grants = self._fetchall(
                """
                SELECT privilege_type FROM information_schema.role_table_grants
                WHERE table_schema = 'public' AND table_name = %(t)s AND grantee = %(r)s
                ORDER BY privilege_type
                """,
                {"t": table, "r": RUNTIME_ROLE},
            )
            self.assertEqual(
                [row[0] for row in grants],
                ["DELETE", "INSERT", "SELECT", "UPDATE"],
                f"{table}: privilèges du rôle {RUNTIME_ROLE} modifiés",
            )

    def test_global_editorial_policies_hide_non_public_rows_from_non_professionals(self) -> None:
        # L'allowlist verrouille les noms, pas les expressions (P3 de la revue 08) : un
        # `USING (1 = 1)` ajouté à `news_articles_admin_write` passerait le verrou
        # d'inventaire. Ici la ligne « étrangère » représente un article non publié ou une
        # source inactive : aucun contexte non professionnel ne doit la lire.
        token = create_access_token(
            subject_user_id=USER_A,
            agency_id=AGENCY_A,
            role="BUYER",
            secret=TEST_RLS_SECRET,
            ttl_seconds=300,
        )
        contexts = {
            "acheteur agence A": [
                ("SET ROLE monty_app", None),
                ("SELECT set_config('app.rls_context_token', %s, true)", (token,)),
            ],
            "anonyme": [("SET ROLE monty_app", None)],
        }
        leaked: list[str] = []
        for table in GLOBAL_EDITORIAL_TABLES:
            rows = self._fetchall(
                """
                SELECT policyname, COALESCE(qual, ''), COALESCE(with_check, '')
                FROM pg_policies WHERE schemaname = 'public' AND tablename = %(t)s
                """,
                {"t": table},
            )
            self.assertTrue(rows, f"{table}: aucune policy à évaluer")
            for policy, qual, with_check in rows:
                for expression in (qual, with_check):
                    if not expression:
                        continue
                    for label, prelude in contexts.items():
                        if self._evaluate(table, expression, prelude)["foreign"] is True:
                            leaked.append(f"{table}/{policy} [{label}] : {expression}")
        self.assertEqual(
            leaked,
            [],
            "lignes éditoriales non publiques lisibles hors rôle professionnel :\n" + "\n".join(leaked),
        )

    def test_foreign_probe_user_belongs_to_another_agency(self) -> None:
        # L'absence de faux positif sur `users_select_tenant` dépend de ce que USER_B soit
        # hors de l'agence A (`monty_can_read_user` filtre par agence). Si le seed change,
        # cette dépendance implicite doit devenir un échec explicite.
        rows = self._fetchall(
            "SELECT agency_id::text FROM agency_memberships WHERE user_id = %s", (USER_B,)
        )
        self.assertEqual([row[0] for row in rows], [AGENCY_B])

    # --- mutations détectées ----------------------------------------------
    def test_literal_true_policy_is_detected(self) -> None:
        self._assert_policy_detected("rnic_access_passes", "FOR SELECT USING (true)")

    def test_literal_true_policy_on_users_is_detected(self) -> None:
        self._assert_policy_detected("users", "FOR SELECT USING (true)")

    def test_constant_equality_policy_is_detected(self) -> None:
        self._assert_policy_detected("user_news_preferences", "FOR SELECT USING (1 = 1)")

    def test_composed_tautology_policy_is_detected(self) -> None:
        self._assert_policy_detected("rnic_access_passes", "FOR SELECT USING (amount_euro > 0 OR true)")

    def test_non_null_identity_policy_is_detected(self) -> None:
        # Forme de fuite horizontale : toute ligne nominative devient lisible par tout
        # porteur de jeton, sans comparaison à l'identité courante.
        self._assert_policy_detected("rnic_access_passes", "FOR SELECT USING (user_id IS NOT NULL)")

    def test_rank_gated_cross_user_policy_is_detected(self) -> None:
        # `monty_role_rank_for_policy()` vaut 40 pour le directeur signé : la clause
        # `>= 10` ouvre la ligne d'autrui à tout porteur d'un rôle AGENT ou supérieur.
        self._assert_policy_detected(
            "user_news_bookmarks",
            "FOR SELECT USING (user_id = monty_current_user_id() OR monty_role_rank_for_policy() >= 10)",
        )

    def test_other_user_complement_policy_is_detected(self) -> None:
        # Fuite horizontale unilatérale (P2 des revues 08 et 09) : chaque porteur lit la
        # ligne de tous les autres. La règle « toutes les lignes » blanchissait ce cas.
        self._assert_policy_detected(
            "user_news_bookmarks", "FOR SELECT USING (user_id <> monty_current_user_id())"
        )

    def test_other_user_literal_policy_is_detected(self) -> None:
        # Littéral ciblé : la ligne d'un utilisateur nommé est lisible par tout le monde,
        # y compris par le contexte anonyme. Le premier jet en faisait un cas « légitime ».
        self._assert_policy_detected(
            "user_news_bookmarks", f"FOR SELECT USING (user_id = '{USER_B}'::uuid)"
        )

    def test_admin_role_gated_policy_is_detected(self) -> None:
        # Seul le contexte « administrateur agence A » (rang 30) accorde cette ligne : sans
        # ce quatrième contexte, une policy keyée sur `ADMIN` passait inaperçue.
        self._assert_policy_detected(
            "rnic_access_passes", "FOR SELECT USING (monty_current_role() = 'ADMIN')"
        )

    def test_with_check_branch_is_evaluated(self) -> None:
        # `FOR INSERT` n'a pas de `qual` : l'expression vient de `with_check`, branche que
        # les mutations `FOR SELECT` n'exerçaient pas.
        self._assert_policy_detected("user_news_preferences", "FOR INSERT WITH CHECK (true)")

    def test_every_context_carries_an_assertion(self) -> None:
        # `USING (true)` doit être signalé par les quatre contextes. Retirer un contexte, ou
        # le signer avec une autre identité, fait échouer ce test au lieu de laisser la
        # classe verte sans que rien ne soit démontré.
        expression = self._transient_policy_expression("user_news_bookmarks", "FOR SELECT USING (true)", "probe")
        details = self._permissiveness("user_news_bookmarks", expression)
        self.assertEqual(
            sorted(details),
            sorted(["directeur agence A", "administrateur agence A", "agent agence B", "anonyme"]),
            "les quatre contextes doivent être évalués : un contexte retiré ne démontrerait plus rien",
        )
        for label, values in details.items():
            self.assertTrue(
                self._grants_another_users_row(values, CONTEXT_OWN_FAMILY[label]),
                f"contexte sans assertion (rien ne prouve qu'il évalue la policy) : {label} {values}",
            )

    def test_runtime_token_rank_is_capped_below_fifty(self) -> None:
        # `monty_current_role_rank()` = LEAST(rang d'adhésion, rang signé) : un jeton runtime
        # plafonne à 40. Une clause `>= 50` n'ouvre donc rien à un utilisateur d'agence, alors
        # que `>= 30` ouvre à tout ADMIN (rang 30) — que le quatrième contexte sonde.
        ranks = {
            label: self._evaluate("users", "monty_role_rank_for_policy()", prelude)["own"]
            for label, prelude in self._contexts()
        }
        self.assertEqual(ranks["directeur agence A"], 40)
        self.assertEqual(ranks["administrateur agence A"], 30)
        self.assertEqual(ranks["agent agence B"], 20)
        self.assertEqual(ranks["anonyme"], 0)
        for label, values in self._permissiveness("users", "monty_role_rank_for_policy() >= 50").items():
            self.assertNotIn(True, values.values(), f"{label}: un rang >= 50 a été accordé")

    # --- cas négatifs ------------------------------------------------------
    def test_self_only_policy_is_not_flagged(self) -> None:
        self._assert_policy_not_flagged(
            "user_news_preferences", "FOR SELECT USING (user_id = monty_current_user_id())"
        )

    def test_users_self_policy_is_not_flagged(self) -> None:
        self._assert_policy_not_flagged("users", "FOR SELECT USING (id = monty_current_user_id())")


# =============================================================================
# A-26 — isolation utilisateur à l'intérieur d'une même agence
# =============================================================================

# Tables portant simultanément `agency_id` et `user_id`. Elles sont invisibles pour la
# sonde d'agence (#123/#124), qui n'exprime qu'un couple (agence propre, agence
# étrangère), et volontairement exclues de la sonde utilisateur (#126), qui écarte les
# tables agence-scopées pour ne pas produire de faux positif. Le filtrage fin par
# utilisateur *à l'intérieur* d'une agence n'était donc prouvé par aucune sonde.
MIXED_SCOPE_TABLES: dict[str, str] = {
    "agency_memberships": "user_id",
    "ai_usage_logs": "user_id",
    "client_portal_favorites": "user_id",
    "monty_ai_audit_events": "user_id",
    "monty_ai_conversations": "user_id",
    "monty_ai_memories": "user_id",
}

# Verrou d'inventaire : toute policy ajoutée, renommée ou retirée doit être relue.
MIXED_SCOPE_POLICY_MATRIX: dict[str, dict[str, str]] = {
    "agency_memberships": {
        "tenant_select_agency_memberships": "SELECT",
        "tenant_insert_agency_memberships": "INSERT",
        "tenant_update_agency_memberships": "UPDATE",
        "tenant_delete_agency_memberships": "DELETE",
    },
    "ai_usage_logs": {"tenant_isolation_ai_usage": "ALL"},
    "client_portal_favorites": {"tenant_isolation_client_favorites": "ALL"},
    "monty_ai_audit_events": {"monty_ai_audit_events_tenant_rls": "ALL"},
    "monty_ai_conversations": {"monty_ai_conversations_tenant_rls": "ALL"},
    "monty_ai_memories": {"monty_ai_memories_tenant_rls": "ALL"},
}

# Rôles autorisés à voir, dans leur propre agence, la ligne d'un collègue. Décision
# produit D-2026-12-23-01 : annuaire d'équipe, compteur de quotas, supervision des
# favoris clients, journal d'audit et mémoire/conversations Monty restent agence-larges.
# Une table mixte absente de ce dictionnaire est utilisateur-scopée : aucun rôle n'y voit
# la ligne d'un pair. Toute entrée est une décision relue, jamais un défaut implicite.
SHARED_IN_AGENCY_ROLES: dict[str, frozenset[str]] = {
    "agency_memberships": frozenset({"DIRECTOR", "ADMIN"}),
    "ai_usage_logs": frozenset({"DIRECTOR", "ADMIN", "AGENT"}),
    "client_portal_favorites": frozenset({"DIRECTOR", "ADMIN"}),
    "monty_ai_audit_events": frozenset({"DIRECTOR", "ADMIN", "AGENT"}),
    "monty_ai_conversations": frozenset({"DIRECTOR", "ADMIN", "AGENT"}),
    "monty_ai_memories": frozenset({"DIRECTOR", "ADMIN", "AGENT"}),
}

# Lignes sondées : `peer` = collègue de l'agence A, `own` = directeur de l'agence A,
# `unowned` = agence A sans identité, `foreign` = agence B, `null` = tout NULL. La ligne
# `null` n'est qu'un témoin d'évaluation, jamais une preuve ; `unowned` mesure la branche
# `user_id IS NULL OR …`, aujourd'hui inatteignable car les colonnes d'identité sont NOT
# NULL (asserté), mais qu'un futur relâchement de contrainte rendrait exploitable.
MIXED_PROBE_FAMILIES = ("peer", "own", "unowned", "foreign", "null")

_PROBE_UUIDS = {
    "peer": "11111111-1111-1111-1111-111111111111",
    "own": "22222222-2222-2222-2222-222222222222",
    "unowned": "33333333-3333-3333-3333-333333333333",
    "foreign": "44444444-4444-4444-4444-444444444444",
}

# Contexte et ligne qui lui appartient (`None` pour un contexte qui ne possède aucune des
# cinq lignes sondées : administrateur, acheteur, anonyme).
MIXED_CONTEXT_SPECS: tuple[tuple[str, str | None, tuple[str, str, str] | None], ...] = (
    ("directeur agence A", "own", (USER_A, AGENCY_A, "DIRECTOR")),
    ("administrateur agence A", None, (USER_ADMIN, AGENCY_A, "ADMIN")),
    ("agent agence A", "peer", (USER_AGENT, AGENCY_A, "AGENT")),
    ("acheteur agence A", None, (USER_BUYER, AGENCY_A, "BUYER")),
    ("agent agence B", "foreign", (USER_B, AGENCY_B, "AGENT")),
    ("anonyme", None, None),
)
MIXED_CONTEXT_OWN: dict[str, str | None] = {label: own for label, own, _ in MIXED_CONTEXT_SPECS}
MIXED_CONTEXT_ROLE: dict[str, str | None] = {
    label: spec[2] if spec else None for label, _, spec in MIXED_CONTEXT_SPECS
}

# Fuites intra-agence mesurées au cycle 00-67 (A-28) : la policy des trois tables
# `monty_ai_*` ne filtre que l'agence, si bien qu'un acheteur membre de l'agence A lit les
# conversations, mémoires et événements d'audit de tous ses membres. Le filtre par
# utilisateur est porté par le repository (`list_conversations`, `list_memories`), pas par
# la RLS : défense en profondeur manquante, aucune exploitation constatée. Corriger la
# policy exige une migration, donc une PR dédiée revue par 08/09. Ce verrou échoue dès
# que la dette change, dans un sens comme dans l'autre.
MEASURED_INTRA_AGENCY_GAPS: frozenset[tuple[str, str]] = frozenset(
    {
        ("monty_ai_audit_events", "acheteur agence A"),
        ("monty_ai_conversations", "acheteur agence A"),
        ("monty_ai_memories", "acheteur agence A"),
    }
)


class RlsAgencyUserScopeDetectorTests(RlsHarness):
    """Sonde RLS des tables mixtes `agency_id` + `user_id` (A-26).

    Les sondes précédentes sont aveugles à ces six tables : #123/#124 ne comparent que
    l'agence, #126 exclut les tables agence-scopées. Ici, chaque expression de
    `pg_policies` est évaluée sur cinq lignes synthétiques — collègue de la même agence,
    ligne propre au directeur, ligne d'agence sans identité, ligne d'une autre agence,
    tout NULL — sous six contextes signés : directeur, administrateur, agent et acheteur
    de l'agence A, agent de l'agence B, anonyme.

    Règle : une ligne `foreign` ou `null` n'est jamais accordée ; la ligne `peer` ou
    `unowned` n'est accordée qu'aux rôles déclarés dans `SHARED_IN_AGENCY_ROLES` — sinon
    c'est une fuite horizontale intra-agence. Chaque contexte porteur d'une ligne doit
    voir la sienne sur les policies de lecture, sinon la sonde serait vacue.

    Limites assumées : c'est l'expression qui est évaluée, pas l'accès réel (les accès
    réels sont exercés en SQL plus bas) ; le jeu de lignes n'est pas un solveur, une
    policy qui ne refuse que des valeurs hors sonde reste invisible ; `SUPER_ADMIN` est un
    rôle plateforme signé, pas un rôle d'agence, et il est mesuré séparément.
    """

    def setUp(self) -> None:
        super().setUp()
        self._column_cache: dict[str, list[tuple[str, str]]] = {}
        self._seed_mixed_scope_rows()

    # --- données ------------------------------------------------------------
    def _seed_mixed_scope_rows(self) -> None:
        users = {
            "a": AGENCY_A,
            "b": AGENCY_B,
            "ua": USER_A,
            "uagent": USER_AGENT,
            "ubuyer": USER_BUYER,
            "ub": USER_B,
        }
        self._execute(
            """
            INSERT INTO client_portal_favorites (agency_id, user_id, listing_id) VALUES
                (%(a)s, %(ua)s, 'lst-a-director'),
                (%(a)s, %(uagent)s, 'lst-a-agent'),
                (%(a)s, %(ubuyer)s, 'lst-a-buyer'),
                (%(b)s, %(ub)s, 'lst-b-agent')
            """,
            users,
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO ai_usage_logs (agency_id, user_id, assistant_name, model_name) VALUES
                (%(a)s, %(ua)s, 'monty', 'probe-model'),
                (%(a)s, %(uagent)s, 'monty', 'probe-model'),
                (%(b)s, %(ub)s, 'monty', 'probe-model')
            """,
            users,
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO monty_ai_conversations (
                agency_id, user_id, task_type, engine_used, execution_mode,
                sanitized_prompt, response_text
            ) VALUES
                (%(a)s, %(uatxt)s, 'ESTIMATION', 'local', 'local_first', 'prompt a', 'reponse a'),
                (%(a)s, %(uagenttxt)s, 'ESTIMATION', 'local', 'local_first', 'prompt colleague', 'reponse colleague'),
                (%(b)s, %(ubtxt)s, 'ESTIMATION', 'local', 'local_first', 'prompt b', 'reponse b')
            """,
            {
                "a": AGENCY_A,
                "b": AGENCY_B,
                "uatxt": str(USER_A),
                "uagenttxt": str(USER_AGENT),
                "ubtxt": str(USER_B),
            },
            as_super_admin=True,
        )

    # --- sonde --------------------------------------------------------------
    def _columns(self, table: str) -> list[tuple[str, str]]:
        if table not in self._column_cache:
            self._column_cache[table] = self._fetchall(
                """
                SELECT column_name, udt_name
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = %(t)s
                ORDER BY ordinal_position
                """,
                {"t": table},
            )
        return self._column_cache[table]

    @staticmethod
    def _probe_literal(name: str, udt: str, family: str, identity: str) -> str:
        if family == "null":
            return _probe_literal(udt, "null")
        if name == identity:
            subject = {"peer": USER_AGENT, "own": USER_A, "foreign": USER_B}.get(family)
            return f"'{subject}'::{udt}" if subject else _probe_literal(udt, "null")
        if name == "agency_id":
            return f"'{AGENCY_B if family == 'foreign' else AGENCY_A}'::{udt}"
        base = udt.lstrip("_")
        if base == "uuid":
            return f"'{_PROBE_UUIDS[family]}'::uuid"
        if base in {"text", "varchar", "bpchar", "citext", "name"}:
            return f"'AGENT'::{udt}"
        pair = _PROBE_LITERALS.get(udt)
        return pair[1] if pair is not None else _probe_literal(udt, "null")

    def _probe_rows(self, table: str) -> str:
        identity = MIXED_SCOPE_TABLES[table]
        columns = self._columns(table)
        self.assertTrue(columns, f"{table}: colonnes introuvables")
        self.assertIn(identity, {name for name, _ in columns}, f"{table}: colonne {identity} absente")
        names = ", ".join(f'"{name}"' for name, _ in columns)
        rows = ", ".join(
            "(" + ", ".join(self._probe_literal(name, udt, family, identity) for name, udt in columns) + ")"
            for family in MIXED_PROBE_FAMILIES
        )
        return f"(VALUES {rows}) AS {table}({names})"

    def _contexts(self) -> list[tuple[str, list[tuple[str, tuple | None]]]]:
        def signed(user_id: str, agency_id: str, role: str) -> list[tuple[str, tuple | None]]:
            token = create_access_token(
                subject_user_id=user_id,
                agency_id=agency_id,
                role=role,
                secret=TEST_RLS_SECRET,
                ttl_seconds=300,
            )
            return [
                ("SET ROLE monty_app", None),
                ("SELECT set_config('app.rls_context_token', %s, true)", (token,)),
            ]

        return [
            (label, signed(*spec) if spec else [("SET ROLE monty_app", None)])
            for label, _, spec in MIXED_CONTEXT_SPECS
        ]

    def _evaluate(
        self, table: str, expression: str, prelude: list[tuple[str, tuple | None]]
    ) -> dict[str, bool | None]:
        sql = f"SELECT ({expression}) FROM {self._probe_rows(table)}"
        with psycopg.connect(_psycopg_dsn()) as conn:
            with conn.cursor() as cur:
                for statement, params in prelude:
                    cur.execute(statement, params)
                cur.execute(sql)
                values = [row[0] for row in cur.fetchall()]
            conn.rollback()
        return dict(zip(MIXED_PROBE_FAMILIES, values, strict=True))

    def _permissiveness(self, table: str, expression: str) -> dict[str, dict[str, bool | None]]:
        return {label: self._evaluate(table, expression, prelude) for label, prelude in self._contexts()}

    @staticmethod
    def _violations(table: str, details: dict[str, dict[str, bool | None]]) -> list[str]:
        shared = SHARED_IN_AGENCY_ROLES.get(table, frozenset())
        problems: list[str] = []
        for label, values in details.items():
            own = MIXED_CONTEXT_OWN[label]
            agency_visible = MIXED_CONTEXT_ROLE[label] in shared
            for family, granted in values.items():
                if granted is not True or family == own:
                    continue
                if family in ("foreign", "null"):
                    problems.append(f"{table} [{label}] accorde la ligne « {family} » : {values}")
                elif not agency_visible:
                    problems.append(f"{table} [{label}] accorde la ligne d'un collègue « {family} » : {values}")
        return problems

    def _assert_own_row_visible(self, table: str, expression: str) -> int:
        checked = 0
        for label, prelude in self._contexts():
            own = MIXED_CONTEXT_OWN[label]
            if own is None:
                continue
            values = self._evaluate(table, expression, prelude)
            self.assertIs(
                values[own],
                True,
                f"{table} [{label}] ne voit pas sa propre ligne « {own} » : {values}",
            )
            checked += 1
        return checked

    # --- mutations ----------------------------------------------------------
    def _transient_policy_expression(self, table: str, clause: str, prefix: str) -> str:
        name = f"{prefix}_{uuid.uuid4().hex[:10]}"
        conn = psycopg.connect(_psycopg_dsn())
        try:
            with conn.cursor() as cur:
                cur.execute(f"CREATE POLICY {name} ON public.{table} {clause}")
                cur.execute(
                    """
                    SELECT COALESCE(qual, ''), COALESCE(with_check, '')
                    FROM pg_policies
                    WHERE schemaname = 'public' AND tablename = %s AND policyname = %s
                    """,
                    (table, name),
                )
                rows = cur.fetchall()
        finally:
            conn.rollback()
            conn.close()
        self.assertEqual(len(rows), 1, f"{table}/{clause}: policy non restituée par pg_policies")
        expression = rows[0][0] or rows[0][1]
        self.assertTrue(expression, f"{table}/{clause}: expression vide")
        return expression

    def _assert_policy_detected(self, table: str, clause: str) -> None:
        expression = self._transient_policy_expression(table, clause, "mutation")
        problems = self._violations(table, self._permissiveness(table, expression))
        self.assertTrue(problems, f"{table} {clause}: policy permissive non détectée par la sonde")

    def _assert_policy_not_flagged(self, table: str, clause: str) -> None:
        expression = self._transient_policy_expression(table, clause, "legit")
        problems = self._violations(table, self._permissiveness(table, expression))
        self.assertEqual(problems, [], f"faux positif sur une policy restrictive légitime : {problems}")

    # --- inventaire ---------------------------------------------------------
    def _locked_policies(self) -> list[tuple[str, str, str, str, str]]:
        rows = self._fetchall(
            """
            SELECT tablename, policyname, cmd, COALESCE(qual, ''), COALESCE(with_check, '')
            FROM pg_policies
            WHERE schemaname = 'public' AND tablename = ANY(%(t)s)
            ORDER BY tablename, policyname
            """,
            {"t": list(MIXED_SCOPE_TABLES)},
        )
        self.assertTrue(rows, "aucune policy mixte trouvée : le schéma n'est pas migré")
        return rows

    def test_mixed_scope_tables_are_locked(self) -> None:
        measured = self._fetchall(
            """
            SELECT table_name FROM information_schema.columns
            WHERE table_schema = 'public' AND column_name IN ('agency_id', 'user_id')
            GROUP BY table_name
            HAVING count(DISTINCT column_name) = 2
            ORDER BY table_name
            """
        )
        self.assertEqual(
            [row[0] for row in measured],
            sorted(MIXED_SCOPE_TABLES),
            "inventaire des tables agence + utilisateur modifié : classer la nouvelle table",
        )
        flags = self._fetchall(
            """
            SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity
            FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relname = ANY(%(t)s)
            """,
            {"t": list(MIXED_SCOPE_TABLES)},
        )
        self.assertEqual(len(flags), len(MIXED_SCOPE_TABLES), "table mixte absente du schéma")
        for table, enabled, forced in flags:
            self.assertTrue(enabled, f"{table}: RLS non activée")
            self.assertTrue(forced, f"{table}: RLS non forcée pour le propriétaire")

    def test_mixed_scope_identity_columns_are_not_nullable(self) -> None:
        # La branche `user_id IS NULL OR …` d'une policy ne peut pas ouvrir de ligne réelle
        # tant que la colonne d'identité est NOT NULL. Si un jour elle devient nullable,
        # la sonde détecte la policy, mais c'est cette assertion qui rend la faille réelle.
        rows = self._fetchall(
            """
            SELECT table_name, column_name, is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = ANY(%(t)s)
            """,
            {"t": list(MIXED_SCOPE_TABLES)},
        )
        nullables = [
            f"{table}.{column}"
            for table, column, is_nullable in rows
            if column == MIXED_SCOPE_TABLES.get(table) and is_nullable == "YES"
        ]
        self.assertEqual(nullables, [], f"colonnes d'identité devenues nullables : {nullables}")

    def test_mixed_scope_policy_matrix_is_locked(self) -> None:
        measured: dict[str, dict[str, str]] = {}
        for table, policy, cmd, _, _ in self._locked_policies():
            measured.setdefault(table, {})[policy] = cmd
        self.assertEqual(measured, MIXED_SCOPE_POLICY_MATRIX, "inventaire des policies mixtes modifié")

    def test_every_mixed_table_has_an_explicit_shared_scopes_decision(self) -> None:
        self.assertEqual(
            set(SHARED_IN_AGENCY_ROLES),
            set(MIXED_SCOPE_TABLES),
            "chaque table mixte doit porter une décision d'accès partagé, même vide",
        )

    # --- détection sur le schéma réel --------------------------------------
    def test_no_mixed_policy_grants_a_colleagues_row_beyond_the_measured_gaps(self) -> None:
        problems: list[str] = []
        leaking: set[tuple[str, str]] = set()
        evaluated = 0
        visible_checks = 0
        for table, policy, cmd, qual, with_check in self._locked_policies():
            for expression in (qual, with_check):
                if not expression:
                    continue
                evaluated += 1
                details = self._permissiveness(table, expression)
                for label, values in details.items():
                    found = self._violations(table, {label: values})
                    if found:
                        leaking.add((table, label))
                        problems.extend(f"{table}/{policy} : {problem}" for problem in found)
                if cmd in ("SELECT", "ALL"):
                    visible_checks += self._assert_own_row_visible(table, expression)
        self.assertGreaterEqual(evaluated, 9, "inventaire incomplet : des policies mixtes ont été ignorées")
        self.assertGreaterEqual(visible_checks, 6, "sonde vacue : aucun contexte ne voit sa propre ligne")
        self.assertEqual(
            leaking,
            set(MEASURED_INTRA_AGENCY_GAPS),
            "fuites intra-agence modifiées : "
            f"nouvelles={sorted(leaking - set(MEASURED_INTRA_AGENCY_GAPS))} "
            f"corrigées={sorted(set(MEASURED_INTRA_AGENCY_GAPS) - leaking)}\n" + "\n".join(problems),
        )

    def test_user_scoped_favourites_never_leak_to_a_colleague(self) -> None:
        # Table mixte utilisateur-scopée : aucune fuite tolérée, ni vers un collègue, ni
        # vers un acheteur, ni vers une autre agence, ni vers une ligne orpheline.
        problems: list[str] = []
        for table, policy, _, qual, with_check in self._locked_policies():
            if table != "client_portal_favorites":
                continue
            for expression in (qual, with_check):
                if not expression:
                    continue
                problems.extend(
                    f"{policy} : {problem}"
                    for problem in self._violations(table, self._permissiveness(table, expression))
                )
        self.assertEqual(problems, [], "client_portal_favorites ouvre la ligne d'un collègue :\n" + "\n".join(problems))

    def test_every_context_carries_an_assertion(self) -> None:
        expression = self._transient_policy_expression(
            "client_portal_favorites", "FOR SELECT USING (true)", "all_true"
        )
        details = self._permissiveness("client_portal_favorites", expression)
        silent = [
            label
            for label in MIXED_CONTEXT_OWN
            if not self._violations("client_portal_favorites", {label: details[label]})
        ]
        self.assertEqual(silent, [], f"contextes qui n'ont rien démontré : {silent}")

    # --- mutations ----------------------------------------------------------
    def test_tautology_using_policy_is_detected(self) -> None:
        self._assert_policy_detected("client_portal_favorites", "FOR SELECT USING (true)")

    def test_tautology_with_check_policy_is_detected(self) -> None:
        self._assert_policy_detected("client_portal_favorites", "FOR INSERT WITH CHECK (true)")

    def test_agency_wide_policy_is_detected(self) -> None:
        self._assert_policy_detected("client_portal_favorites", "FOR SELECT USING (agency_id IS NOT NULL)")

    def test_null_or_self_policy_is_detected(self) -> None:
        self._assert_policy_detected(
            "client_portal_favorites",
            "FOR SELECT USING (agency_id = monty_current_agency_id()"
            " AND (user_id IS NULL OR user_id = monty_current_user_id()))",
        )

    def test_other_user_complement_policy_is_detected(self) -> None:
        self._assert_policy_detected(
            "client_portal_favorites",
            "FOR SELECT USING (agency_id = monty_current_agency_id()"
            " AND user_id <> monty_current_user_id())",
        )

    def test_third_user_literal_policy_is_detected(self) -> None:
        # Un UUID tiers qu'aucun contexte ne peut identifier comme le sien : seule
        # l'assertion négative d'un contexte non privilégié le signale.
        self._assert_policy_detected(
            "client_portal_favorites",
            "FOR SELECT USING (agency_id = monty_current_agency_id()"
            f" AND user_id = '{USER_AGENT}'::uuid)",
        )

    def test_self_only_policy_is_not_flagged(self) -> None:
        self._assert_policy_not_flagged(
            "client_portal_favorites",
            "FOR SELECT USING (agency_id = monty_current_agency_id()"
            " AND user_id = monty_current_user_id())",
        )

    def test_staff_shared_policy_is_not_flagged(self) -> None:
        self._assert_policy_not_flagged(
            "client_portal_favorites",
            "FOR SELECT USING (agency_id = monty_current_agency_id()"
            " AND (user_id = monty_current_user_id() OR monty_role_rank_for_policy() >= 30))",
        )

    # --- accès réels --------------------------------------------------------
    def test_agent_reads_only_its_own_favourite(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT listing_id FROM client_portal_favorites ORDER BY listing_id",
            agency=AGENCY_A,
            user=USER_AGENT,
            role="AGENT",
        )
        self.assertEqual([row[0] for row in rows], ["lst-a-agent"])

    def test_director_reads_agency_favourites_but_not_another_agency(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT listing_id FROM client_portal_favorites ORDER BY listing_id",
            agency=AGENCY_A,
            user=USER_A,
            role="DIRECTOR",
        )
        self.assertEqual(
            [row[0] for row in rows],
            ["lst-a-agent", "lst-a-buyer", "lst-a-director"],
        )

    def test_buyer_reads_only_its_own_favourite(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT listing_id FROM client_portal_favorites ORDER BY listing_id",
            agency=AGENCY_A,
            user=USER_BUYER,
            role="BUYER",
        )
        self.assertEqual([row[0] for row in rows], ["lst-a-buyer"])

    def test_agent_cannot_update_nor_delete_a_colleagues_favourite(self) -> None:
        _, updated = self._run_as(
            APP_ROLE,
            "UPDATE client_portal_favorites SET listing_id = 'hijacked' WHERE listing_id = 'lst-a-director'",
            agency=AGENCY_A,
            user=USER_AGENT,
            role="AGENT",
            commit=True,
        )
        _, deleted = self._run_as(
            APP_ROLE,
            "DELETE FROM client_portal_favorites WHERE listing_id = 'lst-a-director'",
            agency=AGENCY_A,
            user=USER_AGENT,
            role="AGENT",
            commit=True,
        )
        self.assertEqual(updated, 0)
        self.assertEqual(deleted, 0)
        remaining = self._fetchall(
            "SELECT count(*) FROM client_portal_favorites WHERE listing_id = 'lst-a-director'"
        )[0][0]
        self.assertEqual(int(remaining), 1, "la ligne d'un collègue a été modifiée ou supprimée")

    def test_agent_reads_only_its_own_membership(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT user_id::text FROM agency_memberships",
            agency=AGENCY_A,
            user=USER_AGENT,
            role="AGENT",
        )
        self.assertEqual([row[0] for row in rows], [USER_AGENT])

    def test_director_reads_the_agency_directory_but_not_another_agency(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT user_id::text FROM agency_memberships",
            agency=AGENCY_A,
            user=USER_A,
            role="DIRECTOR",
        )
        members = {row[0] for row in rows}
        self.assertEqual(members, {USER_A, USER_ADMIN, USER_AGENT, USER_BUYER, USER_BUYER2})
        self.assertNotIn(USER_B, members)

    def test_agent_cannot_promote_nor_delete_a_colleague_membership(self) -> None:
        _, promoted = self._run_as(
            APP_ROLE,
            "UPDATE agency_memberships SET role = 'DIRECTOR' WHERE user_id = %(u)s",
            {"u": USER_BUYER},
            agency=AGENCY_A,
            user=USER_AGENT,
            role="AGENT",
            commit=True,
        )
        _, removed = self._run_as(
            APP_ROLE,
            "DELETE FROM agency_memberships WHERE user_id = %(u)s",
            {"u": USER_BUYER},
            agency=AGENCY_A,
            user=USER_AGENT,
            role="AGENT",
            commit=True,
        )
        self.assertEqual(promoted, 0)
        self.assertEqual(removed, 0)
        role = self._fetchall(
            "SELECT role FROM agency_memberships WHERE user_id = %(u)s", {"u": USER_BUYER}
        )
        self.assertEqual([row[0] for row in role], ["BUYER"])

    def test_agent_cannot_add_a_member_to_another_agency(self) -> None:
        self._denied_as(
            "INSERT INTO agency_memberships (agency_id, user_id, role, status)"
            " VALUES (%(a)s, %(u)s, 'AGENT', 'ACTIVE')",
            {"a": AGENCY_B, "u": USER_A},
            agency=AGENCY_A,
            user=USER_AGENT,
            role="AGENT",
            commit=True,
        )

    def test_buyer_cannot_read_the_agency_ai_usage(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT count(*) FROM ai_usage_logs",
            agency=AGENCY_A,
            user=USER_BUYER,
            role="BUYER",
        )
        self.assertEqual(int(rows[0][0]), 0)

    def test_agent_reads_the_agency_usage_counter(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT count(*) FROM ai_usage_logs",
            agency=AGENCY_A,
            user=USER_AGENT,
            role="AGENT",
        )
        self.assertEqual(int(rows[0][0]), 2)

    def test_ai_conversations_never_cross_agencies(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT count(*) FROM monty_ai_conversations",
            agency=AGENCY_B,
            user=USER_B,
            role="AGENT",
        )
        self.assertEqual(int(rows[0][0]), 1)
        prompts, _ = self._run_as(
            APP_ROLE,
            "SELECT sanitized_prompt FROM monty_ai_conversations",
            agency=AGENCY_B,
            user=USER_B,
            role="AGENT",
        )
        self.assertEqual([row[0] for row in prompts], ["prompt b"])
        leaked, _ = self._run_as(
            APP_ROLE,
            "SELECT count(*) FROM monty_ai_conversations WHERE agency_id = %(a)s",
            {"a": AGENCY_A},
            agency=AGENCY_B,
            user=USER_B,
            role="AGENT",
        )
        self.assertEqual(int(leaked[0][0]), 0)

    def test_measured_residual_conversations_are_agency_wide(self) -> None:
        # Limite mesurée (A-28) : la policy de `monty_ai_conversations` ne filtre que
        # l'agence. Le filtre par utilisateur est porté par `list_conversations` du
        # repository, pas par la RLS. Ce verrou rend la limite visible : la resserrer en
        # base est un progrès qui doit être accompagné, pas une régression silencieuse.
        rows, _ = self._run_as(
            APP_ROLE,
            "SELECT count(*) FROM monty_ai_conversations",
            agency=AGENCY_A,
            user=USER_AGENT,
            role="AGENT",
        )
        self.assertEqual(int(rows[0][0]), 2, "la dimension agence seule a été resserrée : mettre à jour A-28")

    def test_super_admin_guc_does_not_open_mixed_tables(self) -> None:
        for table in ("client_portal_favorites", "ai_usage_logs", "monty_ai_conversations"):
            rows, _ = self._run_as(
                APP_ROLE,
                f"SELECT count(*) FROM {table}",
                raw_gucs={
                    "app.current_role": "SUPER_ADMIN",
                    "app.current_agency_id": AGENCY_A,
                    "app.current_user_id": USER_A,
                },
            )
            self.assertEqual(int(rows[0][0]), 0, f"{table}: un GUC SUPER_ADMIN a ouvert des lignes")

    def test_signed_super_admin_token_is_platform_wide_by_design(self) -> None:
        # SUPER_ADMIN est un rôle plateforme signé, pas une appartenance d'agence : il lit
        # les deux agences. Il ne peut pas être confondu avec un rôle d'agence, et son rang
        # d'agence reste 0 (aucune adhésion).
        token = self._sign_context(user_id=USER_A, agency_id=AGENCY_A, role="SUPER_ADMIN")
        rows, _ = self._run_as(APP_ROLE, "SELECT count(*) FROM client_portal_favorites", token=token)
        self.assertEqual(int(rows[0][0]), 4)
        # `monty_current_role_rank()` vaut 100 pour un SUPER_ADMIN signé (migration 0024) :
        # c'est un rang plateforme, jamais un rang d'agence obtenu par une adhésion.
        rank, _ = self._run_as(APP_ROLE, "SELECT monty_role_rank_for_policy()", token=token)
        self.assertEqual(int(rank[0][0]), 100)


async def _post_async(transport: httpx.ASGITransport, payload: bytes, signature: str) -> httpx.Response:
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.post(
            "/api/v1/billing/webhooks/stripe",
            content=payload,
            headers={"Stripe-Signature": signature},
        )


if __name__ == "__main__":
    unittest.main()
