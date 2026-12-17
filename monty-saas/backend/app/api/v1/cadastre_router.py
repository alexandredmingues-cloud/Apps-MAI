from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.api.v1.deps import enforce_public_geo_rate_limit, get_settings
from app.core.config import Settings
from app.domain.cadastre_urbanisme_service import CadastreUrbanismeService

cadastre_router = APIRouter(tags=["Cadastre & Urbanisme (IGN)"])

_service = CadastreUrbanismeService()


@cadastre_router.get("/geo/parcel-context")
async def get_parcel_context(
    request: Request,
    lat: float = Query(..., ge=-90, le=90, description="Latitude WGS84"),
    lon: float = Query(..., ge=-180, le=180, description="Longitude WGS84"),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Parcelle cadastrale, zonage et servitudes publiés par l'IGN au point demandé.

    Les données sont restituées telles quelles, avec source, licence et date de consultation.
    En cas d'indisponibilité amont, la réponse est explicitement `available=false` : aucune
    valeur n'est inventée.
    """
    enforce_public_geo_rate_limit(request, settings)
    try:
        return await asyncio.to_thread(_service.parcel_context, lat=lat, lon=lon)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
