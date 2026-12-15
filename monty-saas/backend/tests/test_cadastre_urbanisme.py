from __future__ import annotations

import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import urllib.parse

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("JWT_SECRET", "cadastre-test-secret-0123456789abcdef")
os.environ.setdefault("ENVIRONMENT", "development")

from fastapi.testclient import TestClient  # noqa: E402

from app.api.v1 import cadastre_router  # noqa: E402
from app.domain.cadastre_urbanisme_service import (  # noqa: E402
    CadastreUrbanismeService,
)
from app.main import create_app  # noqa: E402

# Réponses réelles enregistrées depuis apicarto.ign.fr (Montpellier, 2026-12-12),
# tronquées aux propriétés utiles.
PARCEL_PAYLOAD = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {
                "numero": "0374",
                "section": "HL",
                "code_dep": "34",
                "nom_com": "Montpellier",
                "code_com": "172",
                "idu": "34172000HL0374",
                "contenance": 226,
                "code_insee": "34172",
            },
        }
    ],
}
MUNICIPALITY_PAYLOAD = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {
                "gid": 14359678,
                "insee": "34172",
                "name": "MONTPELLIER",
                "is_rnu": False,
            },
        }
    ],
}
ZONE_PAYLOAD = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {
                "gid": 4482427,
                "partition": "DU_243400017",
                "libelle": "UA 1-1-1",
                "libelong": "Tissu urbain de centralité de ville",
                "typezone": "U",
                "nomfic": "243400017_reglement_20260602.pdf#page=63",
                "datvalid": "20250716",
                "idurba": "243400017_PLUi_20260602",
            },
        }
    ],
}
PRESCRIPTION_PAYLOAD = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {
                "libelle": "SMS",
                "typepsc": "17",
                "stypepsc": "00",
                "nature": "",
                "nomfic": "243400017_reglement_20260602.pdf#page=41",
                "datvalid": "20250716",
            },
        }
    ],
}
SERVITUDE_PAYLOAD = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {
                "suptype": "ac1",
                "typeass": "Périmètre des abords",
                "nomass": "AC1_Fontaine-des-Trois-Graces-ID5CG4_abor",
                "modegeoass": "Zone tampon",
                "fichier": "AC1_Fontaine-des-Trois-Graces-ID5CG4_19631205_act.pdf",
            },
        }
    ],
}
EMPTY_PAYLOAD = {"type": "FeatureCollection", "features": []}


def _route(url: str) -> str:
    return urllib.parse.urlparse(url).path.rsplit("/", 1)[-1]


class FakeIgn:
    def __init__(
        self,
        *,
        parcel: dict | None = None,
        municipality: dict | None = None,
        zoning: dict | None = None,
        prescriptions: dict | None = None,
        servitudes: dict | None = None,
        status: int = 200,
    ) -> None:
        self.payloads = {
            "parcelle": PARCEL_PAYLOAD if parcel is None else parcel,
            "municipality": MUNICIPALITY_PAYLOAD if municipality is None else municipality,
            "zone-urba": ZONE_PAYLOAD if zoning is None else zoning,
            "prescription-surf": PRESCRIPTION_PAYLOAD
            if prescriptions is None
            else prescriptions,
            "assiette-sup-s": SERVITUDE_PAYLOAD if servitudes is None else servitudes,
        }
        self.status = status
        self.calls: list[str] = []

    def __call__(self, url: str, timeout: float) -> tuple[int, dict]:
        route = _route(url)
        self.calls.append(route)
        if self.status != 200:
            return self.status, {}
        return 200, self.payloads.get(route, EMPTY_PAYLOAD)


class CadastreUrbanismeServiceTests(unittest.TestCase):
    def test_real_ign_payloads_are_normalized_with_provenance(self) -> None:
        fake = FakeIgn()
        result = CadastreUrbanismeService(transport=fake).parcel_context(lat=43.6060, lon=3.8830)

        self.assertTrue(result["available"])
        self.assertFalse(result["partial"])
        self.assertFalse(result["cached"])
        self.assertEqual(result["municipality"]["code_insee"], "34172")
        self.assertEqual(result["municipality"]["name"], "MONTPELLIER")
        self.assertEqual(result["parcel"]["id"], "34172000HL0374")
        self.assertEqual(result["parcel"]["area_m2"], 226)
        self.assertEqual(result["parcel_status"], "FOUND")
        self.assertEqual(result["urbanism_status"], "ZONED")
        self.assertEqual(result["zoning"][0]["label"], "UA 1-1-1")
        self.assertEqual(result["zoning"][0]["valid_from"], "2025-07-16")
        self.assertEqual(result["prescriptions"][0]["label"], "SMS")
        self.assertEqual(result["servitudes"][0]["type"], "ac1")
        self.assertEqual(result["servitudes"][0]["category"], "Périmètre des abords")
        self.assertTrue(all(source["status"] == "OK" for source in result["sources"]))
        self.assertTrue(all(source["licence"].startswith("Licence Ouverte") for source in result["sources"]))
        self.assertTrue(all(source["retrieved_at"] for source in result["sources"]))
        self.assertGreaterEqual(len(result["limits"]), 4)
        self.assertIsNone(result["reason"])

    def test_point_outside_any_parcel_is_reported_not_invented(self) -> None:
        result = CadastreUrbanismeService(
            transport=FakeIgn(parcel=EMPTY_PAYLOAD)
        ).parcel_context(lat=43.6086, lon=3.8797)

        self.assertTrue(result["available"])
        self.assertIsNone(result["parcel"])
        self.assertEqual(result["parcel_status"], "NOT_FOUND")

    def test_rnu_commune_without_zone_is_labelled_rnu(self) -> None:
        municipality = {
            "type": "FeatureCollection",
            "features": [
                {"type": "Feature", "properties": {"insee": "01087", "name": "CHARIx", "is_rnu": True}}
            ],
        }
        result = CadastreUrbanismeService(
            transport=FakeIgn(municipality=municipality, zoning=EMPTY_PAYLOAD)
        ).parcel_context(lat=46.2022, lon=5.6757)

        self.assertEqual(result["urbanism_status"], "RNU")
        self.assertEqual(result["zoning"], [])

    def test_plu_commune_without_zone_is_not_claimed_constructible(self) -> None:
        result = CadastreUrbanismeService(
            transport=FakeIgn(zoning=EMPTY_PAYLOAD)
        ).parcel_context(lat=43.6060, lon=3.8830)

        self.assertEqual(result["urbanism_status"], "NOT_COVERED")
        self.assertEqual(result["zoning"], [])

    def test_http_200_empty_features_are_available_but_have_no_data(self) -> None:
        empty = EMPTY_PAYLOAD
        result = CadastreUrbanismeService(
            transport=FakeIgn(
                parcel=empty,
                municipality=empty,
                zoning=empty,
                prescriptions=empty,
                servitudes=empty,
            )
        ).parcel_context(lat=43.6060, lon=3.8830)

        self.assertTrue(result["available"], "HTTP 200 confirms the upstream services responded")
        self.assertFalse(result["has_data"], "empty FeatureCollections must not be presented as published data")
        self.assertFalse(result["partial"])
        self.assertIsNone(result["parcel"])
        self.assertEqual(result["zoning"], [])
        self.assertTrue(all(source["status"] == "OK" for source in result["sources"]))

    def test_upstream_failure_is_explicit_and_never_fabricates(self) -> None:
        result = CadastreUrbanismeService(
            transport=FakeIgn(status=503)
        ).parcel_context(lat=43.6060, lon=3.8830)

        self.assertFalse(result["available"])
        self.assertIsNone(result["parcel"])
        self.assertEqual(result["zoning"], [])
        self.assertEqual(result["prescriptions"], [])
        self.assertEqual(result["servitudes"], [])
        self.assertIsNone(result["municipality"])
        self.assertIn("indisponibles", result["reason"])
        self.assertTrue(all(source["status"] == "UNAVAILABLE" for source in result["sources"]))

    def test_transport_exception_is_contained(self) -> None:
        def broken(url: str, timeout: float) -> tuple[int, dict]:
            raise TimeoutError("upstream timeout")

        result = CadastreUrbanismeService(transport=broken).parcel_context(lat=43.6, lon=3.8)

        self.assertFalse(result["available"])
        self.assertIsNone(result["parcel"])

    def test_result_is_cached_and_flagged(self) -> None:
        fake = FakeIgn()
        service = CadastreUrbanismeService(transport=fake)
        first = service.parcel_context(lat=43.6060, lon=3.8830)
        calls_after_first = len(fake.calls)
        second = service.parcel_context(lat=43.6060, lon=3.8830)

        self.assertFalse(first["cached"])
        self.assertTrue(second["cached"])
        self.assertEqual(len(fake.calls), calls_after_first)
        self.assertEqual(second["parcel"]["id"], first["parcel"]["id"])

    def test_invalid_coordinates_are_rejected(self) -> None:
        service = CadastreUrbanismeService(transport=FakeIgn())
        with self.assertRaises(ValueError):
            service.parcel_context(lat=200.0, lon=3.8)
        with self.assertRaises(ValueError):
            service.parcel_context(lat=43.6, lon=300.0)


class CadastreUrbanismeEndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._env_backup = {
            key: os.environ.get(key)
            for key in ("ENVIRONMENT", "ENABLE_DEV_AUTH", "JWT_SECRET", "DATABASE_URL")
        }
        os.environ["ENVIRONMENT"] = "development"
        os.environ["ENABLE_DEV_AUTH"] = "true"
        os.environ["JWT_SECRET"] = "cadastre-endpoint-secret-0123456789abcdef"
        os.environ.pop("DATABASE_URL", None)
        cls.client = TestClient(create_app(), raise_server_exceptions=False)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.client.__exit__(None, None, None)
        for key, value in cls._env_backup.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def test_endpoint_returns_real_structure(self) -> None:
        with patch.object(
            cadastre_router,
            "_service",
            CadastreUrbanismeService(transport=FakeIgn()),
        ):
            response = self.client.get("/api/v1/geo/parcel-context?lat=43.6060&lon=3.8830")
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertTrue(body["available"])
        self.assertEqual(body["parcel"]["id"], "34172000HL0374")
        self.assertEqual(body["sources"][0]["name"], "Cadastre (IGN APICarto PCI)")

    def test_endpoint_rejects_out_of_range_coordinates(self) -> None:
        response = self.client.get("/api/v1/geo/parcel-context?lat=200&lon=3.8")
        self.assertEqual(response.status_code, 422)

    def test_endpoint_reports_upstream_outage_without_error(self) -> None:
        with patch.object(
            cadastre_router,
            "_service",
            CadastreUrbanismeService(transport=FakeIgn(status=503)),
        ):
            response = self.client.get("/api/v1/geo/parcel-context?lat=43.6&lon=3.8")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertFalse(response.json()["available"])


@unittest.skipUnless(
    os.environ.get("MONTY_LIVE_IGN") == "1",
    "Test live IGN désactivé (définir MONTY_LIVE_IGN=1).",
)
class LiveIgnSmokeTests(unittest.TestCase):
    """Preuve de bout en bout contre le service public IGN (opt-in, réseau requis)."""

    def test_live_montpellier_returns_a_real_parcel_and_zone(self) -> None:
        result = CadastreUrbanismeService().parcel_context(lat=43.6060, lon=3.8830)

        self.assertTrue(result["available"])
        self.assertEqual(result["municipality"]["code_insee"], "34172")
        self.assertIsNotNone(result["parcel"])
        self.assertTrue(result["parcel"]["id"].startswith("34172"))
        self.assertGreater(result["parcel"]["area_m2"] or 0, 0)
        self.assertTrue(all(source["retrieved_at"] for source in result["sources"]))


if __name__ == "__main__":
    unittest.main()
