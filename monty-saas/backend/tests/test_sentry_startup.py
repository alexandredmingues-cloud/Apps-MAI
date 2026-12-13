from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import load_settings  # noqa: E402
from app.core.observability import init_sentry  # noqa: E402


class SentryStartupTests(unittest.TestCase):
    """Sentry is optional: enabling it must never prevent the API from booting.

    The crash this guards against only happens when ``create_app()`` runs with a
    DSN set, because ``sentry_sdk.init`` then activates the Starlette
    integration. A bare ``import app.main`` does not trigger it.
    """

    def test_create_app_boots_with_sentry_dsn(self) -> None:
        env = {
            **os.environ,
            "ENVIRONMENT": "development",
            "DATABASE_URL": "",
            "SENTRY_DSN": "https://publickey@example.invalid/1",
            "SENTRY_AGENT_HINTS": "0",
            "PYTHONPATH": str(BACKEND_DIR),
        }
        result = subprocess.run(
            [sys.executable, "-c", "from app.main import create_app; create_app()"],
            cwd=str(BACKEND_DIR),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)

    def test_init_sentry_is_noop_without_dsn(self) -> None:
        with patch.dict(os.environ, {"SENTRY_DSN": ""}, clear=False):
            self.assertFalse(init_sentry(load_settings()))


if __name__ == "__main__":
    unittest.main()
