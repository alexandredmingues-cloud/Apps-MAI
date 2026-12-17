from __future__ import annotations

import os
from pathlib import Path
from dataclasses import replace
import subprocess
import sys
import types
import unittest
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings, load_settings  # noqa: E402
from app.core.observability import init_sentry  # noqa: E402


def _settings(dsn: str) -> Settings:
    return replace(load_settings(), sentry_dsn=dsn)


class SentryInitResilienceTests(unittest.TestCase):
    """La télémétrie ne doit jamais empêcher l'API de démarrer."""

    def test_init_sentry_returns_false_without_dsn(self) -> None:
        self.assertFalse(init_sentry(_settings("")))

    def test_init_sentry_initializes_with_pinned_sdk(self) -> None:
        # Avec starlette 1.10.0 et sans jinja2, l'intégration Starlette de
        # sentry-sdk lève ImportError jusqu'à la version 2.55.0 incluse : le
        # garde-fou ci-dessous éviterait la panne mais la télémétrie resterait
        # muette. Ce test couple donc l'épingle de requirements.txt au comportement.
        self.assertTrue(init_sentry(_settings("https://publickey@example.invalid/1")))

    def test_init_sentry_swallows_initialization_error(self) -> None:
        broken_sdk = types.SimpleNamespace(init=self._raise_import_error)

        with patch.dict(sys.modules, {"sentry_sdk": broken_sdk}):
            with self.assertLogs("monty.api", level="WARNING") as captured:
                self.assertFalse(init_sentry(_settings("https://publickey@example.invalid/1")))

        self.assertIn("sentry_init_failed", captured.output[0])
        self.assertIn("jinja2 must be installed", captured.output[0])

    def test_create_app_boots_with_sentry_dsn(self) -> None:
        env = {
            **os.environ,
            "ENVIRONMENT": "development",
            "DATABASE_URL": "",
            "SENTRY_DSN": "https://publickey@example.invalid/1",
            "PYTHONPATH": str(BACKEND_DIR),
        }
        result = subprocess.run(
            [sys.executable, "-c", "import app.main; print('boot ok')"],
            cwd=str(BACKEND_DIR),
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("boot ok", result.stdout)

    @staticmethod
    def _raise_import_error(*_args, **_kwargs) -> None:
        raise ImportError("jinja2 must be installed to use Jinja2Templates")


if __name__ == "__main__":
    unittest.main()
