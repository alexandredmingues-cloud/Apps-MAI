from __future__ import annotations

from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.domain.dvf_sync_service import DvfSyncService  # noqa: E402
from app.domain.monty_price_index_service import MontyPriceEngine  # noqa: E402
from app.domain.real_estate_engines import DvfComparable  # noqa: E402


class DvfCacheHonestyTests(unittest.TestCase):
    def test_cache_starts_empty_and_is_never_seeded_with_demo_data(self) -> None:
        service = DvfSyncService()
        status = service.get_cache_status()
        self.assertEqual(status["sectors_cached"], [])
        self.assertEqual(status["total_comparables_cached"], 0)
        self.assertFalse(status["data_is_live"])
        self.assertEqual(service.get_cached_comparables("69003"), [])

    def test_sync_failure_without_cache_is_reported_unavailable(self) -> None:
        service = DvfSyncService()

        def down_fetcher(_url: str):
            raise OSError("source down")

        report = service.sync_sector_from_remote(
            sector_code="69003",
            source_url="https://api.example.invalid/dvf",
            fetcher=down_fetcher,
        )
        self.assertEqual(report.status, "unavailable")
        self.assertEqual(report.accepted_rows, 0)

    def test_real_ingestion_marks_cache_live(self) -> None:
        service = DvfSyncService()
        service.ingest_raw_rows(
            sector_code="69003",
            raw_rows=[
                {
                    "id_mutation": "real-1",
                    "date_mutation": "2026-05-10",
                    "valeur_fonciere": 350000,
                    "surface_reelle_bati": 70,
                    "type_local": "Appartement",
                }
            ],
            source_url="https://api.example.invalid/dvf",
        )
        status = service.get_cache_status()
        self.assertTrue(status["data_is_live"])
        self.assertEqual(status["sectors_cached"], ["69003"])

    def test_rows_without_mutation_id_are_rejected_instead_of_fabricating_ids(self) -> None:
        service = DvfSyncService()
        report = service.ingest_raw_rows(
            sector_code="69003",
            raw_rows=[
                {
                    "date_mutation": "2026-05-10",
                    "valeur_fonciere": 350000,
                    "surface_reelle_bati": 70,
                    "type_local": "Appartement",
                }
            ],
            source_url="https://api.example.invalid/dvf",
        )
        self.assertEqual(report.accepted_rows, 0)
        self.assertEqual(report.rejected_rows, 1)
        self.assertEqual(service.get_cached_comparables("69003"), [])

    def test_missing_distance_is_kept_unknown_and_never_invented(self) -> None:
        service = DvfSyncService()
        service.ingest_raw_rows(
            sector_code="69003",
            raw_rows=[
                {
                    "id_mutation": "real-2",
                    "date_mutation": "2026-04-01",
                    "valeur_fonciere": 300000,
                    "surface_reelle_bati": 60,
                    "type_local": "Appartement",
                }
            ],
            source_url="https://api.example.invalid/dvf",
        )
        comps = service.get_cached_comparables("69003")
        self.assertEqual(len(comps), 1)
        self.assertEqual(comps[0].distance_meters, 0)


class PriceIndexHonestyTests(unittest.TestCase):
    def test_synthetic_city_reference_is_flagged_and_never_called_dvf(self) -> None:
        engine = MontyPriceEngine()
        res = engine.evaluate_property(
            title="T3 Antigone",
            city="Montpellier",
            sector_label="Antigone",
            property_kind="Appartement",
            asking_price_euro=325_000,
            surface_m2=75,
        )
        self.assertTrue(res["is_synthetic"])
        self.assertFalse(res["data_is_live"])
        self.assertEqual(res["data_provenance"], "referentiel_indicatif")
        label = res["comparables"]["source_label"]
        self.assertIn("synthétique", label)
        self.assertNotIn("Base DVF officielle", label)
        self.assertIn("démonstration synthétique", res["estimation_disclaimer"])

    def test_caller_provided_comparables_are_unverified_not_synthetic(self) -> None:
        engine = MontyPriceEngine()
        comps = [
            DvfComparable(f"c-{i}", "2026-04-01", 2026, 300_000 + i * 4_000, 75, "Appartement", 200)
            for i in range(5)
        ]
        res = engine.evaluate_property(
            title="T3 fourni",
            city="Lyon",
            property_kind="Appartement",
            asking_price_euro=320_000,
            surface_m2=75,
            explicit_comparables=comps,
            allow_synthetic_fallback=False,
        )
        self.assertFalse(res["is_synthetic"])
        self.assertEqual(res["data_provenance"], "comparables_fournis")
        self.assertIn("non DVF", res["comparables"]["source_label"])
        self.assertIn("expertise immobilière certifiée", res["estimation_disclaimer"])

    def test_live_dvf_comparables_remain_live(self) -> None:
        engine = MontyPriceEngine()
        comps = [
            DvfComparable(
                f"live-{i}",
                "2026-06-15",
                2026,
                pm2 * 80,
                80,
                "Appartement",
                120 + i * 40,
                latitude=45.7649,
                longitude=4.8357,
                source="dvf_cache_geo",
            )
            for i, pm2 in enumerate([3900, 4000, 4050, 4100])
        ]
        res = engine.evaluate_property(
            title="T3 Croix-Rousse",
            city="Lyon",
            postal_code="69003",
            property_kind="Appartement",
            asking_price_euro=330_000,
            surface_m2=80,
            explicit_comparables=comps,
            allow_synthetic_fallback=False,
            filter_surface=True,
        )
        self.assertTrue(res["data_is_live"])
        self.assertFalse(res["is_synthetic"])
        self.assertEqual(res["data_provenance"], "dvf_postgres")


if __name__ == "__main__":
    unittest.main()
