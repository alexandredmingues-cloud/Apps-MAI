"""En-têtes de sécurité HTTP et filtrage de l'hôte.

Constat corrigé : l'API ne renvoyait ni `X-Content-Type-Options`, ni
`X-Frame-Options`, ni `Referrer-Policy`, ni HSTS, et acceptait n'importe quel
en-tête `Host`. Les tests interrogent l'ASGI directement : aucun réseau, aucune
base, donc aucun faux positif lié à un environnement particulier.
"""
from __future__ import annotations

import pathlib
import sys
import unittest

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from starlette.applications import Starlette  # noqa: E402
from starlette.middleware.trustedhost import TrustedHostMiddleware  # noqa: E402
from starlette.responses import JSONResponse  # noqa: E402
from starlette.routing import Route  # noqa: E402

from app.core.http_hardening import SecurityHeadersMiddleware  # noqa: E402


async def _ok(_request):
    return JSONResponse({"ok": True})


def _build_app(**middleware_kwargs) -> Starlette:
    app = Starlette(routes=[Route("/api/v1/health", _ok), Route("/docs", _ok)])
    app.add_middleware(SecurityHeadersMiddleware, **middleware_kwargs)
    return app


def _request(app, path: str, *, headers: dict[str, str] | None = None, scheme: str = "http"):
    """Exécute l'ASGI et renvoie (status, en-têtes) sans client HTTP."""
    raw_headers = [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()]
    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": scheme,
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": raw_headers,
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    }
    captured: dict = {}

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        if message["type"] == "http.response.start":
            captured["status"] = message["status"]
            captured["headers"] = {
                k.decode().lower(): v.decode() for k, v in message.get("headers", [])
            }

    import asyncio

    asyncio.run(app(scope, receive, send))
    return captured.get("status"), captured.get("headers", {})


class SecurityHeadersTests(unittest.TestCase):
    def test_hardening_headers_present_on_api_response(self) -> None:
        status, headers = _request(_build_app(), "/api/v1/health")
        self.assertEqual(status, 200)
        self.assertEqual(headers["x-content-type-options"], "nosniff")
        self.assertEqual(headers["x-frame-options"], "DENY")
        self.assertEqual(headers["referrer-policy"], "no-referrer")
        self.assertIn("frame-ancestors 'none'", headers["content-security-policy"])

    def test_csp_is_limited_to_api_paths(self) -> None:
        _, headers = _request(_build_app(), "/docs")
        self.assertNotIn("content-security-policy", headers)
        self.assertEqual(headers["x-frame-options"], "DENY")

    def test_hsts_only_in_production_over_tls(self) -> None:
        _, dev_headers = _request(_build_app(is_production=False), "/api/v1/health", scheme="https")
        self.assertNotIn("strict-transport-security", dev_headers)

        _, prod_http = _request(_build_app(is_production=True), "/api/v1/health", scheme="http")
        self.assertNotIn("strict-transport-security", prod_http)

        _, prod_https = _request(_build_app(is_production=True), "/api/v1/health", scheme="https")
        self.assertIn("max-age=31536000", prod_https["strict-transport-security"])

    def test_forwarded_proto_ignored_unless_proxy_trusted(self) -> None:
        untrusted = _build_app(is_production=True, trust_proxy_headers=False)
        _, headers = _request(untrusted, "/api/v1/health", headers={"x-forwarded-proto": "https"})
        self.assertNotIn("strict-transport-security", headers)

        trusted = _build_app(is_production=True, trust_proxy_headers=True)
        _, headers = _request(trusted, "/api/v1/health", headers={"x-forwarded-proto": "https"})
        self.assertIn("strict-transport-security", headers)

    def test_auth_responses_are_not_cacheable(self) -> None:
        app = Starlette(routes=[Route("/api/v1/auth/login", _ok), Route("/api/v1/health", _ok)])
        app.add_middleware(SecurityHeadersMiddleware)
        _, auth_headers = _request(app, "/api/v1/auth/login")
        self.assertEqual(auth_headers["cache-control"], "no-store")
        _, health_headers = _request(app, "/api/v1/health")
        self.assertNotIn("cache-control", health_headers)

    def test_existing_header_is_not_overwritten(self) -> None:
        async def handler(_request):
            return JSONResponse({"ok": True}, headers={"X-Frame-Options": "SAMEORIGIN"})

        app = Starlette(routes=[Route("/api/v1/health", handler)])
        app.add_middleware(SecurityHeadersMiddleware)
        _, headers = _request(app, "/api/v1/health")
        self.assertEqual(headers["x-frame-options"], "SAMEORIGIN")


class AuthRateLimitTests(unittest.TestCase):
    """La limitation d'authentification ne dépend pas d'une IP proxy non déclarée."""

    @staticmethod
    def _request(headers: dict[str, str] | None = None):
        from starlette.requests import Request

        return Request(
            {
                "type": "http",
                "method": "POST",
                "path": "/api/v1/auth/login",
                "headers": [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()],
                "client": ("203.0.113.10", 4242),
                "server": ("testserver", 80),
                "scheme": "http",
                "http_version": "1.1",
                "query_string": b"",
            }
        )

    def test_proxy_headers_are_ignored_by_default(self) -> None:
        import dataclasses
        from app.api.v1.deps import client_ip
        from app.core.config import load_settings

        settings = dataclasses.replace(load_settings(), trust_proxy_headers=False)
        request = self._request({"x-forwarded-for": "198.51.100.7, 10.0.0.1"})
        self.assertEqual(client_ip(request, settings), "203.0.113.10")

    def test_trusted_proxy_uses_the_first_forwarded_address(self) -> None:
        import dataclasses
        from app.api.v1.deps import client_ip
        from app.core.config import load_settings

        settings = dataclasses.replace(load_settings(), trust_proxy_headers=True)
        request = self._request({"x-forwarded-for": "198.51.100.7, 10.0.0.1"})
        self.assertEqual(client_ip(request, settings), "198.51.100.7")

    def test_rate_limit_raises_429_with_retry_after(self) -> None:
        import dataclasses
        import uuid

        from fastapi import HTTPException

        from app.api.v1.deps import enforce_auth_rate_limit
        from app.core.config import load_settings

        settings = dataclasses.replace(load_settings(), auth_rate_limit_enabled=True)
        request = self._request()
        identity = f"test-{uuid.uuid4()}"
        enforce_auth_rate_limit(
            request, settings, scope="test", identity=identity, max_requests=2, window_seconds=60
        )
        enforce_auth_rate_limit(
            request, settings, scope="test", identity=identity, max_requests=2, window_seconds=60
        )
        with self.assertRaises(HTTPException) as raised:
            enforce_auth_rate_limit(
                request, settings, scope="test", identity=identity, max_requests=2, window_seconds=60
            )
        self.assertEqual(raised.exception.status_code, 429)
        self.assertIn("Retry-After", raised.exception.headers)


class TrustedHostTests(unittest.TestCase):
    def _host_app(self, allowed: list[str]) -> Starlette:
        app = Starlette(routes=[Route("/api/v1/health", _ok)])
        app.add_middleware(SecurityHeadersMiddleware)
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed)
        return app

    def test_foreign_host_is_rejected(self) -> None:
        status, _ = _request(self._host_app(["api.monty.fr"]), "/api/v1/health", headers={"host": "evil.example"})
        self.assertEqual(status, 400)

    def test_allowed_host_passes(self) -> None:
        status, _ = _request(self._host_app(["api.monty.fr"]), "/api/v1/health", headers={"host": "api.monty.fr"})
        self.assertEqual(status, 200)


class AppWiringTests(unittest.TestCase):
    def test_settings_expose_allowed_hosts_and_storage_flags(self) -> None:
        from app.core.config import load_settings

        settings = load_settings()
        self.assertIsInstance(settings.allowed_hosts, tuple)
        self.assertFalse(settings.storage_allow_local_fallback)
        self.assertTrue(settings.auth_rate_limit_enabled)

    def test_app_builds_with_allowed_hosts_configured(self) -> None:
        import dataclasses
        import os
        from unittest.mock import patch

        from app.main import create_app

        with patch.dict(os.environ, {"ALLOWED_HOSTS": "api.monty.fr,monty.fr"}):
            app = create_app()
        self.assertIsNotNone(app)


if __name__ == "__main__":
    unittest.main()
