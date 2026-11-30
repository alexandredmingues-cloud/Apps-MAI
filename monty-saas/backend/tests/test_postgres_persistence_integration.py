from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import unittest
import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import load_settings  # noqa: E402
from app.core.rbac import MontyRole, TenantContext  # noqa: E402
from app.db.postgres_repositories import PostgresAuthRepository, PostgresCrmRepository  # noqa: E402
from app.db.session import normalize_async_pg_url, tenant_db_session  # noqa: E402

_TEST_DB_URL = os.environ.get("TEST_DATABASE_URL", "").strip()


def _sync_url() -> str:
    raw = os.environ.get("TEST_DATABASE_URL_SYNC", "").strip() or _TEST_DB_URL
    return (
        raw.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1)
        .replace("postgres://", "postgresql+psycopg://", 1)
    )


@unittest.skipUnless(_TEST_DB_URL, "TEST_DATABASE_URL non défini : test PostgreSQL réel ignoré.")
class PostgresPersistenceAndRlsIntegrationTests(unittest.IsolatedAsyncioTestCase):
    """Preuve de persistance réelle + isolation RLS multi-agence sur PostgreSQL.

    Exécuté en CI et en local contre une vraie base (jamais contre des faux stores).
    """

    @classmethod
    def setUpClass(cls) -> None:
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
        )
        self.assertEqual(len(await crm.list_contacts(ctx_a)), 1)
        self.assertEqual(len(await crm.list_contacts(ctx_b)), 0)

        # Simule un redémarrage complet du processus : ferme le pool puis rouvre un nouvel engine.
        await engine1.dispose()
        engine2 = create_async_engine(url, pool_pre_ping=True)
        sf2 = async_sessionmaker(engine2, expire_on_commit=False)
        try:
            crm2 = PostgresCrmRepository(sf2)
            persisted = await crm2.list_contacts(ctx_a)
            self.assertEqual(len(persisted), 1)
            self.assertEqual(persisted[0].id, contact.id)
            self.assertEqual(persisted[0].full_name, "Acquéreur Persistant")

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


if __name__ == "__main__":
    unittest.main()
