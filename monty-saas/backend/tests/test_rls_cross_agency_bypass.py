"""P0 — Isolation multi-agences et tentatives de contournement RLS."""
from __future__ import annotations

import os
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import create_async_engine

from app.db.session import normalize_async_pg_url


def _require_db() -> str:
    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not database_url:
        pytest.skip("DATABASE_URL absent: PostgreSQL RLS integration test only")
    return database_url


@pytest.mark.asyncio
async def test_guc_spoofing_cannot_read_other_agency_without_force_bypass() -> None:
    """Un rôle non privilégié qui forge app.current_agency_id ne doit pas lire l'autre agence."""
    database_url = _require_db()
    engine = create_async_engine(normalize_async_pg_url(database_url))
    suffix = uuid.uuid4().hex
    role_name = f"monagent_bypass_{suffix}"
    agency_a, agency_b = uuid.uuid4(), uuid.uuid4()
    user_a, user_b = uuid.uuid4(), uuid.uuid4()
    contact_a, contact_b = uuid.uuid4(), uuid.uuid4()

    try:
        async with engine.begin() as conn:
            await conn.execute(
                text(f'CREATE ROLE "{role_name}" NOLOGIN NOSUPERUSER NOBYPASSRLS')
            )
            await conn.execute(
                text(
                    f'GRANT SELECT, INSERT, UPDATE, DELETE ON crm_contacts TO "{role_name}"'
                )
            )
            await conn.execute(
                text(
                    "INSERT INTO agencies (id, name, slug) VALUES (:a, 'Bypass A', :sa), (:b, 'Bypass B', :sb)"
                ),
                {
                    "a": agency_a,
                    "b": agency_b,
                    "sa": f"bypass-a-{suffix}",
                    "sb": f"bypass-b-{suffix}",
                },
            )
            await conn.execute(
                text(
                    """
                    INSERT INTO users (id, email, password_hash, display_name)
                    VALUES (:ua, :ea, 'test', 'A'), (:ub, :eb, 'test', 'B')
                    """
                ),
                {
                    "ua": user_a,
                    "ub": user_b,
                    "ea": f"bypass-a-{suffix}@example.test",
                    "eb": f"bypass-b-{suffix}@example.test",
                },
            )
            await conn.execute(
                text(
                    """
                    INSERT INTO crm_contacts
                      (id, agency_id, created_by_user_id, assigned_to_user_id, full_name, contact_type)
                    VALUES
                      (:ca, :a, :ua, :ua, 'Contact A', 'Autre'),
                      (:cb, :b, :ub, :ub, 'Contact B', 'Autre')
                    """
                ),
                {
                    "ca": contact_a,
                    "cb": contact_b,
                    "a": agency_a,
                    "b": agency_b,
                    "ua": user_a,
                    "ub": user_b,
                },
            )

        async with engine.begin() as conn:
            await conn.execute(text(f'SET LOCAL ROLE "{role_name}"'))
            await conn.execute(
                text("SELECT set_config('app.current_agency_id', :agency, true)"),
                {"agency": str(agency_b)},
            )
            await conn.execute(
                text("SELECT set_config('app.current_user_id', :user, true)"),
                {"user": str(user_a)},
            )
            await conn.execute(text("SELECT set_config('app.current_role', 'AGENT', true)"))

            visible = (
                await conn.execute(text("SELECT id FROM crm_contacts ORDER BY id"))
            ).scalars().all()
            assert visible == [contact_b]

            await conn.execute(
                text("SELECT set_config('app.current_agency_id', :agency, true)"),
                {"agency": str(agency_a)},
            )
            hidden = await conn.execute(
                text("UPDATE crm_contacts SET full_name = 'hacked' WHERE id = :id"),
                {"id": contact_b},
            )
            assert hidden.rowcount == 0

            await conn.execute(text("SELECT set_config('app.current_role', 'SUPER_ADMIN', true)"))
            role_flags = (
                await conn.execute(
                    text(
                        "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
                    )
                )
            ).one()
            assert role_flags == (False, False)
    finally:
        try:
            async with engine.begin() as conn:
                await conn.execute(
                    text(
                        f"""
                        DO $cleanup$
                        BEGIN
                          IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role_name}') THEN
                            EXECUTE 'DROP OWNED BY "{role_name}"';
                            EXECUTE 'DROP ROLE "{role_name}"';
                          END IF;
                        END
                        $cleanup$;
                        """
                    )
                )
        finally:
            await engine.dispose()


@pytest.mark.asyncio
async def test_migrations_0015_to_0018_integrity_markers() -> None:
    """Vérifie les artefacts 0015–0018 sans dépendre d'une migration 0020 déjà appliquée."""
    database_url = _require_db()
    engine = create_async_engine(normalize_async_pg_url(database_url))
    try:
        async with engine.connect() as conn:
            auth_fn = (
                await conn.execute(
                    text(
                        """
                        SELECT count(*) FROM pg_proc p
                        JOIN pg_namespace n ON n.oid = p.pronamespace
                        WHERE n.nspname = 'public'
                          AND p.proname IN (
                            'monty_auth_validate_session',
                            'monty_auth_firebase_exchange'
                          )
                        """
                    )
                )
            ).scalar_one()
            assert auth_fn >= 2

            force_rows = (
                await conn.execute(
                    text(
                        """
                        SELECT c.relname
                        FROM pg_class c
                        JOIN pg_namespace n ON n.oid = c.relnamespace
                        WHERE n.nspname = 'public'
                          AND c.relname = ANY(:tables)
                          AND c.relrowsecurity
                          AND c.relforcerowsecurity
                        ORDER BY 1
                        """
                    ),
                    {
                        "tables": [
                            "agency_module_flags",
                            "lead_keyword_rules",
                            "monty_price_index_configs",
                        ]
                    },
                )
            ).scalars().all()
            assert set(force_rows) >= {
                "agency_module_flags",
                "lead_keyword_rules",
                "monty_price_index_configs",
            }

            payment = (
                await conn.execute(
                    text(
                        """
                        SELECT c.relname
                        FROM pg_class c
                        JOIN pg_namespace n ON n.oid = c.relnamespace
                        WHERE n.nspname = 'public'
                          AND c.relname IN ('seller_pack_orders', 'rnic_access_passes')
                          AND c.relrowsecurity AND c.relforcerowsecurity
                        ORDER BY 1
                        """
                    )
                )
            ).scalars().all()
            assert payment == ["rnic_access_passes", "seller_pack_orders"]

            idx = (
                await conn.execute(
                    text(
                        """
                        SELECT indexname FROM pg_indexes
                        WHERE schemaname = 'public'
                          AND indexname = 'uq_mobile_app_releases_package_version'
                        """
                    )
                )
            ).scalar_one_or_none()
            assert idx == "uq_mobile_app_releases_package_version"

            paths = (
                await conn.execute(
                    text(
                        """
                        SELECT p.proname, array_to_string(p.proconfig, ',') AS config
                        FROM pg_proc p
                        JOIN pg_namespace n ON n.oid = p.pronamespace
                        WHERE n.nspname = 'public'
                          AND p.proname IN (
                            'monty_auth_validate_session',
                            'monty_auth_firebase_exchange'
                          )
                        """
                    )
                )
            ).mappings().all()
            assert paths
            for row in paths:
                assert row["config"] and "search_path" in row["config"]
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_security_definer_not_executable_by_ephemeral_role() -> None:
    """Un rôle sans GRANT ne doit pas exécuter les helpers SECURITY DEFINER."""
    database_url = _require_db()
    engine = create_async_engine(normalize_async_pg_url(database_url))
    suffix = uuid.uuid4().hex
    role_name = f"monagent_nodef_{suffix}"

    try:
        async with engine.begin() as conn:
            await conn.execute(
                text(f'CREATE ROLE "{role_name}" NOLOGIN NOSUPERUSER NOBYPASSRLS')
            )

        async with engine.begin() as conn:
            await conn.execute(text(f'SET LOCAL ROLE "{role_name}"'))
            with pytest.raises(DBAPIError):
                async with conn.begin_nested():
                    await conn.execute(
                        text(
                            """
                            SELECT * FROM monty_auth_validate_session(
                              '00000000-0000-0000-0000-000000000001'::uuid,
                              '00000000-0000-0000-0000-000000000002'::uuid,
                              'AGENT'
                            )
                            """
                        )
                    )
    finally:
        try:
            async with engine.begin() as conn:
                await conn.execute(
                    text(
                        f"""
                        DO $cleanup$
                        BEGIN
                          IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role_name}') THEN
                            EXECUTE 'DROP OWNED BY "{role_name}"';
                            EXECUTE 'DROP ROLE "{role_name}"';
                          END IF;
                        END
                        $cleanup$;
                        """
                    )
                )
        finally:
            await engine.dispose()
