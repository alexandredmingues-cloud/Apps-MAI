from __future__ import annotations

import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.rbac import MontyRole, TenantContext  # noqa: E402
from app.domain.country_packs import CountryCode  # noqa: E402
from app.domain.crm_service import (  # noqa: E402
    ContactRole,
    CrmService,
    ExchangeChannel,
)
from app.domain.csv_import_export import (  # noqa: E402
    export_contacts_to_csv,
    import_contacts_from_csv,
)
from app.domain.marketplace_service import (  # noqa: E402
    MarketplaceService,
    PublisherType,
    generate_listing_copy,
)
from app.domain.real_estate_engines import (  # noqa: E402
    BuyerMatchInput,
    DvfComparable,
    DvfValuationCriteria,
    PropertyMatchInput,
    SearchPerimeterMode,
    TransportMode,
    compute_compatibility,
    compute_dvf_valuation_report,
    compute_finance_metrics,
    sector_matches,
)


class Phase2CrmAndRgpdTests(unittest.TestCase):
    def setUp(self) -> None:
        self.crm = CrmService()
        self.director = TenantContext(
            user_id="usr-director",
            agency_id="agency-france-reseau",
            role=MontyRole.DIRECTOR,
        )
        self.agent = TenantContext(
            user_id="usr-agent",
            agency_id="agency-france-reseau",
            role=MontyRole.AGENT,
        )
        self.other_agent = TenantContext(
            user_id="usr-agent-2",
            agency_id="agency-france-reseau",
            role=MontyRole.AGENT,
        )
        self.other_agency = TenantContext(
            user_id="usr-ext",
            agency_id="agency-concurrent",
            role=MontyRole.DIRECTOR,
        )
        self.buyer = TenantContext(
            user_id="usr-buyer",
            agency_id="agency-france-reseau",
            role=MontyRole.BUYER,
        )

    def test_cross_agency_isolation(self) -> None:
        contacts = self.crm.list_contacts(self.other_agency)
        self.assertEqual(contacts, [])
        with self.assertRaises(PermissionError):
            self.crm.list_private_notes(self.other_agency, contact_id="cnt-fr-1")

    def test_private_notes_strict_isolation_and_rgpd_export_exclusion(self) -> None:
        note = self.crm.add_private_note(
            self.agent,
            contact_id="cnt-fr-1",
            content="Note confidentielle : client prêt à monter de 10 k€ si cuisine refaite.",
        )
        self.assertIn("confidentielle", note.content)

        # Même agence mais autre conseiller -> invisible
        self.assertEqual(self.crm.list_private_notes(self.other_agent, contact_id="cnt-fr-1"), [])

        # Auteur & Directeur -> visible
        self.assertEqual(len(self.crm.list_private_notes(self.agent, contact_id="cnt-fr-1")), 1)
        self.assertEqual(len(self.crm.list_private_notes(self.director, contact_id="cnt-fr-1")), 1)

        # Acquéreur -> bloqué RBAC
        with self.assertRaises(PermissionError):
            self.crm.list_private_notes(self.buyer, contact_id="cnt-fr-1")

        # Export portabilité RGPD (Art. 15/20) : NE DOIT JAMAIS contenir les notes privées
        self.crm.log_exchange(
            self.agent,
            contact_id="cnt-fr-1",
            channel=ExchangeChannel.VISIT,
            summary="Visite T3 Lyon Croix-Rousse.",
        )
        rgpd_dump = self.crm.export_contact_rgpd(self.director, contact_id="cnt-fr-1")
        serialized = str(rgpd_dump)
        self.assertNotIn("Note confidentielle", serialized)
        self.assertNotIn("monter de 10", serialized)
        self.assertEqual(len(rgpd_dump["exchanges"]), 1)

    def test_automatic_followups_and_rgpd_purge(self) -> None:
        expired_contact = self.crm.create_contact(
            self.director,
            full_name="Ancien Prospect Expiré",
            email="old@exemple.fr",
            role=ContactRole.PROSPECT,
            country_code=CountryCode.FR,
            city="Nantes",
            retention_until=(date.today() - timedelta(days=5)).isoformat(),
        )
        self.crm.add_private_note(
            self.director,
            contact_id=expired_contact.id,
            content="Note à purger lors de l'anonymisation",
        )

        tasks = self.crm.generate_automatic_followups(self.director)
        titles = " | ".join(t.title for t in tasks)
        self.assertIn("Débriefing visite J+4", titles)
        self.assertIn("Relance offre / décision J+8", titles)
        self.assertIn("Pièces réglementaires", titles)
        self.assertIn("Purge RGPD requise", titles)

        purged = self.crm.execute_rgpd_purge(self.director)
        self.assertEqual(purged, 1)
        reloaded = [c for c in self.crm.list_contacts(self.director) if c.id == expired_contact.id][0]
        self.assertTrue(reloaded.is_anonymized)
        self.assertEqual(reloaded.email, "")
        self.assertEqual(self.crm.list_private_notes(self.director, contact_id=expired_contact.id), [])


class Phase2CsvSecurityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.crm = CrmService()
        self.director = TenantContext(
            user_id="usr-director",
            agency_id="agency-france-reseau",
            role=MontyRole.DIRECTOR,
        )

    def test_csv_import_deduplication_and_export_formula_injection_protection(self) -> None:
        raw_csv = (
            "nom;email;telephone;ville;budget;role;pays\n"
            "=CMD|' /C calc'!A0;malicious@exemple.fr;0601020304;Paris;550000;ACQUEREUR;FR\n"
            "+SUM(1,2);plus@exemple.fr;0601020305;Lyon;320000;VENDEUR;FR\n"
            "Camille Laurent;camille.laurent@exemple.fr;0642189011;Lyon;420000;BUYER;FR\n"
            ";sansnom@exemple.fr;0600000000;Nice;200000;LEAD;FR\n"
            "Diogo Silva;diogo@exemplo.pt;+351910000000;Porto;290000;BUYER;PT\n"
        )
        summary = import_contacts_from_csv(self.director, self.crm, csv_text=raw_csv)
        self.assertEqual(summary.imported_count, 3)
        self.assertEqual(summary.skipped_duplicates, 1)
        self.assertEqual(summary.rejected_rows, 1)

        exported_csv = export_contacts_to_csv(self.director, self.crm)
        self.assertTrue(exported_csv.startswith("\ufeff"))
        # Neutralisation stricte des formules Excel dangereuses
        self.assertIn("'=CMD", exported_csv)
        self.assertIn("'+SUM(1,2)", exported_csv)


class Phase2MarketplaceAndMobilityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.market = MarketplaceService()

    def test_six_transport_modes_and_country_isolation(self) -> None:
        for mode in (
            TransportMode.VOITURE,
            TransportMode.TRAM,
            TransportMode.BUS,
            TransportMode.TRAIN,
            TransportMode.VELO,
            TransportMode.PIED,
        ):
            hits = self.market.search_listings(
                country_code=CountryCode.FR,
                origin_address="Lyon",
                search_mode=SearchPerimeterMode.TRAVEL_TIME,
                transport_mode=mode,
                max_travel_minutes=60,
                only_within_perimeter=True,
            )
            self.assertGreaterEqual(len(hits), 1, f"Mode {mode} should match Lyon listings")
            for hit in hits:
                self.assertEqual(hit.listing.country_code, CountryCode.FR)

        pt_hits = self.market.search_listings(
            country_code=CountryCode.PT,
            origin_address="Lisboa",
            search_mode=SearchPerimeterMode.RADIUS_KM,
            max_radius_km=400,
        )
        self.assertEqual(len(pt_hits), 2)
        self.assertTrue(all(h.listing.country_code == CountryCode.PT for h in pt_hits))

    def test_seller_publish_listing_and_pii_redacted_copywriting(self) -> None:
        copy = generate_listing_copy(
            country_code=CountryCode.FR,
            property_kind="Appartement",
            city="Nantes",
            sector_label="Procé / Monselet — contact vendeur jean@mail.fr",
            surface_m2=68,
            rooms=3,
            price_euro=289000,
            dpe="B",
            condition_label="Bon état",
            highlights=["Balcon Sud", "Tram 4 min"],
            photo_count=6,
            estimated_sale_days=42,
        )
        self.assertNotIn("jean@mail.fr", copy["suggested_description"])
        self.assertIn("[email-masqué-rgpd]", copy["suggested_description"])
        self.assertIn("~42 jours", copy["suggested_description"])

        created = self.market.publish_listing(
            country_code=CountryCode.FR,
            publisher_type=PublisherType.PARTICULIER,
            publisher_label="Propriétaire Nantais",
            title="Appartement T3 lumineux parc de Procé 06 12 34 56 78",
            property_kind="Appartement",
            city="Nantes",
            sector_label="Procé",
            price_euro=289000,
            surface_m2=68,
            rooms=3,
            dpe="B",
            condition_label="Bon état",
            highlights=["Balcon Sud", "Parking"],
            description="Bel appartement traversant sans vis-à-vis proche tramway.",
            photo_count=6,
        )
        self.assertNotIn("06 12 34 56 78", created.title)
        self.assertEqual(created.sale_timeline.status, "READY")
        self.assertGreater(created.sale_timeline.likely_days, 0)


class MatchingEdgeCaseTests(unittest.TestCase):
    def _prop(self, **overrides) -> PropertyMatchInput:
        base = dict(
            price=300000,
            estimated_works=0,
            sector="Lyon 3e Part-Dieu",
            property_type="Appartement",
            surface=70,
            bedrooms=2,
            dpe="B",
        )
        base.update(overrides)
        return PropertyMatchInput(**base)

    def _buyer(self, **overrides) -> BuyerMatchInput:
        base = dict(
            budget_max=320000,
            sectors=["Lyon"],
            property_type="Appartement",
            min_surface=60,
            min_rooms=2,
            essential_criteria=[],
        )
        base.update(overrides)
        return BuyerMatchInput(**base)

    def test_empty_or_partial_sector_never_validates_location(self) -> None:
        self.assertFalse(sector_matches("", ["Lyon"]))
        self.assertFalse(sector_matches("Port Marianne (Jacques Cœur)", ["Porto"]))

        empty_sector = compute_compatibility(self._prop(sector=""), self._buyer(sectors=["Lyon"]))
        self.assertFalse(
            any(reason.startswith("Localisation cible validée") for reason in empty_sector.matched_criteria)
        )
        self.assertTrue(any("hors de la liste prioritaire" in alert for alert in empty_sector.incompatible_criteria))

        port_vs_porto = compute_compatibility(
            self._prop(sector="Port Marianne (Jacques Cœur)"),
            self._buyer(sectors=["Porto"]),
        )
        self.assertFalse(
            any(reason.startswith("Localisation cible validée") for reason in port_vs_porto.matched_criteria)
        )

    def test_sector_matching_is_accent_and_case_insensitive(self) -> None:
        self.assertTrue(sector_matches("Hôpitaux-Facultés", ["Hopitaux-Facultes"]))
        self.assertTrue(sector_matches("Lyon 3e Part-Dieu", ["lyon"]))
        self.assertFalse(sector_matches("Lyon 3e Part-Dieu", ["Marseille"]))

        result = compute_compatibility(
            self._prop(sector="Hôpitaux-Facultés"),
            self._buyer(sectors=["hopitaux facultes"]),
        )
        self.assertIn("Localisation cible validée : Hôpitaux-Facultés.", result.matched_criteria)

    def test_typology_mismatch_is_flagged_and_penalised(self) -> None:
        aligned = compute_compatibility(self._prop(), self._buyer())
        mismatch = compute_compatibility(self._prop(), self._buyer(property_type="Maison"))

        self.assertLess(mismatch.score, aligned.score)
        self.assertTrue(
            any("Typologie incompatible" in alert for alert in mismatch.incompatible_criteria)
        )
        self.assertFalse(any("Typologie conforme" in reason for reason in mismatch.matched_criteria))

    def test_unmet_essential_criteria_are_flagged(self) -> None:
        unmet = compute_compatibility(
            self._prop(dpe="F", exterior="", parking=""),
            self._buyer(essential_criteria=["Terrasse", "Parking", "DPE <= C"]),
        )
        self.assertEqual(
            sum(
                1
                for alert in unmet.incompatible_criteria
                if alert.startswith("Critère essentiel non satisfait")
            ),
            3,
        )

        met = compute_compatibility(
            self._prop(exterior="Terrasse 15 m²", parking="Box fermé"),
            self._buyer(essential_criteria=["Terrasse", "Parking", "DPE <= C"]),
        )
        self.assertGreater(met.score, unmet.score)
        self.assertFalse(
            any(alert.startswith("Critère essentiel non satisfait") for alert in met.incompatible_criteria)
        )

    def test_missing_budget_and_price_are_neutral_not_penalised(self) -> None:
        unknown_budget = compute_compatibility(self._prop(), self._buyer(budget_max=0))
        self.assertTrue(
            any("Budget acquéreur non renseigné" in alert for alert in unknown_budget.incompatible_criteria)
        )
        self.assertFalse(
            any("Dépassement budgétaire" in alert for alert in unknown_budget.incompatible_criteria)
        )

        negative_price = compute_compatibility(self._prop(price=-500000), self._buyer(budget_max=320000))
        self.assertTrue(
            any("Prix du bien non renseigné" in alert for alert in negative_price.incompatible_criteria)
        )
        self.assertFalse(any("Budget maîtrisé" in reason for reason in negative_price.matched_criteria))

    def test_unset_surface_and_room_minimums_are_not_scored(self) -> None:
        no_minimum = compute_compatibility(
            self._prop(), self._buyer(min_surface=0, min_rooms=0)
        )
        self.assertFalse(any("Surface confortable" in reason for reason in no_minimum.matched_criteria))
        self.assertFalse(any("chambres disponibles" in reason for reason in no_minimum.matched_criteria))

        with_minimum = compute_compatibility(self._prop(), self._buyer(min_surface=60, min_rooms=2))
        self.assertGreater(with_minimum.score, no_minimum.score)

    def test_price_surface_location_and_status_shortfalls(self) -> None:
        result = compute_compatibility(
            self._prop(price=650000, surface=40, bedrooms=1, sector="Bordeaux"),
            self._buyer(budget_max=300000, sectors=["Lyon"], min_surface=60, min_rooms=2),
        )
        self.assertTrue(
            any("Dépassement budgétaire significatif" in alert for alert in result.incompatible_criteria)
        )
        self.assertTrue(any("Surface inférieure" in alert for alert in result.incompatible_criteria))
        self.assertTrue(any("chambres insuffisant" in alert for alert in result.incompatible_criteria))
        self.assertTrue(any("hors de la liste prioritaire" in alert for alert in result.incompatible_criteria))
        self.assertLessEqual(result.score, 20)

    def test_score_is_clamped_between_floor_and_ceiling(self) -> None:
        worst = compute_compatibility(
            self._prop(price=1000000, surface=20, bedrooms=0, sector="Nice", dpe="G"),
            self._buyer(
                budget_max=100000,
                sectors=["Lyon"],
                property_type="Maison",
                min_surface=500,
                min_rooms=10,
                essential_criteria=["Piscine"],
            ),
        )
        self.assertEqual(worst.score, 12)

        best = compute_compatibility(
            self._prop(price=100000),
            self._buyer(budget_max=900000, min_surface=10, min_rooms=1),
        )
        self.assertEqual(best.score, 99)

    def test_dvf_blank_criteria_do_not_apply_first_table_row(self) -> None:
        comparables = [
            DvfComparable("m1", "2025-10-10", 2025, 360000, 90, "Appartement", 35),
            DvfComparable("m2", "2025-06-15", 2025, 410000, 100, "Appartement", 75),
            DvfComparable("m3", "2024-09-20", 2024, 312000, 80, "Appartement", 190),
        ]
        blank_criteria = DvfValuationCriteria(
            floor_and_elevator="",
            view_and_exposure="",
            exterior_type="",
            parking_type="",
            environment_calm="",
            has_cellar_or_storage=False,
            has_ac_or_heat_pump=False,
            has_recent_glazing_or_fiber=False,
            has_no_vis_a_vis=False,
            has_major_works_pending=False,
        )
        report = compute_dvf_valuation_report(
            comparables=comparables,
            property_kind="Appartement",
            surface_m2=90,
            dpe="B",
            condition_label="Bon état",
            provided_docs_ratio=0.8,
            criteria=blank_criteria,
            reference_year=2026,
        )
        # Seul le DPE B s'applique (+5 %) : aucun delta ne doit être hérité de la 1re ligne des tables.
        self.assertEqual(report.total_adjustment_percent, 5)

    def test_finance_metrics_rejects_non_positive_duration(self) -> None:
        with self.assertRaises(ValueError):
            compute_finance_metrics(
                price=200000,
                down_payment=0,
                notary_rate_percent=7.8,
                duration_years=0,
                interest_rate_percent=3.0,
                insurance_rate_percent=0.3,
                monthly_income=4000,
                existing_credits=0,
                monthly_charges=0,
            )


class CrmRgpdHardeningTests(unittest.TestCase):
    def setUp(self) -> None:
        self.crm = CrmService()
        self.director = TenantContext(
            user_id="usr-director",
            agency_id="agency-france-reseau",
            role=MontyRole.DIRECTOR,
        )

    def test_invalid_retention_date_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.crm.create_contact(
                self.director,
                full_name="Retention Invalide",
                email="invalide@exemple.fr",
                retention_until="pas-une-date",
            )

    def test_rgpd_purge_also_clears_exchanges_and_followups(self) -> None:
        expired = self.crm.create_contact(
            self.director,
            full_name="Jean Dupont",
            email="jean.dupont@exemple.fr",
            phone="06 12 34 56 78",
            role=ContactRole.BUYER,
            retention_until=(date.today() - timedelta(days=3)).isoformat(),
        )
        self.crm.log_exchange(
            self.director,
            contact_id=expired.id,
            channel=ExchangeChannel.CALL,
            summary="Appel de Jean Dupont au 06 12 34 56 78 pour une visite.",
        )
        generated = self.crm.generate_automatic_followups(self.director)
        self.assertTrue(any(task.contact_id == expired.id for task in generated))

        purged = self.crm.execute_rgpd_purge(self.director)
        self.assertEqual(purged, 1)

        self.assertEqual(self.crm.list_exchanges(self.director, contact_id=expired.id), [])
        self.assertFalse(
            any(task.contact_id == expired.id for task in self.crm.generate_automatic_followups(self.director))
        )
        exported = str(self.crm.export_contact_rgpd(self.director, contact_id=expired.id))
        self.assertNotIn("Jean Dupont", exported)
        self.assertNotIn("06 12 34 56 78", exported)


class MarketplaceEdgeCaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.market = MarketplaceService()

    def test_max_price_zero_is_strict_and_none_is_unlimited(self) -> None:
        hit_zero = self.market.search_listings(
            country_code=CountryCode.FR,
            origin_address="Lyon",
            search_mode=SearchPerimeterMode.TRAVEL_TIME,
            transport_mode=TransportMode.TRAM,
            max_travel_minutes=60,
            max_price_euro=0,
        )
        self.assertEqual(hit_zero, [])

        hit_unlimited = self.market.search_listings(
            country_code=CountryCode.FR,
            origin_address="Lyon",
            search_mode=SearchPerimeterMode.TRAVEL_TIME,
            transport_mode=TransportMode.TRAM,
            max_travel_minutes=60,
            max_price_euro=None,
        )
        self.assertGreater(len(hit_unlimited), 0)

    def test_publish_listing_rejects_out_of_range_coordinates(self) -> None:
        before = len(
            self.market.search_listings(
                country_code=CountryCode.FR,
                origin_address="Lyon",
                search_mode=SearchPerimeterMode.SECTOR_LIST,
                only_within_perimeter=False,
            )
        )
        base = dict(
            country_code=CountryCode.FR,
            publisher_type=PublisherType.PARTICULIER,
            publisher_label="Propriétaire Test",
            title="Appartement test coordonnées",
            property_kind="Appartement",
            city="Lyon",
            sector_label="Part-Dieu",
            price_euro=250000,
            surface_m2=50,
            rooms=2,
            dpe="C",
            condition_label="Bon état",
            highlights=["Balcon"],
            description="Annonce de test.",
            photo_count=5,
        )
        with self.assertRaises(ValueError):
            self.market.publish_listing(**base, latitude=120.0, longitude=4.85)
        with self.assertRaises(ValueError):
            self.market.publish_listing(**base, latitude=45.76, longitude=-190.0)

        after = len(
            self.market.search_listings(
                country_code=CountryCode.FR,
                origin_address="Lyon",
                search_mode=SearchPerimeterMode.SECTOR_LIST,
                only_within_perimeter=False,
            )
        )
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
