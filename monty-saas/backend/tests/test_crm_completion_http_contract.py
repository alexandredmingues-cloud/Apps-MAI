from __future__ import annotations

import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.deps import get_current_tenant, get_db_session_factory
from app.api.v1.crm_router import crm_router
from app.core.rbac import MontyRole, TenantContext


class CrmCompletionHttpContractTests(unittest.TestCase):
    def test_complete_unknown_followup_returns_http_403(self) -> None:
        """The HTTP contract must match PostgreSQL and reject an unknown task as forbidden."""
        app = FastAPI()
        app.include_router(crm_router)
        ctx = TenantContext(
            user_id="usr-http-contract",
            agency_id="agency-http-contract",
            role=MontyRole.DIRECTOR,
        )
        app.dependency_overrides[get_current_tenant] = lambda: ctx
        app.dependency_overrides[get_db_session_factory] = lambda: None

        # Use a fresh in-memory service so this test is isolated from other test cases.
        import app.api.v1.crm_router as crm_module
        original = crm_module._crm
        crm_module._crm = type(original)()
        try:
            with TestClient(app) as client:
                response = client.post("/crm/followups/task-that-does-not-exist/complete")
            self.assertEqual(response.status_code, 403, response.text)
            self.assertTrue(response.json()["detail"])
        finally:
            crm_module._crm = original
            app.dependency_overrides.clear()
