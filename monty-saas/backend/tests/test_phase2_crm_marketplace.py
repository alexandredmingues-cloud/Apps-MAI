from __future__ import annotations

import sys
import unittest
from dataclasses import replace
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
    PropertyMatchInput,
    SearchPerimeterMode,
    TransportMode,
    buyer_match_input_from_criteria,
    buyer_match_notification_message,
    matched_property_labels,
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
        # Fixture de test explicite : le service ne pré-charge plus aucun contact de démonstration.
        self.contact = self.crm.create_contact(
            self.director,
            full_name="Camille Laurent",
            email="camille.laurent@exemple.fr",
            phone="06 42 18 90 11",
            role=ContactRole.BUYER,
            country_code=CountryCode.FR,
            city="Lyon",
            budget_euro=420000,
        )

    def test_buyer_search_criteria_are_validated_and_exported(self) -> None:
        contact = self.crm.create_contact(
            self.director,
            full_name="Acquéreur critères",
            role=ContactRole.BUYER,
            search_criteria={
                "sectors": ["Montpellier", "Croix d'Argent", "Montpellier"],
                "property_types": ["APPARTEMENT", "MAISON"],
                "min_rooms": 3,
                "max_rooms": 5,
                "min_bedrooms": 2,
                "max_bedrooms": 4,
                "min_surface_m2": 65.5,
                "max_surface_m2": 120,
                "min_budget_euro": 250000,
                "max_budget_euro": 350000,
                "essential_criteria": ["Terrasse", "Parking", "Terrasse"],
                "secondary_criteria": ["Calme", "Ascenseur"],
            },
        )
        self.assertEqual(contact.search_criteria["sectors"], ["Montpellier", "Croix d'Argent"])
        self.assertEqual(contact.search_criteria["min_rooms"], 3)
        self.assertEqual(contact.search_criteria["min_bedrooms"], 2)
        self.assertEqual(contact.search_criteria["essential_criteria"], ["Terrasse", "Parking"])
        self.assertEqual(contact.search_criteria["secondary_criteria"], ["Calme", "Ascenseur"])
        self.assertEqual(contact.search_criteria["min_budget_euro"], 250000)
        self.assertEqual(contact.budget_euro, 350000)
        exported = self.crm.export_contact_rgpd(self.director, contact_id=contact.id)
        self.assertEqual(exported["data"]["search_criteria"], contact.search_criteria)

    def test_seller_property_criteria_are_saved(self) -> None:
        contact = self.crm.create_contact(
            self.director,
            full_name="Vendeur critères",
            role=ContactRole.SELLER,
            search_criteria={
                "sector": "Croix d'Argent",
                "property_type": "APPARTEMENT",
                "rooms": 4,
                "surface_m2": 82.5,
                "asking_price_euro": 289000,
                "property_address": "Avenue de Toulouse",
                "mandate_status": "exclusif",
                "property_condition": "Rénové en 2024",
            },
        )
        self.assertEqual(contact.search_criteria["sector"], "Croix d'Argent")
        self.assertEqual(contact.search_criteria["asking_price_euro"], 289000)
        self.assertEqual(contact.search_criteria["mandate_status"], "EXCLUSIF")
        self.assertEqual(contact.search_criteria["property_condition"], "Rénové en 2024")

    def test_contact_search_criteria_can_be_updated_and_remain_tenant_scoped(self) -> None:
        previous_last_contact = self.contact.last_contact_at
        contact = self.crm.update_contact_search_criteria(
            self.director,
            contact_id=self.contact.id,
            search_criteria={
                "sectors": ["Montpellier", "Croix d'Argent"],
                "property_types": ["APPARTEMENT"],
                "min_rooms": 3,
                "max_rooms": 4,
                "min_bedrooms": 2,
                "max_bedrooms": 3,
                "min_surface_m2": 65,
                "min_budget_euro": 240000,
                "max_budget_euro": 320000,
                "essential_criteria": ["Terrasse"],
                "secondary_criteria": ["Parking"],
            },
        )
        self.assertEqual(contact.search_criteria["sectors"], ["Montpellier", "Croix d'Argent"])
        self.assertEqual(contact.search_criteria["min_rooms"], 3)
        self.assertEqual(contact.search_criteria["min_bedrooms"], 2)
        self.assertEqual(contact.search_criteria["essential_criteria"], ["Terrasse"])
        self.assertEqual(contact.budget_euro, 320000)
        self.assertEqual(contact.last_contact_at, previous_last_contact)
        self.assertEqual(
            self.crm.list_contacts(self.director)[0].search_criteria["max_budget_euro"],
            320000,
        )
        with self.assertRaises(PermissionError):
            self.crm.update_contact_search_criteria(
                self.other_agency,
                contact_id=self.contact.id,
                search_criteria={"sectors": ["Paris"]},
            )
        with self.assertRaises(ValueError):
            self.crm.update_contact_search_criteria(
                self.director,
                contact_id=self.contact.id,
                search_criteria={"min_rooms": 5, "max_rooms": 2},
            )

    def test_search_criteria_reject_wrong_role_and_invalid_ranges(self) -> None:
        with self.assertRaises(ValueError):
            self.crm.create_contact(
                self.director,
                full_name="Critères incohérents",
                role=ContactRole.BUYER,
                search_criteria={"min_rooms": 5, "max_rooms": 2},
            )
        with self.assertRaises(ValueError):
            self.crm.create_contact(
                self.director,
                full_name="Critères mauvais rôle",
                role=ContactRole.LEAD,
                search_criteria={"sectors": ["Montpellier"]},
            )

        with self.assertRaises(ValueError):
            self.crm.create_contact(
                self.director,
                full_name="Pièces fractionnaires",
                role=ContactRole.BUYER,
                search_criteria={"min_rooms": 3.5},
            )
        with self.assertRaises(ValueError):
            self.crm.create_contact(
                self.director,
                full_name="Surface non finie",
                role=ContactRole.BUYER,
                search_criteria={"min_surface_m2": float("nan")},
            )
        with self.assertRaises(ValueError):
            self.crm.create_contact(
                self.director,
                full_name="Type invalide",
                role=ContactRole.SELLER,
                search_criteria={"property_type": "BATEAU"},
            )
        with self.assertRaises(ValueError):
            self.crm.create_contact(
                self.director,
                full_name="Mandat invalide",
                role=ContactRole.SELLER,
                search_criteria={"mandate_status": "VERBAL"},
            )
        with self.assertRaises(ValueError):
            self.crm.create_contact(
                self.director,
                full_name="Chambres incohérentes",
                role=ContactRole.BUYER,
                search_criteria={"min_bedrooms": 4, "max_bedrooms": 2},
            )
        with self.assertRaises(ValueError):
            self.crm.create_contact(
                self.director,
                full_name="Critères indispensables invalides",
                role=ContactRole.BUYER,
                search_criteria={"essential_criteria": "Terrasse"},
            )
        with self.assertRaises(ValueError):
            self.crm.create_contact(
                self.director,
                full_name="Chambres hors limites",
                role=ContactRole.BUYER,
                search_criteria={"min_bedrooms": 31},
            )

    def test_cross_agency_isolation(self) -> None:
        contacts = self.crm.list_contacts(self.other_agency)
        self.assertEqual(contacts, [])
        with self.assertRaises(PermissionError):
            self.crm.list_private_notes(self.other_agency, contact_id=self.contact.id)

    def test_private_notes_strict_isolation_and_rgpd_export_exclusion(self) -> None:
        note = self.crm.add_private_note(
            self.agent,
            contact_id=self.contact.id,
            content="Note confidentielle : client prêt à monter de 10 k€ si cuisine refaite.",
        )
        self.assertIn("confidentielle", note.content)

        # Même agence mais autre conseiller -> invisible
        self.assertEqual(self.crm.list_private_notes(self.other_agent, contact_id=self.contact.id), [])

        # Auteur & Directeur -> visible
        self.assertEqual(len(self.crm.list_private_notes(self.agent, contact_id=self.contact.id)), 1)
        self.assertEqual(len(self.crm.list_private_notes(self.director, contact_id=self.contact.id)), 1)

        # Acquéreur -> bloqué RBAC
        with self.assertRaises(PermissionError):
            self.crm.list_private_notes(self.buyer, contact_id=self.contact.id)

        # Export portabilité RGPD (Art. 15/20) : NE DOIT JAMAIS contenir les notes privées
        self.crm.log_exchange(
            self.agent,
            contact_id=self.contact.id,
            channel=ExchangeChannel.VISIT,
            summary="Visite T3 Lyon Croix-Rousse.",
        )
        rgpd_dump = self.crm.export_contact_rgpd(self.director, contact_id=self.contact.id)
        serialized = str(rgpd_dump)
        self.assertNotIn("Note confidentielle", serialized)
        self.assertNotIn("monter de 10", serialized)
        self.assertEqual(len(rgpd_dump["exchanges"]), 1)

    def test_unknown_followup_task_is_not_found_or_forbidden(self) -> None:
        with self.assertRaises(PermissionError):
            self.crm.complete_task(self.director, "tsk-inconnue")

    def test_automatic_followups_and_rgpd_purge(self) -> None:
        expired_contact = self.crm.create_contact(
            self.director,
            full_name="Ancien Prospect Expiré",
            email="old@exemple.fr",
            role=ContactRole.BUYER,
            country_code=CountryCode.FR,
            city="Nantes",
            search_criteria={"sectors": ["Nantes"], "min_rooms": 2},
            retention_until=(date.today() - timedelta(days=5)).isoformat(),
        )
        self.crm.add_private_note(
            self.director,
            contact_id=expired_contact.id,
            content="Note à purger lors de l'anonymisation",
        )

        visit_contact = self.crm.create_contact(
            self.director,
            full_name="Visite Sans Retour",
            email="visite@exemple.fr",
            role=ContactRole.BUYER,
            city="Lyon",
            budget_euro=300000,
        )
        self.crm._contacts[visit_contact.id] = replace(visit_contact, last_visit_days_ago=4)
        offer_contact = self.crm.create_contact(
            self.director,
            full_name="Offre En Attente",
            email="offre@exemple.fr",
            role=ContactRole.BUYER,
            city="Lyon",
            budget_euro=300000,
        )
        self.crm._contacts[offer_contact.id] = replace(offer_contact, pending_offer_days=8)
        docs_contact = self.crm.create_contact(
            self.director,
            full_name="Pièces Manquantes",
            email="pieces@exemple.fr",
            role=ContactRole.SELLER,
            city="Bordeaux",
            budget_euro=300000,
        )
        self.crm._contacts[docs_contact.id] = replace(docs_contact, has_missing_docs=True)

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
        self.assertEqual(reloaded.search_criteria, {})
        self.assertEqual(self.crm.list_private_notes(self.director, contact_id=expired_contact.id), [])


class Phase2CsvSecurityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.crm = CrmService()
        self.director = TenantContext(
            user_id="usr-director",
            agency_id="agency-france-reseau",
            role=MontyRole.DIRECTOR,
        )
        self.crm.create_contact(
            self.director,
            full_name="Camille Laurent",
            email="camille.laurent@exemple.fr",
            role=ContactRole.BUYER,
            city="Lyon",
            budget_euro=420000,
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


class BuyerMatchNotificationHelpersTests(unittest.TestCase):
    """P0-1 : le mapping critères -> matching -> notification est unique (mémoire et PostgreSQL)."""

    def test_criteria_drive_the_matching_input(self) -> None:
        buyer = buyer_match_input_from_criteria(
            budget_euro=350000,
            search_criteria={
                "sectors": ["Port Marianne"],
                "property_types": ["APPARTEMENT"],
                "min_rooms": 3,
                "min_bedrooms": 2,
                "min_budget_euro": 250000,
                "max_budget_euro": 375000,
                "essential_criteria": ["Terrasse"],
            },
            city="Montpellier",
        )
        self.assertIsNotNone(buyer)
        self.assertEqual(buyer.budget_max, 375000)
        self.assertEqual(buyer.budget_min, 250000)
        self.assertEqual(buyer.sectors, ["Port Marianne"])
        self.assertEqual(buyer.property_type, "APPARTEMENT")
        self.assertEqual(buyer.min_bedrooms, 2)
        self.assertEqual(buyer.essential_criteria, ["Terrasse"])

    def test_city_is_used_when_no_sector_is_given(self) -> None:
        buyer = buyer_match_input_from_criteria(budget_euro=200000, search_criteria=None, city="Lyon")
        self.assertEqual(buyer.sectors, ["Lyon"])

    def test_buyer_without_budget_has_no_matching_input(self) -> None:
        self.assertIsNone(
            buyer_match_input_from_criteria(budget_euro=0, search_criteria={}, city="Lyon")
        )

    def test_only_properties_above_the_threshold_are_labelled(self) -> None:
        buyer = buyer_match_input_from_criteria(
            budget_euro=350000,
            search_criteria={
                "sectors": ["Port Marianne"],
                "property_types": ["APPARTEMENT"],
                "min_rooms": 3,
                "min_bedrooms": 2,
            },
            city="Montpellier",
        )
        compatible = PropertyMatchInput(
            price=320000, estimated_works=0, sector="Port Marianne",
            property_type="Appartement", surface=72, bedrooms=3, rooms=4, dpe="C",
        )
        out_of_budget = PropertyMatchInput(
            price=900000, estimated_works=0, sector="Paris 16e",
            property_type="Maison", surface=40, bedrooms=1, rooms=1, dpe="G",
        )
        labels = matched_property_labels(
            buyer,
            [("T3 compatible", compatible), ("Maison hors budget", out_of_budget)],
        )
        self.assertEqual(len(labels), 1)
        self.assertTrue(labels[0].startswith("T3 compatible ("))

    def test_notification_message_is_stable(self) -> None:
        title, detail = buyer_match_notification_message(
            contact_name="Jean Dupont",
            budget_euro=350000,
            city="Montpellier",
            labels=["T3 compatible (88%)"],
        )
        self.assertEqual(title, "Acquéreur compatible : Jean Dupont")
        self.assertIn("350 000 €", detail)
        self.assertIn("(Montpellier)", detail)
        self.assertIn("T3 compatible (88%)", detail)


if __name__ == "__main__":
    unittest.main()
