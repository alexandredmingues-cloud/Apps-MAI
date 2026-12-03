from __future__ import annotations

import asyncio
from datetime import date, timedelta
from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.rbac import MontyRole, TenantContext  # noqa: E402
from app.domain.authorized_feeds_service import (  # noqa: E402
    AuthorizedListingFeedsService,
    FeedFormat,
)
from app.domain.country_packs import CountryCode  # noqa: E402
from app.domain.crm_service import ContactRole, CrmService  # noqa: E402
from app.domain.marketplace_service import MarketplaceService, PublisherType  # noqa: E402
from app.workers.redis_tasks import (  # noqa: E402
    WorkerSettings,
    run_authorized_feeds_sync_job,
    run_csv_excel_import_job,
    run_rgpd_retention_sweep,
)

SAMPLE_XML = """<?xml version="1.0" encoding="utf-8"?>
<biens>
  <bien>
    <id>ARQ-REPLAY-1</id>
    <titre>Appartement T3 Croix-Rousse</titre>
    <type_bien>Appartement</type_bien>
    <ville>Lyon</ville>
    <quartier>Croix-Rousse</quartier>
    <prix>395000</prix>
    <surface_m2>74</surface_m2>
    <pieces>3</pieces>
    <dpe>C</dpe>
    <description>Appartement lumineux avec balcon, proche des commerces.</description>
    <url>https://partenaire-immo.fr/biens/arq-replay-1</url>
  </bien>
</biens>"""


class ArqWorkerRestartRecoveryTests(unittest.TestCase):
    def test_worker_settings_register_every_job_and_cron_after_restart(self) -> None:
        registered = {job.__name__ for job in WorkerSettings.functions}
        self.assertEqual(
            registered,
            {
                "run_csv_excel_import_job",
                "run_rgpd_retention_sweep",
                "run_dvf_sync_job",
                "run_authorized_feeds_sync_job",
            },
        )
        self.assertEqual(len(WorkerSettings.cron_jobs), 3)

    def test_csv_import_replay_after_restart_does_not_duplicate_contacts(self) -> None:
        crm = CrmService()
        director = TenantContext(user_id="usr-director", agency_id="agency-arq", role=MontyRole.DIRECTOR)
        crm.create_contact(
            director,
            full_name="Contact Déjà Présent",
            email="deja.present@exemple.fr",
            role=ContactRole.BUYER,
            country_code=CountryCode.FR,
            city="Lyon",
            budget_euro=300000,
        )
        csv_text = (
            "nom;email;telephone;ville;budget;role;pays\n"
            "Nouveau Contact;nouveau@exemple.fr;+33612345678;Nantes;250000;BUYER;FR\n"
            "Contact Déjà Présent;deja.present@exemple.fr;0642189011;Lyon;300000;BUYER;FR\n"
        )

        first = asyncio.run(
            run_csv_excel_import_job(
                {"crm_service": crm},
                agency_id="agency-arq",
                actor_user_id="usr-director",
                csv_text=csv_text,
                default_country="FR",
            )
        )
        self.assertEqual(first["imported_count"], 1)
        self.assertEqual(first["skipped_duplicates"], 1)
        count_after_first = len(crm.list_contacts(director))

        # ARQ rejoue le job dans un nouveau processus : le contexte est recréé, la persistance reste.
        replay = asyncio.run(
            run_csv_excel_import_job(
                {"crm_service": crm},
                agency_id="agency-arq",
                actor_user_id="usr-director",
                csv_text=csv_text,
                default_country="FR",
            )
        )
        self.assertEqual(replay["imported_count"], 0, replay)
        self.assertEqual(replay["skipped_duplicates"], 2, replay)
        self.assertEqual(len(crm.list_contacts(director)), count_after_first)

    def test_rgpd_sweep_replay_after_restart_does_not_anonymize_twice(self) -> None:
        crm = CrmService()
        director = TenantContext(user_id="usr-director", agency_id="agency-arq", role=MontyRole.DIRECTOR)
        crm.create_contact(
            director,
            full_name="Contact Expiré ARQ",
            email="expire.arq@exemple.fr",
            role=ContactRole.PROSPECT,
            country_code=CountryCode.FR,
            retention_until=(date.today() - timedelta(days=3)).isoformat(),
        )

        first = asyncio.run(run_rgpd_retention_sweep({"crm_service": crm}))
        self.assertEqual(first["anonymized_count"], 1)
        replay = asyncio.run(run_rgpd_retention_sweep({"crm_service": crm}))
        self.assertEqual(replay["anonymized_count"], 0, replay)

        anonymized = [c for c in crm.list_contacts(director) if c.is_anonymized]
        self.assertEqual(len(anonymized), 1)
        self.assertEqual(anonymized[0].full_name, "[Contact anonymisé RGPD]")

    def test_authorized_feeds_sync_replay_after_restart_is_idempotent(self) -> None:
        market = MarketplaceService()
        feeds = AuthorizedListingFeedsService(market)
        director = TenantContext(user_id="usr-director", agency_id="agency-arq", role=MontyRole.DIRECTOR)
        feed = feeds.register_feed(
            director,
            name="Partenaire ARQ Replay",
            country_code=CountryCode.FR,
            publisher_type=PublisherType.AGENCE,
            feed_format=FeedFormat.XML,
            feed_url="https://partenaire-immo.fr/export.xml",
            agreement_confirmed=True,
            auto_publish_verified_agency=True,
        )

        def job_ctx() -> dict:
            return {
                "feeds_service": feeds,
                "fetcher": lambda _url: SAMPLE_XML,
                "robots_fetcher": lambda _url: "User-agent: *\nAllow: /\n",
            }

        first = asyncio.run(
            run_authorized_feeds_sync_job(job_ctx(), agency_ids=["agency-arq"])
        )
        self.assertEqual(first["feeds_processed"], 1)
        self.assertEqual(first["reports"][0]["accepted_count"], 1)
        count_after_first = len(
            market.search_listings(
                country_code=CountryCode.FR,
                origin_address="Lyon",
                only_within_perimeter=False,
            )
        )

        replay = asyncio.run(
            run_authorized_feeds_sync_job(job_ctx(), agency_ids=["agency-arq"])
        )
        self.assertEqual(replay["feeds_processed"], 1)
        self.assertEqual(replay["reports"][0]["accepted_count"], 0, replay)
        self.assertEqual(replay["reports"][0]["skipped_duplicates"], 1, replay)

        count_after_replay = len(
            market.search_listings(
                country_code=CountryCode.FR,
                origin_address="Lyon",
                only_within_perimeter=False,
            )
        )
        self.assertEqual(count_after_replay, count_after_first)


if __name__ == "__main__":
    unittest.main()
