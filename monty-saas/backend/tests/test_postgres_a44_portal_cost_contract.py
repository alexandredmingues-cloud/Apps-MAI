"""A-44 — clôture des réserves P3 de la revue 08 : contrat de coût portail.

Défauts mesurés sur la tête 15af38a8 (PostgreSQL 17.12, rôle `monty_app`
NOSUPERUSER/NOBYPASSRLS, contexte HMAC signé, `TestClient` FastAPI réel) :

* R1 — `GET /api/v1/agents/catalog` rendait `daily_spend_euro` (dépense exacte de
  l'agence) et `daily_budget_euro` à TOUS les rôles, y compris BUYER/SELLER ; le 429 de
  `POST /api/v1/agents/run` répétait le montant exact (« 0.068 € / 0.07 € »).
* R2 — `GET /agents/catalog` appelait `get_daily_spend` sans garde : agrégat
  indisponible → 500, alors que `POST /agents/run` rendait 503 avant tout coût.
* R3 — `get_admin_overview` sommait `agent_execution_logs` en SELECT direct sous RLS
  staff-only : ASSISTANT (PROPERTY_READ, non staff) recevait un zéro silencieux.

Attendu : aucun montant exact d'agence vers le portail, 503 cohérent quand le compteur
est requis et indisponible, jamais de repli à zéro, aucun SELECT élargi.
"""

from __future__ import annotations

import json

from tests.test_postgres_a44_daily_budget import A44Harness, PORTAL_BUDGET_DETAIL
from tests.test_postgres_migrations_integration import (
    AGENCY_A,
    USER_AGENT,
    USER_A,
    USER_ASSISTANT,
    USER_BUYER,
    USER_SELLER,
)


class PortalCostHarness(A44Harness):
    """Ajoute une adhésion ASSISTANT (non staff) à l'agence A."""

    def setUp(self) -> None:
        super().setUp()
        self._execute(
            """
            INSERT INTO users (id, email, password_hash, display_name)
            VALUES (%(u)s, 'assistant.a@a44.fr', 'hash', 'Assistant A')
            ON CONFLICT (id) DO NOTHING
            """,
            {"u": USER_ASSISTANT},
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO agency_memberships (agency_id, user_id, role, status)
            VALUES (%(a)s, %(u)s, 'ASSISTANT', 'ACTIVE')
            ON CONFLICT (agency_id, user_id) DO UPDATE SET role = EXCLUDED.role, status = 'ACTIVE'
            """,
            {"a": AGENCY_A, "u": USER_ASSISTANT},
            as_super_admin=True,
        )


class PortalCatalogConfidentialityTests(PortalCostHarness):
    """R1 : le portail ne reçoit aucun montant exact de dépense d'agence."""

    def _catalog(self, user: str, role: str, agency: str = AGENCY_A):
        with self._client() as client:
            return client.get(
                "/api/v1/agents/catalog", headers=self._headers(user, agency, role)
            )

    def _assert_no_exact_amount(self, response, role: str) -> None:
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertNotIn(
            "daily_spend_euro", body,
            f"{role} ne doit pas recevoir la dépense exacte de l'agence",
        )
        self.assertNotIn(
            "daily_budget_euro", body,
            f"{role} ne doit pas recevoir le budget d'agence exact",
        )
        serialized = json.dumps(body)
        for amount in ("0.05", "0.068"):
            self.assertNotIn(amount, serialized, f"{role}: montant exact fuité ({amount})")

    def test_buyer_catalog_has_no_exact_spend(self) -> None:
        self._assert_no_exact_amount(self._catalog(USER_BUYER, "BUYER"), "BUYER")

    def test_seller_catalog_has_no_exact_spend(self) -> None:
        self._assert_no_exact_amount(self._catalog(USER_SELLER, "SELLER"), "SELLER")

    def test_director_catalog_keeps_agency_total(self) -> None:
        response = self._catalog(USER_A, "DIRECTOR")
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertAlmostEqual(float(body["daily_spend_euro"]), 0.05, places=4)
        self.assertAlmostEqual(float(body["daily_budget_euro"]), 0.07, places=4)

    def test_agent_catalog_keeps_agency_total(self) -> None:
        response = self._catalog(USER_AGENT, "AGENT")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertAlmostEqual(float(response.json()["daily_spend_euro"]), 0.05, places=4)

    def _run_twice(self, user: str, role: str) -> dict:
        headers = self._headers(user, AGENCY_A, role)
        with self._client() as client:
            first = client.post(
                "/api/v1/agents/run", headers=headers,
                json={"agent_id": "dvf_analyst", "prompt_text": f"Contrat {role} 1"},
            )
            self.assertEqual(first.status_code, 200, first.text)
            second = client.post(
                "/api/v1/agents/run", headers=headers,
                json={"agent_id": "dvf_analyst", "prompt_text": f"Contrat {role} 2"},
            )
        self.assertEqual(second.status_code, 429, second.text)
        return second.json()

    def _assert_generic_refusal(self, user: str, role: str) -> None:
        detail = self._run_twice(user, role)["detail"]
        self.assertEqual(detail, PORTAL_BUDGET_DETAIL, f"{role}: message non générique")
        for amount in ("0.068", "0.07", "€", "0.05"):
            self.assertNotIn(amount, detail, f"{role}: montant exact dans le refus")

    def test_buyer_budget_refusal_message_is_generic(self) -> None:
        self._assert_generic_refusal(USER_BUYER, "BUYER")

    def test_seller_budget_refusal_message_is_generic(self) -> None:
        self._assert_generic_refusal(USER_SELLER, "SELLER")

    def test_staff_budget_refusal_keeps_actionable_amounts(self) -> None:
        body = self._run_twice(USER_A, "DIRECTOR")
        detail = body["detail"]
        self.assertIn("Budget quotidien IA dépassé", detail)
        self.assertIn("0.068", detail)


KILL_SWITCH_REASON_WITH_AMOUNTS = "Budget 0.068 € sur 0.07 € (97%)"
PORTAL_KILL_SWITCH_DETAIL = "Agents IA temporairement suspendus. Réessayez plus tard."


class KillSwitchReasonConfidentialityTests(PortalCostHarness):
    """D1 : le motif libre du kill-switch ne fuit jamais vers le portail.

    Un DIRECTOR active le kill-switch avec un motif contenant un montant exact et un
    pourcentage. BUYER/SELLER ne doivent recevoir ni le texte ni ces montants, ni dans
    `GET /agents/catalog`, ni dans le 503 de `POST /agents/run`. Un rôle interne
    autorisé (`may_view_agency_ai_spend`) continue de recevoir le motif.
    """

    def _activate_kill_switch(self, client) -> None:
        response = client.post(
            "/api/v1/agents/kill-switch",
            headers=self._headers(USER_A, AGENCY_A, "DIRECTOR"),
            json={"enabled": True, "reason": KILL_SWITCH_REASON_WITH_AMOUNTS},
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["kill_switch_enabled"])

    def _catalog(self, client, user: str, role: str):
        return client.get(
            "/api/v1/agents/catalog", headers=self._headers(user, AGENCY_A, role)
        )

    def _run(self, client, user: str, role: str):
        return client.post(
            "/api/v1/agents/run",
            headers=self._headers(user, AGENCY_A, role),
            json={"agent_id": "dvf_analyst", "prompt_text": f"Kill switch {role}"},
        )

    def _assert_reason_hidden(self, payload: str, role: str) -> None:
        for fragment in ("0.068", "0.07", "97%", "Budget", "administrateur"):
            self.assertNotIn(fragment, payload, f"{role}: fragment du motif fuité ({fragment})")

    def _assert_portal_catalog_hides_reason(self, user: str, role: str) -> None:
        with self._client() as client:
            self._activate_kill_switch(client)
            response = self._catalog(client, user, role)
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertTrue(body["kill_switch_enabled"], "le booléen reste exposé au portail")
        self.assertNotIn("kill_switch_reason", body, f"{role}: motif libre exposé")
        self._assert_reason_hidden(json.dumps(body), role)

    def _assert_portal_run_hides_reason(self, user: str, role: str) -> None:
        with self._client() as client:
            self._activate_kill_switch(client)
            response = self._run(client, user, role)
        self.assertEqual(response.status_code, 503, response.text)
        detail = response.json()["detail"]
        self.assertEqual(detail, PORTAL_KILL_SWITCH_DETAIL, f"{role}: refus non générique")
        self._assert_reason_hidden(detail, role)

    def test_buyer_catalog_hides_kill_switch_reason(self) -> None:
        self._assert_portal_catalog_hides_reason(USER_BUYER, "BUYER")

    def test_seller_catalog_hides_kill_switch_reason(self) -> None:
        self._assert_portal_catalog_hides_reason(USER_SELLER, "SELLER")

    def test_buyer_run_503_hides_kill_switch_reason(self) -> None:
        self._assert_portal_run_hides_reason(USER_BUYER, "BUYER")

    def test_seller_run_503_hides_kill_switch_reason(self) -> None:
        self._assert_portal_run_hides_reason(USER_SELLER, "SELLER")

    def test_director_catalog_keeps_kill_switch_reason(self) -> None:
        with self._client() as client:
            self._activate_kill_switch(client)
            response = self._catalog(client, USER_A, "DIRECTOR")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(
            response.json()["kill_switch_reason"], KILL_SWITCH_REASON_WITH_AMOUNTS
        )

    def test_director_run_503_keeps_kill_switch_reason(self) -> None:
        with self._client() as client:
            self._activate_kill_switch(client)
            response = self._run(client, USER_A, "DIRECTOR")
        self.assertEqual(response.status_code, 503, response.text)
        self.assertIn(KILL_SWITCH_REASON_WITH_AMOUNTS, response.json()["detail"])


class CatalogFailClosedTests(PortalCostHarness):
    """R2 : catalogue staff fail-closed 503 ; portail n'appelle pas l'agrégat."""

    def _revoke(self) -> None:
        self._execute(
            "REVOKE EXECUTE ON FUNCTION public.monty_agent_daily_spend() FROM monty_app",
            as_super_admin=True,
        )

    def _grant(self) -> None:
        self._execute(
            "GRANT EXECUTE ON FUNCTION public.monty_agent_daily_spend() TO monty_app",
            as_super_admin=True,
        )

    def test_staff_catalog_returns_503_when_aggregate_unavailable(self) -> None:
        self._revoke()
        try:
            with self._client() as client:
                response = client.get(
                    "/api/v1/agents/catalog", headers=self._headers(USER_A, AGENCY_A, "DIRECTOR")
                )
            self.assertEqual(response.status_code, 503, response.text)
            self.assertIn("Compteur de dépense IA indisponible", response.json()["detail"])
        finally:
            self._grant()

    def test_portal_catalog_does_not_500_when_aggregate_unavailable(self) -> None:
        self._revoke()
        try:
            with self._client() as client:
                response = client.get(
                    "/api/v1/agents/catalog",
                    headers=self._headers(USER_BUYER, AGENCY_A, "BUYER"),
                )
            self.assertEqual(response.status_code, 200, response.text)
            self.assertNotIn("daily_spend_euro", response.json())
        finally:
            self._grant()

    def test_portal_run_is_refused_before_cost_when_aggregate_unavailable(self) -> None:
        before = self._count_and_sum(AGENCY_A)[0]
        self._revoke()
        try:
            with self._client() as client:
                response = client.post(
                    "/api/v1/agents/run",
                    headers=self._headers(USER_BUYER, AGENCY_A, "BUYER"),
                    json={"agent_id": "dvf_analyst", "prompt_text": "Panne agregat"},
                )
            self.assertEqual(response.status_code, 503, response.text)
            self.assertEqual(self._count_and_sum(AGENCY_A)[0], before, "aucun coût facturé")
        finally:
            self._grant()


class AdminOverviewSpendTests(PortalCostHarness):
    """R3 : l'aperçu admin utilise l'agrégat protégé, jamais un zéro silencieux."""

    def _overview(self, user: str, role: str):
        with self._client() as client:
            return client.get(
                "/api/v1/admin/overview", headers=self._headers(user, AGENCY_A, role)
            )

    def test_assistant_overview_omits_spend_instead_of_silent_zero(self) -> None:
        response = self._overview(USER_ASSISTANT, "ASSISTANT")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertNotIn(
            "ai_daily_spend_euro", response.json(),
            "ASSISTANT (non staff) ne doit pas recevoir de total, ni un 0 silencieux",
        )

    def test_director_overview_reports_protected_total(self) -> None:
        response = self._overview(USER_A, "DIRECTOR")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertAlmostEqual(float(response.json()["ai_daily_spend_euro"]), 0.05, places=4)

    def test_director_overview_never_falls_back_to_zero(self) -> None:
        self._execute(
            "REVOKE EXECUTE ON FUNCTION public.monty_agent_daily_spend() FROM monty_app",
            as_super_admin=True,
        )
        try:
            response = self._overview(USER_A, "DIRECTOR")
        finally:
            self._execute(
                "GRANT EXECUTE ON FUNCTION public.monty_agent_daily_spend() TO monty_app",
                as_super_admin=True,
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertNotIn(
            "ai_daily_spend_euro", response.json(),
            "agrégat indisponible : omettre plutôt que renvoyer 0",
        )
