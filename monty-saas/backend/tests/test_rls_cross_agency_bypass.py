"""P0 — Isolation multi-agences et tentatives de contournement RLS."""
from __future__ import annotations

import os
import uuid
from dataclasses import replace

from app.core.config import load_settings
from app.core.security import create_access_token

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
    """Un rôle SQL non privilégié ne peut pas forger agence, rôle ou validation."""
    database_url = _require_db()
    engine = create_async_engine(normalize_async_pg_url(database_url))
    suffix = uuid.uuid4().hex
    role_name = f"monagent_bypass_{suffix}"
    agency_a, agency_b = uuid.uuid4(), uuid.uuid4()
    user_a, user_b = uuid.uuid4(), uuid.uuid4()
    contact_a, contact_b = uuid.uuid4(), uuid.uuid4()
    brand_ad_id = uuid.uuid4()
    secret = load_settings().effective_rls_context_secret
    token = create_access_token(
        subject_user_id=str(user_a),
        agency_id=str(agency_a),
        role="AGENT",
        secret=secret,
        ttl_seconds=300,
    )

    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT monty_set_rls_context_secret(:secret)"), {"secret": secret})
            await conn.execute(
                text(f'CREATE ROLE "{role_name}" NOLOGIN NOSUPERUSER NOBYPASSRLS')
            )
            await conn.execute(
                text(f'GRANT SELECT, INSERT, UPDATE, DELETE ON crm_contacts TO "{role_name}"')
            )
            await conn.execute(
                text(f'GRANT SELECT, UPDATE ON brand_ad_campaigns TO "{role_name}"')
            )
            await conn.execute(text(f'GRANT SELECT ON agency_memberships TO "{role_name}"'))
            await conn.execute(text(
                f'GRANT EXECUTE ON FUNCTION monty_current_agency_id(), monty_current_user_id(), '
                f'monty_current_role(), monty_is_super_admin(), monty_has_scope(text), '
                f'monty_is_current_rnic_pass(text) TO "{role_name}"'
            ))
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
                    INSERT INTO agency_memberships (agency_id, user_id, role, status)
                    VALUES (:a, :ua, 'AGENT', 'ACTIVE'), (:b, :ub, 'AGENT', 'ACTIVE')
                    """
                ),
                {"a": agency_a, "b": agency_b, "ua": user_a, "ub": user_b},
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
            await conn.execute(
                text(
                    """
                    INSERT INTO brand_ad_campaigns
                      (id, advertiser_name, brand_name, contact_email, target_url, headline, description, status)
                    VALUES
                      (:id, 'Test advertiser', 'Test brand', 'ads@example.test',
                       'https://example.test', 'Approved headline', 'Approved campaign', 'APPROVED')
                    """
                ),
                {"id": brand_ad_id},
            )

        async with engine.begin() as conn:
            await conn.execute(text(f'SET LOCAL ROLE "{role_name}"'))
            await conn.execute(
                text("SELECT set_config('app.rls_context_token', :token, true)"),
                {"token": token},
            )
            # All legacy GUCs are attacker-controlled and must be ignored.
            await conn.execute(
                text("SELECT set_config('app.current_agency_id', :agency, true)"),
                {"agency": str(agency_b)},
            )
            await conn.execute(
                text("SELECT set_config('app.current_user_id', :user, true)"),
                {"user": str(user_b)},
            )
            await conn.execute(text("SELECT set_config('app.current_role', 'SUPER_ADMIN', true)"))
            await conn.execute(text("SELECT set_config('app.auth_validation', 'on', true)"))

            identity = (
                await conn.execute(
                    text("SELECT monty_current_agency_id(), monty_current_user_id(), monty_current_role(), monty_is_super_admin()")
                )
            ).one()
            assert identity == (agency_a, user_a, "AGENT", False)

            # The old 0014 trigger/policy trusted app.current_role. A forged
            # SUPER_ADMIN GUC must not permit editing an approved campaign.
            with pytest.raises(DBAPIError):
                async with conn.begin_nested():
                    await conn.execute(
                        text("UPDATE brand_ad_campaigns SET headline = 'Forged admin edit' WHERE id = :id"),
                        {"id": brand_ad_id},
                    )

            visible = (
                await conn.execute(text("SELECT id FROM crm_contacts ORDER BY id"))
            ).scalars().all()
            assert visible == [contact_a], "Forged agency GUC must not expose agency B"

            hidden_memberships = (
                await conn.execute(
                    text("SELECT agency_id FROM agency_memberships WHERE agency_id = :agency"),
                    {"agency": agency_b},
                )
            ).scalars().all()
            assert hidden_memberships == [], "app.auth_validation='on' must not bypass membership RLS"

            hidden = await conn.execute(
                text("UPDATE crm_contacts SET full_name = 'hacked' WHERE id = :id"),
                {"id": contact_b},
            )
            assert hidden.rowcount == 0

            # With no valid signed token, legacy GUC values still grant nothing.
            await conn.execute(text("SELECT set_config('app.rls_context_token', 'forged.token.value', true)"))
            forged_only = (
                await conn.execute(text("SELECT id FROM crm_contacts ORDER BY id"))
            ).scalars().all()
            assert forged_only == []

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
                await conn.execute(text("DELETE FROM brand_ad_campaigns WHERE id = :id"), {"id": brand_ad_id})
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
            privileges = (
                await conn.execute(
                    text("""
                        SELECT
                          has_function_privilege(:role, 'monty_set_rls_context_secret(text)', 'EXECUTE'),
                          has_function_privilege(:role, 'monty_verified_rls_payload()', 'EXECUTE'),
                          has_table_privilege(:role, 'monty_private.rls_context_secrets', 'SELECT')
                    """),
                    {"role": role_name},
                )
            ).one()
            assert privileges == (False, False, False), "Runtime roles must not read or rotate the signing secret"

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


@pytest.mark.asyncio
async def test_firebase_exchange_rejects_raw_email_verified_flag_without_signed_scope() -> None:
    """A SQL caller cannot impersonate Firebase verification with a boolean argument."""
    database_url = _require_db()
    engine = create_async_engine(normalize_async_pg_url(database_url))
    try:
        async with engine.connect() as conn:
            async with conn.begin():
                with pytest.raises(DBAPIError):
                    async with conn.begin_nested():
                        await conn.execute(
                            text(
                                """
                                SELECT *
                                FROM monty_auth_firebase_exchange(
                                    CAST(:firebase_uid AS varchar(128)),
                                    CAST(:email AS citext),
                                    true,
                                    CAST(NULL AS uuid)
                                )
                                """
                            ),
                            {
                                "firebase_uid": f"unverified-{uuid.uuid4().hex}",
                                "email": "victim@example.test",
                            },
                        )
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_auth_session_lookup_rejects_unbound_identity_arguments() -> None:
    """SECURITY DEFINER session lookup cannot be used to enumerate arbitrary users."""
    database_url = _require_db()
    engine = create_async_engine(normalize_async_pg_url(database_url))
    try:
        async with engine.connect() as conn:
            async with conn.begin():
                with pytest.raises(DBAPIError):
                    async with conn.begin_nested():
                        await conn.execute(
                            text(
                                """
                                SELECT *
                                FROM monty_auth_validate_session(
                                    CAST(:user_id AS uuid),
                                    CAST(:agency_id AS uuid),
                                    CAST('AGENT' AS varchar(30))
                                )
                                """
                            ),
                            {
                                "user_id": str(uuid.uuid4()),
                                "agency_id": str(uuid.uuid4()),
                            },
                        )
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_firebase_email_link_requires_signed_verified_email_scope() -> None:
    """The legacy SQL boolean cannot link an account without the signed verified-email scope."""
    database_url = _require_db()
    engine = create_async_engine(normalize_async_pg_url(database_url))
    secret = load_settings().effective_rls_context_secret
    user_id = uuid.uuid4()
    firebase_uid = f"firebase-{uuid.uuid4().hex}"
    email = f"firebase-link-{uuid.uuid4().hex}@example.test"
    zero_uuid = "00000000-0000-0000-0000-000000000000"
    try:
        async with engine.begin() as conn:
            await conn.execute(
                text("SELECT public.monty_set_rls_context_secret(:secret)"),
                {"secret": secret},
            )
            await conn.execute(
                text(
                    """
                    INSERT INTO users (id, email, password_hash, display_name)
                    VALUES (:id, :email, 'test-hash', 'Firebase Link Test')
                    """
                ),
                {"id": user_id, "email": email},
            )
            token = create_access_token(
                subject_user_id=zero_uuid,
                agency_id=zero_uuid,
                role="SYSTEM",
                secret=secret,
                ttl_seconds=300,
                scopes=("firebase_auth",),
            )
            await conn.execute(
                text("SELECT set_config('app.rls_context_token', :token, true)"),
                {"token": token},
            )
            result = (
                await conn.execute(
                    text(
                        """
                        SELECT *
                        FROM monty_auth_firebase_exchange(
                            CAST(:firebase_uid AS varchar(128)),
                            CAST(:email AS citext),
                            true,
                            CAST(NULL AS uuid)
                        )
                        """
                    ),
                    {"firebase_uid": firebase_uid, "email": email},
                )
            ).mappings().first()
            assert result is None

            stored_uid = await conn.execute(
                text("SELECT firebase_uid FROM users WHERE id = :id"),
                {"id": user_id},
            )
            assert stored_uid.scalar_one() is None
    finally:
        await engine.dispose()


def test_rls_context_secret_must_be_separate_from_jwt_secret() -> None:
    settings = replace(
        load_settings(),
        environment="production",
        jwt_secret="a" * 64,
        rls_context_secret="a" * 64,
    )
    with pytest.raises(RuntimeError, match="distinct de JWT_SECRET"):
        _ = settings.effective_rls_context_secret


def test_rls_context_secret_accepts_a_distinct_production_secret() -> None:
    settings = replace(
        load_settings(),
        environment="production",
        jwt_secret="a" * 64,
        rls_context_secret="b" * 64,
    )
    assert settings.effective_rls_context_secret == "b" * 64


def test_rls_context_secret_is_required_in_production() -> None:
    settings = replace(
        load_settings(),
        environment="production",
        jwt_secret="a" * 64,
        rls_context_secret="",
    )
    with pytest.raises(RuntimeError, match="RLS_CONTEXT_SECRET"):
        _ = settings.effective_rls_context_secret
