"""Runtime PostgreSQL role contract: tests execute using the real app role, not postgres."""
from __future__ import annotations

import os

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import create_async_engine

from app.db.session import normalize_async_pg_url


@pytest.mark.asyncio
async def test_runtime_connection_is_nonprivileged_and_ignores_legacy_gucs() -> None:
    database_url = os.environ.get("RLS_RUNTIME_DATABASE_URL", "").strip()
    if not database_url:
        pytest.skip("RLS_RUNTIME_DATABASE_URL absent: runtime-role contract test only")

    engine = create_async_engine(normalize_async_pg_url(database_url))
    try:
        async with engine.begin() as conn:
            role = (
                await conn.execute(
                    text(
                        """
                        SELECT current_user, r.rolsuper, r.rolbypassrls
                        FROM pg_roles r
                        WHERE r.rolname = current_user
                        """
                    )
                )
            ).one()
            assert role == ("mon_agent_app", False, False), (
                "RLS contract must run as mon_agent_app with NOSUPERUSER and NOBYPASSRLS"
            )

            await conn.execute(
                text("SELECT set_config('app.current_agency_id', '00000000-0000-0000-0000-000000000001', true)")
            )
            await conn.execute(text("SELECT set_config('app.current_user_id', '00000000-0000-0000-0000-000000000002', true)"))
            await conn.execute(text("SELECT set_config('app.current_role', 'SUPER_ADMIN', true)"))
            await conn.execute(text("SELECT set_config('app.auth_validation', 'on', true)"))

            identity = (
                await conn.execute(
                    text(
                        """
                        SELECT public.monty_current_agency_id(),
                               public.monty_current_user_id(),
                               public.monty_current_role(),
                               public.monty_is_super_admin()
                        """
                    )
                )
            ).one()
            assert identity == (None, None, "ANONYMOUS", False), (
                "Caller-controlled legacy GUCs must not establish an authenticated identity"
            )

            secret_access = (
                await conn.execute(
                    text(
                        """
                        SELECT
                          has_table_privilege(current_user, 'monty_private.rls_context_secrets', 'SELECT'),
                          has_function_privilege(current_user, 'public.monty_set_rls_context_secret(text)', 'EXECUTE'),
                          has_function_privilege(current_user, 'public.monty_verified_rls_payload()', 'EXECUTE')
                        """
                    )
                )
            ).one()
            assert secret_access == (False, False, False), (
                "Runtime role must not read or rotate the signing secret or invoke its verifier"
            )

            with pytest.raises(DBAPIError):
                async with conn.begin_nested():
                    await conn.execute(text("SELECT * FROM monty_private.rls_context_secrets"))
    finally:
        await engine.dispose()
