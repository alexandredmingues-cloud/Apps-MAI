"""Connecteur ADEME DPE : dataset data-fair actif et contrat de sortie.

Défaut reproduit avant correction (30/11/2026) : l'URL codée en dur visait
`dpe-v2-logements-existants`, dataset retiré du catalogue data-fair. Appel réel
=> HTTP 404, `reachable: False`, `count: 0`, donc aucun diagnostic DPE exploitable.
Ces tests verrouillent l'identifiant actif, le schéma de champs et la provenance
sans aucun appel réseau.
"""

from __future__ import annotations

import unittest
from urllib.parse import parse_qs, urlparse

from app.domain.ademe_dpe_service import (
    ADEME_DPE_DATASET_ID,
    ADEME_DPE_DATASET_URL,
    AdemeDpeService,
)

ACTIVE_DATASET_ID = "meg-83tjwtg8dyz4vv7h1dqe"

NEW_SCHEMA_ROW = {
    "numero_dpe": "2669E0081199X",
    "etiquette_dpe": "E",
    "etiquette_ges": "B",
    "conso_5_usages_par_m2_ep": 272,
    "emission_ges_5_usages_par_m2": 12.5,
    "nom_commune_ban": "Lyon",
    "code_postal_ban": "69003",
    "surface_habitable_logement": 73.9,
    "annee_construction": 1975,
    "date_etablissement_dpe": "2026-01-12",
}


class AdemeDpeDatasetRepairTests(unittest.TestCase):
    def test_dataset_id_targets_active_catalog_entry(self) -> None:
        self.assertEqual(ADEME_DPE_DATASET_ID, ACTIVE_DATASET_ID)
        self.assertIn(ACTIVE_DATASET_ID, ADEME_DPE_DATASET_URL)
        self.assertNotIn("dpe-v2-logements-existants", ADEME_DPE_DATASET_URL)

    def test_query_uses_active_dataset_field_names(self) -> None:
        captured: dict[str, str] = {}

        def transport(url: str, timeout: float) -> tuple[int, dict]:
            captured["url"] = url
            return 200, {"results": []}

        AdemeDpeService().lookup(
            postal_code="69003",
            city="Lyon",
            dpe_number="2669e0081199x",
            transport=transport,
        )

        parsed = urlparse(captured["url"])
        self.assertEqual(
            f"{parsed.scheme}://{parsed.netloc}{parsed.path}", ADEME_DPE_DATASET_URL
        )
        query = parse_qs(parsed.query)
        self.assertIn('code_postal_ban:"69003"', query["qs"][0])
        self.assertIn('nom_commune_ban:"Lyon"', query["qs"][0])
        self.assertIn('numero_dpe:"2669E0081199X"', query["qs"][0])
        selected = query["select"][0].split(",")
        for field in (
            "numero_dpe",
            "etiquette_dpe",
            "etiquette_ges",
            "conso_5_usages_par_m2_ep",
            "emission_ges_5_usages_par_m2",
            "code_postal_ban",
            "nom_commune_ban",
            "date_etablissement_dpe",
        ):
            self.assertIn(field, selected)

    def test_new_schema_payload_is_mapped_with_provenance(self) -> None:
        service = AdemeDpeService()
        result = service.lookup(
            postal_code="69003", transport=lambda url, timeout: (200, {"results": [NEW_SCHEMA_ROW]})
        )

        self.assertTrue(result["reachable"])
        self.assertFalse(result["cached"])
        self.assertEqual(result["dataset"], ACTIVE_DATASET_ID)
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["latest_issued_date"], "2026-01-12")
        record = result["records"][0]
        self.assertEqual(record["dpe_number"], "2669E0081199X")
        self.assertEqual(record["dpe_label"], "E")
        self.assertEqual(record["ges_label"], "B")
        self.assertEqual(record["conso_kwh_m2_an"], 272.0)
        self.assertEqual(record["emission_ges_kg_m2_an"], 12.5)
        self.assertEqual(record["city"], "Lyon")
        self.assertEqual(record["postal_code"], "69003")
        self.assertEqual(record["surface_m2"], 73.9)
        self.assertEqual(record["construction_year"], 1975)
        self.assertEqual(record["issued_date"], "2026-01-12")
        self.assertIn(ACTIVE_DATASET_ID, record["source"])

    def test_legacy_schema_payload_still_supported(self) -> None:
        legacy_row = {
            "N°DPE": "2434E0012345X",
            "Etiquette_DPE": "B",
            "Etiquette_GES": "A",
            "Conso_5_usages_par_m²_é_primaire": 82.0,
            "Emission_GES_5_usages_par_m²": 3.2,
            "Nom__commune_(BAN)": "Montpellier",
            "Code_postal_(BAN)": "34000",
            "Surface_habitable_logement": 78.0,
            "Année_construction": 2018,
            "Date_établissement_DPE": "2025-09-14",
        }
        result = AdemeDpeService().lookup(
            postal_code="34000", transport=lambda url, timeout: (200, {"results": [legacy_row]})
        )

        self.assertEqual(result["count"], 1)
        record = result["records"][0]
        self.assertEqual(record["dpe_number"], "2434E0012345X")
        self.assertEqual(record["dpe_label"], "B")
        self.assertEqual(record["ges_label"], "A")
        self.assertEqual(record["conso_kwh_m2_an"], 82.0)
        self.assertEqual(record["emission_ges_kg_m2_an"], 3.2)
        self.assertEqual(record["city"], "Montpellier")
        self.assertEqual(record["postal_code"], "34000")
        self.assertEqual(record["surface_m2"], 78.0)
        self.assertEqual(record["construction_year"], 2018)
        self.assertEqual(record["issued_date"], "2025-09-14")

    def test_http_404_is_reported_and_not_cached(self) -> None:
        service = AdemeDpeService()
        calls = 0

        def not_found(url: str, timeout: float) -> tuple[int, dict]:
            nonlocal calls
            calls += 1
            return 404, {}

        first = service.lookup(postal_code="69003", transport=not_found)
        second = service.lookup(postal_code="69003", transport=not_found)

        self.assertEqual(calls, 2)
        for result in (first, second):
            self.assertFalse(result["reachable"])
            self.assertFalse(result["cached"])
            self.assertEqual(result["count"], 0)
            self.assertEqual(result["records"], [])
            self.assertIn("HTTP 404", result["warning"])
            self.assertEqual(result["dataset"], ACTIVE_DATASET_ID)

    def test_cache_hit_exposes_same_provenance_and_freshness(self) -> None:
        service = AdemeDpeService()
        calls = 0

        def transport(url: str, timeout: float) -> tuple[int, dict]:
            nonlocal calls
            calls += 1
            return 200, {"results": [NEW_SCHEMA_ROW]}

        service.lookup(postal_code="69003", transport=transport)
        cached = service.lookup(postal_code="69003", transport=transport)

        self.assertEqual(calls, 1)
        self.assertTrue(cached["cached"])
        self.assertEqual(cached["dataset"], ACTIVE_DATASET_ID)
        self.assertEqual(cached["latest_issued_date"], "2026-01-12")
        self.assertEqual(cached["count"], 1)


if __name__ == "__main__":
    unittest.main()
