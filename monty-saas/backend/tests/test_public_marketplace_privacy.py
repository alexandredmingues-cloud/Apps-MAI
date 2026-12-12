from __future__ import annotations

import asyncio
from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.v1.marketplace_router import search_marketplace_listings  # noqa: E402
from app.domain.country_packs import CountryCode  # noqa: E402
from app.domain.real_estate_engines import SearchPerimeterMode, TransportMode  # noqa: E402


class PublicMarketplacePrivacyTests(unittest.TestCase):
    def test_public_listing_search_never_exposes_internal_moderation_note(self) -> None:
        res = asyncio.run(
            search_marketplace_listings(
                country_code=CountryCode.FR,
                publisher_type=None,
                origin_address="Lyon",
                origin_lat=45.7640,
                origin_lon=4.8357,
                search_mode=SearchPerimeterMode.TRAVEL_TIME,
                transport_mode=TransportMode.TRAM,
                max_radius_km=20,
                max_travel_minutes=35,
                max_price_euro=None,
                min_surface_m2=0,
                only_within_perimeter=True,
                price_index_category=None,
                sort_by="default",
                sf=None,
            )
        )
        self.assertGreater(res["count"], 0)
        for hit in res["hits"]:
            self.assertNotIn("moderation_note", hit["listing"])
            self.assertIn("price_euro", hit["listing"])
            self.assertIn("is_synthetic", hit["listing"]["price_index"])


if __name__ == "__main__":
    unittest.main()
