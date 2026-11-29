from __future__ import annotations

import uuid
import hashlib

from app.core.config import load_settings
from app.core.security import create_access_token

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import create_async_engine

from app.db.session import normalize_async_pg_url


@pytest.mark.asyncio
async def test_rls_blocks_cross_agency_reads_and_writes_as_non_superuser(monkeypatch) -> None:
    """RLS trusts only a valid signed context; forged legacy GUCs grant no access."""
    import os

    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not database_url:
        pytest.skip("DATABASE_URL absent: PostgreSQL RLS integration test only")

    engine = create_async_engine(normalize_async_pg_url(database_url))
    suffix = uuid.uuid4().hex
    role_name = f"monagent_rls_{suffix}"
    agency_a, agency_b = uuid.uuid4(), uuid.uuid4()
    user_a, user_b = uuid.uuid4(), uuid.uuid4()
    contact_a, contact_b = uuid.uuid4(), uuid.uuid4()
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
            await conn.execute(text(f'CREATE ROLE "{role_name}" NOLOGIN NOSUPERUSER NOBYPASSRLS'))
            await conn.execute(text(f'GRANT SELECT, INSERT, UPDATE, DELETE ON crm_contacts TO "{role_name}"'))
            await conn.execute(text(
                f'GRANT EXECUTE ON FUNCTION monty_current_agency_id(), monty_current_user_id(), '
                f'monty_current_role(), monty_is_super_admin(), monty_has_scope(text), '
                f'monty_is_current_rnic_pass(text) TO "{role_name}"'
            ))
            await conn.execute(
                text("INSERT INTO agencies (id, name, slug) VALUES (:a, 'RLS A', :sa), (:b, 'RLS B', :sb)"),
                {"a": agency_a, "b": agency_b, "sa": f"rls-a-{suffix}", "sb": f"rls-b-{suffix}"},
            )
            await conn.execute(
                text("""
                    INSERT INTO users (id, email, password_hash, display_name)
                    VALUES (:ua, :ea, 'test', 'RLS A'), (:ub, :eb, 'test', 'RLS B')
                """),
                {"ua": user_a, "ub": user_b, "ea": f"rls-a-{suffix}@example.test", "eb": f"rls-b-{suffix}@example.test"},
            )
            await conn.execute(
                text("""
                    INSERT INTO crm_contacts
                      (id, agency_id, created_by_user_id, assigned_to_user_id, full_name, contact_type)
                    VALUES
                      (:ca, :a, :ua, :ua, 'Contact agence A', 'Autre'),
                      (:cb, :b, :ub, :ub, 'Contact agence B', 'Autre')
                """),
                {"ca": contact_a, "cb": contact_b, "a": agency_a, "b": agency_b, "ua": user_a, "ub": user_b},
            )

        async with engine.begin() as conn:
            await conn.execute(text(f'SET LOCAL ROLE "{role_name}"'))
            role_state = (
                await conn.execute(
                    text("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
                )
            ).one()
            assert role_state == (False, False), "The RLS test must not run with a privileged role"

            await conn.execute(
                text("SELECT set_config('app.rls_context_token', :token, true)"),
                {"token": token},
            )
            await conn.execute(
                text("SELECT set_config('app.current_agency_id', :agency, true)"),
                {"agency": str(agency_b)},
            )
            await conn.execute(text("SELECT set_config('app.current_user_id', :user, true)"), {"user": str(user_b)})
            await conn.execute(text("SELECT set_config('app.current_role', 'SUPER_ADMIN', true)"))

            identity = (
                await conn.execute(
                    text("SELECT monty_current_agency_id(), monty_current_user_id(), monty_current_role(), monty_is_super_admin()")
                )
            ).one()
            assert identity == (agency_a, user_a, "AGENT", False)

            visible = (
                await conn.execute(text("SELECT id FROM crm_contacts ORDER BY id"))
            ).scalars().all()
            assert visible == [contact_a], "Agency A must not read agency B CRM rows"

            hidden_update = await conn.execute(
                text("UPDATE crm_contacts SET full_name = 'Intrusion' WHERE id = :id"),
                {"id": contact_b},
            )
            assert hidden_update.rowcount == 0, "Agency A must not update agency B CRM rows"

            hidden_delete = await conn.execute(
                text("DELETE FROM crm_contacts WHERE id = :id"),
                {"id": contact_b},
            )
            assert hidden_delete.rowcount == 0, "Agency A must not delete agency B CRM rows"

            with pytest.raises(DBAPIError):
                async with conn.begin_nested():
                    await conn.execute(
                        text("""
                            INSERT INTO crm_contacts
                              (agency_id, created_by_user_id, assigned_to_user_id, full_name, contact_type)
                            VALUES (:agency, :user, :user, 'Forbidden cross-tenant insert', 'Autre')
                        """),
                        {"agency": str(agency_b), "user": str(user_a)},
                    )

            own_update = await conn.execute(
                text("UPDATE crm_contacts SET full_name = 'A modifié' WHERE id = :id"),
                {"id": contact_a},
            )
            assert own_update.rowcount == 1, "Agency A should retain access to its own CRM row"
    finally:
        try:
            async with engine.begin() as conn:
                await conn.execute(text(f"""
                    DO $cleanup$
                    BEGIN
                      IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role_name}') THEN
                        EXECUTE 'DROP OWNED BY "{role_name}"';
                        EXECUTE 'DROP ROLE "{role_name}"';
                      END IF;
                    END
                    $cleanup$;
                """))
        finally:
            await engine.dispose()


@pytest.mark.asyncio
async def test_agency_scoped_tables_force_rls_for_table_owners() -> None:
    import os

    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not database_url:
        pytest.skip("DATABASE_URL absent: PostgreSQL RLS integration test only")

    expected = [
        "news_sources",
        "news_articles",
        "monty_ai_memories",
        "monty_ai_conversations",
        "monty_ai_pending_actions",
        "monty_ai_audit_events",
        "agency_module_flags",
        "lead_keyword_rules",
        "monty_price_index_configs",
        "monty_price_index_history",
        "seller_pack_orders",
        "rnic_access_passes",
    ]
    engine = create_async_engine(normalize_async_pg_url(database_url))
    try:
        async with engine.connect() as conn:
            rows = (
                await conn.execute(
                    text("""
                        SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity
                        FROM pg_class c
                        JOIN pg_namespace n ON n.oid = c.relnamespace
                        WHERE n.nspname = 'public' AND c.relname = ANY(:tables)
                    """),
                    {"tables": expected},
                )
            ).all()
        state = {row.relname: (row.relrowsecurity, row.relforcerowsecurity) for row in rows}
        assert set(state) == set(expected), "Every expected agency-scoped table must exist"
        assert all(enabled and forced for enabled, forced in state.values()), (
            "Agency-scoped tables must have RLS enabled and FORCE RLS set"
        )
    finally:
        await engine.dispose()

@pytest.mark.asyncio
async def test_payment_and_rnic_entitlements_are_restricted_by_signed_rls_context() -> None:
    import os
    from datetime import datetime, timedelta, timezone

    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not database_url:
        pytest.skip("DATABASE_URL absent: PostgreSQL RLS integration test only")

    engine = create_async_engine(normalize_async_pg_url(database_url))
    suffix = uuid.uuid4().hex
    role_name = f"monagent_pay_{suffix}"
    order_id = f"sp_rls_{suffix}"
    pass_token = f"rnic_rls_{suffix}"
    stripe_session = f"cs_test_{suffix}"
    secret = load_settings().effective_rls_context_secret

    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT monty_set_rls_context_secret(:secret)"), {"secret": secret})
            await conn.execute(text(f'CREATE ROLE "{role_name}" NOLOGIN NOSUPERUSER NOBYPASSRLS'))
            await conn.execute(text(f'GRANT SELECT, INSERT, UPDATE, DELETE ON seller_pack_orders TO "{role_name}"'))
            await conn.execute(text(f'GRANT SELECT, INSERT, UPDATE, DELETE ON rnic_access_passes TO "{role_name}"'))
            await conn.execute(text(
                f'GRANT EXECUTE ON FUNCTION monty_current_agency_id(), monty_current_user_id(), '
                f'monty_current_role(), monty_is_super_admin(), monty_has_scope(text), '
                f'monty_is_current_rnic_pass(text) TO "{role_name}"'
            ))
            await conn.execute(
                text("""
                    INSERT INTO seller_pack_orders
                      (order_id, dossier_id, buyer_email, amount_euro, status, stripe_session_id)
                    VALUES (:oid, 'dossier-rls', 'buyer@example.test', 29, 'PENDING_PAYMENT', :sid)
                """),
                {"oid": order_id, "sid": stripe_session},
            )
            await conn.execute(
                text("""
                    INSERT INTO rnic_access_passes
                      (buyer_email, pass_token, stripe_session_id, amount_euro, status, expires_at)
                    VALUES ('buyer@example.test', :token, :sid, 19, 'ACTIVE', :expires)
                """),
                {"token": pass_token, "sid": stripe_session, "expires": datetime.now(timezone.utc) + timedelta(days=30)},
            )

        async with engine.begin() as conn:
            await conn.execute(text(f'SET LOCAL ROLE "{role_name}"'))
            state = (
                await conn.execute(text("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"))
            ).one()
            assert state == (False, False)

            hidden_order = await conn.execute(
                text("SELECT order_id FROM seller_pack_orders WHERE order_id = :oid"),
                {"oid": order_id},
            )
            assert hidden_order.first() is None

            await conn.execute(text("SELECT set_config('app.payment_processor', 'on', true)"))
            raw_flag_order = await conn.execute(
                text("SELECT order_id FROM seller_pack_orders WHERE order_id = :oid"),
                {"oid": order_id},
            )
            assert raw_flag_order.first() is None, "A caller-controlled payment GUC must grant nothing"

            hidden_pass = await conn.execute(
                text("SELECT pass_token FROM rnic_access_passes WHERE pass_token = :token"),
                {"token": pass_token},
            )
            assert hidden_pass.first() is None

            await conn.execute(text("SELECT set_config('app.rnic_pass_token', :token, true)"), {"token": pass_token})
            raw_token_pass = await conn.execute(
                text("SELECT pass_token FROM rnic_access_passes WHERE pass_token = :token"),
                {"token": pass_token},
            )
            assert raw_token_pass.first() is None, "A raw RNIC token GUC must grant nothing"

            rnic_context = create_access_token(
                subject_user_id="00000000-0000-0000-0000-000000000000",
                agency_id="00000000-0000-0000-0000-000000000000",
                role="SYSTEM",
                secret=secret,
                ttl_seconds=300,
                rnic_pass_hash=hashlib.sha256(pass_token.encode("utf-8")).hexdigest(),
            )
            await conn.execute(
                text("SELECT set_config('app.rls_context_token', :token, true)"),
                {"token": rnic_context},
            )
            visible_pass = await conn.execute(
                text("SELECT pass_token FROM rnic_access_passes WHERE pass_token = :token"),
                {"token": pass_token},
            )
            assert visible_pass.scalar_one() == pass_token

            payment_context = create_access_token(
                subject_user_id="00000000-0000-0000-0000-000000000000",
                agency_id="00000000-0000-0000-0000-000000000000",
                role="SYSTEM",
                secret=secret,
                ttl_seconds=300,
                scopes=("payment_processor",),
            )
            await conn.execute(
                text("SELECT set_config('app.rls_context_token', :token, true)"),
                {"token": payment_context},
            )
            visible_order = await conn.execute(
                text("SELECT order_id FROM seller_pack_orders WHERE order_id = :oid"),
                {"oid": order_id},
            )
            assert visible_order.scalar_one() == order_id

            updated = await conn.execute(
                text("UPDATE seller_pack_orders SET status = 'PAID' WHERE order_id = :oid"),
                {"oid": order_id},
            )
            assert updated.rowcount == 1
    finally:
        try:
            async with engine.begin() as conn:
                await conn.execute(text("DELETE FROM seller_pack_orders WHERE order_id = :oid"), {"oid": order_id})
                await conn.execute(text("DELETE FROM rnic_access_passes WHERE pass_token = :token"), {"token": pass_token})
                await conn.execute(text(f"""
                    DO $cleanup$
                    BEGIN
                      IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role_name}') THEN
                        EXECUTE 'DROP OWNED BY "{role_name}"';
                        EXECUTE 'DROP ROLE "{role_name}"';
                      END IF;
                    END
                    $cleanup$;
                """))
        finally:
            await engine.dispose()
