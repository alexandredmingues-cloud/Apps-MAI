from __future__ import annotations

import asyncio
from dataclasses import replace
from pathlib import Path
import sys
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.v1 import router as api_router  # noqa: E402
from app.core.config import load_settings  # noqa: E402


class ReadinessProbeTests(unittest.TestCase):
    def setUp(self) -> None:
        api_router._READINESS_CACHE["at"] = 0.0
        api_router._READINESS_CACHE["payload"] = None

    def test_without_database_reports_degraded_and_never_claims_persistence(self) -> None:
        settings = replace(load_settings(), database_url="", environment="development")
        res = asyncio.run(api_router.readiness_check(settings=settings, sf=None))
        self.assertEqual(res.status, "degraded")
        self.assertFalse(res.database_configured)
        self.assertIsNone(res.database_reachable)
        self.assertIsNone(res.persistence_write_ok)
        self.assertIsNone(res.migrations_current)
        self.assertIsNotNone(res.checked_at)

    def test_storage_probe_is_verified_and_leaves_no_file_behind(self) -> None:
        settings = replace(load_settings(), database_url="", environment="development")
        res = asyncio.run(api_router.readiness_check(settings=settings, sf=None))
        self.assertIs(res.storage_writable, True)
        uploads = BACKEND_DIR / "storage" / "uploads"
        leftovers = list(uploads.glob("_healthcheck/*.txt")) if uploads.exists() else []
        self.assertEqual(leftovers, [])


if __name__ == "__main__":
    unittest.main()
