from __future__ import annotations

import os
from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("JWT_SECRET", "deal-score-test-secret-0123456789abcdef")
os.environ.setdefault("ENVIRONMENT", "development")

from app.domain.deal_score import (  # noqa: E402
    DealScoreInput,
    compute_deal_score,
)


def _buyer(**overrides) -> DealScoreInput:
    base = dict(
        budget_max=320_000,
        sectors=("Montpellier",),
        property_types=("Appartement",),
        min_surface=55,
        min_rooms=3,
        min_bedrooms=2,
        essential_criteria=("terrasse", "parking"),
        financing="preapproved",
        maturity="hot",
        price=280_000,
        surface=70,
        rooms=3,
        bedrooms=2,
        property_type="Appartement",
        sector="Montpellier",
        city="Montpellier",
        dpe="C",
        exterior="Terrasse 12 m²",
        parking="Box fermé",
        environment="Très calme / Impasse",
        transports="Tram à 300 m",
        floor="3e avec ascenseur",
        market_median_price_m2=4_200,
        market_comparables=8,
        market_data_is_live=True,
        market_freshness_days=30,
        market_source="DVF",
    )
    base.update(overrides)
    return DealScoreInput(**base)


class DealScoreComputationTests(unittest.TestCase):
    def test_full_data_produces_a_reliable_explainable_score(self) -> None:
        result = compute_deal_score(_buyer())
        self.assertTrue(result.is_reliable)
        self.assertGreaterEqual(result.score, 65)
        self.assertEqual(result.confidence_label, "Élevée")
        self.assertTrue(result.matched)
        self.assertEqual(len(result.components), 6)
        self.assertIn("price", [c.key for c in result.components if c.score is not None])
        self.assertAlmostEqual(result.price_per_m2 or 0, 4_000.0, places=1)
        self.assertLess(result.price_gap_percent or 0, 0)
        self.assertTrue(any("marché" in r for r in result.reasons))

    def test_missing_market_data_is_never_invented(self) -> None:
        result = compute_deal_score(
            _buyer(market_median_price_m2=None, market_comparables=0, market_data_is_live=False)
        )
        price = next(c for c in result.components if c.key == "price")
        self.assertIsNone(price.score)
        self.assertIn("prix de marché de référence", result.missing_data)
        self.assertLess(result.confidence, 0.75)
        self.assertIsNone(result.price_gap_percent)

    def test_synthetic_market_data_is_excluded_and_flagged(self) -> None:
        result = compute_deal_score(
            _buyer(market_is_synthetic=True, market_data_is_live=False)
        )
        price = next(c for c in result.components if c.key == "price")
        self.assertIsNone(price.score)
        self.assertTrue(any("synthétique" in a for a in result.alerts))
        self.assertTrue(any("synthétiques" in m for m in result.missing_data))

    def test_fewer_than_three_comparables_disables_price_scoring(self) -> None:
        result = compute_deal_score(_buyer(market_comparables=2))
        price = next(c for c in result.components if c.key == "price")
        self.assertIsNone(price.score)
        self.assertTrue(any("comparables" in a for a in price.alerts))

    def test_overpriced_property_scores_low_on_price(self) -> None:
        result = compute_deal_score(_buyer(price=420_000, budget_max=500_000))
        price = next(c for c in result.components if c.key == "price")
        self.assertIsNotNone(price.score)
        self.assertLessEqual(price.score or 100, 30)
        self.assertTrue(any("supérieur" in r for r in price.reasons))

    def test_budget_overrun_penalises_criteria(self) -> None:
        result = compute_deal_score(_buyer(price=400_000, budget_max=320_000))
        criteria = next(c for c in result.components if c.key == "criteria")
        self.assertLess(criteria.score or 100, 40)
        self.assertTrue(any("budget" in a.lower() for a in criteria.alerts))

    def test_location_outside_search_area_is_flagged(self) -> None:
        result = compute_deal_score(_buyer(sector="Paris 15e", city="Paris"))
        location = next(c for c in result.components if c.key == "location")
        self.assertEqual(location.score, 25.0)
        self.assertTrue(any("hors des secteurs" in a for a in location.alerts))

    def test_poor_dpe_reduces_the_risk_component(self) -> None:
        good = compute_deal_score(_buyer(dpe="B"))
        poor = compute_deal_score(_buyer(dpe="G"))
        good_risk = next(c for c in good.components if c.key == "risks")
        poor_risk = next(c for c in poor.components if c.key == "risks")
        self.assertGreater(good_risk.score or 0, poor_risk.score or 0)
        self.assertTrue(any("passoire" in a for a in poor_risk.alerts))

    def test_missing_criteria_are_listed_instead_of_scored(self) -> None:
        result = compute_deal_score(
            DealScoreInput(budget_max=0, price=250_000, surface=60)
        )
        self.assertIn("secteurs recherchés", result.missing_data)
        self.assertIn("critères essentiels", result.missing_data)
        self.assertFalse(result.is_reliable)
        self.assertEqual(result.grade, "À confirmer")

    def test_score_is_deterministic_and_bounded(self) -> None:
        first = compute_deal_score(_buyer())
        second = compute_deal_score(_buyer())
        self.assertEqual(first.as_dict(), second.as_dict())
        for payload in (
            _buyer(),
            _buyer(price=0, surface=0),
            _buyer(price=10_000_000, budget_max=1),
            _buyer(dpe="", essential_criteria=()),
        ):
            score = compute_deal_score(payload).score
            self.assertGreaterEqual(score, 0)
            self.assertLessEqual(score, 100)

    def test_works_are_included_in_the_total_cost(self) -> None:
        without_works = compute_deal_score(_buyer(estimated_works=0))
        with_works = compute_deal_score(_buyer(estimated_works=60_000))
        self.assertGreater(
            next(c for c in without_works.components if c.key == "criteria").score or 0,
            next(c for c in with_works.components if c.key == "criteria").score or 0,
        )


_RLS_SECRET = "deal-score-rls-context-secret-0123456789abcdef"


def _provision_db_secret(secret: str) -> None:
    dsn = os.environ.get("MONTY_TEST_DATABASE_URL_SYNC", "").strip()
    if not dsn:
        return
    import psycopg

    sync_dsn = dsn.replace("postgresql+psycopg://", "postgresql://", 1)
    try:
        with psycopg.connect(sync_dsn, connect_timeout=5) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT to_regprocedure('public.monty_set_rls_context_secret(text)')")
                if cur.fetchone()[0] is not None:
                    cur.execute("SELECT monty_set_rls_context_secret(%s)", (secret,))
            conn.commit()
    except Exception:  # base absente : le parcours mémoire suffit
        return


class DealScoreEndpointTests(unittest.TestCase):
    _previous_env: dict[str, str | None] = {}

    @classmethod
    def setUpClass(cls) -> None:
        cls._previous_env = {
            "RLS_CONTEXT_SECRET": os.environ.get("RLS_CONTEXT_SECRET"),
            "JWT_SECRET": os.environ.get("JWT_SECRET"),
        }
        os.environ["RLS_CONTEXT_SECRET"] = _RLS_SECRET
        _provision_db_secret(_RLS_SECRET)

    @classmethod
    def tearDownClass(cls) -> None:
        from app.db.session import _cached_session_factory

        _cached_session_factory.cache_clear()
        previous = cls._previous_env.get("RLS_CONTEXT_SECRET") or cls._previous_env.get("JWT_SECRET")
        for key, value in cls._previous_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        if previous:
            _provision_db_secret(previous)

    def setUp(self) -> None:
        from fastapi.testclient import TestClient
        from app.db.session import _cached_session_factory
        from app.main import create_app

        # Chaque TestClient a sa propre boucle asyncio : ne jamais réutiliser le pool.
        _cached_session_factory.cache_clear()
        self.client = TestClient(create_app())
        self.client.__enter__()

    def tearDown(self) -> None:
        self.client.__exit__(None, None, None)

    def _register(self) -> str:
        import uuid

        suffix = uuid.uuid4().hex[:8]
        response = self.client.post(
            "/api/v1/auth/register",
            json={
                "agency_name": f"Agence Deal Score {suffix}",
                "email": f"deal.score.{suffix}@monty-test.fr",
                "password": "MontySecurePassword2026!",
                "display_name": "Directeur Deal Score",
                "city": "Montpellier",
            },
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["access_token"]

    @staticmethod
    def _payload() -> dict:
        return {
            "budget_max": 320_000,
            "sectors": ["Montpellier"],
            "property_types": ["Appartement"],
            "min_surface": 55,
            "min_rooms": 3,
            "min_bedrooms": 2,
            "essential_criteria": ["terrasse", "parking"],
            "price": 280_000,
            "surface": 70,
            "rooms": 3,
            "bedrooms": 2,
            "property_type": "Appartement",
            "sector": "Montpellier",
            "city": "Montpellier",
            "dpe": "C",
            "exterior": "Terrasse 12 m²",
            "parking": "Box fermé",
            "market_median_price_m2": 4_200,
            "market_comparables": 8,
            "market_data_is_live": True,
            "market_freshness_days": 30,
            "market_source": "DVF",
        }

    def test_endpoint_requires_authentication(self) -> None:
        response = self.client.post("/api/v1/crm/deal-score", json=self._payload())
        self.assertEqual(response.status_code, 401, response.text)

    def test_agency_director_gets_a_decomposed_score(self) -> None:
        token = self._register()
        response = self.client.post(
            "/api/v1/crm/deal-score",
            json=self._payload(),
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertIn("score", body)
        self.assertEqual(len(body["components"]), 6)
        self.assertTrue(body["agency_id"])
        self.assertIn("missing_data", body)

    def test_requires_an_authenticated_agency_session(self) -> None:
        response = self.client.post("/api/v1/crm/deal-score", json=self._payload())
        self.assertIn(response.status_code, (401, 403), response.text)

    def test_rejects_invalid_payload(self) -> None:
        token = self._register()
        payload = self._payload()
        payload["budget_max"] = -1
        response = self.client.post(
            "/api/v1/crm/deal-score",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(response.status_code, 422, response.text)


if __name__ == "__main__":
    unittest.main()
