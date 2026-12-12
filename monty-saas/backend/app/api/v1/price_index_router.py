from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.api.v1.deps import (
    get_current_tenant,
    get_db_session_factory,
    get_optional_tenant,
    require_permission,
    use_postgres_tenant_store,
)
from app.core.rbac import MontyRole, Permission, TenantContext
from app.db.postgres_v2_ops_repository import PostgresV2OpsRepository
from app.db.postgres_v3_orchestrator_repository import PostgresV3OrchestratorRepository
from app.domain.ademe_dpe_service import ademe_dpe_service
from app.domain.country_packs import CountryCode
from app.domain.geocoding_service import geocode_french_address
from app.domain.monty_price_index_service import PriceIndexHistoryRecord, monty_price_engine
from app.domain.real_estate_engines import DvfComparable

price_index_router = APIRouter(tags=["Phase 29 — Monty Price Index"])


def _use_pg_agency(sf: Any, agency_id: str) -> bool:
    return use_postgres_tenant_store(sf, agency_id)


class ComparableIn(BaseModel):
    mutation_id: str = Field(min_length=1, max_length=80)
    date_mutation: str = Field(min_length=8, max_length=20)
    year: int = Field(ge=2014, le=2035)
    price_euro: int = Field(ge=15000, le=50_000_000)
    surface_m2: int = Field(ge=10, le=2500)
    property_type: str = Field(min_length=2, max_length=40)
    distance_meters: int = Field(ge=0, le=15000)
    source: str = Field(default="", max_length=80)
    source_url: str = Field(default="", max_length=500)
    collected_at: str = Field(default="", max_length=40)
    data_kind: str = Field(default="UNKNOWN", max_length=32)
    validation_status: str = Field(default="UNVERIFIED", max_length=32)


class PriceIndexEvaluateRequest(BaseModel):
    agency_id: str = Field(
        default="",
        max_length=128,
        description="Déprécié et ignoré : l'agence est déduite du jeton Bearer.",
    )
    target_ref: str = Field(default="", max_length=120)
    title: str = Field(default="Bien analysé", max_length=200)
    country_code: CountryCode = CountryCode.FR
    city: str = Field(min_length=2, max_length=120)
    address: str = Field(default="", max_length=180)
    sector_label: str = Field(default="", max_length=120)
    postal_code: str = Field(default="", max_length=16)
    property_kind: str = Field(default="Appartement", max_length=60)
    asking_price_euro: int = Field(ge=10_000, le=50_000_000)
    surface_m2: int = Field(ge=5, le=5000)
    dpe: str = Field(default="C", max_length=4)
    condition_label: str = Field(default="Bon état", max_length=80)
    has_exterior: bool = False
    has_parking: bool = False
    estimated_works_euro: int = Field(default=0, ge=0, le=5_000_000)
    comparables: list[ComparableIn] = Field(default_factory=list)


@price_index_router.get("/price-index/ademe-dpe")
async def lookup_ademe_dpe_diagnostics(
    postal_code: str = Query(default="", max_length=10),
    city: str = Query(default="", max_length=80),
    dpe_number: str = Query(default="", max_length=32),
    address: str = Query(default="", max_length=180),
    surface_m2: float | None = Query(default=None, gt=0, le=5000),
    property_kind: str = Query(default="", max_length=40),
    limit: int = Query(default=5, ge=1, le=15),
) -> dict[str, Any]:
    try:
        return await asyncio.to_thread(
            ademe_dpe_service.lookup,
            postal_code=postal_code,
            city=city,
            dpe_number=dpe_number,
            address=address,
            surface_m2=surface_m2,
            property_kind=property_kind,
            limit=limit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@price_index_router.post("/price-index/evaluate")
async def evaluate_monty_price_index(
    body: PriceIndexEvaluateRequest,
    sf=Depends(get_db_session_factory),
    tenant: TenantContext | None = Depends(get_optional_tenant),
) -> dict[str, Any]:
    comps = [
        DvfComparable(
            mutation_id=c.mutation_id,
            date_mutation=c.date_mutation,
            year=c.year,
            price_euro=c.price_euro,
            surface_m2=c.surface_m2,
            property_type=c.property_type,
            distance_meters=c.distance_meters,
            source=c.source or "comparables_fournis",
            source_url=c.source_url,
            collected_at=c.collected_at,
            data_kind=c.data_kind,
            validation_status=c.validation_status,
        )
        for c in body.comparables
    ]
    # L'agence est toujours dérivée du jeton authentifié : `body.agency_id` n'est jamais
    # utilisé pour choisir le tenant (empêche la lecture/écriture cross-agence anonyme).
    agency_id = tenant.agency_id if tenant is not None else ""
    cfg_override = None
    pg_ctx: TenantContext | None = None
    if tenant is not None and _use_pg_agency(sf, agency_id):
        pg_ctx = TenantContext(user_id=tenant.user_id, agency_id=agency_id, role=tenant.role)
        cfg_override = await PostgresV3OrchestratorRepository(sf).get_price_index_config(pg_ctx)

    effective_cfg = cfg_override or monty_price_engine.get_config(body.agency_id)
    live_comps: list[DvfComparable] = []
    source_label = ""
    geocoding_info: dict[str, Any] = {}
    address_query = " ".join(part for part in (body.address, body.postal_code, body.city) if part).strip()
    live_requested = bool(body.address or body.postal_code)
    if live_requested:
        geo = await asyncio.to_thread(
            geocode_french_address,
            address_query,
            country_code=body.country_code,
            fallback_city=body.city,
        )
        geocoding_info = {
            "label": geo.label,
            "latitude": geo.latitude,
            "longitude": geo.longitude,
            "source": geo.source,
            "postcode": geo.postcode,
            "precision": "adresse" if geo.source == "ban_api_adresse" else "centroide_commune",
        }
        if sf is not None:
            dvf_repo = PostgresV2OpsRepository(sf)
            if geo.source == "ban_api_adresse":
                live_comps = await dvf_repo.list_dvf_comparables_near(
                    latitude=geo.latitude,
                    longitude=geo.longitude,
                    radius_m=effective_cfg.max_comparable_distance_m,
                    max_age_months=effective_cfg.max_comparable_age_months,
                    property_type=body.property_kind,
                    surface_min_m2=max(1, round(body.surface_m2 * 0.55)),
                    surface_max_m2=max(1, round(body.surface_m2 * 1.45)),
                )
                if live_comps:
                    source_label = f"DVF PostgreSQL géolocalisé autour de {geo.label}"
            if not live_comps and body.postal_code:
                live_comps = await dvf_repo.list_dvf_comparables_by_sector(
                    sector_code=body.postal_code,
                    max_age_months=effective_cfg.max_comparable_age_months,
                    property_type=body.property_kind,
                    surface_min_m2=max(1, round(body.surface_m2 * 0.55)),
                    surface_max_m2=max(1, round(body.surface_m2 * 1.45)),
                )
                if live_comps:
                    source_label = f"DVF PostgreSQL secteur {body.postal_code} (distance non géolocalisée)"

    explicit_pool = live_comps or comps or None
    try:
        res = monty_price_engine.evaluate_property(
            agency_id=agency_id,
            target_ref=body.target_ref,
            title=body.title,
            country_code=body.country_code,
            city=body.city,
            sector_label=body.sector_label,
            postal_code=body.postal_code,
            property_kind=body.property_kind,
            asking_price_euro=body.asking_price_euro,
            surface_m2=body.surface_m2,
            dpe=body.dpe,
            condition_label=body.condition_label,
            has_exterior=body.has_exterior,
            has_parking=body.has_parking,
            estimated_works_euro=body.estimated_works_euro,
            explicit_comparables=explicit_pool,
            record_history=tenant is not None,
            config_override=cfg_override,
            allow_synthetic_fallback=False,
            source_label_override=source_label if live_comps else "",
            filter_surface=bool(live_comps),
            geocoding_info=geocoding_info,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if pg_ctx is not None and res.get("display_badge") and res.get("history_record_id"):
        await PostgresV3OrchestratorRepository(sf).record_price_index_history(
            pg_ctx,
            PriceIndexHistoryRecord(
                id=str(res["history_record_id"]),
                agency_id=agency_id,
                target_ref=body.target_ref,
                title=body.title,
                country_code=body.country_code.value,
                city=body.city,
                property_kind=body.property_kind,
                asking_price_euro=body.asking_price_euro,
                estimated_market_value=int(res["estimated_market_value"]),
                gap_percent=float(res["gap_percent"]),
                category=str(res["category"]),
                confidence_tier=str(res["confidence_tier"]),
                comparables_count=int((res.get("comparables") or {}).get("comparables_retained_count") or 0),
                evaluated_by=pg_ctx.user_id,
                created_at=str(res["calculated_at"]),
            ),
        )
    return res


@price_index_router.get("/price-index/history")
async def get_price_index_history(
    limit: int = Query(default=40, ge=1, le=200),
    ctx: TenantContext = Depends(get_current_tenant),
    sf=Depends(get_db_session_factory),
) -> dict[str, Any]:
    if _use_pg_agency(sf, ctx.agency_id):
        items = await PostgresV3OrchestratorRepository(sf).list_price_index_history(ctx, limit=limit)
    else:
        items = monty_price_engine.list_history(ctx, limit=limit)
    return {"count": len(items), "history": [h.__dict__ for h in items]}


@price_index_router.get("/admin/price-index/config")
async def admin_get_price_index_config(
    ctx: TenantContext = Depends(require_permission(Permission.AGENCY_MANAGE)),
    sf=Depends(get_db_session_factory),
) -> dict[str, Any]:
    if _use_pg_agency(sf, ctx.agency_id):
        cfg = await PostgresV3OrchestratorRepository(sf).get_price_index_config(ctx)
        return cfg.__dict__
    return monty_price_engine.get_config(ctx.agency_id).__dict__


class UpdatePriceIndexConfigRequest(BaseModel):
    excellent_deal_pct: float | None = Field(default=None, ge=-60.0, le=-5.0)
    very_good_deal_pct: float = Field(ge=-40.0, le=-2.0)
    good_deal_pct: float = Field(ge=-30.0, le=-1.0)
    above_market_pct: float = Field(ge=1.0, le=30.0)
    overpriced_pct: float = Field(ge=2.0, le=50.0)
    min_comparables_required: int = Field(ge=2, le=20)
    max_comparable_distance_m: int = Field(ge=300, le=15000)
    max_comparable_age_months: int = Field(ge=6, le=60)


@price_index_router.put("/admin/price-index/config")
async def admin_update_price_index_config(
    body: UpdatePriceIndexConfigRequest,
    ctx: TenantContext = Depends(require_permission(Permission.AGENCY_MANAGE)),
    sf=Depends(get_db_session_factory),
) -> dict[str, Any]:
    try:
        cfg = monty_price_engine.update_config(
            ctx,
            excellent_deal_pct=body.excellent_deal_pct,
            very_good_deal_pct=body.very_good_deal_pct,
            good_deal_pct=body.good_deal_pct,
            above_market_pct=body.above_market_pct,
            overpriced_pct=body.overpriced_pct,
            min_comparables_required=body.min_comparables_required,
            max_comparable_distance_m=body.max_comparable_distance_m,
            max_comparable_age_months=body.max_comparable_age_months,
        )
        if _use_pg_agency(sf, ctx.agency_id):
            cfg = await PostgresV3OrchestratorRepository(sf).upsert_price_index_config(ctx, cfg)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return cfg.__dict__
