from __future__ import annotations

import inspect
import pathlib
import sys
import unittest

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.postgres_interconnections_repository import PostgresInterconnectionsRepository  # noqa: E402


class InterconnectionsTenantSqlGuardTests(unittest.TestCase):
    """Static regression guards: every tenant-owned query is explicitly scoped.

    RLS is defense in depth, not the only boundary: PostgreSQL SUPERUSER/BYPASSRLS
    roles can bypass policies, so repository SQL must also bind agency_id.
    """

    def assert_tenant_scope(self, method_name: str, expected_predicates: int = 1) -> None:
        source = inspect.getsource(getattr(PostgresInterconnectionsRepository, method_name))
        self.assertEqual(
            source.count("agency_id = CAST(:aid AS uuid)"),
            expected_predicates,
            f"{method_name} must explicitly scope every tenant-owned query",
        )
        self.assertIn("ctx.agency_id", source, f"{method_name} must bind the authenticated tenant")

    def test_notifications_are_tenant_scoped_for_read_and_update(self) -> None:
        self.assert_tenant_scope("list_notifications")
        self.assert_tenant_scope("mark_notification_read")

    def test_unified_agenda_scopes_visits_tasks_and_offers(self) -> None:
        self.assert_tenant_scope("get_unified_agenda", expected_predicates=3)

    def test_portal_favorites_are_tenant_scoped(self) -> None:
        self.assert_tenant_scope("list_favorites")
        self.assert_tenant_scope("remove_favorite")

    def test_client_documents_are_tenant_scoped_for_pro_and_client(self) -> None:
        self.assert_tenant_scope("list_client_documents", expected_predicates=2)

    def test_seller_listings_are_tenant_scoped_for_pro_and_seller(self) -> None:
        self.assert_tenant_scope("list_seller_listings", expected_predicates=2)

    def test_admin_kpis_are_tenant_scoped(self) -> None:
        self.assert_tenant_scope("get_admin_overview", expected_predicates=8)

    def test_audit_logs_are_tenant_scoped(self) -> None:
        self.assert_tenant_scope("list_audit_logs")


if __name__ == "__main__":
    unittest.main()
