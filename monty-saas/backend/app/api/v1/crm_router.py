from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

from app.api.v1.deps import get_db_session_factory, require_permission
from app.core.rbac import Permission, TenantContext
from app.core.rgpd import (
    LEGAL_BASIS_CONSENT,
    LEGAL_BASIS_LEGITIMATE,
    LEGAL_BASIS_MANDATE,
    LEGAL_BASIS_OBLIGATION,
    LEGAL_BASIS_PRECONTRACT,
)
from app.core.security import InputSanitizer
from app.db.postgres_portfolio_leads_repository import PostgresPortfolioLeadsRepository
from app.db.postgres_repositories import PostgresCrmRepository
from app.db.postgres_v3_orchestrator_repository import PostgresV3OrchestratorRepository, is_valid_uuid
from app.domain.country_packs import CountryCode
from app.domain.crm_service import (
    ContactRole,
    CrmService,
    ExchangeChannel,
)
from app.domain.csv_import_export import (
    export_contacts_to_csv,
    import_contacts_from_csv,
)
from app.domain.interconnections_service import interconnections_service
from app.domain.portfolio_and_leads_service import (
    LeadStatus,
    PortfolioAndLeadsService,
)

crm_router = APIRouter(prefix="/crm", tags=["Phase 2 — CRM & RGPD"])

_ALLOWED_LEGAL_BASES = frozenset(
    {
        LEGAL_BASIS_CONSENT,
        LEGAL_BASIS_PRECONTRACT,
        LEGAL_BASIS_MANDATE,
        LEGAL_BASIS_LEGITIMATE,
        LEGAL_BASIS_OBLIGATION,
    }
)

_crm = CrmService()
_leads_service = PortfolioAndLeadsService(_crm, interconnections_service)


def _public_lead_dto(lead) -> dict:
    qual = _leads_service.qualify_lead(lead.agency_id or "agency-france-reseau", lead)
    return {
        "id": lead.id,
        "agency_id": lead.agency_id,
        "crm_contact_id": lead.crm_contact_id,
        "lead_kind": lead.lead_kind.value,
        "country_code": lead.country_code.value,
        "full_name": lead.full_name,
        "email": lead.email,
        "phone": lead.phone,
        "city": lead.city,
        "budget_euro": lead.budget_euro,
        "min_rooms": lead.min_rooms,
        "search_transport_mode": lead dual.search_transport_mode if False else lead.search_transport_mode,
        "max_travel_minutes": lead.max_travel_minutes,
        "horizon": lead.horizon,
        "property_title": lead.property_title,
        "notes": lead.notes,
        "rgpd_consent_granted": lead.rgpd_consent_granted,
        "rgpd_consent_at": lead.rgpd_consent_at,
        "status": lead.status.value,
        "created_at": lead.created_at,
        "qualification_score": qual.score,
        "intent_stage": qual.intent_stage,
        "qualification_reasons": qual.reasons,
        "matched_keywords": qual.matched_keywords,
    }
