from __future__ import annotations

from dataclasses import dataclass
import json
import time
from typing import Any, Callable
import urllib.error
import urllib.parse
import urllib.request

from app.core.security import InputSanitizer


# Dataset ADEME actif « DPE Logements existants (depuis juillet 2021) ».
# L'ancien identifiant `dpe-v2-logements-existants` renvoie HTTP 404 depuis la
# réorganisation du catalogue data-fair ; ses champs étaient accentués.
ADEME_DPE_DATASET_ID = "meg-83tjwtg8dyz4vv7h1dqe"
ADEME_DPE_DATASET_URL = (
    f"https://data.ademe.fr/data-fair/api/v1/datasets/{ADEME_DPE_DATASET_ID}/lines"
)

# Champs du dataset actif (snake_case) -> anciens libellés conservés en repli
# pour ne pas casser les transports/tests qui rejouent l'ancien schéma.
_FIELD_ALIASES: dict[str, tuple[str, ...]] = {
    "dpe_number": ("numero_dpe", "N°DPE"),
    "dpe_label": ("etiquette_dpe", "Etiquette_DPE"),
    "ges_label": ("etiquette_ges", "Etiquette_GES"),
    "conso": ("conso_5_usages_par_m2_ep", "Conso_5_usages_par_m²_é_primaire"),
    "emission": ("emission_ges_5_usages_par_m2", "Emission_GES_5_usages_par_m²"),
    "city": ("nom_commune_ban", "Nom__commune_(BAN)"),
    "postal_code": ("code_postal_ban", "Code_postal_(BAN)"),
    "surface": ("surface_habitable_logement", "Surface_habitable_logement"),
    "construction_year": ("annee_construction", "Année_construction"),
    "issued_date": ("date_etablissement_dpe", "Date_établissement_DPE"),
}


def _pick(row: dict[str, Any], field: str) -> Any:
    for key in _FIELD_ALIASES[field]:
        if row.get(key) is not None:
            return row[key]
    return None


@dataclass(frozen=True)
class AdemeDpeRecord:
    dpe_number: str
    dpe_label: str
    ges_label: str
    conso_kwh_m2_an: float | None
    emission_ges_kg_m2_an: float | None
    city: str
    postal_code: str
    surface_m2: float | None
    construction_year: int | None
    issued_date: str
    source: str = f"ADEME Open Data ({ADEME_DPE_DATASET_ID})"


class AdemeDpeService:
    """Connecteur officiel ADEME Open Data DPE avec cache mémoire TTL et fallback gracieux."""

    CACHE_TTL_SECONDS = 1800

    def __init__(self) -> None:
        self._cache: dict[str, tuple[float, list[AdemeDpeRecord]]] = {}

    def lookup(
        self,
        *,
        postal_code: str = "",
        city: str = "",
        dpe_number: str = "",
        limit: int = 5,
        transport: Callable[[str, float], tuple[int, dict[str, Any]]] | None = None,
    ) -> dict[str, Any]:
        clean_cp = InputSanitizer.sanitize_text(postal_code, 10)
        clean_city = InputSanitizer.sanitize_text(city, 80)
        clean_num = InputSanitizer.sanitize_text(dpe_number, 32).upper()
        if not (clean_cp or clean_city or clean_num):
            raise ValueError("Code postal, ville ou numéro ADEME requis.")

        cache_key = f"{clean_num}|{clean_cp}|{clean_city.lower()}|{limit}"
        cached = self._cache.get(cache_key)
        if cached and (time.monotonic() - cached[0]) <= self.CACHE_TTL_SECONDS:
            return {
                "source": "ADEME Open Data",
                "dataset": ADEME_DPE_DATASET_ID,
                "cached": True,
                "count": len(cached[1]),
                "latest_issued_date": max((r.issued_date for r in cached[1]), default=""),
                "records": [r.__dict__ for r in cached[1]],
            }

        qs_parts: list[str] = []
        if clean_num:
            qs_parts.append(f'numero_dpe:"{clean_num}"')
        if clean_cp:
            qs_parts.append(f'code_postal_ban:"{clean_cp}"')
        if clean_city:
            qs_parts.append(f'nom_commune_ban:"{clean_city}"')
        params = urllib.parse.urlencode(
            {
                "qs": " AND ".join(qs_parts),
                "size": max(1, min(15, int(limit))),
                "select": ",".join(
                    alias[0] for alias in _FIELD_ALIASES.values()
                ),
            }
        )
        url = f"{ADEME_DPE_DATASET_URL}?{params}"
        getter = transport or self._http_get_json
        try:
            code, payload = getter(url, 8.0)
            if code >= 400:
                return {
                    "source": "ADEME Open Data",
                    "dataset": ADEME_DPE_DATASET_ID,
                    "cached": False,
                    "reachable": False,
                    "count": 0,
                    "records": [],
                    "warning": f"API ADEME indisponible (HTTP {code}).",
                }
            rows = payload.get("results") or []
            records = [
                AdemeDpeRecord(
                    dpe_number=str(_pick(row, "dpe_number") or ""),
                    dpe_label=str(_pick(row, "dpe_label") or "N/C")[:1].upper(),
                    ges_label=str(_pick(row, "ges_label") or "N/C")[:1].upper(),
                    conso_kwh_m2_an=(
                        float(_pick(row, "conso"))
                        if _pick(row, "conso") is not None
                        else None
                    ),
                    emission_ges_kg_m2_an=(
                        float(_pick(row, "emission"))
                        if _pick(row, "emission") is not None
                        else None
                    ),
                    city=str(_pick(row, "city") or clean_city),
                    postal_code=str(_pick(row, "postal_code") or clean_cp),
                    surface_m2=(
                        float(_pick(row, "surface"))
                        if _pick(row, "surface") is not None
                        else None
                    ),
                    construction_year=(
                        int(_pick(row, "construction_year"))
                        if _pick(row, "construction_year") is not None
                        else None
                    ),
                    issued_date=str(_pick(row, "issued_date") or ""),
                )
                for row in rows
                if isinstance(row, dict)
            ]
            self._cache[cache_key] = (time.monotonic(), records)
            return {
                "source": "ADEME Open Data",
                "dataset": ADEME_DPE_DATASET_ID,
                "cached": False,
                "reachable": True,
                "count": len(records),
                "latest_issued_date": max((r.issued_date for r in records), default=""),
                "records": [r.__dict__ for r in records],
            }
        except Exception:
            return {
                "source": "ADEME Open Data",
                "dataset": ADEME_DPE_DATASET_ID,
                "cached": False,
                "reachable": False,
                "count": 0,
                "records": [],
                "warning": "Service ADEME temporairement injoignable.",
            }

    @staticmethod
    def _http_get_json(url: str, timeout_s: float) -> tuple[int, dict[str, Any]]:
        req = urllib.request.Request(
            url,
            headers={"Accept": "application/json", "User-Agent": "MontyImmo/3.0"},
            method="GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                raw = resp.read().decode("utf-8")
                return int(getattr(resp, "status", 200)), json.loads(raw) if raw else {}
        except urllib.error.HTTPError as err:
            return int(err.code), {}


ademe_dpe_service = AdemeDpeService()
