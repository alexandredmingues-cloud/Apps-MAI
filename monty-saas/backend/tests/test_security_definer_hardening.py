from __future__ import annotations

import os

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.db.session import normalize_async_pg_url


@pytest.mark.asyncio
async def test_all_security_definer_routines_have_fixed_search_paths() -> None:
    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not database_url:
        pytest.skip("DATABASE_URL absent: PostgreSQL privilege audit requires a database")

    engine = create_async_engine(normalize_async_pg_url(database_url))
    expected_server_routines = {
        "monty_auth_register_agency",
        "monty_auth_lookup_login",
        "monty_auth_claim_invite",
        "monty_submit_public_lead",
        "monty_auth_register_client",
    }
    try:
        async with engine.connect() as conn:
            all_definers = (
                await conn.execute(
                    text(
                        """
                        SELECT
                          p.proname,
                          p.proconfig,
                          EXISTS (
                            SELECT 1
                            FROM aclexplode(
                              COALESCE(p.proacl, acldefault('f', p.proowner))
                            ) AS acl
                            WHERE acl.grantee = 0
                              AND acl.privilege_type = 'EXECUTE'
                          ) AS public_execute
                        FROM pg_proc AS p
                        JOIN pg_namespace AS n ON n.oid = p.pronamespace
                        WHERE n.nspname = 'public'
                          AND p.prosecdef
                        """
                    )
                )
            ).mappings().all()
            assert all_definers, "The migration inventory found no SECURITY DEFINER routines"

            for routine in all_definers:
                config = routine["proconfig"] or []
                path_setting = next(
                    (item for item in config if item.startswith("search_path=")),
                    None,
                )
                assert path_setting is not None, f"{routine['proname']} has no fixed search_path"
                search_path = [
                    item.strip()
                    for item in path_setting.split("=", 1)[1].split(",")
                ]
                assert search_path[-1] == "pg_temp", (
                    f"{routine['proname']} must put pg_temp last"
                )
                assert "public" in search_path, (
                    f"{routine['proname']} must explicitly include its trusted application schema"
                )
                assert "$user" not in search_path
                assert routine["public_execute"] is False, (
                    f"{routine['proname']} must not be executable by PUBLIC"
                )

            exposed_supabase_roles = (
                await conn.execute(
                    text(
                        """
                        SELECT r.rolname, p.proname
                        FROM pg_roles AS r
                        JOIN pg_proc AS p ON p.prosecdef
                        JOIN pg_namespace AS n ON n.oid = p.pronamespace
                        WHERE n.nspname = 'public'
                          AND r.rolname IN ('anon', 'authenticated', 'service_role')
                          AND has_function_privilege(r.oid, p.oid, 'EXECUTE')
                        """
                    )
                )
            ).all()
            assert exposed_supabase_roles == []

            public_create = await conn.scalar(
                text(
                    """
                    SELECT EXISTS (
                      SELECT 1
                      FROM pg_namespace AS n
                      CROSS JOIN LATERAL aclexplode(
                        COALESCE(n.nspacl, acldefault('n', n.nspowner))
                      ) AS acl
                      WHERE n.nspname = 'public'
                        AND acl.grantee = 0
                        AND acl.privilege_type = 'CREATE'
                    )
                    """
                )
            )
            assert public_create is False

            creatable_roles = (
                await conn.execute(
                    text(
                        """
                        SELECT r.rolname
                        FROM pg_roles AS r
                        WHERE r.rolname IN (
                          'anon', 'authenticated', 'service_role', 'monty_app', 'mon_agent_app'
                        )
                          AND has_schema_privilege(r.oid, 'public', 'CREATE')
                        """
                    )
                )
            ).all()
            assert creatable_roles == []

            server_routines = (
                await conn.execute(
                    text(
                        """
                        SELECT p.proname, p.prosecdef
                        FROM pg_proc AS p
                        JOIN pg_namespace AS n ON n.oid = p.pronamespace
                        WHERE n.nspname = 'public'
                          AND p.prosecdef
                          AND p.proname IN (
                            'monty_auth_register_agency',
                            'monty_auth_lookup_login',
                            'monty_auth_claim_invite',
                            'monty_submit_public_lead',
                            'monty_auth_register_client'
                          )
                        """
                    )
                )
            ).mappings().all()
            assert {row["proname"] for row in server_routines} == expected_server_routines
            assert all(row["prosecdef"] is True for row in server_routines)

            runtime_roles_missing_execute = (
                await conn.execute(
                    text(
                        """
                        SELECT r.rolname, p.proname
                        FROM pg_roles AS r
                        JOIN pg_proc AS p ON p.proname IN (
                          'monty_auth_register_agency',
                          'monty_auth_lookup_login',
                          'monty_auth_claim_invite',
                          'monty_submit_public_lead',
                          'monty_auth_register_client'
                        )
                        JOIN pg_namespace AS n ON n.oid = p.pronamespace
                        WHERE n.nspname = 'public'
                          AND r.rolname IN ('monty_app', 'mon_agent_app')
                          AND NOT has_function_privilege(r.oid, p.oid, 'EXECUTE')
                        """
                    )
                )
            ).all()
            assert runtime_roles_missing_execute == []
    finally:
        await engine.dispose()
