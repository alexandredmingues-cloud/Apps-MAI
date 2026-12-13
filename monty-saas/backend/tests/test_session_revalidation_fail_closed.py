"""Fail-closed tests for production session revalidation."""

from __future__ import annotations

import asyncio
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.v1.deps import _revalidate_session  # noqa: E402
from app.core.rbac import MontyRole, TenantContext  # noqa: E402


class SessionRevalidationWithoutDatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ctx = TenantContext(
            user_id="00000000-0000-0000-0000-000000000001",
            agency_id="00000000-0000-0000-0000-0000000000c1",
            role=MontyRole.AGENT,
        )

    def test_production_session_is_rejected_when_database_is_unconfigured(self) -> None:
        settings = SimpleNamespace(is_production=True)
        self.assertFalse(asyncio.run(_revalidate_session(self.ctx, None, settings)))

    def test_non_production_session_keeps_explicit_local_fallback(self) -> None:
        settings = SimpleNamespace(is_production=False)
        self.assertTrue(asyncio.run(_revalidate_session(self.ctx, None, settings)))


if __name__ == "__main__":
    unittest.main()
