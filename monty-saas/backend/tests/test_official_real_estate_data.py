"""Régression données immobilières officielles : DVF, DPE ADEME, provenance et fiabilité."""
from __future__ import annotations

from dataclasses import replace
import pathlib
import sys
import unittest

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.rbac import MontyRole, TenantContext  # noqa: E402
from app.domain.ademe_dpe_service import AdemeDpeService, address_similarity  # noqa: E402
from app.domain.dvf_official_source import (  # noqa: E402
    department_from_insee,
    parse_geo_dvf_csv,
    resolve_commune_csv_url,
)
from app.domain.dvf_sync_service import DvfSyncService  # noqa: E402
from app.domain.monty_price_index_service import MontyPriceEngine  # noqa: E402
from app.domain.real_estate_engines import (  # noqa: E402
    DvfComparable,
    compute_dvf_valuation_report,
    haversine_meters,
)

CSV_HEADER = (
    "id_mutation,date_mutation,nature_mutation,valeur_fonciere,adresse_numero,adresse_nom_voie,"
    "code_postal,code_commune,nom_commune,type_local,surface_reelle_bati,nombre_pieces_principales,"
    "longitude,latitude,id_parcelle,surface_terrain\n"
)

MONTPELLIER_SECTORS = {
    "Croix d'Argent": ("34070", 43.5908, 3.8614),
    "Mas Drevon": ("34000", 43.5974, 3.8648),
    "Arceaux": ("34000", 43.6119, 3.8645),
    "Port Marianne": ("34000", 43.6003, 3.9041),
    "Antigone": ("34000", 43.6087, 3.8902),
    "Hôpitaux-Facultés": ("34090", 43.6335, 3.8618),
    "Juvignac": ("34990", 43.6132, 3.8104),
    "Baillargues": ("34670", 43.6606, 4.0132),
}


def _sector_csv(postal_code: str, lat: float, lon: float, *, count: int = 18, base_m2: int = 4000) -> str:
    rows = [CSV_HEADER]
    for idx in range(count):
        surface = 55 + (idx % 5) * 10
        price = (base_m2 + (idx % 4 - 2) * 90) * surface
        rows.append(
            f"2025-{idx + 1},{2025 if idx % 3 else 2026}-0{(idx % 9) + 1}-12,Vente,{price},"
            f"{10 + idx},RUE SECTEUR {idx},{postal_code},34172,Montpellier,Appartement,{surface},"
            f"{(idx % 3) + 1},{lon + idx * 0.0004:.6f},{lat + idx * 0.0003:.6f},"
            f"34172000{idx:02d},0\n"
        )
    return "".join(rows)


class DvfOfficialSourceTests(unittest.TestCase):
    def test_insee_resolution_and_department(self) -> None:
        self.assertEqual(
            resolve_commune_csv_url("34172", 2025),
            "https://files.data.gouv.fr/geo-dvf/latest/csv/2025/communes/34/34172.csv",
        )
        self.assertEqual(department_from_insee("2A004"), "2A")
        self.assertEqual(department_from_insee("97101"), "971")
        with self.assertRaises(ValueError):
            resolve_commune_csv_url("34", 2025)

    def test_aggregates_lots_and_deduplicates_mutations(self) -> None:
        content = (
            CSV_HEADER
            + "2025-1,2025-03-01,Vente,300000,12,RUE TEST,34000,34172,Montpellier,Appartement,70,3,3.88,43.61,34172000AB,0\n"
            + "2025-1,2025-03-01,Vente,300000,12,RUE TEST,34000,34172,Montpellier,Dépendance,,0,3.88,43.61,34172000AB,0\n"
            + "2025-2,2025-04-01,Vente,500000,5,AV TEST,34000,34172,Montpellier,Maison,110,4,3.87,43.62,34172000CD,200\n"
        )
        result = parse_geo_dvf_csv(content, source_url="https://example.test/dvf.csv")
        self.assertEqual(result.accepted_rows, 2)
        self.assertEqual(result.duplicate_rows, 1)
        apartment = next(r for r in result.records if r.mutation_id == "2025-1")
        self.assertEqual(apartment.surface_m2, 70)
        self.assertEqual(apartment.property_type, "Appartement")
        self.assertEqual(apartment.data_kind, "GEOLOCATED")
        self.assertEqual(apartment.validation_status, "VALIDATED")
        self.assertEqual(apartment.source_url, "https://example.test/dvf.csv")
        self.assertEqual(apartment.cadastral_refs, "34172000AB")
        self.assertTrue(apartment.collected_at)

    def test_rejects_unsupported_or_incoherent_rows(self) -> None:
        content = (
            CSV_HEADER
            + "2025-1,2025-03-01,Donation,300000,12,RUE TEST,34000,34172,Montpellier,Appartement,70,3,3.88,43.61,,0\n"
            + "2025-2,2025-03-01,Vente,300000,12,RUE TEST,34000,34172,Montpellier,Appartement,70,3,3.88,43.61,,0\n"
            + "2025-2,2025-03-01,Vente,300000,12,RUE TEST,34000,34172,Montpellier,Maison,90,4,3.88,43.61,,0\n"
            + "2025-3,2025-03-01,Vente,16000,12,RUE TEST,34000,34172,Montpellier,Appartement,220,3,3.88,43.61,,0\n"
            + "2025-4,2025-03-01,Vente,0,12,RUE TEST,34000,34172,Montpellier,Appartement,70,3,3.88,43.61,,0\n"
        )
        result = parse_geo_dvf_csv(content)
        self.assertEqual(result.accepted_rows, 0)
        self.assertIn("nature_mutation_non_vente", result.rejections_by_reason)
        self.assertIn("types_de_bien_melanges", result.rejections_by_reason)
        self.assertIn("prix_absent", result.rejections_by_reason)

    def test_missing_coordinates_are_partial_never_validated(self) -> None:
        content = (
            CSV_HEADER
            + "2025-9,2025-03-01,Vente,300000,12,RUE TEST,34000,34172,Montpellier,Appartement,70,3,,,34172000AB,0\n"
        )
        result = parse_geo_dvf_csv(content)
        record = result.records[0]
        self.assertIsNone(record.latitude)
        self.assertEqual(record.data_kind, "OFFICIAL_IMPORTED")
        self.assertEqual(record.validation_status, "PARTIAL")
        self.assertTrue(record.is_real_market_data)

    def test_ingest_rejects_bad_coordinates(self) -> None:
        service = DvfSyncService()
        report = service.ingest_raw_rows(
            sector_code="34172",
            raw_rows=[
                {
                    "id_mutation": "bad-lat",
                    "date_mutation": "2025-03-01",
                    "valeur_fonciere": 300000,
                    "surface_reelle_bati": 70,
                    "type_local": "Appartement",
                    "latitude": 200.0,
                    "longitude": 3.88,
                }
            ],
            source_url="https://example.test/dvf.csv",
        )
        self.assertEqual(report.status, "source_unavailable")
        self.assertEqual(report.accepted_rows, 0)
        self.assertEqual(report.rejected_rows, 1)


class DvfSyncAvailabilityTests(unittest.TestCase):
    def test_source_unavailable_returns_no_fake_data(self) -> None:
        service = DvfSyncService()

        def broken(_url: str) -> str:
            raise OSError("network down")

        report = service.sync_sector_from_remote(
            sector_code="34172", year=2025, fetcher=broken
        )
        self.assertEqual(report.status, "source_unavailable")
        self.assertEqual(report.accepted_rows, 0)
        self.assertIn("indisponible", report.error)
        self.assertEqual(service.get_cached_comparables("34172"), [])

    def test_fallback_uses_only_previous_official_batch(self) -> None:
        service = DvfSyncService()
        first = service.sync_sector_from_remote(
            sector_code="34172",
            year=2025,
            fetcher=lambda _url: _sector_csv("34000", 43.61, 3.88, count=4),
        )
        self.assertEqual(first.status, "synced_live")

        second = service.sync_sector_from_remote(
            sector_code="34172", year=2025, fetcher=lambda _url: (_ for _ in ()).throw(OSError("down"))
        )
        self.assertEqual(second.status, "fallback_cached")
        self.assertEqual(second.served_from, "transient_import_batch")
        self.assertGreater(second.accepted_rows, 0)
        self.assertTrue(all(c.is_real_market_data for c in service.get_cached_comparables("34172")))


class MontpellierSectorReliabilityTests(unittest.TestCase):
    def _comparables_for(self, name: str, count: int = 18) -> list[DvfComparable]:
        postal, lat, lon = MONTPELLIER_SECTORS[name]
        parsed = parse_geo_dvf_csv(_sector_csv(postal, lat, lon, count=count))
        comps = []
        for record in parsed.records:
            distance = round(haversine_meters(lat, lon, record.latitude or lat, record.longitude or lon))
            comps.append(replace(record, distance_meters=distance))
        return comps

    def test_all_montpellier_sectors_produce_traceable_estimates(self) -> None:
        for name in MONTPELLIER_SECTORS:
            with self.subTest(sector=name):
                comps = self._comparables_for(name)
                report = compute_dvf_valuation_report(
                    comparables=comps,
                    property_kind="Appartement",
                    surface_m2=72,
                    dpe="C",
                    condition_label="Bon état",
                    provided_docs_ratio=0.8,
                    reference_year=2026,
                )
                self.assertEqual(report.status, "ESTIMATED")
                self.assertGreaterEqual(report.comparables_used_count, 15)
                self.assertGreater(report.estimated_mid_euro, 100_000)
                self.assertEqual(report.data_source, "dvf_geolocalisee_etalab")
                self.assertTrue(report.period_start and report.period_end)
                self.assertGreater(report.max_distance_m, 0)
                self.assertIn("comparable(s) retenu(s)", report.confidence_justification)

    def test_unknown_distance_never_counts_as_zero_metres(self) -> None:
        postal, lat, lon = MONTPELLIER_SECTORS["Port Marianne"]
        parsed = parse_geo_dvf_csv(_sector_csv(postal, lat, lon, count=18))
        no_distance = [replace(r, distance_meters=0) for r in parsed.records]
        known_distance = [
            replace(r, distance_meters=round(haversine_meters(lat, lon, r.latitude or lat, r.longitude or lon)))
            for r in parsed.records
        ]
        kwargs = dict(
            property_kind="Appartement",
            surface_m2=72,
            dpe="C",
            condition_label="Bon état",
            provided_docs_ratio=0.8,
            reference_year=2026,
        )
        report_unknown = compute_dvf_valuation_report(comparables=no_distance, **kwargs)
        report_known = compute_dvf_valuation_report(comparables=known_distance, **kwargs)
        self.assertLess(report_unknown.confidence_index, report_known.confidence_index)
        self.assertEqual(report_unknown.avg_distance_m, 0)
        self.assertIn("distance des comparables non disponible", report_unknown.confidence_justification)

    def test_insufficient_data_is_explicit_and_never_invented(self) -> None:
        report = compute_dvf_valuation_report(
            comparables=[],
            property_kind="Appartement",
            surface_m2=72,
            dpe="C",
            condition_label="Bon état",
            provided_docs_ratio=0.8,
        )
        self.assertEqual(report.status, "INSUFFICIENT_DATA")
        self.assertEqual(report.estimated_mid_euro, 0)
        self.assertEqual(report.comparables_used_count, 0)
        self.assertIn("insuffisantes", report.message.lower())

    def test_old_transactions_are_excluded_from_current_market(self) -> None:
        engine = MontyPriceEngine()
        old = [
            DvfComparable(
                f"old-{idx}",
                "2019-05-01",
                2019,
                250_000,
                70,
                "Appartement",
                120,
                source="dvf_cache_geo",
                data_kind="GEOLOCATED",
                validation_status="VALIDATED",
            )
            for idx in range(5)
        ]
        result = engine.evaluate_property(
            title="Données anciennes",
            city="Montpellier",
            postal_code="34000",
            property_kind="Appartement",
            asking_price_euro=300_000,
            surface_m2=70,
            explicit_comparables=old,
            allow_synthetic_fallback=False,
        )
        self.assertEqual(result["estimation_status"], "INSUFFICIENT_DATA")
        self.assertEqual(result["comparables"]["comparables_retained_count"], 0)

    def test_price_index_marks_official_provenance_and_ignores_synthetic(self) -> None:
        engine = MontyPriceEngine()
        comps = [
            DvfComparable(
                f"m-{idx}",
                "2026-03-01",
                2026,
                4_050 * 70,
                70,
                "Appartement",
                100 + idx * 30,
                source="dvf_geolocalisee_etalab",
                data_kind="GEOLOCATED",
                validation_status="VALIDATED",
                source_url="https://files.data.gouv.fr/geo-dvf/latest/csv/2026/communes/34/34172.csv",
                collected_at="2026-12-01T02:00:00Z",
            )
            for idx in range(5)
        ]
        result = engine.evaluate_property(
            title="T3 Arceaux",
            city="Montpellier",
            postal_code="34000",
            property_kind="Appartement",
            asking_price_euro=300_000,
            surface_m2=70,
            explicit_comparables=comps,
        )
        self.assertTrue(result["display_badge"])
        self.assertEqual(result["data_status"], "OFFICIAL_LIVE")
        self.assertEqual(result["data_provenance"], "dvf_officiel")
        self.assertEqual(result["provenance"]["comparables_retained"], 5)
        self.assertEqual(result["provenance"]["data_date"], "2026-03-01")

    def test_synthetic_comparables_are_never_used_as_market_data(self) -> None:
        engine = MontyPriceEngine()
        synthetic = [
            DvfComparable(
                f"demo-{idx}",
                "2025-06-01",
                2025,
                300_000,
                70,
                "Appartement",
                100,
                source="demo_seed",
                data_kind="SYNTHETIC_DEMO",
                validation_status="SYNTHETIC",
            )
            for idx in range(6)
        ]
        result = engine.evaluate_property(
            title="Données de démonstration",
            city="Montpellier",
            postal_code="34000",
            property_kind="Appartement",
            asking_price_euro=300_000,
            surface_m2=70,
            explicit_comparables=synthetic,
            allow_synthetic_fallback=False,
        )
        self.assertEqual(result["estimation_status"], "INSUFFICIENT_DATA")
        self.assertEqual(result["comparables"]["comparables_retained_count"], 0)
        self.assertFalse(result["data_is_live"])

    def test_unknown_distance_does_not_boost_price_index_confidence(self) -> None:
        engine = MontyPriceEngine()
        comps = [
            DvfComparable(
                f"known-{idx}",
                "2025-06-01",
                2025,
                300_000,
                70,
                "Appartement",
                120,
                source="dvf_official_import",
                data_kind="OFFICIAL_IMPORTED",
                validation_status="VALIDATED",
            )
            for idx in range(6)
        ]
        unknown_distance = [replace(c, distance_meters=0) for c in comps]
        kwargs = dict(
            title="Distance inconnue",
            city="Montpellier",
            postal_code="34000",
            property_kind="Appartement",
            asking_price_euro=300_000,
            surface_m2=70,
            allow_synthetic_fallback=False,
        )
        result_unknown = engine.evaluate_property(explicit_comparables=unknown_distance, **kwargs)
        result_known = engine.evaluate_property(explicit_comparables=comps, **kwargs)
        self.assertFalse(result_unknown["provenance"]["distance_known"])
        self.assertLess(result_unknown["reliability_score"], result_known["reliability_score"])
        self.assertIn("distance des comparables non disponible", result_unknown["provenance"]["confidence_basis"])

    def test_tenant_isolation_of_estimations(self) -> None:
        engine = MontyPriceEngine()
        dir_a = TenantContext(user_id="u-a", agency_id="ag-a", role=MontyRole.DIRECTOR)
        dir_b = TenantContext(user_id="u-b", agency_id="ag-b", role=MontyRole.DIRECTOR)
        comps = [
            DvfComparable(
                f"iso-{idx}", "2026-03-01", 2026, 280_000, 70, "Appartement", 100, source="dvf_geolocalisee_etalab"
            )
            for idx in range(4)
        ]
        engine.evaluate_property(
            agency_id="ag-a",
            user_id="u-a",
            title="Bien A",
            city="Montpellier",
            asking_price_euro=290_000,
            surface_m2=70,
            explicit_comparables=comps,
            record_history=True,
        )
        self.assertEqual(len(engine.list_history(dir_a)), 1)
        self.assertEqual(len(engine.list_history(dir_b)), 0)


class AdemeDpeReliabilityTests(unittest.TestCase):
    def _payload(self, *, address: str, surface: float = 72.0) -> dict:
        return {
            "results": [
                {
                    "numero_dpe": "2634E0078521O",
                    "etiquette_dpe": "C",
                    "etiquette_ges": "B",
                    "conso_5_usages_par_m2_ep": 145.0,
                    "emission_ges_5_usages_par_m2": 9.0,
                    "nom_commune_ban": "Montpellier",
                    "code_postal_ban": "34000",
                    "code_insee_ban": "34172",
                    "surface_habitable_logement": surface,
                    "annee_construction": 1975,
                    "date_etablissement_dpe": "2025-06-01",
                    "adresse_ban": address,
                    "type_batiment": "appartement",
                }
            ]
        }

    def test_verified_by_number(self) -> None:
        svc = AdemeDpeService()
        payload = self._payload(address="12 Rue de la Verrerie 34000 Montpellier")
        res = svc.lookup(
            dpe_number="2634E0078521O",
            postal_code="34000",
            transport=lambda _url, _timeout: (200, payload),
        )
        self.assertEqual(res["match_status"], "verified_number")
        self.assertTrue(res["is_verified_for_property"])
        self.assertEqual(res["records"][0]["dpe_label"], "C")

    def test_verified_by_address_surface_and_type(self) -> None:
        svc = AdemeDpeService()
        payload = self._payload(address="12 Rue de la Verrerie 34000 Montpellier", surface=72.0)
        res = svc.lookup(
            postal_code="34000",
            address="12 rue de la verrerie",
            surface_m2=72.0,
            property_kind="Appartement",
            transport=lambda _url, _timeout: (200, payload),
        )
        self.assertEqual(res["match_status"], "verified_address")
        self.assertTrue(res["is_verified_for_property"])

    def test_postal_code_only_is_never_verified(self) -> None:
        svc = AdemeDpeService()
        payload = self._payload(address="12 Rue de la Verrerie 34000 Montpellier")
        res = svc.lookup(
            postal_code="34000",
            transport=lambda _url, _timeout: (200, payload),
        )
        self.assertEqual(res["match_status"], "candidates_only")
        self.assertFalse(res["is_verified_for_property"])
        self.assertIn("candidats", " ".join(res["verification_notes"]))

    def test_wrong_address_is_not_verified(self) -> None:
        svc = AdemeDpeService()
        payload = self._payload(address="99 Avenue du Languedoc 34070 Montpellier")
        res = svc.lookup(
            postal_code="34000",
            address="12 Rue de la Verrerie",
            surface_m2=72.0,
            property_kind="Appartement",
            transport=lambda _url, _timeout: (200, payload),
        )
        self.assertFalse(res["is_verified_for_property"])
        self.assertNotEqual(res["match_status"], "verified_address")

    def test_unavailable_source_returns_no_record(self) -> None:
        svc = AdemeDpeService()

        def broken(_url: str, _timeout: float):
            raise RuntimeError("timeout")

        res = svc.lookup(postal_code="34000", transport=broken)
        self.assertFalse(res["reachable"])
        self.assertEqual(res["match_status"], "unavailable")
        self.assertEqual(res["count"], 0)
        self.assertFalse(res["is_verified_for_property"])

    def test_address_similarity_penalizes_wrong_number(self) -> None:
        self.assertGreater(
            address_similarity("12 rue de la verrerie", "12 Rue de la Verrerie 34000 Montpellier"),
            0.5,
        )
        self.assertLess(
            address_similarity("12 rue de la verrerie", "99 rue de la verrerie"),
            address_similarity("12 rue de la verrerie", "12 rue de la verrerie"),
        )


class MigrationProvenanceStaticTests(unittest.TestCase):
    def test_migration_0032_is_reversible_and_adds_provenance(self) -> None:
        versions = BACKEND_DIR / "alembic" / "versions"
        sql = (versions / "0032_dvf_provenance_import.sql").read_text(encoding="utf-8")
        py = (versions / "0032_dvf_provenance_import.py").read_text(encoding="utf-8")
        for column in ("source_url", "collected_at", "data_year", "validation_status", "data_kind"):
            self.assertIn(column, sql)
        self.assertIn("dvf_import_runs", sql)
        self.assertIn("SYNTHETIC_DEMO", sql)
        self.assertIn("DROP TABLE IF EXISTS dvf_import_runs", py)
        self.assertIn("DROP COLUMN IF EXISTS validation_status", py)


if __name__ == "__main__":
    unittest.main()
