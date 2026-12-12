"""Connecteur officiel ADEME Open Data — DPE logements existants.

Un DPE n'est déclaré « vérifié pour ce bien » que si le numéro ADEME correspond, ou si
l'adresse, la surface et le type de logement concordent. Une recherche par code postal
renvoie uniquement des diagnostics *candidats du secteur*, jamais un DPE attribué au bien.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import json
import re
import time
from typing import Any, Callable
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

from app.core.security import InputSanitizer


# Dataset officiel « DPE Logements existants (depuis juillet 2021) ».
ADEME_DPE_DATASET_ID = "meg-83tjwtg8dyz4vv7h1dqe"
ADEME_DPE_DATASET_URL = (
    f"https://data.ademe.fr/data-fair/api/v1/datasets/{ADEME_DPE_DATASET_ID}/lines"
)
ADEME_DPE_DOC_URL = (
    "https://www.data.gouv.fr/fr/datasets/dpe-v2-logements-existants/"
)

DPE_SELECT_FIELDS = (
    "numero_dpe",
    "etiquette_dpe",
    "etiquette_ges",
    "conso_5_usages_par_m2_ep",
    "emission_ges_5_usages_par_m2",
    "nom_commune_ban",
    "code_postal_ban",
    "code_insee_ban",
    "surface_habitable_logement",
    "annee_construction",
    "date_etablissement_dpe",
    "adresse_ban",
    "type_batiment",
    "score_ban",
    "statut_geocodage",
)

MATCH_LEVELS = {
    "verified_number": "Numéro DPE ADEME correspondant exactement",
    "verified_address": "Adresse, surface et type de logement concordants",
    "probable_address": "Adresse proche et surface cohérente — à confirmer",
    "candidates_only": "Diagnostics candidats du secteur — non attribués à ce bien",
    "not_found": "Aucun diagnostic ADEME trouvé",
    "unavailable": "Source ADEME indisponible",
}


@dataclass(frozen=True)
class AdemeDpeRecord:
    dpe_number: str
    dpe_label: str
    ges_label: str
    conso_kwh_m2_an: float | None
    emission_ges_kg_m2_an: float | None
    city: str
    postal_code: str
    code_insee: str
    surface_m2: float | None
    construction_year: int | None
    issued_date: str
    address: str
    building_type: str
    geocoding_score: float | None
    source: str = "ADEME Open Data (DPE Logements existants depuis 2021)"
    source_url: str = ADEME_DPE_DOC_URL


@dataclass
class DpeCandidateMatch:
    record: AdemeDpeRecord
    address_score: float
    surface_delta_ratio: float | None
    type_match: bool
    match_level: str


def _strip_accents(text: str) -> str:
    return "".join(
        char for char in unicodedata.normalize("NFD", text) if unicodedata.category(char) != "Mn"
    )


def _normalize_address(address: str) -> tuple[set[str], str]:
    cleaned = _strip_accents((address or "").lower())
    cleaned = re.sub(r"[^a-z0-9 ]+", " ", cleaned)
    tokens = [token for token in cleaned.split() if len(token) > 1]
    street_number = next((token for token in tokens if token.isdigit()), "")
    return set(tokens), street_number


def address_similarity(left: str, right: str) -> float:
    """Similarité 0..1 fondée sur les tokens d'adresse et le numéro de voie."""
    left_tokens, left_number = _normalize_address(left)
    right_tokens, right_number = _normalize_address(right)
    if not left_tokens or not right_tokens:
        return 0.0
    intersection = left_tokens & right_tokens
    union = left_tokens | right_tokens
    jaccard = len(intersection) / len(union)
    number_bonus = 0.0
    if left_number and right_number:
        number_bonus = 0.15 if left_number == right_number else -0.15
    return max(0.0, min(1.0, jaccard + number_bonus))


class AdemeDpeService:
    """Connecteur ADEME avec cache TTL court (accélérateur uniquement, jamais source de vérité)."""

    CACHE_TTL_SECONDS = 1800

    def __init__(self) -> None:
        self._cache: dict[str, tuple[float, list[AdemeDpeRecord]]] = {}

    def lookup(
        self,
        *,
        postal_code: str = "",
        city: str = "",
        dpe_number: str = "",
        address: str = "",
        surface_m2: float | None = None,
        property_kind: str = "",
        limit: int = 5,
        transport: Callable[[str, float], tuple[int, dict[str, Any]]] | None = None,
    ) -> dict[str, Any]:
        clean_cp = InputSanitizer.sanitize_text(postal_code, 10)
        clean_city = InputSanitizer.sanitize_text(city, 80)
        clean_num = InputSanitizer.sanitize_text(dpe_number, 32).upper()
        clean_address = InputSanitizer.sanitize_text(address, 180)
        if not (clean_cp or clean_city or clean_num):
            raise ValueError("Code postal, ville ou numéro ADEME requis.")
        if clean_num and not re.fullmatch(r"[0-9A-Z]{8,20}", clean_num):
            raise ValueError("Numéro ADEME invalide.")

        cache_key = f"{clean_num}|{clean_cp}|{clean_city.lower()}|{clean_address.lower()}|{surface_m2}|{property_kind}|{limit}"
        cached = self._cache.get(cache_key)
        if cached and (time.monotonic() - cached[0]) <= self.CACHE_TTL_SECONDS:
            return self._build_response(
                cached[1],
                cached=True,
                dpe_number=clean_num,
                address=clean_address,
                surface_m2=surface_m2,
                property_kind=property_kind,
                limit=limit,
            )

        params = self._build_query(
            dpe_number=clean_num,
            postal_code=clean_cp,
            city=clean_city,
            limit=limit,
        )
        url = f"{ADEME_DPE_DATASET_URL}?{params}"
        getter = transport or self._http_get_json
        try:
            code, payload = getter(url, 10.0)
        except Exception:
            return self._unavailable_response("Service ADEME temporairement injoignable.")

        if code >= 400:
            return self._unavailable_response(f"API ADEME indisponible (HTTP {code}).")

        rows = payload.get("results") or []
        records = [self._to_record(row) for row in rows if isinstance(row, dict)]
        self._cache[cache_key] = (time.monotonic(), records)
        return self._build_response(
            records,
            cached=False,
            dpe_number=clean_num,
            address=clean_address,
            surface_m2=surface_m2,
            property_kind=property_kind,
            limit=limit,
        )

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _build_query(*, dpe_number: str, postal_code: str, city: str, limit: int) -> str:
        parts: list[str] = []
        if dpe_number:
            parts.append(f'numero_dpe:"{dpe_number}"')
        if postal_code:
            parts.append(f'code_postal_ban:"{postal_code}"')
        if city:
            parts.append(f'nom_commune_ban:"{city}"')
        size = 1 if dpe_number else max(5, min(60, int(limit) * 6))
        return urllib.parse.urlencode(
            {
                "qs": " AND ".join(parts),
                "size": size,
                "select": ",".join(DPE_SELECT_FIELDS),
            }
        )

    @staticmethod
    def _to_record(row: dict[str, Any]) -> AdemeDpeRecord:
        def _float(key: str) -> float | None:
            value = row.get(key)
            return float(value) if value not in (None, "") else None

        def _int(key: str) -> int | None:
            value = row.get(key)
            return int(float(value)) if value not in (None, "") else None

        return AdemeDpeRecord(
            dpe_number=str(row.get("numero_dpe") or ""),
            dpe_label=str(row.get("etiquette_dpe") or "N/C")[:1].upper(),
            ges_label=str(row.get("etiquette_ges") or "N/C")[:1].upper(),
            conso_kwh_m2_an=_float("conso_5_usages_par_m2_ep"),
            emission_ges_kg_m2_an=_float("emission_ges_5_usages_par_m2"),
            city=str(row.get("nom_commune_ban") or ""),
            postal_code=str(row.get("code_postal_ban") or ""),
            code_insee=str(row.get("code_insee_ban") or ""),
            surface_m2=_float("surface_habitable_logement"),
            construction_year=_int("annee_construction"),
            issued_date=str(row.get("date_etablissement_dpe") or ""),
            address=str(row.get("adresse_ban") or ""),
            building_type=str(row.get("type_batiment") or ""),
            geocoding_score=_float("score_ban"),
        )

    def _build_response(
        self,
        records: list[AdemeDpeRecord],
        *,
        cached: bool,
        dpe_number: str,
        address: str,
        surface_m2: float | None,
        property_kind: str,
        limit: int,
    ) -> dict[str, Any]:
        matches = [self._score(record, address, surface_m2, property_kind) for record in records]
        matches.sort(
            key=lambda match: (
                {"verified_number": 0, "verified_address": 1, "probable_address": 2, "candidates_only": 3}.get(
                    match.match_level, 4
                ),
                -match.address_score,
            )
        )
        if dpe_number:
            exact = [match for match in matches if match.record.dpe_number.upper() == dpe_number]
            if exact:
                matches = exact
                overall = "verified_number"
            else:
                overall = "not_found"
        elif matches and matches[0].match_level in {"verified_address", "probable_address"}:
            overall = matches[0].match_level
        elif matches:
            overall = "candidates_only"
        else:
            overall = "not_found"

        selected = matches[: max(1, int(limit))]
        return {
            "source": "ADEME Open Data",
            "source_url": ADEME_DPE_DOC_URL,
            "dataset_id": ADEME_DPE_DATASET_ID,
            "cached": cached,
            "reachable": True,
            "match_status": overall,
            "match_label": MATCH_LEVELS[overall],
            "is_verified_for_property": overall in {"verified_number", "verified_address"},
            "verification_notes": self._verification_notes(overall, address, surface_m2),
            "count": len(selected),
            "records": [
                {
                    **match.record.__dict__,
                    "property_match": {
                        "address_score": round(match.address_score, 3),
                        "surface_delta_ratio": match.surface_delta_ratio,
                        "type_match": match.type_match,
                        "match_level": match.match_level,
                        "match_label": MATCH_LEVELS[match.match_level],
                    },
                }
                for match in selected
            ],
        }

    def _score(
        self,
        record: AdemeDpeRecord,
        address: str,
        surface_m2: float | None,
        property_kind: str,
    ) -> DpeCandidateMatch:
        address_score = address_similarity(address, record.address) if address else 0.0
        surface_delta = None
        if surface_m2 and record.surface_m2:
            surface_delta = round(abs(record.surface_m2 - surface_m2) / surface_m2, 3)
        expected_type = (property_kind or "").strip().lower()
        type_match = (
            True
            if not expected_type or not record.building_type
            else expected_type in record.building_type.lower() or record.building_type.lower() in expected_type
        )

        level = "candidates_only"
        if address and address_score >= 0.75 and type_match and (surface_delta is None or surface_delta <= 0.15):
            level = "verified_address"
        elif address and address_score >= 0.55 and type_match and (surface_delta is None or surface_delta <= 0.25):
            level = "probable_address"
        return DpeCandidateMatch(
            record=record,
            address_score=address_score,
            surface_delta_ratio=surface_delta,
            type_match=type_match,
            match_level=level,
        )

    @staticmethod
    def _verification_notes(overall: str, address: str, surface_m2: float | None) -> list[str]:
        notes: list[str] = []
        if overall == "verified_number":
            notes.append("Le numéro DPE ADEME a été retrouvé : le diagnostic est rattaché au bien.")
        elif overall == "verified_address":
            notes.append("Adresse, surface et type de logement concordent : rattachement considéré comme vérifié.")
        elif overall == "probable_address":
            notes.append("Correspondance probable : à confirmer avec le numéro DPE du diagnostic remis au client.")
        elif overall == "candidates_only":
            notes.append(
                "Aucun rattachement fiable : ces diagnostics sont des candidats du secteur, "
                "ils ne constituent pas le DPE vérifié du bien."
            )
        else:
            notes.append("Aucun diagnostic correspondant n'a été trouvé dans la base ADEME.")
        if not address:
            notes.append("Aucune adresse fournie : impossible de vérifier le rattachement du DPE au bien.")
        if surface_m2 is None:
            notes.append("Surface non fournie : le contrôle de cohérence surfacique n'a pas pu être effectué.")
        return notes

    @staticmethod
    def _unavailable_response(warning: str) -> dict[str, Any]:
        return {
            "source": "ADEME Open Data",
            "source_url": ADEME_DPE_DOC_URL,
            "dataset_id": ADEME_DPE_DATASET_ID,
            "cached": False,
            "reachable": False,
            "match_status": "unavailable",
            "match_label": MATCH_LEVELS["unavailable"],
            "is_verified_for_property": False,
            "verification_notes": [warning, "Aucune donnée ADEME n'est affichée tant que la source est indisponible."],
            "count": 0,
            "records": [],
            "warning": warning,
        }

    @staticmethod
    def _http_get_json(url: str, timeout_s: float) -> tuple[int, dict[str, Any]]:
        req = urllib.request.Request(
            url,
            headers={"Accept": "application/json", "User-Agent": "MontyImmo/3.1"},
            method="GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                raw = resp.read().decode("utf-8")
                return int(getattr(resp, "status", 200)), json.loads(raw) if raw else {}
        except urllib.error.HTTPError as err:
            return int(err.code), {}


ademe_dpe_service = AdemeDpeService()
