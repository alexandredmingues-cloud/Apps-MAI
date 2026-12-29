"""A-44 — le plafond quotidien IA reste opposable aux rôles portail (BUYER/SELLER).

Défaut mesuré (PostgreSQL 17.12 + `monty_app` NOSUPERUSER/NOBYPASSRLS) : `get_daily_spend`
sommait `agent_execution_logs` par un SELECT direct, mais 0043 réserve la lecture de cette
table au staff. Pour BUYER/SELLER l'agrégat rendait donc toujours 0 et `POST /agents/run`
réamorçait le compteur en mémoire à 0 : le plafond `ai_daily_budget_euro` ne s'opposait plus
à aucune exécution successive.

La correction 0045 expose un agrégat scalaire `public.monty_agent_daily_spend()`
(SECURITY DEFINER, propriétaire `monty_auth`, `search_path` figé, `EXECUTE` réservé à
`monty_app`, aucun paramètre : l'agence vient du contexte HMAC signé). Aucune policy SELECT
n'est élargie et aucune ligne de log n'est exposée.

Les tests SQL tournent sous le rôle réel `monty_app` ; les tests de bout en bout passent par
le routeur FastAPI réel (`TestClient`) et la base réelle, sur une connexion `monty_app`
(`TEST_DATABASE_URL`), sans faux dépôt.
"""

from __future__ import annotations

import os
import unittest
import urllib.parse

from tests.test_postgres_migrations_integration import (
    AGENCY_A,
    AGENCY_B,
    APP_ROLE,
    RlsHarness,
    TEST_RLS_SECRET,
    USER_A,
    USER_AGENT,
    USER_B,
    USER_BUYER,
    USER_BUYER2,
    USER_SELLER,
    _role_gates,
)

BUDGET = "0.07"
# Même valeur que JWT_SECRET posé par tests/test_postgres_migrations_integration.py.
TEST_JWT_SECRET = "monty-test-jwt-secret-0123456789abcdefghij"
USER_BUYER_B = "b4b4b4b4-b4b4-b4b4-b4b4-b4b4b4b4b4b4"
PORTAL_BUDGET_DETAIL = "Budget quotidien IA de l'agence atteint. Réessayez demain."


class A44Harness(RlsHarness):
    """Schéma 0045 + membres portail + coût préexistant, et helpers du chemin applicatif."""

    def setUp(self) -> None:
        super().setUp()
        self._seed_portal_members()
        self._reset_agent_logs()
        self._prev_env = {
            key: os.environ.get(key)
            for key in ("DATABASE_URL", "RLS_CONTEXT_SECRET", "JWT_SECRET", "AI_DAILY_BUDGET_EURO",
                        "ENVIRONMENT", "REDIS_URL")
        }
        os.environ.update(
            DATABASE_URL=self._app_dsn(),
            RLS_CONTEXT_SECRET=TEST_RLS_SECRET,
            JWT_SECRET=TEST_JWT_SECRET,
            AI_DAILY_BUDGET_EURO=BUDGET,
            ENVIRONMENT="development",
            REDIS_URL="",
        )
        self.addCleanup(self._restore_env)
        self._clear_process_state()

    def tearDown(self) -> None:
        self._clear_process_state()
        super().tearDown()

    def _restore_env(self) -> None:
        for key, value in self._prev_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    @staticmethod
    def _clear_process_state() -> None:
        from app.db.session import _cached_session_factory
        import app.api.v1.deps as deps
        from app.api.v1.legal_agents_router import _agents_service

        _cached_session_factory.cache_clear()
        deps._rate_limiter._buckets.clear()
        _agents_service._rate_limiter._buckets.clear()
        _agents_service._response_cache.clear()
        _agents_service._daily_spend_by_agency.clear()
        _agents_service._kill_switch_enabled = False
        _agents_service._kill_switch_reason = ""

    def _seed_portal_members(self) -> None:
        self._execute(
            """
            INSERT INTO users (id, email, password_hash, display_name)
            VALUES (%(seller)s, 'vendeur.a@a44.fr', 'hash', 'Vendeur A'),
                   (%(buyer_b)s, 'acheteur.b@a44.fr', 'hash', 'Acheteur B')
            ON CONFLICT (id) DO NOTHING
            """,
            {"seller": USER_SELLER, "buyer_b": USER_BUYER_B},
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO agency_memberships (agency_id, user_id, role, status)
            VALUES (%(a)s, %(seller)s, 'SELLER', 'ACTIVE'),
                   (%(b)s, %(buyer_b)s, 'BUYER', 'ACTIVE')
            ON CONFLICT (agency_id, user_id) DO UPDATE SET role = EXCLUDED.role, status = 'ACTIVE'
            """,
            {"a": AGENCY_A, "seller": USER_SELLER, "b": AGENCY_B, "buyer_b": USER_BUYER_B},
            as_super_admin=True,
        )

    def _reset_agent_logs(self) -> None:
        """Coût préexistant : 0,05 € pour l'agence A (staff), 0,01 € pour l'agence B."""
        self._execute("DELETE FROM agent_execution_logs", as_super_admin=True)
        self._execute(
            """
            INSERT INTO agent_execution_logs
              (agency_id, actor_user_id, agent_id, model_used, sanitized_input, output_summary,
               duration_ms, cost_euro, cache_hit, created_at)
            VALUES (%(a)s, %(ua)s, 'dvf_analyst', 'seed', 'seed-a', 'seed-a', 1, 0.05, false, now()),
                   (%(b)s, %(ub)s, 'dvf_analyst', 'seed', 'seed-b', 'seed-b', 1, 0.01, false, now())
            """,
            {"a": AGENCY_A, "ua": USER_A, "b": AGENCY_B, "ub": USER_B},
            as_super_admin=True,
        )

    def _app_dsn(self) -> str:
        dsn = os.environ.get("TEST_DATABASE_URL", "").strip()
        if not dsn:
            self.skipTest("TEST_DATABASE_URL absent : le chemin applicatif RLS ne peut pas être prouvé")
        parsed = urllib.parse.urlsplit(dsn.replace("+asyncpg", "").replace("+psycopg", ""))
        if parsed.username != APP_ROLE:
            self.fail(f"TEST_DATABASE_URL doit pointer vers le rôle {APP_ROLE} (reçu {parsed.username})")
        return dsn.replace("postgresql+psycopg://", "postgresql+asyncpg://")

    def _token(self, user: str, agency: str, role: str) -> str:
        from app.core.security import create_access_token

        return create_access_token(
            subject_user_id=user, agency_id=agency, role=role, secret=TEST_JWT_SECRET
        )

    def _client(self):
        from fastapi.testclient import TestClient
        from app.main import app

        return TestClient(app)

    def _headers(self, user: str, agency: str, role: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._token(user, agency, role)}"}

    def _count_and_sum(self, agency: str) -> tuple[int, float]:
        rows = self._fetchall(
            "SELECT count(*), COALESCE(SUM(cost_euro),0) FROM agent_execution_logs "
            "WHERE agency_id = %(a)s AND created_at >= date_trunc('day', now())",
            {"a": agency},
        )
        return int(rows[0][0]), float(rows[0][1])

    def _daily_spend_sql(self, user: str, role: str, agency: str = AGENCY_A, token: str | None = None):
        rows, _ = self._run_as(
            APP_ROLE, "SELECT public.monty_agent_daily_spend()", agency=agency, user=user,
            role=role, token=token,
        )
        return float(rows[0][0])

    def _set_membership_status(self, user: str, status: str) -> None:
        self._execute(
            "UPDATE agency_memberships SET status = %(s)s WHERE agency_id = %(a)s AND user_id = %(u)s",
            {"s": status, "a": AGENCY_A, "u": user},
            as_super_admin=True,
        )

    def _remove_membership(self, user: str) -> None:
        self._execute(
            "DELETE FROM agency_memberships WHERE agency_id = %(a)s AND user_id = %(u)s",
            {"a": AGENCY_A, "u": user},
            as_super_admin=True,
        )


class A44BudgetOpposableTests(A44Harness):
    """Le plafond quotidien s'oppose réellement à la 2e exécution portail."""

    def _assert_two_runs_are_capped(self, user: str, role: str) -> None:
        headers = self._headers(user, AGENCY_A, role)
        n0, a0 = self._count_and_sum(AGENCY_A)
        self.assertEqual((n0, round(a0, 4)), (1, 0.05), "un coût préexistant est présent")

        with self._client() as client:
            catalog = client.get("/api/v1/agents/catalog", headers=headers)
            self.assertEqual(catalog.status_code, 200, catalog.text)
            # Le portail n'obtient aucun montant exact d'agence (R1), mais le plafond
            # reste appliqué côté serveur : la 2e exécution doit être refusée.
            self.assertNotIn(
                "daily_spend_euro", catalog.json(),
                f"{role} ne doit pas recevoir la dépense exacte de l'agence",
            )

            first = client.post(
                "/api/v1/agents/run", headers=headers,
                json={"agent_id": "dvf_analyst", "prompt_text": f"Estimation {role} 1"},
            )
            self.assertEqual(first.status_code, 200, first.text)
            n1, a1 = self._count_and_sum(AGENCY_A)
            self.assertEqual(n1, 2)
            self.assertAlmostEqual(a1, 0.068, places=4)

            second = client.post(
                "/api/v1/agents/run", headers=headers,
                json={"agent_id": "dvf_analyst", "prompt_text": f"Estimation {role} 2"},
            )
            self.assertEqual(second.status_code, 429, f"{role}: 2e exécution non plafonnée -> {second.text}")
            self.assertEqual(second.json()["detail"], PORTAL_BUDGET_DETAIL)
            n2, a2 = self._count_and_sum(AGENCY_A)
            self.assertEqual(n2, 2, "le refus ne doit journaliser aucune nouvelle ligne")
            self.assertAlmostEqual(a2, 0.068, places=4, msg="le refus ne doit ajouter aucun coût")

    def test_buyer_is_capped_after_first_run(self) -> None:
        self._assert_two_runs_are_capped(USER_BUYER, "BUYER")

    def test_seller_is_capped_after_first_run(self) -> None:
        self._assert_two_runs_are_capped(USER_SELLER, "SELLER")


class A44StaffBehaviourTests(A44Harness):
    """DIRECTOR/AGENT conservent le comportement staff (agrégat complet, plafond opposé)."""

    def _assert_staff_capped(self, user: str, role: str) -> None:
        headers = self._headers(user, AGENCY_A, role)
        with self._client() as client:
            catalog = client.get("/api/v1/agents/catalog", headers=headers)
            self.assertEqual(catalog.status_code, 200, catalog.text)
            self.assertAlmostEqual(float(catalog.json()["daily_spend_euro"]), 0.05, places=4)
            first = client.post(
                "/api/v1/agents/run", headers=headers,
                json={"agent_id": "dvf_analyst", "prompt_text": f"Staff {role} 1"},
            )
            self.assertEqual(first.status_code, 200, first.text)
            second = client.post(
                "/api/v1/agents/run", headers=headers,
                json={"agent_id": "dvf_analyst", "prompt_text": f"Staff {role} 2"},
            )
            self.assertEqual(second.status_code, 429, second.text)

    def test_director_keeps_staff_behaviour(self) -> None:
        self._assert_staff_capped(USER_A, "DIRECTOR")

    def test_agent_keeps_staff_behaviour(self) -> None:
        self._assert_staff_capped(USER_AGENT, "AGENT")


class A44IsolationTests(A44Harness):
    """L'agence B ne voit ni le montant ni les lignes de l'agence A."""

    def test_agency_b_spend_is_its_own_and_unaffected_by_agency_a(self) -> None:
        buyer_b = self._headers(USER_BUYER_B, AGENCY_B, "BUYER")
        with self._client() as client:
            catalog_b = client.get("/api/v1/agents/catalog", headers=buyer_b)
            self.assertEqual(catalog_b.status_code, 200, catalog_b.text)
            self.assertNotIn(
                "daily_spend_euro", catalog_b.json(),
                "l'agence B (portail) ne reçoit aucun montant exact",
            )
            # L'isolation du montant se prouve sur l'agrégat protégé : B lit sa propre
            # dépense (0,01 €), jamais les 0,05 € de l'agence A.
            self.assertAlmostEqual(
                self._daily_spend_sql(USER_BUYER_B, "BUYER", AGENCY_B), 0.01, places=4,
                msg="l'agence B lit sa propre dépense, jamais les 0,05 € de l'agence A",
            )
            # L'agence A est déjà au-dessus de son plafond (0,068 > 0,07 une fois +0,018) ;
            # l'agence B, elle, reste largement sous le sien et peut exécuter.
            run = client.post(
                "/api/v1/agents/run", headers=buyer_b,
                json={"agent_id": "dvf_analyst", "prompt_text": "Estimation agence B"},
            )
            self.assertEqual(run.status_code, 200, run.text)
        n_b, a_b = self._count_and_sum(AGENCY_B)
        self.assertEqual(n_b, 2)
        self.assertAlmostEqual(a_b, 0.028, places=4)

    def test_agency_b_buyer_sees_no_agency_a_log_line(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE, "SELECT count(*) FROM agent_execution_logs WHERE agency_id = %(a)s",
            {"a": AGENCY_A}, agency=AGENCY_B, user=USER_BUYER_B, role="BUYER",
        )
        self.assertEqual(int(rows[0][0]), 0, "aucune ligne de l'agence A lisible depuis B")

    def test_sql_aggregate_is_scoped_to_the_signed_agency(self) -> None:
        self.assertAlmostEqual(self._daily_spend_sql(USER_BUYER, "BUYER", AGENCY_A), 0.05, places=4)
        self.assertAlmostEqual(self._daily_spend_sql(USER_BUYER_B, "BUYER", AGENCY_B), 0.01, places=4)


class A44RefusalBeforeCostTests(A44Harness):
    """Rôles suspendus/supprimés, anonyme et absence d'agrégat : refus avant tout coût."""

    def _post_once(self, headers: dict[str, str]):
        with self._client() as client:
            return client.post(
                "/api/v1/agents/run", headers=headers,
                json={"agent_id": "dvf_analyst", "prompt_text": "Tentative refusee"},
            )

    def test_suspended_member_is_refused_before_cost(self) -> None:
        self._set_membership_status(USER_BUYER2, "SUSPENDED")
        r = self._post_once(self._headers(USER_BUYER2, AGENCY_A, "BUYER"))
        self.assertEqual(r.status_code, 401, r.text)
        self.assertEqual(self._count_and_sum(AGENCY_A)[0], 1, "aucune ligne facturable écrite")

    def test_removed_member_is_refused_before_cost(self) -> None:
        self._remove_membership(USER_BUYER2)
        r = self._post_once(self._headers(USER_BUYER2, AGENCY_A, "BUYER"))
        self.assertEqual(r.status_code, 401, r.text)
        self.assertEqual(self._count_and_sum(AGENCY_A)[0], 1, "aucune ligne facturable écrite")

    def test_anonymous_context_is_refused_before_cost(self) -> None:
        r = self._post_once({})
        self.assertEqual(r.status_code, 401, r.text)
        self.assertEqual(self._count_and_sum(AGENCY_A)[0], 1)
        # Sans jeton signé, l'agrégat lui-même retombe à zéro (aucune fuite).
        rows, _ = self._run_as(APP_ROLE, "SELECT public.monty_agent_daily_spend()", token="")
        self.assertEqual(float(rows[0][0]), 0.0)

    def test_suspended_membership_makes_the_aggregate_zero(self) -> None:
        self.assertEqual(self._daily_spend_sql(USER_BUYER2, "BUYER"), 0.05)
        self._set_membership_status(USER_BUYER2, "SUSPENDED")
        self.assertEqual(self._daily_spend_sql(USER_BUYER2, "BUYER"), 0.0)

    def test_unavailable_aggregate_is_fail_closed_before_cost(self) -> None:
        # Simule une panne réelle de l'agrégat : on retire l'EXECUTE au rôle runtime,
        # le routeur doit refuser (503) AVANT `run_agent`, sans écrire de coût.
        self._execute(
            "REVOKE EXECUTE ON FUNCTION public.monty_agent_daily_spend() FROM monty_app",
            as_super_admin=True,
        )
        try:
            r = self._post_once(self._headers(USER_BUYER, AGENCY_A, "BUYER"))
            self.assertEqual(r.status_code, 503, r.text)
            self.assertIn("Compteur de dépense IA indisponible", r.json()["detail"])
            self.assertEqual(self._count_and_sum(AGENCY_A)[0], 1, "aucun coût sans agrégat fiable")
        finally:
            self._execute(
                "GRANT EXECUTE ON FUNCTION public.monty_agent_daily_spend() TO monty_app",
                as_super_admin=True,
            )

    def test_no_database_is_refused_before_cost(self) -> None:
        from unittest.mock import patch

        from app.api.v1.deps import get_settings
        from app.core.config import Settings
        from app.main import app

        prod = Settings(
            environment="production",
            database_url="",
            redis_url="",
            jwt_secret=TEST_JWT_SECRET,
            jwt_ttl_minutes=60,
            allowed_origins=["https://app.monty.fr"],
            openai_api_key="",
            openai_model_fast="gpt-4.1-mini",
            openai_model_complex="gpt-4.1",
            stripe_secret_key="",
            stripe_webhook_secret="",
            s3_endpoint="",
            s3_bucket="",
            s3_access_key="",
            s3_secret_key="",
            rls_context_secret=TEST_RLS_SECRET,
        )
        app.dependency_overrides[get_settings] = lambda: prod
        self.addCleanup(app.dependency_overrides.pop, get_settings, None)
        r = self._post_once(self._headers(USER_BUYER, AGENCY_A, "BUYER"))
        self.assertEqual(r.status_code, 503, r.text)
        self.assertEqual(self._count_and_sum(AGENCY_A)[0], 1)


class A44SchemaGateTests(A44Harness):
    """Aucune policy SELECT élargie ; l'agrégat est un scalaire à moindre privilège."""

    def test_agent_execution_logs_select_stays_staff_only(self) -> None:
        rows = self._fetchall(
            "SELECT policyname, cmd, coalesce(qual,'') FROM pg_policies "
            "WHERE schemaname='public' AND tablename='agent_execution_logs'"
        )
        gates: dict[str, list] = {}
        for policy, cmd, qual in rows:
            gates[policy] = _role_gates(qual)
        # La policy historique (FOR ALL) reste le seul chemin SELECT, réservé au staff.
        self.assertIn("tenant_isolation_agent_logs", gates)
        for kind, roles in gates["tenant_isolation_agent_logs"]:
            for role in ("BUYER", "SELLER"):
                self.assertNotIn(role, roles, "la lecture des logs ne doit jamais inclure les rôles portail")
        # Aucune policy SELECT distincte n'a été ajoutée par 0045.
        for policy, cmd, qual in rows:
            if cmd in ("SELECT",):
                self.assertIn("tenant_isolation_agent_logs", policy, f"policy SELECT inattendue: {policy}")

    def test_buyer_still_reads_zero_lines_but_gets_the_scalar(self) -> None:
        rows, _ = self._run_as(
            APP_ROLE, "SELECT count(*) FROM agent_execution_logs",
            agency=AGENCY_A, user=USER_BUYER, role="BUYER",
        )
        self.assertEqual(int(rows[0][0]), 0, "les lignes de logs restent invisibles au portail")
        self.assertGreater(self._daily_spend_sql(USER_BUYER, "BUYER"), 0.0)

    def test_aggregate_function_is_least_privilege(self) -> None:
        rows = self._fetchall(
            """
            SELECT pg_get_userbyid(p.proowner),
                   p.prosecdef,
                   COALESCE(array_to_string(p.proconfig, ','), ''),
                   has_function_privilege('monty_app', p.oid, 'EXECUTE'),
                   has_function_privilege('monty_service', p.oid, 'EXECUTE')
            FROM pg_proc p
            WHERE p.proname = 'monty_agent_daily_spend'
            """
        )
        self.assertEqual(len(rows), 1, "une seule fonction d'agrégat")
        owner, secdef, config, app_exec, service_exec = rows[0]
        self.assertEqual(owner, "monty_auth")
        self.assertTrue(secdef, "SECURITY DEFINER attendu")
        self.assertIn("search_path", config)
        self.assertTrue(app_exec, "le rôle runtime doit pouvoir exécuter l'agrégat")
        self.assertFalse(service_exec, "EXECUTE ne doit pas être accordé hors rôle runtime")
        public_exec = self._fetchall(
            "SELECT count(*) FROM pg_proc p, aclexplode(p.proacl) a "
            "WHERE p.proname = 'monty_agent_daily_spend' "
            "AND a.grantee = 0 AND a.privilege_type = 'EXECUTE'"
        )
        self.assertEqual(int(public_exec[0][0]), 0, "EXECUTE PUBLIC doit être révoqué")

    def test_aggregate_has_no_tenant_parameter(self) -> None:
        rows = self._fetchall(
            "SELECT pg_get_function_identity_arguments(p.oid) FROM pg_proc p "
            "WHERE p.proname = 'monty_agent_daily_spend'"
        )
        self.assertEqual(rows[0][0], "", "aucun paramètre : l'agence vient du contexte signé")


if __name__ == "__main__":
    unittest.main()
