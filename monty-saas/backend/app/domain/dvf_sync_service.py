from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from typing import Any, Callable
import urllib.error
import urllib.request

from app.domain.real_estate_engines import DvfComparable, validate_dvf_comparable


@dataclass(frozen=True)
class DvfSyncReport:
    sector_code: str
    status: str  # "synced_live" | "fallback_cached" | "unavailable"
    fetched_rows: int
    accepted_rows: int
    rejected_rows: int
    last_synced_at: str
    data_date: str
    source_url: str


class DvfSyncService:
    """Import DVF planifié avec validation Pydantic/métier, cache et fallback résilient."""

    def __init__(self) -> None:
        # Le cache ne contient que des mutations réellement importées depuis une source DVF.
        # Aucune valeur de démonstration n'est injectée : un cache vide doit rester vide.
        self._cache_by_sector: dict[str, list[DvfComparable]] = {}
        self._last_sync_iso_by_sector: dict[str, str] = {}

    def ingest_raw_rows(
        self,
        *,
        sector_code: str,
        raw_rows: list[dict[str, Any]],
        source_url: str,
    ) -> DvfSyncReport:
        accepted: list[DvfComparable] = []
        rejected = 0
        for row in raw_rows:
            try:
                mut_id = str(row.get("id_mutation") or row.get("mutation_id") or "").strip()
                if not mut_id:
                    # Un identifiant fabriqué ferait passer une ligne non traçable pour une mutation DVF.
                    raise ValueError("Mutation DVF sans identifiant")
                date_mut = str(row.get("date_mutation") or "")[:10]
                year = int(row.get("year") or (date_mut[:4] if len(date_mut) >= 4 else 0))
                price_euro = int(float(row.get("valeur_fonciere") or row.get("price_euro") or 0))
                surface_m2 = int(float(row.get("surface_reelle_bati") or row.get("surface_m2") or 0))
                prop_type = str(row.get("type_local") or row.get("property_type") or "Appartement").strip()
                dist_m = int(row.get("distance_meters") or 0)  # 0 = distance inconnue, jamais inventée
                lat_raw = row.get("latitude")
                if lat_raw is None:
                    lat_raw = row.get("lat")
                lon_raw = row.get("longitude")
                if lon_raw is None:
                    lon_raw = row.get("lon")
                if lon_raw is None:
                    lon_raw = row.get("lng")
                latitude = float(lat_raw) if lat_raw not in (None, "") else None
                longitude = float(lon_raw) if lon_raw not in (None, "") else None
                if latitude is not None and not (-90.0 <= latitude <= 90.0):
                    raise ValueError("Latitude DVF invalide")
                if longitude is not None and not (-180.0 <= longitude <= 180.0):
                    raise ValueError("Longitude DVF invalide")

                validate_dvf_comparable(
                    mutation_id=mut_id,
                    year=year,
                    price_euro=price_euro,
                    surface_m2=surface_m2,
                )
                accepted.append(
                    DvfComparable(
                        mutation_id=mut_id,
                        date_mutation=date_mut or f"{year}-01-01",
                        year=year,
                        price_euro=price_euro,
                        surface_m2=surface_m2,
                        property_type=prop_type,
                        distance_meters=dist_m,
                        latitude=latitude,
                        longitude=longitude,
                        source=str(row.get("source") or "dvf_api").strip()[:80],
                    )
                )
            except (TypeError, ValueError):
                rejected += 1

        now_iso = datetime.now(timezone.utc).isoformat()
        if accepted:
            self._cache_by_sector[sector_code] = accepted
            self._last_sync_iso_by_sector[sector_code] = now_iso
            latest_date = max(c.date_mutation for c in accepted)
            return DvfSyncReport(
                sector_code=sector_code,
                status="synced_live",
                fetched_rows=len(raw_rows),
                accepted_rows=len(accepted),
                rejected_rows=rejected,
                last_synced_at=now_iso,
                data_date=latest_date,
                source_url=source_url,
            )

        cached = self._cache_by_sector.get(sector_code, [])
        latest_cached = max((c.date_mutation for c in cached), default="N/A")
        return DvfSyncReport(
            sector_code=sector_code,
            status="fallback_cached" if cached else "unavailable",
            fetched_rows=len(raw_rows),
            accepted_rows=len(cached),
            rejected_rows=rejected,
            last_synced_at=self._last_sync_iso_by_sector.get(sector_code, now_iso),
            data_date=latest_cached,
            source_url=source_url,
        )

    def sync_sector_from_remote(
        self,
        *,
        sector_code: str,
        source_url: str,
        fetcher: Callable[[str], list[dict[str, Any]]] | None = None,
    ) -> DvfSyncReport:
        url = f"{source_url.rstrip('/')}?code_commune={sector_code}"
        try:
            if fetcher is not None:
                rows = fetcher(url)
            else:
                req = urllib.request.Request(url, method="GET", headers={"Accept": "application/json"})
                with urllib.request.urlopen(req, timeout=12.0) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
                rows = payload.get("resultats", payload.get("results", [])) if isinstance(payload, dict) else []
            return self.ingest_raw_rows(sector_code=sector_code, raw_rows=rows, source_url=url)
        except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError, OSError):
            cached = self._cache_by_sector.get(sector_code, [])
            now_iso = datetime.now(timezone.utc).isoformat()
            return DvfSyncReport(
                sector_code=sector_code,
                status="fallback_cached" if cached else "unavailable",
                fetched_rows=0,
                accepted_rows=len(cached),
                rejected_rows=0,
                last_synced_at=self._last_sync_iso_by_sector.get(sector_code, now_iso),
                data_date=max((c.date_mutation for c in cached), default="N/A"),
                source_url=url,
            )

    def get_cached_comparables(self, sector_code: str) -> list[DvfComparable]:
        return list(self._cache_by_sector.get(sector_code, []))

    def get_cache_status(self) -> dict[str, Any]:
        return {
            "sectors_cached": sorted(self._cache_by_sector.keys()),
            "total_comparables_cached": sum(len(v) for v in self._cache_by_sector.values()),
            "last_synced_at_by_sector": dict(self._last_sync_iso_by_sector),
            # Toute entrée du cache provient d'un import DVF réel ; un cache vide n'est pas "live".
            "data_is_live": bool(self._cache_by_sector),
            "source": "dvf_sync",
        }
