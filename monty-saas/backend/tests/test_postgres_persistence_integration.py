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
from app.db.session import normalize_async_pg_url, tenant_db_session  # noqa: E402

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
