from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import json
import re
import secrets
import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.rbac import ROLE_PERMISSIONS, MontyRole, Permission, TenantContext
from app.core.rgpd import (
    LEGAL_BASIS_CONSENT,
    build_rgpd_portability_export,
    compute_retention_until,
    is_retention_expired,
    redact_direct_pii_for_ai,
)
from app.core.security import (
    InputSanitizer,
    create_access_token,
    hash_password,
    verify_password,
)
from app.db.session import tenant_db_session
from app.domain.auth_and_billing import AgencyBillingState, AuthSessionResult, InviteRecord, SAAS_PLANS
from app.domain.country_packs import CountryCode, get_country_pack
from app.domain.crm_service import (
    AdvisorPrivateNote,
    ContactExchange,
    ContactRole,
    CrmContact,
    ExchangeChannel,
    FollowUpPriority,
    FollowUpTask,
)
from app.domain.marketplace_service import (
    ListingModerationStatus,
    MarketplaceListing,
    MarketplaceSearchHit,
    PublisherType,
    _resolve_city_geo,
)
from app.domain.real_estate_engines import (
    SearchPerimeterMode,
    TransportMode,
    estimate_sale_timeline,
    evaluate_property_access,
)

# RESTORE_MARKER_START
# Full content continues in subsequent commit if this push is truncated by transport limits.
# If this file is incomplete, reset from main: 766608a2509a7cc7e9206ea19e95efa2edc1eff7
