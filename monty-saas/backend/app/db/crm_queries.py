"""CRM SQL helpers — explicit tenant filters (defense in depth)."""

from __future__ import annotations

from app.core.rbac import MontyRole, TenantContext


def contact_list_agency_clause(ctx: TenantContext) -> tuple[str, dict[str, object]]:
    """Return extra WHERE fragment and params for non-super-admin agency isolation."""
    if ctx.role == MontyRole.SUPER_ADMIN:
        return "", {}
    return "agency_id = CAST(:aid AS uuid)", {"aid": ctx.agency_id}


def rgpd_purge_agency_params(ctx: TenantContext) -> dict[str, object]:
    """Params for purge WHERE agency scope (empty aid = SUPER_ADMIN all agencies)."""
    return {"aid": "" if ctx.role == MontyRole.SUPER_ADMIN else ctx.agency_id}
