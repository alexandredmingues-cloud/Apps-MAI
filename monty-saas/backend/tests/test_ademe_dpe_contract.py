from __future__ import annotations

import pathlib
import sys
import unittest
from urllib.parse import parse_qs, urlparse

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.domain.ademe_dpe_service import (  # noqa: E402
    ADEME_DPE_DATASET_URL,
    AdemeDpeService,
)


class AdemeDpeContractTests(unittest.TestCase):
    def test_current_dataset_fields_are_mapped(self) -> None:
        seen_url = ""

        def transport(url: str, timeout: float):
            nonlocal seen_url
            seen_url = url
            return 200, {
                "results": [
                    {
                        "numero_dpe": "2669E0062799F",
                        "etiquette_dpe": "D",
                        "etiquette_ges": "B",
                        "conso_5_usages_par_m2_ep": 242,
                        "emission_ges_5_usages_par_m2": 9,
                        "nom_commune_ban": "Lyon",
                        "code_postal_ban": "69002",
                        "surface_habitable_logement": 24.9,
                        "periode_construction": "2013-2021",
                        "date_etablissement_dpe": "2026-01-09",
                    }
                ]
            }

        result = AdemeDpeService().lookup(postal_code="69002", transport=transport)

        self.assertTrue(result["reachable"])
        self.assertEqual(result["count"], 1)
        record = result["records"][0]
        self.assertEqual(record["dpe_number"], "2669E0062799F")
        self.assertEqual(record["dpe_label"], "D")
        self.assertEqual(record["ges_label"], "B")
        self.assertEqual(record["conso_kwh_m2_an"], 242.0)
        self.assertEqual(record["emission_ges_kg_m2_an"], 9.0)
        self.assertEqual(record["city"], "Lyon")
        self.assertEqual(record["postal_code"], "69002")
        self.assertEqual(record["surface_m2"], 24.9)
        self.assertEqual(record["construction_year"], 2013)
        self.assertEqual(record["issued_date"], "2026-01-09")

        parsed = urlparse(seen_url)
        self.assertTrue(seen_url.startswith(ADEME_DPE_DATASET_URL + "?"))
        self.assertEqual(parsed.path, "/data-fair/api/v1/datasets/dpe03existant/lines")
        self.assertEqual(parse_qs(parsed.query)["qs"], ['code_postal_ban:"69002"'])

    def test_legacy_fields_remain_supported(self) -> None:
        def transport(url: str, timeout: float):
            return 200, {
                "results": [
                    {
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
                ]
            }

        record = AdemeDpeService().lookup(postal_code="34000", transport=transport)[
            "records"
        ][0]
        self.assertEqual(record["dpe_number"], "2434E0012345X")
        self.assertEqual(record["dpe_label"], "B")
        self.assertEqual(record["construction_year"], 2018)


if __name__ == "__main__":
    unittest.main()
