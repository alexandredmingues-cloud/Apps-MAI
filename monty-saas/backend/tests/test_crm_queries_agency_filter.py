"""Unit tests for CRM agency SQL filter helpers."""

from __future__ import annotations

from app.core.rbac import MontyRole, TenantContext
from app.db.crm_queries import contact_list_agency_clause, rgpd_purge_agency_params


def test_agent_gets_agency_clause() -> None:
    ctx = TenantContext(user_id="u1", agency_id="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee", role=MontyRole.AGENT)
    clause, params = contact_list_agency_clause(ctx)
    assert "agency_id" in clause
    assert params["aid"] == ctx.agency_id


def test_super_admin_skips_agency_clause() -> None:
    ctx = TenantContext(user_id="sa", agency_id="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee", role=MontyRole.SUPER_ADMIN)
    clause, params = contact_list_agency_clause(ctx)
    assert clause == ""
    assert params == {}


def test_rgpd_purge_params() -> None:
    agent = TenantContext(user_id="u1", agency_id="agency-1", role=MontyRole.ADMIN)
    assert rgpd_purge_agency_params(agent)["aid"] == "agency-1"
    sa = TenantContext(user_id="sa", agency_id="agency-1", role=MontyRole.SUPER_ADMIN)
    assert rgpd_purge_agency_params(sa)["aid"] == ""
