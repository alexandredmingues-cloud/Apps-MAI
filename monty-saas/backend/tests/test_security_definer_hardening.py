from __future__ import annotations

import os

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.db.session import normalize_async_pg_url


@pytest.mark.asyncio
async def test_remaining_security_definer_routines_are_not_publicly_executable() -> None:
    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not database_url:
        pytest.skip("DATABASE_URL absent: PostgreSQL privilege audit requires a database")

    engine = create_async_engine(normalize_async_pg_url(database_url))
    expected = {
        "monty_auth_register_agency",
        "monty_auth_lookup_login",
        "monty_auth_claim_invite",
        "monty_submit_public_lead",
        "monty_auth_register_client",
    }
    try:
        async with engine.connect() as conn:
            rows = (
                await conn.execute(
                    text(
                        """
                        SELECT
                          p.proname,
                          p.prosecdef,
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

            assert {row["proname"] for row in rows} == expected
            for row in rows:
                assert row["prosecdef"] is True
                config = row["proconfig"] or []
                assert "search_path=pg_catalog, public, pg_temp" in config
                assert row["public_execute"] is False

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

            exposed_roles = (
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
                          AND r.rolname IN ('anon', 'authenticated', 'service_role')
                          AND has_function_privilege(r.oid, p.oid, 'EXECUTE')
                        """
                    )
                )
            ).all()
            assert exposed_roles == []

            runtime_roles = (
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
            assert runtime_roles == []
    finally:
        await engine.dispose()
