from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.deps import get_db_session_factory, require_permission
from app.api.v1.crm_router import _crm, crm_router
from app.core.rbac import MontyRole, Permission, TenantContext


def test_complete_unknown_followup_returns_http_403() -> None:
    """The HTTP contract must match PostgreSQL and reject an unknown task as forbidden."""
    app = FastAPI()
    app.include_router(crm_router)
    ctx = TenantContext(
        user_id="usr-http-contract",
        agency_id="agency-http-contract",
        role=MontyRole.DIRECTOR,
    )
    app.dependency_overrides[require_permission(Permission.CRM_WRITE)] = lambda: ctx
    app.dependency_overrides[get_db_session_factory] = lambda: None

    # Use a fresh in-memory service so this test is isolated from other test cases.
    from app.api.v1 import crm_router as crm_module
    original = crm_module._crm
    crm_module._crm = type(original)()
    try:
        with TestClient(app) as client:
            response = client.post("/crm/followups/task-that-does-not-exist/complete")
        assert response.status_code == 403, response.text
        assert response.json()["detail"]
    finally:
        crm_module._crm = original
        app.dependency_overrides.clear()
