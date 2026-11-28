"""Cartographie des erreurs Stripe vers des réponses API stables (sans fuite de secrets)."""
from __future__ import annotations

from typing import Any

import httpx
from fastapi import HTTPException, status


def _stripe_error_code(resp: httpx.Response) -> str:
    try:
        payload = resp.json()
    except Exception:
        return "unknown"
    err = payload.get("error") if isinstance(payload, dict) else None
    if not isinstance(err, dict):
        return "unknown"
    code = str(err.get("code") or err.get("type") or "unknown").strip()
    return code[:64] or "unknown"


def map_stripe_http_error(resp: httpx.Response, *, context: str) -> None:
    """Lève une HTTPException 502/503 structurée pour une réponse Stripe non réussie."""
    code = _stripe_error_code(resp)
    if resp.status_code in (401, 403):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "stripe_auth_failed",
                "context": context,
                "stripe_code": code,
            },
        )
    if resp.status_code == 429:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "stripe_rate_limited",
                "context": context,
                "stripe_code": code,
            },
        )
    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail={
            "error": "stripe_upstream_error",
            "context": context,
            "http_status": resp.status_code,
            "stripe_code": code,
        },
    )


def stripe_transport_guard(exc: BaseException) -> None:
    """Lève une HTTPException pour timeout / réseau vers Stripe."""
    if isinstance(exc, httpx.TimeoutException):
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail={
                "error": "stripe_timeout",
                "message": "Délai dépassé lors de l'appel Stripe.",
            },
        ) from exc
    if isinstance(exc, httpx.RequestError):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "error": "stripe_unreachable",
                "message": "Service Stripe injoignable.",
            },
        ) from exc
    raise exc


def require_checkout_session_payload(data: dict[str, Any], *, context: str) -> dict[str, str]:
    session_id = str(data.get("id") or "").strip()
    checkout_url = str(data.get("url") or "").strip()
    if not session_id or not checkout_url:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "error": "stripe_incomplete_session",
                "context": context,
                "message": "Réponse Checkout Stripe incomplète.",
            },
        )
    return {"id": session_id, "url": checkout_url}
