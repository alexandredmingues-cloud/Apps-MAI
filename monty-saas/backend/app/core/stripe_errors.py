"""Stripe HTTP / transport error mapping — never leak upstream bodies."""

from __future__ import annotations

from typing import Any

import httpx
from fastapi import HTTPException, status


def map_stripe_http_error(
    resp: httpx.Response,
    *,
    context: str = "Stripe",
) -> HTTPException:
    """
    Map a non-2xx Stripe API response to a safe HTTPException.

    Rules:
    - Never include Stripe response body in the client-facing detail.
    - Distinguish auth, rate-limit, and generic upstream failures.
    """
    code = resp.status_code

    if code in (401, 403):
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"{context} : authentification API refusée (clé ou permissions).",
        )
    if code == 429:
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"{context} : limite de débit atteinte, réessayez plus tard.",
        )
    if 400 <= code < 500:
        return HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"{context} : requête refusée par Stripe ({code}).",
        )
    return HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"{context} : erreur temporaire du service de paiement ({code}).",
    )


def stripe_transport_guard(
    exc: BaseException,
    *,
    context: str = "Stripe",
) -> HTTPException:
    """Map httpx transport failures (timeout, connect, etc.) to safe HTTPExceptions."""
    if isinstance(exc, httpx.TimeoutException):
        return HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=f"{context} : délai d'attente dépassé.",
        )
    if isinstance(exc, httpx.ConnectError):
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"{context} : service de paiement injoignable.",
        )
    if isinstance(exc, httpx.HTTPError):
        return HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"{context} : erreur de transport vers le service de paiement.",
        )
    return HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"{context} : erreur inattendue lors de l'appel paiement.",
    )


def require_checkout_session_payload(
    data: dict[str, Any],
    *,
    context: str = "Stripe Checkout",
) -> dict[str, str]:
    """Validate minimal Checkout Session fields; raise if id/url missing."""
    session_id = str(data.get("id") or "").strip()
    checkout_url = str(data.get("url") or "").strip()
    if not session_id or not checkout_url:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"{context} : réponse de session incomplète.",
        )
    return {"checkout_session_id": session_id, "checkout_url": checkout_url}
