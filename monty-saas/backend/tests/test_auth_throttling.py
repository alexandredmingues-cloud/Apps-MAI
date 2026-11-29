"""Anti brute-force sur les points d'entrée d'authentification non authentifiés.

Constat corrigé : `/auth/login`, `/auth/register`, `/auth/register-client`,
`/team/invites/claim` et `/auth/firebase-exchange` n'avaient aucune limitation
de débit, ce qui autorisait le bourrage d'identifiants et la création massive
de comptes (OWASP A07).
"""
from __future__ import annotations

import asyncio
import dataclasses
import pathlib
import sys
import unittest
from types import SimpleNamespace

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi import HTTPException  # noqa: E402

from app.api.v1 import deps as deps_module  # noqa: E402
from app.core.config import load_settings  # noqa: E402
from app.core.security import SlidingWindowRateLimiter  # noqa: E402


def _request(ip: str = "203.0.113.7", forwarded: str | None = None):
    headers = {"x-forwarded-for": forwarded} if forwarded else {}
    return SimpleNamespace(client=SimpleNamespace(host=ip), headers=headers)


def _settings(**overrides):
    return dataclasses.replace(load_settings(), **overrides)


class AuthThrottlingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.settings = _settings(auth_rate_limit_enabled=True, trust_proxy_headers=False)

    def _attempt(self, limiter, *, scope="login", account="victime@monty.fr", request=None):
        deps_module.enforce_auth_rate_limit(
            request or _request(),
            self.settings,
            scope,
            account,
            limiter=limiter,
        )

    def test_login_is_blocked_after_five_attempts_on_same_account(self) -> None:
        limiter = SlidingWindowRateLimiter(clock=lambda: 1000.0)
        for _ in range(5):
            self._attempt(limiter)

        with self.assertRaises(HTTPException) as raised:
            self._attempt(limiter)
        self.assertEqual(raised.exception.status_code, 429)
        self.assertIn("Retry-After", raised.exception.headers)

    def test_other_accounts_are_not_locked_out(self) -> None:
        limiter = SlidingWindowRateLimiter(clock=lambda: 1000.0)
        for _ in range(5):
            self._attempt(limiter, account="victime@monty.fr")
        self._attempt(limiter, account="autre@monty.fr")  # ne doit pas lever

    def test_window_expiry_unlocks_account(self) -> None:
        now = {"value": 1000.0}
        limiter = SlidingWindowRateLimiter(clock=lambda: now["value"])
        for _ in range(6):
            try:
                self._attempt(limiter)
            except HTTPException:
                pass
        now["value"] += 301.0
        self._attempt(limiter)  # fenêtre de 5 min écoulée

    def test_ip_limit_stops_spraying_across_accounts(self) -> None:
        limiter = SlidingWindowRateLimiter(clock=lambda: 1000.0)
        for index in range(30):
            self._attempt(limiter, account=f"cible{index}@monty.fr")
        with self.assertRaises(HTTPException) as raised:
            self._attempt(limiter, account="cible31@monty.fr")
        self.assertEqual(raised.exception.status_code, 429)

    def test_forwarded_for_is_ignored_without_trusted_proxy(self) -> None:
        untrusted = _settings(trust_proxy_headers=False)
        trusted = _settings(trust_proxy_headers=True)
        self.assertEqual(deps_module.client_ip(_request(forwarded="198.51.100.9"), untrusted), "203.0.113.7")
        self.assertEqual(deps_module.client_ip(_request(forwarded="198.51.100.9"), trusted), "198.51.100.9")

    def test_kill_switch_disables_throttling(self) -> None:
        limiter = SlidingWindowRateLimiter(clock=lambda: 1000.0)
        for _ in range(4):
            self._attempt(limiter)
        disabled = _settings(auth_rate_limit_enabled=False)
        deps_module.enforce_auth_rate_limit(_request(), disabled, "login", "victime@monty.fr", limiter=limiter)

    def test_account_digest_does_not_leak_email_in_key(self) -> None:
        seen: list[str] = []
        limiter = SlidingWindowRateLimiter(clock=lambda: 1000.0)
        original = limiter.check_and_consume

        def spy(key, *, max_requests, window_seconds):
            seen.append(key)
            return original(key, max_requests=max_requests, window_seconds=window_seconds)

        limiter.check_and_consume = spy  # type: ignore[method-assign]
        self._attempt(limiter, account="victime@monty.fr")
        self.assertTrue(any(":acct:" in key for key in seen))
        self.assertFalse(any("victime" in key for key in seen))


class AuthEndpointThrottlingIntegrationTests(unittest.TestCase):
    """Vérifie que les endpoints d'authentification appellent réellement le limiteur."""

    def test_login_endpoint_returns_429_after_repeated_failures(self) -> None:
        from app.api.v1.router import LoginRequest, login_account

        limiter = SlidingWindowRateLimiter(clock=lambda: 1000.0)
        original = deps_module._auth_limiter
        deps_module._auth_limiter = limiter
        try:
            body = LoginRequest(email="spray-target@monty.fr", password="MauvaisMotDePasse1!")
            statuses: list[int] = []
            for _ in range(7):
                try:
                    asyncio.run(login_account(body, _request(), _settings(), sf=None))
                    statuses.append(200)
                except HTTPException as exc:
                    statuses.append(exc.status_code)
        finally:
            deps_module._auth_limiter = original
        self.assertEqual(statuses[:5], [401, 401, 401, 401, 401])
        self.assertEqual(statuses[5:], [429, 429])


if __name__ == "__main__":
    unittest.main()
