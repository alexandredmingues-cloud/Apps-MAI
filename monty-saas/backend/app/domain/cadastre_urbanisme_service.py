from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import time
from typing import Any, Callable
import urllib.error
import urllib.parse
import urllib.request


CADASTRE_PARCEL_URL = "https://apicarto.ign.fr/api/cadastre/parcelle"
GPU_MUNICIPALITY_URL = "https://apicarto.ign.fr/api/gpu/municipality"
GPU_ZONE_URL = "https://apicarto.ign.fr/api/gpu/zone-urba"
GPU_PRESCRIPTION_URL = "https://apicarto.ign.fr/api/gpu/prescription-surf"
GPU_SERVITUDE_URL = "https://apicarto.ign.fr/api/gpu/assiette-sup-s"

SOURCE_LICENCE = "Licence Ouverte 2.0 (Etalab)"
PARCEL_LIMIT_NOTE = (
    "Le cadastre IGN (PCI) couvre le territoire français. Un point situé sur une voie publique, "
    "une emprise non cadastrée ou hors couverture ne renvoie aucune parcelle."
)
URBANISM_LIMIT_NOTE = (
    "Le Géoportail de l'urbanisme ne publie que les documents transmis par les collectivités. "
    "L'absence de zone ne signifie jamais que le terrain est constructible."
)
AUTHORITY_LIMIT_NOTE = (
    "Prescriptions et servitudes sont indicatives et peuvent être incomplètes : seul un certificat "
    "d'urbanisme délivré par la mairie fait foi."
)
NO_INVENTION_NOTE = (
    "Données restituées telles que publiées par l'IGN, sans recalcul, complément ni estimation par MON-AGENT."
)

Transport = Callable[[str, float], tuple[int, dict[str, Any]]]


def _http_get_json(url: str, timeout: float) -> tuple[int, dict[str, Any]]:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "MON-AGENT/1.0 (cadastre-urbanisme; contact@monty.fr)",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(2_000_000)
            payload = json.loads(raw.decode("utf-8"))
            return int(response.status), payload if isinstance(payload, dict) else {}
    except urllib.error.HTTPError as exc:
        return int(exc.code), {}
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError, ValueError):
        return 0, {}


def _with_geom(base_url: str, geom: str) -> str:
    return f"{base_url}?{urllib.parse.urlencode({'geom': geom})}"


def _text(value: Any, limit: int = 240) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())[:limit]


def _int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _iso_date(value: Any) -> str | None:
    text = _text(value, 16)
    if len(text) == 8 and text.isdigit():
        return f"{text[0:4]}-{text[4:6]}-{text[6:8]}"
    return text or None


def _features(payload: dict[str, Any]) -> list[dict[str, Any]]:
    raw = payload.get("features")
    if not isinstance(raw, list):
        return []
    return [item for item in raw if isinstance(item, dict)]


def _props(feature: dict[str, Any]) -> dict[str, Any]:
    props = feature.get("properties")
    return props if isinstance(props, dict) else {}


def _source(name: str, url: str, status: str, retrieved_at: str) -> dict[str, Any]:
    return {
        "name": name,
        "url": url,
        "licence": SOURCE_LICENCE,
        "retrieved_at": retrieved_at,
        "status": status,
    }


class CadastreUrbanismeService:
    """Connecteur direct IGN APICarto (cadastre PCI + Géoportail de l'urbanisme).

    Aucune donnée n'est inventée : chaque bloc expose sa source, sa date de consultation
    et un statut explicite (FOUND / NOT_FOUND / RNU / NOT_COVERED / UNAVAILABLE).
    """

    CACHE_TTL_SECONDS = 24 * 3600
    MAX_CACHE_ENTRIES = 512
    TIMEOUT_SECONDS = 8.0

    def __init__(self, transport: Transport | None = None) -> None:
        self._transport = transport or _http_get_json
        self._cache: dict[str, tuple[float, dict[str, Any]]] = {}

    def parcel_context(self, *, lat: float, lon: float) -> dict[str, Any]:
        if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
            raise ValueError("Coordonnées hors limites (latitude -90..90, longitude -180..180).")

        cache_key = f"{lat:.5f},{lon:.5f}"
        cached = self._cache.get(cache_key)
        if cached and (time.monotonic() - cached[0]) <= self.CACHE_TTL_SECONDS:
            result = json.loads(json.dumps(cached[1]))
            result["cached"] = True
            return result

        geom = json.dumps(
            {"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]},
            separators=(",", ":"),
        )
        endpoints = {
            "municipality": GPU_MUNICIPALITY_URL,
            "parcel": CADASTRE_PARCEL_URL,
            "zoning": GPU_ZONE_URL,
            "prescriptions": GPU_PRESCRIPTION_URL,
            "servitudes": GPU_SERVITUDE_URL,
        }
        with ThreadPoolExecutor(max_workers=len(endpoints)) as pool:
            futures = {
                name: pool.submit(self._fetch, url, geom) for name, url in endpoints.items()
            }
            payloads = {name: future.result() for name, future in futures.items()}

        retrieved_at = datetime.now(timezone.utc).isoformat()
        result = self._build_result(lat, lon, payloads, retrieved_at)
        if result["available"]:
            self._store_cache(cache_key, result)
        return result

    def _fetch(self, url: str, geom: str) -> tuple[str, dict[str, Any]]:
        try:
            status_code, payload = self._transport(_with_geom(url, geom), self.TIMEOUT_SECONDS)
        except Exception:
            return "UNAVAILABLE", {}
        if status_code != 200:
            return "UNAVAILABLE", {}
        return "OK", payload

    def _store_cache(self, key: str, result: dict[str, Any]) -> None:
        if len(self._cache) >= self.MAX_CACHE_ENTRIES:
            oldest = min(self._cache.items(), key=lambda item: item[1][0])[0]
            self._cache.pop(oldest, None)
        self._cache[key] = (time.monotonic(), result)

    def _build_result(
        self,
        lat: float,
        lon: float,
        payloads: dict[str, tuple[str, dict[str, Any]]],
        retrieved_at: str,
    ) -> dict[str, Any]:
        municipality_status, municipality_payload = payloads["municipality"]
        parcel_status, parcel_payload = payloads["parcel"]
        zoning_status, zoning_payload = payloads["zoning"]
        prescription_status, prescription_payload = payloads["prescriptions"]
        servitude_status, servitude_payload = payloads["servitudes"]

        municipality = self._normalize_municipality(municipality_status, municipality_payload)
        parcel, parcel_outcome = self._normalize_parcel(parcel_status, parcel_payload)
        zoning, urbanism_outcome = self._normalize_zoning(
            zoning_status, zoning_payload, municipality
        )
        prescriptions = self._normalize_prescriptions(prescription_status, prescription_payload)
        servitudes = self._normalize_servitudes(servitude_status, servitude_payload)

        statuses = [municipality_status, parcel_status, zoning_status, prescription_status, servitude_status]
        available = any(status == "OK" for status in statuses)
        has_data = bool(municipality or parcel or zoning or prescriptions or servitudes)
        partial = available and any(status != "OK" for status in statuses)

        sources = [
            _source("Cadastre (IGN APICarto PCI)", CADASTRE_PARCEL_URL, parcel_status, retrieved_at),
            _source("Commune (IGN APICarto GPU)", GPU_MUNICIPALITY_URL, municipality_status, retrieved_at),
            _source("Zonage d'urbanisme (IGN GPU)", GPU_ZONE_URL, zoning_status, retrieved_at),
            _source("Prescriptions d'urbanisme (IGN GPU)", GPU_PRESCRIPTION_URL, prescription_status, retrieved_at),
            _source("Servitudes d'utilité publique (IGN GPU)", GPU_SERVITUDE_URL, servitude_status, retrieved_at),
        ]

        return {
            "available": available,
            "has_data": has_data,
            "partial": partial,
            "cached": False,
            "location": {"lat": lat, "lon": lon},
            "municipality": municipality,
            "parcel": parcel,
            "parcel_status": parcel_outcome,
            "zoning": zoning,
            "urbanism_status": urbanism_outcome,
            "prescriptions": prescriptions,
            "servitudes": servitudes,
            "sources": sources,
            "limits": [PARCEL_LIMIT_NOTE, URBANISM_LIMIT_NOTE, AUTHORITY_LIMIT_NOTE, NO_INVENTION_NOTE],
            "reason": None
            if available
            else "Services IGN indisponibles (cadastre et urbanisme). Aucune donnée n'est affichée.",
        }

    def _normalize_municipality(
        self, status: str, payload: dict[str, Any]
    ) -> dict[str, Any] | None:
        if status != "OK":
            return None
        features = _features(payload)
        if not features:
            return None
        props = _props(features[0])
        is_rnu = props.get("is_rnu")
        return {
            "code_insee": _text(props.get("insee"), 8) or None,
            "name": _text(props.get("name"), 120) or None,
            "has_local_urban_plan": (not bool(is_rnu)) if isinstance(is_rnu, bool) else None,
        }

    def _normalize_parcel(
        self, status: str, payload: dict[str, Any]
    ) -> tuple[dict[str, Any] | None, str]:
        if status != "OK":
            return None, "UNAVAILABLE"
        features = _features(payload)
        if not features:
            return None, "NOT_FOUND"
        props = _props(features[0])
        return (
            {
                "id": _text(props.get("idu"), 32) or None,
                "section": _text(props.get("section"), 8) or None,
                "number": _text(props.get("numero"), 8) or None,
                "commune": _text(props.get("nom_com"), 120) or None,
                "code_insee": _text(props.get("code_insee"), 8) or None,
                "area_m2": _int(props.get("contenance")),
            },
            "FOUND",
        )

    def _normalize_zoning(
        self,
        status: str,
        payload: dict[str, Any],
        municipality: dict[str, Any] | None,
    ) -> tuple[list[dict[str, Any]], str]:
        if status != "OK":
            return [], "UNAVAILABLE"
        features = _features(payload)
        if not features:
            if municipality and municipality.get("has_local_urban_plan") is False:
                return [], "RNU"
            return [], "NOT_COVERED"
        zones: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()
        for feature in features[:12]:
            props = _props(feature)
            label = _text(props.get("libelle"), 80)
            document = _text(props.get("idurba"), 80)
            key = (label, document)
            if not label or key in seen:
                continue
            seen.add(key)
            zones.append(
                {
                    "label": label,
                    "description": _text(props.get("libelong"), 240) or None,
                    "type": _text(props.get("typezone"), 8) or None,
                    "document_id": document or None,
                    "valid_from": _iso_date(props.get("datvalid")),
                    "regulation_reference": _text(props.get("nomfic"), 200) or None,
                }
            )
        return zones, "ZONED"

    def _normalize_prescriptions(
        self, status: str, payload: dict[str, Any]
    ) -> list[dict[str, Any]]:
        if status != "OK":
            return []
        items: list[dict[str, Any]] = []
        seen: set[tuple[str, str, str]] = set()
        for feature in _features(payload)[:20]:
            props = _props(feature)
            label = _text(props.get("libelle"), 120)
            type_code = _text(props.get("typepsc"), 8)
            subtype_code = _text(props.get("stypepsc"), 8)
            key = (label, type_code, subtype_code)
            if not label or key in seen:
                continue
            seen.add(key)
            items.append(
                {
                    "label": label,
                    "type_code": type_code or None,
                    "subtype_code": subtype_code or None,
                    "nature": _text(props.get("nature"), 120) or None,
                    "document": _text(props.get("nomfic"), 200) or None,
                    "valid_from": _iso_date(props.get("datvalid")),
                }
            )
        return items

    def _normalize_servitudes(
        self, status: str, payload: dict[str, Any]
    ) -> list[dict[str, Any]]:
        if status != "OK":
            return []
        items: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()
        for feature in _features(payload)[:20]:
            props = _props(feature)
            type_code = _text(props.get("suptype"), 16)
            category = _text(props.get("typeass"), 160)
            name = _text(props.get("nomass"), 160)
            key = (type_code, name or category)
            if not (type_code or category or name) or key in seen:
                continue
            seen.add(key)
            items.append(
                {
                    "type": type_code or None,
                    "category": category or None,
                    "name": name or None,
                    "geometry_mode": _text(props.get("modegeoass"), 80) or None,
                    "document": _text(props.get("fichier"), 200) or None,
                }
            )
        return items
