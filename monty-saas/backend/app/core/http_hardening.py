"""En-têtes de sécurité HTTP et filtrage d'hôte.

L'API ne posait aucun en-tête de durcissement : `grep -rn "nosniff|X-Frame-Options|
Strict-Transport-Security|TrustedHost" app` ne renvoyait rien. Une réponse JSON
pouvait donc être interprétée hors de son type déclaré, encadrée par un site
tiers, ou indexée par un cache intermédiaire.
"""
from __future__ import annotations

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

_CSP_API = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
_CACHE_SENSITIVE_PREFIXES = ("/api/v1/auth",)


class SecurityHeadersMiddleware:
    def __init__(
        self,
        app: ASGIApp,
        *,
        is_production: bool = False,
        trust_proxy_headers: bool = False,
    ) -> None:
        self.app = app
        self._is_production = is_production
        self._trust_proxy_headers = trust_proxy_headers

    def _is_https(self, scope: Scope) -> bool:
        if scope.get("scheme") == "https":
            return True
        if not self._trust_proxy_headers:
            return False
        forwarded = Headers(scope=scope).get("x-forwarded-proto", "")
        return forwarded.split(",")[0].strip().lower() == "https"

    def _extra_headers(self, scope: Scope) -> dict[str, str]:
        path = scope.get("path", "")
        headers = {
            "x-content-type-options": "nosniff",
            "x-frame-options": "DENY",
            "referrer-policy": "no-referrer",
            "cross-origin-resource-policy": "same-site",
        }
        if path.startswith("/api"):
            headers["content-security-policy"] = _CSP_API
        if path.startswith(_CACHE_SENSITIVE_PREFIXES):
            headers["cache-control"] = "no-store"
        if self._is_production and self._is_https(scope):
            headers["strict-transport-security"] = "max-age=31536000; includeSubDomains"
        return headers

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        extra = self._extra_headers(scope)

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in extra.items():
                    headers.setdefault(name, value)
            await send(message)

        await self.app(scope, receive, send_with_headers)
