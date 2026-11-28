"""Tests unitaires — cartographie des erreurs de paiement Stripe."""
from __future__ import annotations

import httpx
import pytest
from fastapi import HTTPException

from app.core.stripe_errors import (
    map_stripe_http_error,
    require_checkout_session_payload,
    stripe_transport_guard,
)


def _resp(status_code: int, payload: dict | None = None) -> httpx.Response:
    return httpx.Response(
        status_code,
        json=payload
        if payload is not None
        else {"error": {"type": "invalid_request_error", "code": "card_declined"}},
        request=httpx.Request("POST", "https://api.stripe.com/v1/checkout/sessions"),
    )


def test_map_stripe_card_error_is_bad_gateway_structured() -> None:
    with pytest.raises(HTTPException) as ei:
        map_stripe_http_error(_resp(402), context="checkout_saas")
    assert ei.value.status_code == 502
    assert ei.value.detail["error"] == "stripe_upstream_error"
    assert ei.value.detail["stripe_code"] == "card_declined"
    assert ei.value.detail["context"] == "checkout_saas"


def test_map_stripe_auth_failure_is_service_unavailable() -> None:
    with pytest.raises(HTTPException) as ei:
        map_stripe_http_error(
            _resp(401, {"error": {"type": "invalid_request_error", "code": "api_key_expired"}}),
            context="checkout_rnic",
        )
    assert ei.value.status_code == 503
    assert ei.value.detail["error"] == "stripe_auth_failed"


def test_map_stripe_rate_limit() -> None:
    with pytest.raises(HTTPException) as ei:
        map_stripe_http_error(_resp(429, {"error": {"type": "rate_limit_error"}}), context="checkout_saas")
    assert ei.value.status_code == 503
    assert ei.value.detail["error"] == "stripe_rate_limited"


def test_transport_timeout() -> None:
    with pytest.raises(HTTPException) as ei:
        stripe_transport_guard(httpx.TimeoutException("timeout"))
    assert ei.value.status_code == 504
    assert ei.value.detail["error"] == "stripe_timeout"


def test_require_checkout_session_payload() -> None:
    ok = require_checkout_session_payload(
        {"id": "cs_test_1", "url": "https://checkout.stripe.com/c/pay/cs_test_1"},
        context="checkout_saas",
    )
    assert ok["id"] == "cs_test_1"
    with pytest.raises(HTTPException) as ei:
        require_checkout_session_payload({"id": "cs_test_1"}, context="checkout_saas")
    assert ei.value.detail["error"] == "stripe_incomplete_session"
