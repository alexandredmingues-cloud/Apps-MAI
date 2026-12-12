"""Garde-fous : les requêtes PostgreSQL du CRM doivent filtrer explicitement sur l'agence.

La RLS ne protège que si le rôle applicatif n'est ni superuser ni BYPASSRLS. Ces tests
vérifient que le filtre applicatif reste présent, indépendamment de la base.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.rbac import MontyRole, TenantContext  # noqa: E402
from app.db import postgres_repositories as repo_module  # noqa: E402
from app.db.postgres_repositories import PostgresCrmRepository  # noqa: E402

AGENCY_A = "11111111-1111-1111-1111-111111111111"


class _CapturingResult:
    def __init__(self, rows: list[dict] | None = None) -> None:
        self._rows = rows or []

    def mappings(self) -> "_CapturingResult":
        return self

    def all(self) -> list:
        return list(self._rows)

    def first(self):
        return self._rows[0] if self._rows else None

    def one(self):
        return self._rows[0]

    def scalars(self) -> "_CapturingResult":
        return self

    def scalar(self):
        return self._rows[0] if self._rows else None


class _CapturingSession:
    def __init__(self) -> None:
        self.statements: list[tuple[str, dict]] = []
        self.results: list[_CapturingResult] = []

    async def execute(self, statement, params=None) -> _CapturingResult:
        sql = str(getattr(statement, "text", statement))
        self.statements.append((sql, dict(params or {})))
        return self.results.pop(0) if self.results else _CapturingResult()


class _FakeFactory:
    def __init__(self, session: _CapturingSession) -> None:
        self._session = session

    def __call__(self):
        session = self._session

        @asynccontextmanager
        async def _ctx():
            yield session

        return _ctx()


class PostgresTenantFilterTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.session = _CapturingSession()
        self.ctx = TenantContext(user_id="usr-1", agency_id=AGENCY_A, role=MontyRole.DIRECTOR)
        self.repo = PostgresCrmRepository(_FakeFactory(self.session))
        self._original = repo_module.tenant_db_session
        repo_module.tenant_db_session = self._fake_tenant_session

    def tearDown(self) -> None:
        repo_module.tenant_db_session = self._original

    @asynccontextmanager
    async def _fake_tenant_session(self, _sf, _ctx):
        yield self.session

    async def test_list_contacts_filters_on_agency(self) -> None:
        await self.repo.list_contacts(self.ctx)
        sql, params = self.session.statements[-1]
        self.assertIn("agency_id = CAST(:tenant_agency_id AS uuid)", sql)
        self.assertEqual(params["tenant_agency_id"], AGENCY_A)

    async def test_update_buyer_search_criteria_binds_max_budget(self) -> None:
        now = datetime.now(timezone.utc)
        criteria = {
            "sectors": ["Mas Drevon", "Croix d'Argent"],
            "property_types": ["APPARTEMENT"],
            "min_rooms": 4,
            "max_budget_euro": 375000,
        }
        row = {
            "id": "22222222-2222-2222-2222-222222222222",
            "agency_id": AGENCY_A,
            "assigned_to_user_id": "usr-1",
            "country_code": "FR",
            "full_name": "Acquéreur test",
            "email": None,
            "phone": None,
            "contact_type": "Acquéreur",
            "sector": "Montpellier",
            "budget_max": 375000,
            "rgpd_legal_basis": "CONSENTEMENT",
            "rgpd_consent_granted": True,
            "rgpd_retention_until": None,
            "created_at": now,
            "last_contacted_at": now,
            "has_missing_docs": False,
            "pending_offer_days": 0,
            "last_visit_days_ago": None,
            "is_anonymized": False,
            "search_criteria": criteria,
        }
        self.session.results = [
            _CapturingResult([{"contact_type": "Acquéreur"}]),
            _CapturingResult([row]),
        ]

        contact = await self.repo.update_contact_search_criteria(
            self.ctx,
            contact_id=row["id"],
            search_criteria=criteria,
        )

        update_sql, params = self.session.statements[1]
        self.assertIn("budget_max = COALESCE(:budget_max, budget_max)", update_sql)
        self.assertEqual(params["budget_max"], 375000)
        self.assertEqual(params["tenant_agency_id"], AGENCY_A)
        self.assertEqual(contact.budget_euro, 375000)

    def test_portfolio_property_update_is_explicitly_tenant_scoped(self) -> None:
        source = (BACKEND_DIR / "app" / "db" / "postgres_portfolio_leads_repository.py").read_text(encoding="utf-8")
        update_section = source.split("async def update_property(", 1)[1].split("# --- VISITES ---", 1)[0]
        self.assertIn("AND agency_id = CAST(:agency_id AS uuid)", update_section)

    def test_portfolio_and_lead_queries_have_explicit_agency_filters(self) -> None:
        source = (BACKEND_DIR / "app" / "db" / "postgres_portfolio_leads_repository.py").read_text(encoding="utf-8")
        methods = [
            ("list_properties", "WHERE agency_id = CAST(:aid AS uuid)"),
            ("list_visits", "WHERE v.agency_id = CAST(:aid AS uuid)"),
            ("create_visit", "AND agency_id = CAST(:aid AS uuid)"),
            ("update_visit_status", "AND agency_id = CAST(:aid AS uuid)"),
            ("list_transactions", "WHERE o.agency_id = CAST(:aid AS uuid)"),
            ("create_transaction", "AND agency_id = CAST(:aid AS uuid)"),
            ("update_transaction_stage", "AND agency_id = CAST(:aid AS uuid)"),
            ("list_public_leads", "agency_id = CAST(:aid AS uuid)"),
            ("update_public_lead_status", "AND agency_id = CAST(:aid AS uuid)"),
        ]
        for method_name, required_filter in methods:
            with self.subTest(method=method_name):
                section = source.split(f"async def {method_name}(", 1)[1].split("\n    async def ", 1)[0]
                self.assertIn(required_filter, section)

    async def test_private_notes_require_contact_in_tenant(self) -> None:
        with self.assertRaises(PermissionError):
            await self.repo.list_private_notes(
                self.ctx, contact_id="22222222-2222-2222-2222-222222222222"
            )
        contact_sql, params = self.session.statements[0]
        self.assertIn("AND agency_id = CAST(:aid AS uuid)", contact_sql)
        self.assertEqual(params["aid"], AGENCY_A)


if __name__ == "__main__":
    unittest.main()
