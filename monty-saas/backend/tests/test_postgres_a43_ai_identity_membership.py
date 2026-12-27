"""A-43 — la branche d'identité des 7 policies Monty AI exige une adhésion ACTIVE (0044).

Mesure de départ (QA 6511983145, PostgreSQL 17.12 + `monty_app`) : après suspension PUIS
suppression de l'adhésion, un jeton BUYER encore valide lisait et écrivait ses PROPRES
lignes sur `monty_ai_conversations`, `monty_ai_memories` et `monty_ai_audit_events`.
La migration 0044 ajoute `public.monty_persisted_role() IS NOT NULL` sur la branche
d'identité, sans toucher les branches staff ni super-admin.

Les tests SQL tournent sous le rôle réel `monty_app` (NOSUPERUSER, NOBYPASSRLS) avec un
contexte HMAC signé, comme la CI. Les tests applicatifs passent par le repository réel
`PostgresV3OrchestratorRepository` (D-2026-12-26-07), sur une connexion `monty_app` :
aucune instruction SQL « équivalente » ne remplace le chemin de code.
"""

from __future__ import annotations

import asyncio
import os
import unittest
import urllib.parse

import psycopg
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from tests.test_postgres_migrations_integration import (
    A28_EXPECTED_ROLE_GATES,
    AGENCY_A,
    AGENCY_B,
    APP_ROLE,
    USER_A,
    USER_AGENT,
    USER_B,
    USER_BUYER2,
    RlsHarness,
    _role_gates,
)

CONV_OWNER_A = "a4300000-0000-4000-8000-000000000001"
CONV_COLLEAGUE_A = "a4300000-0000-4000-8000-000000000002"
CONV_B = "a4300000-0000-4000-8000-000000000003"
MEM_OWNER_A = "a4300000-0000-4000-8000-000000000011"
MEM_AGENCY_A = "a4300000-0000-4000-8000-000000000012"
MEM_B = "a4300000-0000-4000-8000-000000000013"
EVT_OWNER_A = "a4300000-0000-4000-8000-000000000021"
EVT_B = "a4300000-0000-4000-8000-000000000022"

A43_TABLES = ("monty_ai_conversations", "monty_ai_memories", "monty_ai_audit_events")


class A43Harness(RlsHarness):
    """Schéma 0044 + agences A/B + lignes Monty AI appartenant à USER_BUYER2 (A)."""

    def setUp(self) -> None:
        super().setUp()
        self._seed_monty_ai_rows()

    def _seed_monty_ai_rows(self) -> None:
        self._execute(
            """
            INSERT INTO monty_ai_conversations
              (id, agency_id, user_id, task_type, engine_used, execution_mode, sanitized_prompt, response_text)
            VALUES
              (%(own)s, %(a)s, %(b2)s, 'ESTIMATION', 'local', 'SYNC', 'prompt acheteur 2', 'reponse'),
              (%(colleague)s, %(a)s, %(agent)s, 'ESTIMATION', 'local', 'SYNC', 'prompt agent A', 'reponse'),
              (%(b)s, %(b_agency)s, %(ub)s, 'ESTIMATION', 'local', 'SYNC', 'prompt agent B', 'reponse')
            """,
            {
                "own": CONV_OWNER_A,
                "colleague": CONV_COLLEAGUE_A,
                "b": CONV_B,
                "a": AGENCY_A,
                "b_agency": AGENCY_B,
                "b2": USER_BUYER2,
                "agent": USER_AGENT,
                "ub": USER_B,
            },
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO monty_ai_memories (id, agency_id, user_id, scope, title, content)
            VALUES
              (%(own)s, %(a)s, %(b2)s, 'USER', 'Memoire acheteur 2', 'contenu personnel'),
              (%(agency)s, %(a)s, %(agent)s, 'AGENCY', 'Connaissance agence A', 'contenu agence A'),
              (%(b)s, %(b_agency)s, %(ub)s, 'AGENCY', 'Connaissance agence B', 'contenu agence B')
            """,
            {
                "own": MEM_OWNER_A,
                "agency": MEM_AGENCY_A,
                "b": MEM_B,
                "a": AGENCY_A,
                "b_agency": AGENCY_B,
                "b2": USER_BUYER2,
                "agent": USER_AGENT,
                "ub": USER_B,
            },
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO monty_ai_audit_events (id, agency_id, user_id, engine_id, task_type, status)
            VALUES
              (%(own)s, %(a)s, %(b2)s, 'local', 'ESTIMATION', 'OK'),
              (%(b)s, %(b_agency)s, %(ub)s, 'local', 'ESTIMATION', 'OK')
            """,
            {
                "own": EVT_OWNER_A,
                "b": EVT_B,
                "a": AGENCY_A,
                "b_agency": AGENCY_B,
                "b2": USER_BUYER2,
                "ub": USER_B,
            },
            as_super_admin=True,
        )

    def _visible(self, table: str, where: str = "", params: dict | None = None, **identity) -> int:
        sql = f"SELECT count(*) FROM {table}" + (f" WHERE {where}" if where else "")
        rows, _ = self._run_as(APP_ROLE, sql, params, **identity)
        return int(rows[0][0])

    def _attempt(self, sql: str, params: dict | None = None, **identity) -> int:
        _, rowcount = self._run_as(APP_ROLE, sql, params, **identity)
        return rowcount

    def _assert_denied(self, sql: str, params: dict | None = None, **identity) -> None:
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self._run_as(APP_ROLE, sql, params, **identity)

    def _identity(self, user: str = USER_BUYER2, role: str = "BUYER") -> dict:
        return {"agency": AGENCY_A, "user": user, "role": role}

    def _set_status(self, status: str, user: str = USER_BUYER2) -> None:
        self._execute(
            "UPDATE agency_memberships SET status = %(s)s WHERE agency_id = %(a)s AND user_id = %(u)s",
            {"s": status, "a": AGENCY_A, "u": user},
            as_super_admin=True,
        )

    def _remove_membership(self, user: str = USER_BUYER2) -> None:
        self._execute(
            "DELETE FROM agency_memberships WHERE agency_id = %(a)s AND user_id = %(u)s",
            {"a": AGENCY_A, "u": user},
            as_super_admin=True,
        )


class A43PolicyGateTests(A43Harness):
    """Verrou de schéma : la porte d'adhésion est présente, les portes staff inchangées."""

    def test_the_seven_identity_policies_carry_the_membership_gate(self) -> None:
        rows = self._fetchall(
            "SELECT tablename, policyname, coalesce(qual, '') || ' ' || coalesce(with_check, '') "
            "FROM pg_policies WHERE schemaname = 'public' AND tablename = ANY(%(t)s)",
            {"t": list(A43_TABLES)},
        )
        self.assertEqual(len(rows), 7, "3 tables, 7 policies : ALL + 4 mémoires + 2 audit")
        for table, policy, expression in rows:
            with self.subTest(table=table, policy=policy):
                self.assertIn("monty_current_user_id()", expression)
                self.assertIn(
                    "monty_persisted_role() IS NOT NULL",
                    expression,
                    f"{table}.{policy} : la branche d'identité n'exige aucune adhésion persistée",
                )

    def test_audit_events_stay_append_only(self) -> None:
        commands = {
            command
            for (command,) in self._fetchall(
                "SELECT DISTINCT cmd FROM pg_policies "
                "WHERE schemaname = 'public' AND tablename = 'monty_ai_audit_events'"
            )
        }
        self.assertEqual(commands, {"SELECT", "INSERT"})

    def test_staff_role_gate_lists_are_unchanged_by_0044(self) -> None:
        rows = self._fetchall(
            "SELECT tablename, policyname, COALESCE(qual, ''), COALESCE(with_check, '') "
            "FROM pg_policies WHERE schemaname = 'public' AND tablename = ANY(%(t)s)",
            {"t": list(A43_TABLES)},
        )
        observed: dict[tuple[str, str, str], tuple] = {}
        for table, policy, qual, with_check in rows:
            for field, expression in (("qual", qual), ("with_check", with_check)):
                observed[(table, policy, field)] = tuple(_role_gates(expression))
        self.assertEqual(observed, A28_EXPECTED_ROLE_GATES)

    def test_force_rls_is_enabled_on_the_three_tables(self) -> None:
        rows = dict(
            (name, (enabled, forced))
            for name, enabled, forced in self._fetchall(
                "SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class "
                "WHERE relname = ANY(%(t)s)",
                {"t": list(A43_TABLES)},
            )
        )
        self.assertEqual(set(rows), set(A43_TABLES))
        for table, (enabled, forced) in rows.items():
            self.assertTrue(enabled, f"{table}: RLS non activée")
            self.assertTrue(forced, f"{table}: FORCE RLS absente")


class A43ActiveMembershipTests(A43Harness):
    """Adhésion ACTIVE : les parcours légitimes et l'isolation restent intacts."""

    def test_owner_reads_its_own_rows(self) -> None:
        owner = self._identity()
        self.assertEqual(self._visible("monty_ai_conversations", **owner), 1)
        self.assertEqual(self._visible("monty_ai_memories", **owner), 1)
        self.assertEqual(self._visible("monty_ai_audit_events", **owner), 1)

    def test_owner_cannot_read_a_colleague_or_the_agency_memory(self) -> None:
        owner = self._identity()
        self.assertEqual(
            self._visible(
                "monty_ai_conversations",
                where="id = %(i)s",
                params={"i": CONV_COLLEAGUE_A},
                **owner,
            ),
            0,
        )
        self.assertEqual(
            self._visible("monty_ai_memories", where="scope = 'AGENCY'", **owner), 0
        )
        self.assertEqual(
            self._visible("monty_ai_audit_events", where="id = %(i)s", params={"i": EVT_OWNER_A}, **owner),
            1,
            "l'auteur voit son propre événement",
        )

    def test_owner_writes_its_own_rows(self) -> None:
        owner = self._identity()
        self.assertEqual(
            self._attempt(
                "INSERT INTO monty_ai_conversations "
                "(id, agency_id, user_id, task_type, engine_used, execution_mode, sanitized_prompt, response_text) "
                "VALUES ('a4300000-0000-4000-8000-000000000031', CAST(%(a)s AS uuid), %(u)s, "
                "'ESTIMATION', 'local', 'SYNC', 'p', 'r')",
                {"a": AGENCY_A, "u": USER_BUYER2},
                **owner,
            ),
            1,
        )
        self.assertEqual(
            self._attempt(
                "INSERT INTO monty_ai_memories (agency_id, user_id, scope, title, content) "
                "VALUES (CAST(%(a)s AS uuid), %(u)s, 'USER', 't', 'c')",
                {"a": AGENCY_A, "u": USER_BUYER2},
                **owner,
            ),
            1,
        )
        self.assertEqual(
            self._attempt(
                "INSERT INTO monty_ai_audit_events (agency_id, user_id, engine_id, task_type, status) "
                "VALUES (CAST(%(a)s AS uuid), %(u)s, 'local', 'ESTIMATION', 'OK')",
                {"a": AGENCY_A, "u": USER_BUYER2},
                **owner,
            ),
            1,
        )
        self.assertEqual(
            self._attempt(
                "UPDATE monty_ai_memories SET content = 'corrige' WHERE id = CAST(%(i)s AS uuid)",
                {"i": MEM_OWNER_A},
                **owner,
            ),
            1,
        )
        self.assertEqual(
            self._attempt(
                "DELETE FROM monty_ai_memories WHERE id = CAST(%(i)s AS uuid)",
                {"i": MEM_OWNER_A},
                **owner,
            ),
            1,
        )

    def test_staff_keeps_its_supervision(self) -> None:
        agent = self._identity(USER_AGENT, "AGENT")
        self.assertEqual(self._visible("monty_ai_memories", where="scope = 'AGENCY'", **agent), 1)
        director = self._identity(USER_A, "DIRECTOR")
        self.assertEqual(self._visible("monty_ai_conversations", **director), 2)
        self.assertEqual(self._visible("monty_ai_audit_events", **director), 1)

    def test_agency_b_stays_isolated(self) -> None:
        b = {"agency": AGENCY_B, "user": USER_B, "role": "AGENT"}
        self.assertEqual(self._visible("monty_ai_conversations", **b), 1)
        self.assertEqual(self._visible("monty_ai_memories", **b), 1)
        self.assertEqual(self._visible("monty_ai_audit_events", **b), 1)
        for table in A43_TABLES:
            with self.subTest(table=table):
                self.assertEqual(
                    self._visible(table, where="agency_id = %(a)s", params={"a": AGENCY_A}, **b),
                    0,
                    f"{table} : aucune ligne de l'agence A lisible depuis l'agence B",
                )

    def test_anonymous_context_reads_nothing(self) -> None:
        for table in A43_TABLES:
            with self.subTest(table=table):
                rows, _ = self._run_as(APP_ROLE, f"SELECT count(*) FROM {table}", token="")
                self.assertEqual(int(rows[0][0]), 0)


class A43RevocationTests(A43Harness):
    """SUSPENDED puis REMOVED : plus aucune commande sur ses propres lignes."""

    INSERT_CONV = (
        "INSERT INTO monty_ai_conversations "
        "(id, agency_id, user_id, task_type, engine_used, execution_mode, sanitized_prompt, response_text) "
        "VALUES ('a4300000-0000-4000-8000-000000000041', CAST(%(a)s AS uuid), %(u)s, "
        "'ESTIMATION', 'local', 'SYNC', 'p', 'r')"
    )
    INSERT_MEMORY = (
        "INSERT INTO monty_ai_memories (agency_id, user_id, scope, title, content) "
        "VALUES (CAST(%(a)s AS uuid), %(u)s, 'USER', 't', 'c')"
    )
    INSERT_AUDIT = (
        "INSERT INTO monty_ai_audit_events (agency_id, user_id, engine_id, task_type, status) "
        "VALUES (CAST(%(a)s AS uuid), %(u)s, 'local', 'ESTIMATION', 'OK')"
    )

    def _assert_own_rows(self, expected: int) -> None:
        owner = self._identity()
        for table in A43_TABLES:
            with self.subTest(table=table):
                self.assertEqual(self._visible(table, **owner), expected)

    def _assert_no_write(self) -> None:
        owner = self._identity()
        params = {"a": AGENCY_A, "u": USER_BUYER2}
        self._assert_denied(self.INSERT_CONV, params, **owner)
        self._assert_denied(self.INSERT_MEMORY, params, **owner)
        self._assert_denied(self.INSERT_AUDIT, params, **owner)
        # UPDATE/DELETE : USING faux ⇒ 0 ligne (aucun élargissement, aucun 42501 requis).
        self.assertEqual(
            self._attempt(
                "UPDATE monty_ai_conversations SET response_text = 'x' WHERE id = CAST(%(i)s AS uuid)",
                {"i": CONV_OWNER_A},
                **owner,
            ),
            0,
        )
        self.assertEqual(
            self._attempt(
                "DELETE FROM monty_ai_conversations WHERE id = CAST(%(i)s AS uuid)",
                {"i": CONV_OWNER_A},
                **owner,
            ),
            0,
        )
        self.assertEqual(
            self._attempt(
                "UPDATE monty_ai_memories SET content = 'x' WHERE id = CAST(%(i)s AS uuid)",
                {"i": MEM_OWNER_A},
                **owner,
            ),
            0,
        )
        self.assertEqual(
            self._attempt(
                "DELETE FROM monty_ai_memories WHERE id = CAST(%(i)s AS uuid)",
                {"i": MEM_OWNER_A},
                **owner,
            ),
            0,
        )
        # Audit : aucune policy UPDATE/DELETE (append-only), donc 0 ligne même ACTIVE.
        self.assertEqual(
            self._attempt(
                "UPDATE monty_ai_audit_events SET status = 'OK' WHERE id = CAST(%(i)s AS uuid)",
                {"i": EVT_OWNER_A},
                **owner,
            ),
            0,
        )
        self.assertEqual(
            self._attempt(
                "DELETE FROM monty_ai_audit_events WHERE id = CAST(%(i)s AS uuid)",
                {"i": EVT_OWNER_A},
                **owner,
            ),
            0,
        )

    def test_suspended_membership_loses_every_command_on_own_rows(self) -> None:
        self._assert_own_rows(1)
        self._set_status("SUSPENDED")
        self._assert_own_rows(0)
        self._assert_no_write()

    def test_removed_membership_loses_every_command_on_own_rows(self) -> None:
        self._assert_own_rows(1)
        self._remove_membership()
        self._assert_own_rows(0)
        self._assert_no_write()

    def test_reactivation_restores_the_identity_access(self) -> None:
        self._set_status("SUSPENDED")
        self._assert_own_rows(0)
        self._set_status("ACTIVE")
        self._assert_own_rows(1)

    def test_suspended_member_no_longer_samples_the_agency_rows(self) -> None:
        self._set_status("SUSPENDED")
        owner = self._identity()
        for table in ("monty_ai_conversations", "monty_ai_audit_events"):
            with self.subTest(table=table):
                self.assertEqual(
                    self._visible(
                        table, where="agency_id = %(a)s", params={"a": AGENCY_A}, **owner
                    ),
                    0,
                )
        self.assertEqual(self._visible("monty_ai_memories", where="scope = 'AGENCY'", **owner), 0)


class A43ApplicationPathTests(A43Harness):
    """Le repository réel sous `monty_app` : la révocation ne dépend pas d'une requête SQL."""

    def _app_dsn(self) -> str:
        dsn = os.environ.get("TEST_DATABASE_URL", "").strip()
        if not dsn:
            self.skipTest("TEST_DATABASE_URL absent : le chemin applicatif RLS ne peut pas être prouvé")
        parsed = urllib.parse.urlsplit(dsn.replace("+asyncpg", "").replace("+psycopg", ""))
        if parsed.username != APP_ROLE:
            self.fail(f"TEST_DATABASE_URL doit pointer vers le rôle {APP_ROLE} (reçu {parsed.username})")
        return dsn.replace("postgresql+psycopg://", "postgresql+asyncpg://")

    def _run_repository(self, coro_factory):
        engine = create_async_engine(self._app_dsn())
        factory = async_sessionmaker(engine, expire_on_commit=False)

        async def wrapper():
            try:
                return await coro_factory(factory)
            finally:
                await engine.dispose()

        return asyncio.run(wrapper())

    def _ctx(self, role: str = "BUYER"):
        from app.core.rbac import MontyRole, TenantContext

        return TenantContext(user_id=USER_BUYER2, agency_id=AGENCY_A, role=MontyRole(role))

    def test_repository_reads_and_writes_while_membership_is_active(self) -> None:
        from app.db.postgres_v3_orchestrator_repository import PostgresV3OrchestratorRepository

        ctx = self._ctx()

        async def scenario(factory):
            repo = PostgresV3OrchestratorRepository(factory)
            conversations = await repo.list_conversations(ctx)
            memories = await repo.list_memories(ctx)
            created = await repo.upsert_memory(ctx, scope="USER", title="Titre test", content="Contenu test")
            turn = await repo.record_chat_turn(
                ctx,
                task_type="ESTIMATION",
                engine_used="local",
                execution_mode="SYNC",
                sanitized_prompt="prompt applicatif",
                response_text="reponse applicative",
                sources=[],
                latency_ms=5,
                estimated_cost_euro=0.0,
                audit_status="SUCCESS",
            )
            return conversations, memories, created, turn

        conversations, memories, created, turn = self._run_repository(scenario)
        self.assertEqual(len(conversations), 1)
        self.assertEqual([m.id for m in memories], [MEM_OWNER_A])
        self.assertEqual(created.scope, "USER")
        self.assertTrue(turn["conversation_id"])
        # Le chat a écrit une conversation et un événement d'audit réels.
        self.assertEqual(
            self._fetchall(
                "SELECT count(*) FROM monty_ai_conversations WHERE user_id = %(u)s", {"u": USER_BUYER2}
            )[0][0],
            2,
        )

    def test_repository_stops_after_suspension(self) -> None:
        from app.core.rls_errors import is_rls_privilege_error
        from app.db.postgres_v3_orchestrator_repository import PostgresV3OrchestratorRepository

        ctx = self._ctx()
        self._set_status("SUSPENDED")

        async def scenario(factory):
            repo = PostgresV3OrchestratorRepository(factory)
            conversations = await repo.list_conversations(ctx)
            memories = await repo.list_memories(ctx)
            deleted = await repo.delete_memory(ctx, MEM_OWNER_A)
            errors: list[BaseException] = []
            try:
                await repo.upsert_memory(ctx, scope="USER", title="Titre test", content="Contenu test")
            except BaseException as exc:  # noqa: BLE001 - on vérifie que c'est bien un refus RLS
                errors.append(exc)
            try:
                await repo.record_chat_turn(
                    ctx,
                    task_type="ESTIMATION",
                    engine_used="local",
                    execution_mode="SYNC",
                    sanitized_prompt="p",
                    response_text="r",
                    sources=[],
                    latency_ms=1,
                    estimated_cost_euro=0.0,
                    audit_status="SUCCESS",
                )
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)
            return conversations, memories, deleted, errors

        conversations, memories, deleted, errors = self._run_repository(scenario)
        self.assertEqual(conversations, [])
        self.assertEqual(memories, [])
        self.assertFalse(deleted, "une adhésion suspendue ne supprime plus sa propre mémoire")
        self.assertEqual(len(errors), 2)
        for exc in errors:
            self.assertTrue(is_rls_privilege_error(exc), f"attendu 42501, reçu {exc!r}")
        # La ligne est toujours là — la révocation est un refus d'accès, pas une perte de donnée.
        self.assertEqual(
            self._fetchall(
                "SELECT count(*) FROM monty_ai_memories WHERE id = %(i)s", {"i": MEM_OWNER_A}
            )[0][0],
            1,
        )

    def test_repository_stops_after_membership_removal(self) -> None:
        from app.core.rls_errors import is_rls_privilege_error
        from app.db.postgres_v3_orchestrator_repository import PostgresV3OrchestratorRepository

        ctx = self._ctx()
        self._remove_membership()

        async def scenario(factory):
            repo = PostgresV3OrchestratorRepository(factory)
            conversations = await repo.list_conversations(ctx)
            memories = await repo.list_memories(ctx)
            errors: list[BaseException] = []
            try:
                await repo.upsert_memory(ctx, scope="USER", title="Titre test", content="Contenu test")
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)
            return conversations, memories, errors

        conversations, memories, errors = self._run_repository(scenario)
        self.assertEqual(conversations, [])
        self.assertEqual(memories, [])
        self.assertEqual(len(errors), 1)
        self.assertTrue(is_rls_privilege_error(errors[0]), f"attendu 42501, reçu {errors[0]!r}")

    def test_repository_still_isolates_another_agency(self) -> None:
        from app.core.rbac import MontyRole, TenantContext
        from app.db.postgres_v3_orchestrator_repository import PostgresV3OrchestratorRepository

        ctx_b = TenantContext(user_id=USER_B, agency_id=AGENCY_B, role=MontyRole.AGENT)

        async def scenario(factory):
            repo = PostgresV3OrchestratorRepository(factory)
            return await repo.list_conversations(ctx_b), await repo.list_memories(ctx_b)

        conversations, memories = self._run_repository(scenario)
        self.assertEqual([c.id for c in conversations], [CONV_B])
        self.assertEqual([m.id for m in memories], [MEM_B])


if __name__ == "__main__":
    unittest.main()
