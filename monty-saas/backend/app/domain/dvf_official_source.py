"""Connecteur officiel DVF (DGFiP / Etalab « DVF géolocalisées »).

Source unique de vérité : fichiers CSV publiés sur data.gouv.fr / files.data.gouv.fr
(licence Lov2). Aucune donnée de démonstration n'est générée ici : les lignes qui ne
passent pas les contrôles sont rejetées et comptabilisées, jamais remplacées.
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import Any, Callable, Iterable
import urllib.request

from app.domain.real_estate_engines import DvfComparable, validate_dvf_comparable


GEO_DVF_CSV_BASE = "https://files.data.gouv.fr/geo-dvf/latest/csv"
DVF_GEO_DATASET_PAGE = "https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres-geolocalisees/"
DVF_DATASET_PAGE = "https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres/"


@dataclass(frozen=True)
class DvfSourceDescriptor:
    key: str
    label: str
    publisher: str
    license: str
    documentation_url: str
    url_template: str
    geolocated: bool
    availability: str
    notes: str


DVF_SOURCES: dict[str, DvfSourceDescriptor] = {
    "dvf_geolocalisee_etalab": DvfSourceDescriptor(
        key="dvf_geolocalisee_etalab",
        label="DVF géolocalisées (Etalab / DGFiP)",
        publisher="Etalab / DGFiP",
        license="Licence Ouverte 2.0 (Lov2)",
        documentation_url=DVF_GEO_DATASET_PAGE,
        url_template=GEO_DVF_CSV_BASE + "/{year}/communes/{department}/{code_insee}.csv",
        geolocated=True,
        availability="disponible (CSV par commune et par millésime)",
        notes="Mutations agrégées avec coordonnées, parcelles et lots. Mise à jour semestrielle.",
    ),
    "dvf_brute_etalab": DvfSourceDescriptor(
        key="dvf_brute_etalab",
        label="DVF brutes (DGFiP)",
        publisher="DGFiP / Etalab",
        license="Licence Ouverte 2.0 (Lov2)",
        documentation_url=DVF_DATASET_PAGE,
        url_template="https://static.data.gouv.fr/resources/demandes-de-valeurs-foncieres/",
        geolocated=False,
        availability="disponible (archives annuelles txt.zip)",
        notes="Référence légale ; pas de coordonnées. Utiliser la version géolocalisée en priorité.",
    ),
}


ALLOWED_NATURE_MUTATIONS = frozenset(
    {"vente", "vente en l'état futur d'achèvement", "vente en etat futur d'achevement"}
)
HOUSING_TYPES = frozenset({"appartement", "maison"})


def department_from_insee(code_insee: str) -> str:
    clean = (code_insee or "").strip().upper()
    if clean.startswith(("97", "98")):
        return clean[:3]
    return clean[:2]


def resolve_commune_csv_url(code_insee: str, year: int) -> str:
    clean = (code_insee or "").strip().upper()
    if len(clean) != 5 or not clean.isalnum():
        raise ValueError(f"Code INSEE invalide pour DVF : {code_insee!r}")
    dept = department_from_insee(clean)
    return f"{GEO_DVF_CSV_BASE}/{int(year)}/communes/{dept}/{clean}.csv"


def fetch_text(url: str, timeout_s: float = 20.0) -> str:
    req = urllib.request.Request(
        url,
        headers={"Accept": "text/csv,text/plain,*/*", "User-Agent": "MontyImmo-DVF/3.1"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return resp.read().decode("utf-8-sig", errors="replace")


@dataclass
class DvfParseResult:
    records: list[DvfComparable] = field(default_factory=list)
    fetched_rows: int = 0
    accepted_rows: int = 0
    rejected_rows: int = 0
    duplicate_rows: int = 0
    rejections_by_reason: dict[str, int] = field(default_factory=dict)
    data_year: int | None = None
    data_date: str = ""

    def reject(self, reason: str) -> None:
        self.rejected_rows += 1
        self.rejections_by_reason[reason] = self.rejections_by_reason.get(reason, 0) + 1


def _parse_float(raw: Any) -> float | None:
    text = str(raw or "").strip().replace("\u00a0", "").replace(" ", "").replace(",", ".")
    if not text:
        return None
    try:
        value = float(text)
    except ValueError:
        return None
    return value


def _parse_int(raw: Any) -> int | None:
    value = _parse_float(raw)
    return int(round(value)) if value is not None else None


def _parse_date(raw: str) -> str:
    text = (raw or "").strip()
    if not text:
        return ""
    try:
        return datetime.strptime(text[:10], "%Y-%m-%d").date().isoformat()
    except ValueError:
        try:
            return datetime.strptime(text[:10], "%d/%m/%Y").date().isoformat()
        except ValueError:
            return ""


def _aggregate_mutation(rows: list[dict[str, str]]) -> DvfComparable:
    """Agrège les lignes d'une même mutation en un comparable unique et contrôlé."""
    first = rows[0]
    mutation_id = str(first.get("id_mutation") or "").strip()
    date_mutation = _parse_date(str(first.get("date_mutation") or ""))
    nature = str(first.get("nature_mutation") or "").strip()
    if nature.lower() not in ALLOWED_NATURE_MUTATIONS:
        raise ValueError("nature_mutation_non_vente")
    if not date_mutation:
        raise ValueError("date_mutation_invalide")

    price = next(
        (
            parsed
            for parsed in (_parse_int(row.get("valeur_fonciere")) for row in rows)
            if parsed is not None and parsed > 0
        ),
        None,
    )
    if price is None or price <= 0:
        raise ValueError("prix_absent")

    housing = [
        row for row in rows
        if str(row.get("type_local") or "").strip().lower() in HOUSING_TYPES
        and (_parse_float(row.get("surface_reelle_bati")) or 0) > 0
    ]
    if not housing:
        raise ValueError("aucun_lot_habitation")

    types = {str(row.get("type_local") or "").strip().lower() for row in housing}
    if len(types) > 1:
        raise ValueError("types_de_bien_melanges")

    property_type = "Appartement" if "appartement" in types else "Maison"
    surface = int(round(sum(_parse_float(row.get("surface_reelle_bati")) or 0.0 for row in housing)))
    if surface <= 0:
        raise ValueError("surface_absente")

    rooms = sum(_parse_int(row.get("nombre_pieces_principales")) or 0 for row in housing) or None
    land = max((_parse_float(row.get("surface_terrain")) or 0.0 for row in rows), default=0.0)

    lat = lon = None
    for row in rows:
        cand_lat = _parse_float(row.get("latitude"))
        cand_lon = _parse_float(row.get("longitude"))
        if cand_lat is not None and cand_lon is not None and -90 <= cand_lat <= 90 and -180 <= cand_lon <= 180:
            lat, lon = cand_lat, cand_lon
            break

    cadastral = sorted({str(row.get("id_parcelle") or "").strip() for row in rows if row.get("id_parcelle")})
    address_parts = [
        str(first.get("adresse_numero") or "").strip(),
        str(first.get("adresse_suffixe") or "").strip(),
        str(first.get("adresse_nom_voie") or "").strip(),
    ]
    address_label = " ".join(part for part in address_parts if part).strip() or None

    year = int(date_mutation[:4])
    validate_dvf_comparable(
        mutation_id=mutation_id,
        year=year,
        price_euro=price,
        surface_m2=surface,
    )

    return DvfComparable(
        mutation_id=mutation_id,
        date_mutation=date_mutation,
        year=year,
        price_euro=price,
        surface_m2=surface,
        property_type=property_type,
        distance_meters=0,
        latitude=lat,
        longitude=lon,
        source="dvf_geolocalisee_etalab" if (lat is not None and lon is not None) else "dvf_brute_etalab",
        data_kind="GEOLOCATED" if (lat is not None and lon is not None) else "OFFICIAL_IMPORTED",
        validation_status="VALIDATED" if (lat is not None and lon is not None) else "PARTIAL",
        source_url="",
        collected_at=datetime.now(timezone.utc).isoformat(),
        data_year=year,
        nature_mutation=nature,
        code_insee=str(first.get("code_commune") or "").strip(),
        code_postal=str(first.get("code_postal") or "").strip(),
        address_label=address_label,
        cadastral_refs="|".join(cadastral) or None,
        rooms=rooms,
        land_surface_m2=int(round(land)) if land > 0 else None,
    )


def parse_geo_dvf_csv(
    content: str,
    *,
    source_url: str = "",
    collected_at: str | None = None,
    max_rows: int | None = None,
) -> DvfParseResult:
    """Parse et agrège un CSV DVF officiel. Fonction pure (aucun accès réseau)."""
    result = DvfParseResult()
    reader = csv.DictReader(io.StringIO(content.lstrip("\ufeff")))
    grouped: dict[str, list[dict[str, str]]] = {}
    for row in reader:
        result.fetched_rows += 1
        mutation_id = str(row.get("id_mutation") or "").strip()
        if not mutation_id:
            result.reject("identifiant_mutation_absent")
            continue
        if mutation_id in grouped:
            result.duplicate_rows += 1
            grouped[mutation_id].append(row)
            continue
        grouped[mutation_id] = [row]
        if max_rows is not None and len(grouped) >= max_rows:
            break

    stamp = collected_at or datetime.now(timezone.utc).isoformat()
    years: list[int] = []
    for mutation_id, rows in grouped.items():
        try:
            comparable = _aggregate_mutation(rows)
        except ValueError as exc:
            result.reject(str(exc))
            continue
        comparable = replace(
            comparable,
            source_url=source_url,
            collected_at=stamp,
            mutation_id=mutation_id,
        )
        result.records.append(comparable)
        years.append(comparable.year)
        result.accepted_rows += 1

    if years:
        result.data_year = max(years)
        result.data_date = max(record.date_mutation for record in result.records)
    return result


def import_commune_year(
    *,
    code_insee: str,
    year: int,
    fetcher: Callable[[str], str] | None = None,
    max_rows: int | None = None,
) -> tuple[DvfParseResult, str]:
    """Télécharge et parse le millésime officiel d'une commune. Retourne (résultat, URL)."""
    url = resolve_commune_csv_url(code_insee, year)
    getter = fetcher or fetch_text
    content = getter(url)
    result = parse_geo_dvf_csv(content, source_url=url, max_rows=max_rows)
    return result, url


def iter_supported_years(reference_year: int | None = None) -> Iterable[int]:
    current = reference_year or datetime.now(timezone.utc).year
    # Les millésimes DVF publiés démarrent en 2014 (5 ans de rétention légale).
    return range(max(2014, current - 4), current + 1)
