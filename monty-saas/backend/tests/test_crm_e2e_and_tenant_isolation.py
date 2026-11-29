from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.rbac import MontyRole, TenantContext  # noqa: E402
from app.domain.country_packs import CountryCode  # noqa: E402
from app.domain.crm_service import ContactRole, CrmService, ExchangeChannel  # noqa: E402
from app.domain.interconnections_service import InterconnectionsService  # noqa: E402
from app.domain.marketplace_service import (  # noqa: E402
    ListingModerationStatus,
    MarketplaceService,
    PublisherType,
)
from app.domain.portfolio_and_leads_service import (  # noqa: E402
    LeadKind,
    LeadStatus,
    PortfolioAndLeadsService,
    TransactionStage,
    VisitStatus,
)
from app.domain.pre_etat_date import (  # noqa: E402
    CoproLotInput,
    PreEtatDateInput,
    compute_pre_etat_date,
    render_pre_etat_date_html,
)
from app.domain.real_estate_engines import (  # noqa: E402
    BuyerMatchInput,
    PropertyMatchInput,
    compute_compatibility,
)


class CrmEndToEndScenarioTests(unittest.TestCase):
    """Scénario métier complet : lead web → contact → mandat → matching → visite → offre → acte → pré-état daté."""

    def setUp(self) -> None:
        self.crm = CrmService()
        self.interconnections = InterconnectionsService()
        self.portfolio = PortfolioAndLeadsService(self.crm, self.interconnections)
        self.director = TenantContext(user_id="usr-dir-a", agency_id="agency-a", role=MontyRole.DIRECTOR)
        self.agent = TenantContext(user_id="usr-agent-a", agency_id="agency-a", role=MontyRole.AGENT)

    def test_full_buyer_journey_from_public_lead_to_notary_pre_etat(self) -> None:
        # 1. Lead public entrant RGPD : le téléphone doit être masqué dans les notes minimisées.
        lead = self.portfolio.submit_public_lead(
            agency_id="agency-a",
            lead_kind=LeadKind.BUYER_CONCIERGE,
            country_code=CountryCode.FR,
            full_name="Claire Martin",
            email="claire.martin@exemple.fr",
            phone="06 11 22 33 44",
            city="Lyon",
            budget_euro=430000,
            min_rooms=2,
            horizon="Sous 3 mois",
            notes="Recherche T3 avec terrasse proche tram, rappeler au 06 11 22 33 44",
            rgpd_consent_granted=True,
        )
        self.assertEqual(lead.agency_id, "agency-a")
        self.assertEqual(lead.status, LeadStatus.NEW)
        self.assertIsNotNone(lead.crm_contact_id)
        self.assertNotIn("06 11 22 33 44", lead.notes)
        self.assertIn("[tél-masqué-rgpd]", lead.notes)

        qualification = self.portfolio.qualify_lead("agency-a", lead)
        self.assertGreaterEqual(qualification.score, 85)
        self.assertEqual(qualification.intent_stage, "RECHERCHE_ACTIVE")

        # 2. Pont lead → contact CRM exploitable par le matching.
        buyers = self.crm.list_contacts(
            self.director, role=ContactRole.BUYER, query="claire.martin@exemple.fr"
        )
        self.assertEqual(len(buyers), 1)
        buyer = buyers[0]
        self.assertEqual(buyer.city, "Lyon")
        self.assertEqual(buyer.budget_euro, 430000)

        # 3. Mandat exclusif sur un bien : notification d'acquéreur compatible.
        prop = self.portfolio.create_property(
            self.director,
            title="T3 Terrasse Part-Dieu",
            sector="Lyon 3e Part-Dieu",
            property_type="Appartement",
            price=415000,
            surface=72,
            bedrooms=2,
            dpe="B",
            mandate="EXCLUSIF",
            docs_ratio=0.80,
        )
        self.assertEqual(prop.mandate, "EXCLUSIF")
        self.assertEqual(prop.agency_id, "agency-a")
        notifications = self.interconnections.list_notifications(self.director)
        match_notif = [n for n in notifications if n.target_id == prop.id and n.event_type == "BUYER_MATCH_FOUND"]
        self.assertEqual(len(match_notif), 1)
        self.assertIn("Claire Martin", match_notif[0].detail)

        # 4. Matching détaillé avec les critères réels de l'acquéreur.
        match = compute_compatibility(
            PropertyMatchInput(
                price=prop.price,
                estimated_works=0,
                sector=prop.sector,
                property_type=prop.property_type,
                surface=prop.surface,
                bedrooms=prop.bedrooms,
                dpe=prop.dpe,
                exterior="Terrasse 12 m²",
                parking="Box fermé",
                environment="Calme",
                transports="Tram T3 à 4 min",
            ),
            BuyerMatchInput(
                budget_max=buyer.budget_euro,
                sectors=[buyer.city],
                property_type="Appartement",
                min_surface=60,
                min_rooms=2,
                essential_criteria=["Terrasse", "Tram"],
            ),
        )
        self.assertGreaterEqual(match.score, 90)
        self.assertEqual(match.incompatible_criteria, [])

        # 5. Visite planifiée puis réalisée avec compte rendu.
        visit = self.portfolio.create_visit(
            self.agent,
            property_id=prop.id,
            buyer_name=buyer.full_name,
            date_label="Samedi 10h30",
        )
        self.assertEqual(visit.status, VisitStatus.PLANIFIEE)
        completed_visit = self.portfolio.update_visit_status(
            self.agent,
            visit_id=visit.id,
            status=VisitStatus.REALISEE,
            feedback="Coup de cœur, financement HCSF validé à 31 %.",
        )
        self.assertEqual(completed_visit.status, VisitStatus.REALISEE)
        self.assertIn("financement", completed_visit.feedback)

        # 6. Offre → compromis → acte, avec tâches inter-modules automatiques.
        tx = self.portfolio.create_transaction(
            self.agent,
            property_id=prop.id,
            buyer_name=buyer.full_name,
            offer_euro=408000,
            stage=TransactionStage.OFFRE,
            notary_target_date="2027-01-20",
        )
        self.assertEqual(tx.stage, TransactionStage.OFFRE)

        compromis = self.portfolio.update_transaction_stage(
            self.agent, tx_id=tx.id, stage=TransactionStage.COMPROMIS
        )
        self.assertEqual(compromis.stage, TransactionStage.COMPROMIS)
        acte = self.portfolio.update_transaction_stage(
            self.agent, tx_id=tx.id, stage=TransactionStage.ACTE
        )
        self.assertEqual(acte.stage, TransactionStage.ACTE)

        events = [n.event_type for n in self.interconnections.list_notifications(self.director)]
        self.assertIn("TRANSACTION_COMPROMIS", events)
        self.assertIn("TRANSACTION_ACTE", events)
        task_titles = [t["title"] for t in self.interconnections.list_auto_tasks(self.director)]
        self.assertTrue(any("Pré-État Daté L.721-2" in title for title in task_titles))
        self.assertTrue(any("acte définitif" in title for title in task_titles))

        # 7. Pré-état daté L.721-2 sur le lot vendu, exportable.
        dossier = PreEtatDateInput(
            dossier_ref="DOS-E2E-001",
            seller_name="Vendeur E2E",
            property_address="12 Rue de la Villette, 69003 Lyon",
            syndic_name="Syndic Rhône",
            total_tantiemes_copro=10000,
            lots=[
                CoproLotInput("12", "Appartement T3", 410),
                CoproLotInput("45", "Cave", 12),
            ],
            annual_budget_copro_euro=64000.0,
            charges_n_minus_1_lot_euro=2840.0,
            charges_n_minus_2_lot_euro=2710.0,
            works_fund_alur_balance_euro=940.0,
            current_quarter_called_euro=720.0,
            sale_date=date(2026, 5, 15),
        )
        pre_etat = compute_pre_etat_date(dossier)
        self.assertTrue(pre_etat.export_allowed)
        self.assertEqual(pre_etat.tantiemes_share_percent, 4.22)
        self.assertEqual(pre_etat.prorata_days_total_quarter, 91)
        self.assertEqual(pre_etat.prorata_days_seller, 44)
        self.assertAlmostEqual(
            pre_etat.seller_quarter_share_euro + pre_etat.buyer_quarter_reimbursement_euro,
            720.0,
            places=2,
        )
        self.assertEqual(pre_etat.works_fund_alur_attached_euro, 940.0)
        html_doc = render_pre_etat_date_html(dossier, pre_etat)
        self.assertIn("Art. L. 721-2 CCH", html_doc)

    def test_marketplace_moderation_workflow_from_particulier_to_publication(self) -> None:
        market = MarketplaceService()
        moderation_director = TenantContext(
            user_id="usr-dir-fr", agency_id="agency-france-reseau", role=MontyRole.DIRECTOR
        )
        listing = market.publish_listing(
            country_code=CountryCode.FR,
            publisher_type=PublisherType.PARTICULIER,
            publisher_label="Propriétaire Lyon 3e",
            title="T3 terrasse Part-Dieu",
            property_kind="Appartement",
            city="Lyon",
            sector_label="Part-Dieu",
            price_euro=415000,
            surface_m2=72,
            rooms=3,
            dpe="B",
            condition_label="Bon état",
            highlights=["Terrasse 12 m²", "Tram 4 min"],
            description="T3 lumineux avec terrasse, proche tramway.",
            photo_count=6,
        )
        self.assertEqual(listing.moderation_status, ListingModerationStatus.A_VERIFIER)

        visible_ids = [
            hit.listing.id
            for hit in market.search_listings(
                country_code=CountryCode.FR,
                origin_address="Lyon",
                only_within_perimeter=True,
                max_travel_minutes=60,
            )
        ]
        self.assertNotIn(listing.id, visible_ids)

        pending_ids = [item.id for item in market.list_pending_moderation(moderation_director)]
        self.assertIn(listing.id, pending_ids)

        approved = market.moderate_listing(
            moderation_director, listing_id=listing.id, approve=True, moderation_note="Photos et titre conformes."
        )
        self.assertEqual(approved.moderation_status, ListingModerationStatus.PUBLIEE)

        visible_ids = [
            hit.listing.id
            for hit in market.search_listings(
                country_code=CountryCode.FR,
                origin_address="Lyon",
                only_within_perimeter=True,
                max_travel_minutes=60,
            )
        ]
        self.assertIn(listing.id, visible_ids)


class MultiAgencyIsolationTests(unittest.TestCase):
    """Un conseiller de l'agence A ne doit jamais voir ni modifier les données de l'agence B."""

    def setUp(self) -> None:
        self.crm = CrmService()
        self.interconnections = InterconnectionsService()
        self.portfolio = PortfolioAndLeadsService(self.crm, self.interconnections)
        self.market = MarketplaceService()
        self.dir_a = TenantContext(user_id="usr-dir-a", agency_id="agency-a", role=MontyRole.DIRECTOR)
        self.dir_b = TenantContext(user_id="usr-dir-b", agency_id="agency-b", role=MontyRole.DIRECTOR)
        self.agent_a = TenantContext(user_id="usr-agent-a", agency_id="agency-a", role=MontyRole.AGENT)

    def test_contacts_notes_and_exchanges_are_isolated(self) -> None:
        contact = self.crm.create_contact(
            self.dir_a,
            full_name="Contact Agence A",
            email="contact.a@exemple.fr",
            phone="06 00 00 00 01",
            role=ContactRole.BUYER,
            city="Lyon",
            budget_euro=400000,
        )
        self.assertIn(contact.id, [c.id for c in self.crm.list_contacts(self.dir_a)])
        self.assertEqual(self.crm.list_contacts(self.dir_b), [])

        with self.assertRaises(PermissionError):
            self.crm.add_private_note(self.dir_b, contact_id=contact.id, content="Tentative inter-agences")
        with self.assertRaises(PermissionError):
            self.crm.log_exchange(
                self.dir_b, contact_id=contact.id, channel=ExchangeChannel.CALL, summary="Appel interdit"
            )
        with self.assertRaises(PermissionError):
            self.crm.export_contact_rgpd(self.dir_b, contact_id=contact.id)

        # Le SUPER_ADMIN reste le seul rôle autorisé à voir au-delà de son agence courante.
        root = TenantContext(user_id="usr-root", agency_id="agency-a", role=MontyRole.SUPER_ADMIN)
        self.assertIn(contact.id, [c.id for c in self.crm.list_contacts(root)])

    def test_properties_mandates_visits_and_transactions_are_isolated(self) -> None:
        prop = self.portfolio.create_property(
            self.dir_a,
            title="Maison Mandat A",
            sector="Lyon 6e",
            property_type="Maison",
            price=620000,
            surface=120,
            bedrooms=4,
            mandate="EXCLUSIF",
        )
        self.assertEqual(self.portfolio.list_properties(self.dir_b), [])

        with self.assertRaises(PermissionError):
            self.portfolio.update_property(self.dir_b, property_id=prop.id, price=590000)
        with self.assertRaises(PermissionError):
            self.portfolio.update_property(self.dir_b, property_id=prop.id, mandate="SIMPLE")
        with self.assertRaises(PermissionError):
            self.portfolio.create_visit(
                self.dir_b, property_id=prop.id, buyer_name="Intrusion", date_label="Lundi 9h"
            )
        with self.assertRaises(PermissionError):
            self.portfolio.create_transaction(
                self.dir_b, property_id=prop.id, buyer_name="Intrusion", offer_euro=600000
            )

        visit = self.portfolio.create_visit(
            self.agent_a, property_id=prop.id, buyer_name="Visiteur A", date_label="Mardi 18h"
        )
        tx = self.portfolio.create_transaction(
            self.agent_a, property_id=prop.id, buyer_name="Visiteur A", offer_euro=605000
        )
        self.assertEqual(self.portfolio.list_visits(self.dir_b), [])
        self.assertEqual(self.portfolio.list_transactions(self.dir_b), [])
        with self.assertRaises(PermissionError):
            self.portfolio.update_visit_status(
                self.dir_b, visit_id=visit.id, status=VisitStatus.REALISEE
            )
        with self.assertRaises(PermissionError):
            self.portfolio.update_transaction_stage(
                self.dir_b, tx_id=tx.id, stage=TransactionStage.ACTE
            )

    def test_public_leads_are_isolated(self) -> None:
        lead = self.portfolio.submit_public_lead(
            agency_id="agency-a",
            lead_kind=LeadKind.SELLER_VALUATION,
            email="vendeur.a@exemple.fr",
            city="Lyon",
            property_title="Maison 120 m²",
            rgpd_consent_granted=True,
        )
        self.assertIn(lead.id, [item.id for item in self.portfolio.list_public_leads(self.dir_a)])
        self.assertEqual(self.portfolio.list_public_leads(self.dir_b), [])

        with self.assertRaises(PermissionError):
            self.portfolio.update_public_lead_status(
                self.dir_b, lead_id=lead.id, status=LeadStatus.CONTACTED
            )

    def test_notifications_and_auto_tasks_are_isolated(self) -> None:
        self.portfolio.create_property(
            self.dir_a,
            title="Bien Notifié A",
            sector="Lyon 3e",
            price=390000,
            surface=68,
            bedrooms=2,
        )
        self.assertTrue(self.interconnections.list_notifications(self.dir_a))
        self.assertEqual(self.interconnections.list_notifications(self.dir_b), [])
        self.assertEqual(self.interconnections.list_auto_tasks(self.dir_b), [])

    def test_marketplace_moderation_is_isolated(self) -> None:
        listing = self.market.publish_listing(
            country_code=CountryCode.FR,
            publisher_type=PublisherType.PARTICULIER,
            publisher_label="Propriétaire Agence A",
            title="T2 Agence A",
            property_kind="Appartement",
            city="Lyon",
            sector_label="Part-Dieu",
            price_euro=280000,
            surface_m2=48,
            rooms=2,
            dpe="C",
            condition_label="Bon état",
            highlights=["Cave"],
            description="T2 investisseur.",
            photo_count=5,
            ctx=self.agent_a,
        )
        self.assertEqual(listing.agency_id, "agency-a")
        self.assertEqual(listing.moderation_status, ListingModerationStatus.A_VERIFIER)

        self.assertEqual(self.market.list_pending_moderation(self.dir_b), [])
        with self.assertRaises(PermissionError):
            self.market.moderate_listing(self.dir_b, listing_id=listing.id, approve=True)
        approved = self.market.moderate_listing(self.dir_a, listing_id=listing.id, approve=True)
        self.assertEqual(approved.moderation_status, ListingModerationStatus.PUBLIEE)


if __name__ == "__main__":
    unittest.main()
