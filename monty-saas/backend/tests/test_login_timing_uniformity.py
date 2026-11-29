"""Le login ne doit pas révéler l'existence d'un compte par son temps de réponse.

Constat corrigé : un e-mail inconnu levait `ValueError` immédiatement (quelques
microsecondes) alors qu'un e-mail valide payait scrypt (n=2**14). Le message
d'erreur était identique, mais la latence distinguait les deux cas — énumération
de comptes à l'aveugle, puis ciblage du brute-force.
"""
from __future__ import annotations

import pathlib
import sys
import time
import unittest

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import load_settings  # noqa: E402
from app.core.security import (  # noqa: E402
    dummy_password_hash,
    hash_password,
    verify_password_or_dummy,
)
from app.domain.auth_and_billing import AuthService  # noqa: E402

# Coût plancher du travail factice : scrypt n=2**14 dépasse la dizaine de ms même
# sur un runner lent, alors que le chemin sans travail était sous la milliseconde.
_MIN_HASH_SECONDS = 0.010


def _login(service: AuthService, settings, email: str, password: str):
    """Tente un login et renvoie None : on ne mesure que le coût, pas le résultat."""
    try:
        return service.login(email=email, password=password, settings=settings)
    except ValueError:
        return None


def _timed(fn) -> tuple[float, object]:
    start = time.perf_counter()
    result = fn()
    return time.perf_counter() - start, result


class DummyVerificationTests(unittest.TestCase):
    def test_missing_hash_consumes_hash_time_and_fails(self) -> None:
        elapsed, result = _timed(lambda: verify_password_or_dummy("motdepasse-test", None))
        self.assertFalse(result)
        self.assertGreater(elapsed, _MIN_HASH_SECONDS)

    def test_known_hash_still_verified_normally(self) -> None:
        stored = hash_password("motdepasse-test")
        self.assertTrue(verify_password_or_dummy("motdepasse-test", stored))
        self.assertFalse(verify_password_or_dummy("mauvais-mot-de-passe", stored))

    def test_dummy_hash_shape_matches_real_hashes(self) -> None:
        dummy = dummy_password_hash()
        self.assertTrue(dummy.startswith("scrypt$16384$8$1$"))
        self.assertEqual(dummy, dummy_password_hash(), "empreinte factice recalculée à chaque appel")

    def test_unknown_and_known_email_costs_are_comparable(self) -> None:
        settings = load_settings()
        service = AuthService()
        stored = hash_password("motdepasse-test")

        unknown, _ = _timed(
            lambda: _login(service, settings, "inconnu@example.com", "motdepasse-test")
        )
        known, _ = _timed(lambda: verify_password_or_dummy("motdepasse-test", stored))

        self.assertGreater(unknown, _MIN_HASH_SECONDS)
        ratio = unknown / known
        self.assertGreater(ratio, 0.3, f"chemin inconnu trop rapide (ratio {ratio:.2f})")
        self.assertLess(ratio, 3.0, f"chemin inconnu anormalement lent (ratio {ratio:.2f})")

    def test_error_message_does_not_distinguish_unknown_email(self) -> None:
        settings = load_settings()
        service = AuthService()
        with self.assertRaises(ValueError) as raised:
            service.login(email="inconnu@example.com", password="motdepasse-test", settings=settings)
        self.assertEqual(str(raised.exception), "Identifiants invalides.")

    def test_postgres_path_uses_constant_cost_helper(self) -> None:
        """La voie PostgreSQL est la voie de production : elle doit utiliser le même helper."""
        source = (BACKEND_DIR / "app" / "db" / "postgres_repositories.py").read_text(encoding="utf-8")
        login_section = source.split("async def login(", 1)[1].split("async def ", 1)[0]
        self.assertIn("verify_password_or_dummy(password, None)", login_section)
        self.assertNotIn("verify_password(password,", login_section)


if __name__ == "__main__":
    unittest.main()
