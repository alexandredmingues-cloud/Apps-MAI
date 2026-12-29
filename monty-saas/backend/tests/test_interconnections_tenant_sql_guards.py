from __future__ import annotations

import inspect
import pathlib
import sys
import unittest

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.postgres_interconnections_repository import (  # noqa: E402
    PostgresInterconnectionsRepository,
)


class InterconnectionsTenantSqlGuardTests(unittest.TestCase):
    """RLS is not the only tenant boundary: BYPASSRLS roles also exist."""

    def assert_tenant_scope(self, method_name: str, expected_predicates: int = 1) -> None:
        source = inspect.getsource(
            getattr(PostgresInterconnectionsRepository, method_name)
        )
        self.assertEqual(
            source.count("agency_id = CAST(:aid AS uuid)"),
            expected_predicates,
            method_name,
        )
        self.assertIn("ctx.agency_id", source, method_name)

    def test_notifications_are_scoped(self) -> None:
        self.assert_tenant_scope("list_notifications")
        self.assert_tenant_scope("mark_notification_read")

    def test_agenda_is_scoped(self) -> None:
        self.assert_tenant_scope("get_unified_agenda", 3)

    def test_favorites_are_scoped(self) -> None:
        self.assert_tenant_scope("list_favorites")
        self.assert_tenant_scope("remove_favorite")

    def test_documents_are_scoped(self) -> None:
        self.assert_tenant_scope("list_client_documents", 2)
        self.assert_tenant_scope("get_client_document")
        self.assert_tenant_scope("delete_client_document")

    def test_seller_listings_are_scoped(self) -> None:
        self.assert_tenant_scope("list_seller_listings", 2)

    def test_admin_kpis_are_scoped(self) -> None:
        # 7 requêtes filtrées par agence + le total IA via l'agrégat protégé
        # `monty_agent_daily_spend()` (contexte signé), sans SELECT direct sur
        # `agent_execution_logs` (staff-only sous RLS).
        self.assert_tenant_scope("get_admin_overview", 7)
        source = inspect.getsource(PostgresInterconnectionsRepository.get_admin_overview)
        self.assertIn("monty_agent_daily_spend()", source)
        self.assertNotIn("FROM agent_execution_logs", source)

    def test_audit_logs_are_scoped(self) -> None:
        self.assert_tenant_scope("list_audit_logs")


if __name__ == "__main__":
    unittest.main()
