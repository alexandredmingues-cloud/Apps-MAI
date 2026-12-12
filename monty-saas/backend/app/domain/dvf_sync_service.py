"""Import DVF officiel : validation, déduplication et provenance traçable.

Le tampon mémoire ci-dessous n'est qu'un lot d'import transitoire destiné à la
persistance PostgreSQL. Il ne fait jamais office de base de données ni de source de
vérité : `get_cached_comparables` n'expose que le dernier lot officiel importé par ce
processus, et toute indisponibilité de la source est signalée sans donnée inventée.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable
import urllib.error

from app.domain.dvf_official_source import (
    DVF_SOURCES,
    fetch_text,
    parse_geo_dvf_csv,
    resolve_commune_csv_url,
)
from app.domain.real_estate_engines import DvfComparable, validate_dvf_comparable


@dataclass(frozen=True)
class DvfSyncReport:
    sector_code: str
    status: str  # synced_live | fallback_cached | source_unavailable
    fetched_rows: int
    accepted_rows: int
    rejected_rows: int
    last_synced_at: str
    data_date: str
    source_url: str
    source_dataset: str = ""
    data_year: int | None = None
    duplicate_rows: int = 0
    data_kind: str = "UNKNOWN"
    validation_status: str = "UNVERIFIED"
    served_from: str = ""
    error: str = ""
    rejections_by_reason: dict[str, int] = field(default_factory=dict)


class DvfSyncService:
    """Import DVF planifié à partir des fichiers officiels DGFiP / Etalab."""

    def __init__(self) -> None:
        self._last_batch_by_sector: dict[str, list[DvfComparable]] = {}
        self._last_report_by_sector: dict[str, DvfSyncReport] = {}

    # ------------------------------------------------------------------ ingest
    def ingest_raw_rows(
        self,
        *,
        sector_code: str,
        raw_rows: list[dict[str, Any]],
        source_url: str,
        source_dataset: str = "dvf_brute_etalab",
    ) -> DvfSyncReport:
        """Valide un lot de lignes déjà normalisées (CSV/API) sans jamais inventer de ligne."""
        accepted: list[DvfComparable] = []
        seen: set[str] = set()
        rejected = 0
        duplicates = 0
        now_iso = datetime.now(timezone.utc).isoformat()

        for row in raw_rows:
            try:
                mut_id = str(row.get("id_mutation") or row.get("mutation_id") or "").strip()
                if not mut_id:
                    raise ValueError("identifiant mutation absent")
                if mut_id in seen:
                    duplicates += 1
                    continue
                date_mut = str(row.get("date_mutation") or "")[:10]
                year = int(row.get("year") or (date_mut[:4] if len(date_mut) >= 4 else 0))
                price_euro = int(float(row.get("valeur_fonciere") or row.get("price_euro") or 0))
                surface_m2 = int(float(row.get("surface_reelle_bati") or row.get("surface_m2") or 0))
                prop_type = str(row.get("type_local") or row.get("property_type") or "").strip()
                if prop_type.lower() not in {"appartement", "maison"}:
                    raise ValueError("type de bien non résidentiel")
                dist_m = int(row.get("distance_meters") or 0)
                latitude = self._parse_coordinate(row.get("latitude") or row.get("lat"), -90.0, 90.0)
                longitude = self._parse_coordinate(
                    row.get("longitude") or row.get("lon") or row.get("lng"), -180.0, 180.0
                )
                validate_dvf_comparable(
                    mutation_id=mut_id,
                    year=year,
                    price_euro=price_euro,
                    surface_m2=surface_m2,
                )
                seen.add(mut_id)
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
                        source=str(row.get("source") or "dvf_official_import").strip()[:80],
                        data_kind=str(
                            row.get("data_kind")
                            or (
                                "GEOLOCATED"
                                if latitude is not None and longitude is not None
                                else "OFFICIAL_IMPORTED"
                            )
                        ),
                        validation_status=str(
                            row.get("validation_status")
                            or ("VALIDATED" if latitude is not None and longitude is not None else "PARTIAL")
                        ),
                        source_url=str(row.get("source_url") or source_url)[:500],
                        collected_at=str(row.get("collected_at") or now_iso),
                        data_year=int(row.get("data_year") or year),
                        nature_mutation=str(row.get("nature_mutation") or "Vente"),
                        code_insee=str(row.get("code_commune") or row.get("code_insee") or "")[:8],
                        code_postal=str(row.get("code_postal") or "")[:8],
                        address_label=str(row.get("address_label") or "")[:180] or None,
                        cadastral_refs=str(row.get("cadastral_refs") or row.get("id_parcelle") or "") or None,
                        rooms=int(row["nombre_pieces_principales"])
                        if row.get("nombre_pieces_principales")
                        else None,
                        land_surface_m2=int(row["surface_terrain"]) if row.get("surface_terrain") else None,
                    )
                )
            except (TypeError, ValueError):
                rejected += 1

        if accepted:
            self._last_batch_by_sector[sector_code] = accepted
            report = DvfSyncReport(
                sector_code=sector_code,
                status="synced_live",
                fetched_rows=len(raw_rows),
                accepted_rows=len(accepted),
                rejected_rows=rejected,
                last_synced_at=now_iso,
                data_date=max(c.date_mutation for c in accepted),
                source_url=source_url,
                source_dataset=source_dataset,
                data_year=max(c.year for c in accepted),
                duplicate_rows=duplicates,
                data_kind="GEOLOCATED"
                if any(c.latitude is not None for c in accepted)
                else "OFFICIAL_IMPORTED",
                validation_status="VALIDATED"
                if all(c.validation_status == "VALIDATED" for c in accepted)
                else "PARTIAL",
                served_from="official_source",
            )
            self._last_report_by_sector[sector_code] = report
            return report

        return self._unavailable_report(
            sector_code=sector_code,
            source_url=source_url,
            source_dataset=source_dataset,
            fetched_rows=len(raw_rows),
            rejected=rejected,
            duplicates=duplicates,
            error="Aucune ligne officielle valide dans le lot fourni.",
        )

    # -------------------------------------------------------------- remote sync
    def sync_sector_from_remote(
        self,
        *,
        sector_code: str,
        source_url: str = "",
        fetcher: Callable[[str], str] | None = None,
        year: int | None = None,
        code_insee: str = "",
    ) -> DvfSyncReport:
        """Importe le millésime officiel d'une commune. Aucun repli synthétique."""
        insee = (code_insee or sector_code or "").strip().upper()
        ref_year = int(year or datetime.now(timezone.utc).year)
        years_to_try = [ref_year] if year is not None else [ref_year, ref_year - 1]
        getter = fetcher or fetch_text
        url = ""
        content: str | None = None
        last_error = ""
        for candidate_year in years_to_try:
            try:
                url = resolve_commune_csv_url(insee, candidate_year)
            except ValueError as exc:
                return self._unavailable_report(
                    sector_code=sector_code,
                    source_url=source_url or "",
                    source_dataset="dvf_geolocalisee_etalab",
                    fetched_rows=0,
                    rejected=0,
                    duplicates=0,
                    error=f"Millésime/commune DVF non résoluble : {exc}",
                )
            try:
                content = getter(url)
                break
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
                last_error = f"Source DVF officielle indisponible ({candidate_year}) : {type(exc).__name__}"
                content = None

        if content is None:
            return self._unavailable_report(
                sector_code=sector_code,
                source_url=url,
                source_dataset="dvf_geolocalisee_etalab",
                fetched_rows=0,
                rejected=0,
                duplicates=0,
                error=last_error or "Source DVF officielle indisponible.",
            )

        parsed = parse_geo_dvf_csv(content, source_url=url)
        if not parsed.records:
            return self._unavailable_report(
                sector_code=sector_code,
                source_url=url,
                source_dataset="dvf_geolocalisee_etalab",
                fetched_rows=parsed.fetched_rows,
                rejected=parsed.rejected_rows,
                duplicates=parsed.duplicate_rows,
                error="Aucune mutation officielle exploitable pour ce millésime.",
                rejections_by_reason=parsed.rejections_by_reason,
            )

        self._last_batch_by_sector[sector_code] = parsed.records
        report = DvfSyncReport(
            sector_code=sector_code,
            status="synced_live",
            fetched_rows=parsed.fetched_rows,
            accepted_rows=parsed.accepted_rows,
            rejected_rows=parsed.rejected_rows,
            last_synced_at=datetime.now(timezone.utc).isoformat(),
            data_date=parsed.data_date,
            source_url=url,
            source_dataset="dvf_geolocalisee_etalab",
            data_year=parsed.data_year,
            duplicate_rows=parsed.duplicate_rows,
            data_kind="GEOLOCATED",
            validation_status="VALIDATED",
            served_from="official_source",
            rejections_by_reason=dict(parsed.rejections_by_reason),
        )
        self._last_report_by_sector[sector_code] = report
        return report

    # ------------------------------------------------------------------ lecture
    def get_cached_comparables(self, sector_code: str) -> list[DvfComparable]:
        """Dernier lot officiel importé par ce processus (jamais une base de vérité)."""
        return list(self._last_batch_by_sector.get(sector_code, []))

    def get_last_report(self, sector_code: str) -> DvfSyncReport | None:
        return self._last_report_by_sector.get(sector_code)

    def get_cache_status(self) -> dict[str, Any]:
        return {
            "buffer_kind": "transient_import_batch",
            "sectors_cached": sorted(self._last_batch_by_sector.keys()),
            "total_comparables_cached": sum(len(v) for v in self._last_batch_by_sector.values()),
            "last_synced_at_by_sector": {
                code: report.last_synced_at for code, report in self._last_report_by_sector.items()
            },
            "sources": {key: descriptor.__dict__ for key, descriptor in DVF_SOURCES.items()},
        }

    # ----------------------------------------------------------------- helpers
    def _unavailable_report(
        self,
        *,
        sector_code: str,
        source_url: str,
        source_dataset: str,
        fetched_rows: int,
        rejected: int,
        duplicates: int,
        error: str,
        rejections_by_reason: dict[str, int] | None = None,
    ) -> DvfSyncReport:
        batch = self._last_batch_by_sector.get(sector_code, [])
        previous = self._last_report_by_sector.get(sector_code)
        now_iso = datetime.now(timezone.utc).isoformat()
        if batch:
            return DvfSyncReport(
                sector_code=sector_code,
                status="fallback_cached",
                fetched_rows=fetched_rows,
                accepted_rows=len(batch),
                rejected_rows=rejected,
                last_synced_at=previous.last_synced_at if previous else now_iso,
                data_date=max((c.date_mutation for c in batch), default=""),
                source_url=source_url,
                source_dataset=previous.source_dataset if previous else source_dataset,
                data_year=previous.data_year if previous else None,
                duplicate_rows=duplicates,
                data_kind=previous.data_kind if previous else "OFFICIAL_IMPORTED",
                validation_status=previous.validation_status if previous else "PARTIAL",
                served_from="transient_import_batch",
                error=error,
                rejections_by_reason=rejections_by_reason or {},
            )
        return DvfSyncReport(
            sector_code=sector_code,
            status="source_unavailable",
            fetched_rows=fetched_rows,
            accepted_rows=0,
            rejected_rows=rejected,
            last_synced_at=now_iso,
            data_date="",
            source_url=source_url,
            source_dataset=source_dataset,
            data_year=None,
            duplicate_rows=duplicates,
            data_kind="UNKNOWN",
            validation_status="UNVERIFIED",
            served_from="none",
            error=error,
            rejections_by_reason=rejections_by_reason or {},
        )

    @staticmethod
    def _parse_coordinate(raw: Any, low: float, high: float) -> float | None:
        if raw in (None, ""):
            return None
        value = float(raw)
        if not (low <= value <= high):
            raise ValueError("coordonnée hors bornes")
        return value
