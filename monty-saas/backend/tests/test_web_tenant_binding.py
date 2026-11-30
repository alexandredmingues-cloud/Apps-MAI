from __future__ import annotations

import pathlib
import sys
import unittest

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import load_settings  # noqa: E402
from app.core.rbac import MontyRole, TenantContext  # noqa: E402
from app.core.security import create_access_token  # noqa: E402
from app.domain.monty_price_index_service import monty_price_engine  # noqa: E402
from app.main import create_app  # noqa: E402

PUBLIC_AGENCY = "agency-france-reseau"
OTHER_AGENCY = "11111111-1111-1111-1111-111111111111"

COMPARABLES = [
    {
        "mutation_id": f"dvf-test-{idx}",
        "date_mutation": "2025-03-14",
        "year": 2025,
        "price_euro": (5200 + idx * 40) * (72 + (idx % 3) * 6),
        "surface_m2": 72 + (idx % 3) * 6,
        "property_type": "Appartement",
        "distance_meters": 50 + idx * 20,
    }
    for idx in range(16)
]


def _evaluate_payload(agency_id: str) -> dict:
    return {
        "agency_id": agency_id,
        "target_ref": "t-web-1",
        "title": "T3 Test Tenant",
        "country_code": "FR",
        "city": "Lyon",
        "sector_label": "Lyon 3e",
        "property_kind": "Appartement",
        "asking_price_euro": 418000,
        "surface_m2": 78,
        "dpe": "B",
        "condition_label": "Bon état",
        "comparables": COMPARABLES,
    }


class WebTenantBindingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(create_app())
        self.settings = load_settings()
        self.agency_ctx = TenantContext(user_id="usr-web", agency_id=PUBLIC_AGENCY, role=MontyRole.DIRECTOR)

    def _bearer(self, agency_id: str, role: MontyRole = MontyRole.DIRECTOR) -> dict[str, str]:
        token = create_access_token(
            subject_user_id="usr-web",
            agency_id=agency_id,
            role=role.value,
            secret=self.settings.effective_jwt_secret,
            ttl_seconds=600,
        )
        return {"Authorization": f"Bearer {token}"}

    def test_anonymous_price_index_evaluation_does_not_persist_history(self) -> None:
        before = len(monty_price_engine.list_history(self.agency_ctx))
        res = self.client.post("/api/v1/price-index/evaluate", json=_evaluate_payload(PUBLIC_AGENCY))
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(len(monty_price_engine.list_history(self.agency_ctx)), before)

    def test_authenticated_price_index_evaluation_ignores_body_agency_id(self) -> None:
        before = len(monty_price_engine.list_history(self.agency_ctx))
        res = self.client.post(
            "/api/v1/price-index/evaluate",
            json=_evaluate_payload(OTHER_AGENCY),
            headers=self._bearer(PUBLIC_AGENCY),
        )
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(len(monty_price_engine.list_history(self.agency_ctx)), before + 1)

        other_ctx = TenantContext(user_id="usr-other", agency_id=OTHER_AGENCY, role=MontyRole.DIRECTOR)
        self.assertEqual(monty_price_engine.list_history(other_ctx), [])

    def test_anonymous_module_flags_are_restricted_to_public_agency(self) -> None:
        res = self.client.get("/api/v1/module-flags/active", params={"agency_id": OTHER_AGENCY})
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["agency_id"], PUBLIC_AGENCY)

    def test_authenticated_module_flags_use_token_agency(self) -> None:
        res = self.client.get(
            "/api/v1/module-flags/active",
            params={"agency_id": PUBLIC_AGENCY},
            headers=self._bearer("agency-autre-test"),
        )
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["agency_id"], "agency-autre-test")

    def test_dev_session_is_unavailable_without_explicit_opt_in(self) -> None:
        res = self.client.post(
            "/api/v1/auth/dev-session",
            json={"user_id": "usr-web", "agency_id": PUBLIC_AGENCY, "role": "DIRECTOR"},
        )
        if self.settings.can_issue_dev_session:
            self.assertEqual(res.status_code, 200, res.text)
        else:
            self.assertEqual(res.status_code, 404, res.text)


if __name__ == "__main__":
    unittest.main()
