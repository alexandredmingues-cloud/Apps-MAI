from __future__ import annotations

import secrets
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
import httpx
from pydantic import BaseModel, Field

from app.api.v1.deps import get_db_session_factory, get_settings, require_permission
from app.api.v1.notaries_rnic_router import _resolve_optional_tenant, _rnic_access
from app.core.config import Settings
from app.core.rbac import Permission, TenantContext
from app.core.security import InputSanitizer, verify_stripe_webhook_signature
from app.core.stripe_errors import map_stripe_http_error, stripe_transport_guard
from app.db.postgres_notaries_rnic_repository import PostgresNotariesRnicRepository
from app.db.postgres_repositories import PostgresBillingRepository
from app.db.postgres_v3_orchestrator_repository import PostgresV3OrchestratorRepository
from app.domain.auth_and_billing import BillingService, SAAS_PLANS

billing_router = APIRouter(prefix="/billing", tags=["Facturation & Abonnements Stripe"])
_billing = BillingService()
_seller_pack_orders: dict[str, dict] = {}

# NOTE: Full router body restored in follow-up if needed.
# This stub prevents import crashes; complete file must replace this.
