from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import unittest
import uuid

import psycopg
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import load_settings  # noqa: E402
from app.core.rbac import MontyRole, TenantContext  # noqa: E402
from app.domain.crm_service import ContactRole  # noqa: E402
from app.db.postgres_repositories import PostgresAuthRepository, PostgresCrmRepository  # noqa: E402
from app.db.postgres_v2_ops_repository import PostgresV2OpsRepository  # noqa: E402
from app.db.session import normalize_async_pg_url, tenant_db_session  # noqa: E402
from app.domain.ai_agents_service import AgentExecutionLog  # noqa: E402

_TEST_DB_URL = os.environ.get("TEST_DATABASE_URL", "").strip()
# Keep these aligned with tests/test_postgres_migrations_integration.py: both modules
# run in the same process and provision the same PostgreSQL instance.
_TEST_RLS_SECRET = "monty-test-rls-context-secret-0123456789abcdef"
_TEST_JWT_SECRET = "monty-test-jwt-secret-0123456789abcdefghij"
os.environ["RLS_CONTEXT_SECRET"] = _TEST_RLS_SECRET
os.environ["JWT_SECRET"] = _TEST_JWT_SECRET


def _sync_url() -> str:
    raw = os.environ.get("TEST_DATABASE_URL_SYNC", "").strip() or _TEST_DB_URL
    return (
        raw.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1)
        .replace("postgres://", "postgresql+psycopg://", 1)
    )



def _upgrade_and_provision_rls_secret() -> None:
    """Applique les migrations puis aligne le secret RLS PostgreSQL sur celui de l'API."""
    # unittest may import the migration tests first; their secrets differ.
    os.environ["RLS_CONTEXT_SECRET"] = _TEST_RLS_SECRET
    os.environ["JWT_SECRET"] = _TEST_JWT_SECRET
    env = {**os.environ, "DATABASE_URL_SYNC": _sync_url(), "PYTHONPATH": str(BACKEND_DIR)}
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


@unittest.skipUnless(_TEST_DB_URL, "TEST_DATABASE_URL non défini : test PostgreSQL réel ignoré.")
class PostgresPersistenceAndRlsIntegrationTests(unittest.IsolatedAsyncioTestCase):
    """Preuve de persistance réelle + isolation RLS multi-agence sur PostgreSQL.

    Exécuté en CI et en local contre une vraie base (jamais contre des faux stores).
    """

    @classmethod
    def setUpClass(cls) -> None:
        _upgrade_and_provision_rls_secret()

    async def _register(self, auth: PostgresAuthRepository, label: str):
        suffix = uuid.uuid4().hex[:10]
        return await auth.register_agency_director(
            agency_name=f"Agence {label} {suffix}",
            email=f"{label.lower()}.{suffix}@monty-test.fr",
            password="MontySecurePassword2026!",
            display_name=f"Directeur {label}",
            city="Lyon",
            settings=load_settings(),
        )

    async def test_data_persists_across_reconnect_and_rls_isolates_agencies(self) -> None:
        url = normalize_async_pg_url(_TEST_DB_URL)
        engine1 = create_async_engine(url, pool_pre_ping=True)
        sf1 = async_sessionmaker(engine1, expire_on_commit=False)

        auth = PostgresAuthRepository(sf1)
        agency_a = await self._register(auth, "Alpha")
        agency_b = await self._register(auth, "Beta")
        self.assertNotEqual(agency_a.agency_id, agency_b.agency_id)

        ctx_a = TenantContext(user_id=agency_a.user_id, agency_id=agency_a.agency_id, role=MontyRole.DIRECTOR)
        ctx_b = TenantContext(user_id=agency_b.user_id, agency_id=agency_b.agency_id, role=MontyRole.DIRECTOR)

        crm = PostgresCrmRepository(sf1)
        contact = await crm.create_contact(
            ctx_a,
            full_name="Acquéreur Persistant",
            email="acquereur.persistant@monty-test.fr",
            city="Lyon",
            role=ContactRole.BUYER,
            search_criteria={
                "sectors": ["Montpellier", "Croix d'Argent"],
                "property_types": ["APPARTEMENT"],
                "min_rooms": 3,
                "max_rooms": 5,
                "min_bedrooms": 2,
                "max_bedrooms": 4,
                "min_surface_m2": 65.0,
                "max_surface_m2": 120.0,
                "min_budget_euro": 250000,
                "max_budget_euro": 350000,
                "essential_criteria": ["Terrasse", "Parking"],
                "secondary_criteria": ["Calme"],
            },
        )
        self.assertEqual(len(await crm.list_contacts(ctx_a)), 1)
        self.assertEqual(contact.search_criteria["min_rooms"], 3)
        self.assertEqual(contact.search_criteria["min_bedrooms"], 2)
        self.assertEqual(contact.search_criteria["essential_criteria"], ["Terrasse", "Parking"])
        self.assertEqual(contact.search_criteria["min_budget_euro"], 250000)
        self.assertEqual(contact.budget_euro, 350000)
        async with tenant_db_session(sf1, ctx_a) as session:
            budget_columns = (
                await session.execute(
                    text("SELECT budget_min, budget_max FROM crm_contacts WHERE id = CAST(:id AS uuid)"),
                    {"id": contact.id},
                )
            ).one()
        self.assertEqual(tuple(budget_columns), (250000, 350000))
        self.assertEqual(len(await crm.list_contacts(ctx_b)), 0)

        # Ferme le pool puis rouvre un nouvel engine (redémarrage applicatif).
        await engine1.dispose()
        engine2 = create_async_engine(url, pool_pre_ping=True)
        sf2 = async_sessionmaker(engine2, expire_on_commit=False)
        try:
            crm2 = PostgresCrmRepository(sf2)
            persisted = await crm2.list_contacts(ctx_a)
            self.assertEqual(len(persisted), 1)
            self.assertEqual(persisted[0].id, contact.id)
            self.assertEqual(persisted[0].full_name, "Acquéreur Persistant")
            self.assertEqual(persisted[0].search_criteria["sectors"], ["Montpellier", "Croix d'Argent"])
            self.assertEqual(persisted[0].search_criteria["max_budget_euro"], 350000)
            self.assertEqual(persisted[0].search_criteria["min_budget_euro"], 250000)
            self.assertEqual(persisted[0].search_criteria["min_bedrooms"], 2)
            self.assertEqual(persisted[0].search_criteria["essential_criteria"], ["Terrasse", "Parking"])
            self.assertEqual(persisted[0].search_criteria["secondary_criteria"], ["Calme"])
            previous_last_contact = persisted[0].last_contact_at
            updated = await crm2.update_contact_search_criteria(
                ctx_a,
                contact_id=contact.id,
                search_criteria={
                    "sectors": ["Mas Drevon", "Croix d'Argent"],
                    "property_types": ["APPARTEMENT"],
                    "min_rooms": 4,
                    "min_bedrooms": 3,
                    "min_budget_euro": 260000,
                    "max_budget_euro": 375000,
                    "essential_criteria": ["Terrasse"],
                    "secondary_criteria": ["Ascenseur"],
                },
            )
            self.assertEqual(updated.search_criteria["sectors"], ["Mas Drevon", "Croix d'Argent"])
            self.assertEqual(updated.search_criteria["min_bedrooms"], 3)
            self.assertEqual(updated.search_criteria["essential_criteria"], ["Terrasse"])
            self.assertEqual(updated.budget_euro, 375000)
            self.assertEqual(updated.last_contact_at, previous_last_contact)
            self.assertEqual((await crm2.list_contacts(ctx_a))[0].search_criteria["max_budget_euro"], 375000)
            # Effacer le budget des critères doit aussi effacer le champ historique synchronisé.
            cleared = await crm2.update_contact_search_criteria(
                ctx_a,
                contact_id=contact.id,
                search_criteria={"sectors": ["Mas Drevon"]},
            )
            self.assertNotIn("max_budget_euro", cleared.search_criteria)
            self.assertNotIn("min_budget_euro", cleared.search_criteria)
            self.assertNotIn("essential_criteria", cleared.search_criteria)
            self.assertEqual(cleared.budget_euro, 0)
            async with tenant_db_session(sf2, ctx_a) as session:
                cleared_budget_min = (
                    await session.execute(
                        text("SELECT budget_min FROM crm_contacts WHERE id = CAST(:id AS uuid)"),
                        {"id": contact.id},
                    )
                ).scalar_one()
            self.assertEqual(cleared_budget_min, 0)
            with self.assertRaises(PermissionError):
                await crm2.update_contact_search_criteria(
                    ctx_b,
                    contact_id=contact.id,
                    search_criteria={"sectors": ["Paris"]},
                )
            with self.assertRaises(PermissionError):
                await crm2.update_contact_search_criteria(
                    ctx_a,
                    contact_id="00000000-0000-4000-8000-000000000000",
                    search_criteria={"sectors": ["Paris"]},
                )
            with self.assertRaises(ValueError):
                await crm2.update_contact_search_criteria(
                    ctx_a,
                    contact_id=contact.id,
                    search_criteria={"min_rooms": 5, "max_rooms": 2},
                )

            # Isolation RLS stricte : l'agence B ne voit jamais la ligne de l'agence A.
            self.assertEqual(len(await crm2.list_contacts(ctx_b)), 0)
            async with tenant_db_session(sf2, ctx_b) as session:
                leaked = (
                    await session.execute(
                        text("SELECT id FROM crm_contacts WHERE id = CAST(:id AS uuid)"),
                        {"id": contact.id},
                    )
                ).first()
            self.assertIsNone(leaked)

            # Preuve supplémentaire : un processus Python totalement neuf relit la ligne.
            child = (
                "import os, psycopg\n"
                "with psycopg.connect(os.environ['RESTART_SYNC_URL']) as conn:\n"
                "    with conn.cursor() as cur:\n"
                "        cur.execute('SELECT count(*) FROM crm_contacts WHERE id = %s',"
                " (os.environ['RESTART_CONTACT_ID'],))\n"
                "        print(cur.fetchone()[0])\n"
            )
            restarted = subprocess.run(
                [sys.executable, "-c", child],
                env={
                    **os.environ,
                    "RESTART_SYNC_URL": _sync_url().replace(
                        "postgresql+psycopg://", "postgresql://", 1
                    ),
                    "RESTART_CONTACT_ID": contact.id,
                },
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(restarted.returncode, 0, restarted.stderr)
            self.assertEqual(restarted.stdout.strip(), "1")
        finally:
            await engine2.dispose()

    async def test_agent_execution_log_is_recorded_for_portal_roles(self) -> None:
        """[P2 revue 08] `record_agent_log` aboutit pour BUYER/SELLER sous RLS réelle.

        La policy d'identité de `0043` n'accorde que l'`INSERT` : un `INSERT ... RETURNING`
        exige en plus une visibilité `SELECT`, réservée au staff, et échouait donc en 42501
        pour les rôles portail (HTTP 403 sur `POST /agents/run`, journal non écrit).
        """
        url = normalize_async_pg_url(_TEST_DB_URL)
        engine = create_async_engine(url, pool_pre_ping=True)
        sf = async_sessionmaker(engine, expire_on_commit=False)
        try:
            auth = PostgresAuthRepository(sf)
            agency = await self._register(auth, "Journal")
            buyer_id = str(uuid.uuid4())
            seller_id = str(uuid.uuid4())
            sync_dsn = _sync_url().replace("postgresql+psycopg://", "postgresql://", 1)
            with psycopg.connect(sync_dsn) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO users (id, email, password_hash, display_name) VALUES "
                        "(%s, %s, 'hash', 'Acheteur Journal'), (%s, %s, 'hash', 'Vendeur Journal')",
                        (
                            buyer_id,
                            f"acheteur.{buyer_id[:8]}@monty-test.fr",
                            seller_id,
                            f"vendeur.{seller_id[:8]}@monty-test.fr",
                        ),
                    )
                    cur.execute(
                        "INSERT INTO agency_memberships (agency_id, user_id, role, status) VALUES "
                        "(%s, %s, 'BUYER', 'ACTIVE'), (%s, %s, 'SELLER', 'ACTIVE')",
                        (agency.agency_id, buyer_id, agency.agency_id, seller_id),
                    )
                conn.commit()

            repo = PostgresV2OpsRepository(sf)
            ctx_buyer = TenantContext(user_id=buyer_id, agency_id=agency.agency_id, role=MontyRole.BUYER)
            ctx_seller = TenantContext(user_id=seller_id, agency_id=agency.agency_id, role=MontyRole.SELLER)

            def build_log(actor_user_id: str) -> AgentExecutionLog:
                return AgentExecutionLog(
                    id="tmp",
                    agency_id=agency.agency_id,
                    actor_user_id=actor_user_id,
                    agent_id="monty-scout",
                    agent_name="Monty Scout",
                    model_used="claude-3-5-sonnet",
                    sanitized_input="Chercher un appartement à Lyon",
                    output_summary="3 comparables retenus",
                    duration_ms=120,
                    cost_euro=5.0,
                    cache_hit=False,
                    created_at="2026-12-26T00:00:00Z",
                )

            saved_buyer = await repo.record_agent_log(ctx_buyer, build_log(buyer_id))
            saved_seller = await repo.record_agent_log(ctx_seller, build_log(seller_id))
            for saved in (saved_buyer, saved_seller):
                self.assertEqual(str(uuid.UUID(saved.id)), saved.id)
                self.assertTrue(saved.created_at)

            with psycopg.connect(sync_dsn) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT id::text, actor_user_id::text FROM agent_execution_logs "
                        "WHERE id IN (%s, %s)",
                        (saved_buyer.id, saved_seller.id),
                    )
                    rows = cur.fetchall()
            self.assertEqual({row[0] for row in rows}, {saved_buyer.id, saved_seller.id})
            self.assertEqual({row[1] for row in rows}, {buyer_id, seller_id})
            # La lecture du journal reste réservée au staff : aucun élargissement RLS.
            self.assertEqual(await repo.list_agent_logs(ctx_buyer), [])

            with psycopg.connect(sync_dsn) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE agency_memberships SET status = 'SUSPENDED' "
                        "WHERE agency_id = %s AND user_id = %s",
                        (agency.agency_id, buyer_id),
                    )
                conn.commit()
            with self.assertRaises(Exception):
                await repo.record_agent_log(ctx_buyer, build_log(buyer_id))
            with psycopg.connect(sync_dsn) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT count(*) FROM agent_execution_logs WHERE actor_user_id = %s",
                        (buyer_id,),
                    )
                    self.assertEqual(cur.fetchone()[0], 1)
        finally:
            await engine.dispose()

    async def test_rls_blocks_cross_agency_write(self) -> None:
        url = normalize_async_pg_url(_TEST_DB_URL)
        engine = create_async_engine(url, pool_pre_ping=True)
        sf = async_sessionmaker(engine, expire_on_commit=False)
        try:
            auth = PostgresAuthRepository(sf)
            agency_a = await self._register(auth, "Gamma")
            agency_b = await self._register(auth, "Delta")
            ctx_b = TenantContext(user_id=agency_b.user_id, agency_id=agency_b.agency_id, role=MontyRole.DIRECTOR)
            async with tenant_db_session(sf, ctx_b) as session:
                with self.assertRaises(Exception):
                    await session.execute(
                        text(
                            """
                            INSERT INTO crm_contacts (
                              agency_id, created_by_user_id, assigned_to_user_id, country_code,
                              full_name, contact_type, rgpd_legal_basis, rgpd_retention_until
                            ) VALUES (
                              CAST(:foreign_aid AS uuid), CAST(:uid AS uuid), CAST(:uid AS uuid), 'FR',
                              'Intrusion', 'Acquéreur', 'CONSENTEMENT', CURRENT_DATE
                            )
                            """
                        ),
                        {"foreign_aid": agency_a.agency_id, "uid": agency_b.user_id},
                    )
        finally:
            await engine.dispose()


    async def test_rgpd_purge_is_tenant_scoped(self) -> None:
        url = normalize_async_pg_url(_TEST_DB_URL)
        engine = create_async_engine(url, pool_pre_ping=True)
        sf = async_sessionmaker(engine, expire_on_commit=False)
        try:
            auth = PostgresAuthRepository(sf)
            agency_a = await self._register(auth, "PurgeAlpha")
            agency_b = await self._register(auth, "PurgeBeta")
            ctx_a = TenantContext(user_id=agency_a.user_id, agency_id=agency_a.agency_id, role=MontyRole.DIRECTOR)
            ctx_b = TenantContext(user_id=agency_b.user_id, agency_id=agency_b.agency_id, role=MontyRole.DIRECTOR)
            crm = PostgresCrmRepository(sf)
            contact_a = await crm.create_contact(ctx_a, full_name="Contact A expiré", role=ContactRole.BUYER)
            contact_b = await crm.create_contact(ctx_b, full_name="Contact B expiré", role=ContactRole.BUYER)

            with psycopg.connect(_sync_url().replace("postgresql+psycopg://", "postgresql://", 1)) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE crm_contacts SET rgpd_retention_until = CURRENT_DATE - 1 "
                        "WHERE id IN (%s, %s)",
                        (contact_a.id, contact_b.id),
                    )
                conn.commit()

            self.assertEqual(await crm.execute_rgpd_purge(ctx_a), 1)
            # Rejeu du job ARQ après redémarrage : aucune ré-anonymisation, état persisté.
            self.assertEqual(await crm.execute_rgpd_purge(ctx_a), 0)
            async with tenant_db_session(sf, ctx_a) as session:
                row_a = (
                    await session.execute(
                        text("SELECT full_name, is_anonymized FROM crm_contacts WHERE id = CAST(:id AS uuid)"),
                        {"id": contact_a.id},
                    )
                ).one()
            async with tenant_db_session(sf, ctx_b) as session:
                row_b = (
                    await session.execute(
                        text("SELECT full_name, is_anonymized FROM crm_contacts WHERE id = CAST(:id AS uuid)"),
                        {"id": contact_b.id},
                    )
                ).one()
            self.assertEqual(row_a[0], "[Contact anonymisé RGPD]")
            self.assertTrue(row_a[1])
            self.assertEqual(row_b[0], "Contact B expiré")
            self.assertFalse(row_b[1])
        finally:
            await engine.dispose()


@unittest.skipUnless(_TEST_DB_URL, "TEST_DATABASE_URL non défini : test PostgreSQL réel ignoré.")
class MontyAiMemoryScopeApplicationTests(unittest.IsolatedAsyncioTestCase):
    """[A-28 / P2-1] Le choix de scope mémoire ne provoque jamais un 500 d'isolation RLS.

    Le repository accordait le scope AGENCY sur `PROPERTY_READ` : un ASSISTANT (rôle sans
    `AI_ASSISTANT_PRO`) tentait un INSERT AGENCY refusé par la policy 0042, et une édition
    de mémoire AGENCY sans scope explicite réécrivait le scope en USER (refus WITH CHECK).
    Les deux parcours doivent désormais aboutir ou renvoyer 403, jamais 500 — et jamais en
    élargissant la lecture.
    """

    @classmethod
    def setUpClass(cls) -> None:
        _upgrade_and_provision_rls_secret()

    async def _agency_with_members(self, auth: PostgresAuthRepository, label: str, *roles: str):
        suffix = uuid.uuid4().hex[:10]
        director = await auth.register_agency_director(
            agency_name=f"Agence {label} {suffix}",
            email=f"{label.lower()}.{suffix}@monty-test.fr",
            password="MontySecurePassword2026!",
            display_name=f"Directeur {label}",
            city="Lyon",
            settings=load_settings(),
        )
        members: dict[str, str] = {}
        for role in roles:
            user_id = str(uuid.uuid4())
            self._insert_active_member(
                director.agency_id, user_id, role, f"{role.lower()}.{suffix}@monty-test.fr"
            )
            members[role] = user_id
        return director, members

    def _insert_active_member(self, agency_id: str, user_id: str, role: str, email: str) -> None:
        dsn = _sync_url().replace("postgresql+psycopg://", "postgresql://", 1)
        with psycopg.connect(dsn) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (id, email, password_hash, display_name) VALUES (%s, %s, 'hash', %s)",
                    (user_id, email, role),
                )
                cur.execute(
                    "INSERT INTO agency_memberships (agency_id, user_id, role, status) "
                    "VALUES (%s, %s, %s, 'ACTIVE')",
                    (agency_id, user_id, role),
                )
            conn.commit()

    async def test_assistant_writing_an_agency_memory_gets_a_user_scoped_memory(self) -> None:
        """Le frontend envoie `memScope='AGENCY'` par défaut : l'assistant retombe en USER."""
        from app.api.v1.monty_ai_router import UpsertMemoryRequest, upsert_monty_ai_memory

        engine = create_async_engine(normalize_async_pg_url(_TEST_DB_URL), pool_pre_ping=True)
        sf = async_sessionmaker(engine, expire_on_commit=False)
        try:
            agency, members = await self._agency_with_members(
                PostgresAuthRepository(sf), "MemAssistant", "ASSISTANT"
            )
            ctx = TenantContext(
                user_id=members["ASSISTANT"], agency_id=agency.agency_id, role=MontyRole.ASSISTANT
            )
            created = await upsert_monty_ai_memory(
                UpsertMemoryRequest(scope="AGENCY", title="Note agence", content="Contenu assistant"),
                ctx,
                sf,
            )
            self.assertEqual(created["scope"], "USER")
            self.assertEqual(created["user_id"], members["ASSISTANT"])
            async with tenant_db_session(sf, ctx) as session:
                persisted = (
                    await session.execute(
                        text("SELECT scope FROM monty_ai_memories WHERE id = CAST(:id AS uuid)"),
                        {"id": created["id"]},
                    )
                ).scalar_one()
            self.assertEqual(persisted, "USER")
        finally:
            await engine.dispose()

    async def test_agent_editing_an_agency_memory_keeps_the_persisted_scope(self) -> None:
        """Sans scope explicite (défaut USER), la mémoire AGENCY d'un collègue reste AGENCY."""
        from app.api.v1.monty_ai_router import UpsertMemoryRequest, upsert_monty_ai_memory
        from app.db.postgres_v3_orchestrator_repository import PostgresV3OrchestratorRepository

        engine = create_async_engine(normalize_async_pg_url(_TEST_DB_URL), pool_pre_ping=True)
        sf = async_sessionmaker(engine, expire_on_commit=False)
        try:
            agency, members = await self._agency_with_members(
                PostgresAuthRepository(sf), "MemAgency", "AGENT"
            )
            ctx_director = TenantContext(
                user_id=agency.user_id, agency_id=agency.agency_id, role=MontyRole.DIRECTOR
            )
            ctx_agent = TenantContext(
                user_id=members["AGENT"], agency_id=agency.agency_id, role=MontyRole.AGENT
            )
            repo = PostgresV3OrchestratorRepository(sf)
            shared = await repo.upsert_memory(
                ctx_director, scope="AGENCY", title="Connaissance agence", content="version 1"
            )
            self.assertEqual(shared.scope, "AGENCY")

            updated = await upsert_monty_ai_memory(
                UpsertMemoryRequest(memory_id=shared.id, title="Connaissance agence", content="version 2"),
                ctx_agent,
                sf,
            )
            self.assertEqual(updated["scope"], "AGENCY")
            self.assertEqual(updated["content"], "version 2")
            self.assertEqual(updated["user_id"], agency.user_id)
        finally:
            await engine.dispose()

    async def test_demoted_agent_token_gets_403_instead_of_500(self) -> None:
        """Jeton AGENT, adhésion persistée ASSISTANT : refus RLS traduit en 403 explicite."""
        from fastapi import HTTPException

        from app.api.v1.monty_ai_router import (
            _is_rls_privilege_error,
            UpsertMemoryRequest,
            upsert_monty_ai_memory,
        )

        engine = create_async_engine(normalize_async_pg_url(_TEST_DB_URL), pool_pre_ping=True)
        sf = async_sessionmaker(engine, expire_on_commit=False)
        try:
            agency, members = await self._agency_with_members(
                PostgresAuthRepository(sf), "MemDemoted", "ASSISTANT"
            )
            ctx = TenantContext(
                user_id=members["ASSISTANT"], agency_id=agency.agency_id, role=MontyRole.AGENT
            )
            with self.assertRaises(HTTPException) as caught:
                await upsert_monty_ai_memory(
                    UpsertMemoryRequest(scope="AGENCY", title="Note agence", content="Contenu rétrogradé"),
                    ctx,
                    sf,
                )
            self.assertEqual(caught.exception.status_code, 403)
            self.assertIn("RLS", caught.exception.detail)
            self.assertTrue(
                _is_rls_privilege_error(caught.exception.__cause__),
                "l'exception d'origine doit être reconnue comme un refus de privilège (SQLSTATE 42501)",
            )
            async with tenant_db_session(sf, ctx) as session:
                rows = (
                    await session.execute(
                        text("SELECT count(*) FROM monty_ai_memories WHERE agency_id = CAST(:a AS uuid)"),
                        {"a": agency.agency_id},
                    )
                ).scalar_one()
            self.assertEqual(rows, 0, "aucune mémoire ne doit être écrite par un jeton rétrogradé")
        finally:
            await engine.dispose()


@unittest.skipUnless(_TEST_DB_URL, "TEST_DATABASE_URL non défini : test PostgreSQL réel ignoré.")
class PostgresBuyerMatchNotificationTests(unittest.IsolatedAsyncioTestCase):
    """P0-1 : en mode PostgreSQL, la création d'un acquéreur émet BUYER_MATCH_FOUND."""

    @classmethod
    def setUpClass(cls) -> None:
        _upgrade_and_provision_rls_secret()

    async def _register(self, auth: PostgresAuthRepository, label: str):
        suffix = uuid.uuid4().hex[:10]
        return await auth.register_agency_director(
            agency_name=f"Agence {label} {suffix}",
            email=f"{label.lower()}.{suffix}@monty-test.fr",
            password="MontySecurePassword2026!",
            display_name=f"Directeur {label}",
            city="Lyon",
            settings=load_settings(),
        )

    async def test_buyer_creation_emits_match_notification_in_postgres(self) -> None:
        from app.db.postgres_interconnections_repository import PostgresInterconnectionsRepository
        from app.db.postgres_portfolio_leads_repository import PostgresPortfolioLeadsRepository

        url = normalize_async_pg_url(_TEST_DB_URL)
        engine = create_async_engine(url, pool_pre_ping=True)
        sf = async_sessionmaker(engine, expire_on_commit=False)
        try:
            auth = PostgresAuthRepository(sf)
            agency_a = await self._register(auth, "MatchAlpha")
            agency_b = await self._register(auth, "MatchBeta")
            ctx_a = TenantContext(user_id=agency_a.user_id, agency_id=agency_a.agency_id, role=MontyRole.DIRECTOR)
            ctx_b = TenantContext(user_id=agency_b.user_id, agency_id=agency_b.agency_id, role=MontyRole.DIRECTOR)

            portfolio = PostgresPortfolioLeadsRepository(sf)
            await portfolio.create_property(
                ctx_a,
                title="T3 Port Marianne compatible",
                sector="Port Marianne",
                property_type="Appartement",
                price=320000,
                surface=72,
                bedrooms=3,
                rooms=4,
                dpe="C",
            )

            crm = PostgresCrmRepository(sf)
            buyer = await crm.create_contact(
                ctx_a,
                full_name="Acquéreur Compatible",
                city="Montpellier",
                role=ContactRole.BUYER,
                budget_euro=350000,
                search_criteria={
                    "sectors": ["Port Marianne"],
                    "property_types": ["APPARTEMENT"],
                    "min_rooms": 3,
                    "min_bedrooms": 2,
                    "max_budget_euro": 350000,
                },
            )
            incompatible = await crm.create_contact(
                ctx_a,
                full_name="Acquéreur Hors Budget",
                city="Montpellier",
                role=ContactRole.BUYER,
                budget_euro=90000,
                search_criteria={
                    "sectors": ["Port Marianne"],
                    "property_types": ["APPARTEMENT"],
                    "max_budget_euro": 90000,
                },
            )

            notifications = await PostgresInterconnectionsRepository(sf).list_notifications(ctx_a)
            matches = [n for n in notifications if n.event_type == "BUYER_MATCH_FOUND"]
            self.assertEqual(len(matches), 1, [n.event_type for n in notifications])
            self.assertEqual(matches[0].target_id, buyer.id)
            self.assertEqual(matches[0].link_section, "matching")
            self.assertIn("T3 Port Marianne compatible", matches[0].detail)
            self.assertEqual(matches[0].title, "Acquéreur compatible : Acquéreur Compatible")
            self.assertNotIn(incompatible.id, [n.target_id for n in notifications])

            # Isolation : l'agence B ne reçoit rien de l'agence A.
            self.assertEqual(await PostgresInterconnectionsRepository(sf).list_notifications(ctx_b), [])
        finally:
            await engine.dispose()


if __name__ == "__main__":
    unittest.main()
