"""Unit tests for Stripe error mapping (no network)."""

from __future__ import annotations

import httpx
import pytest
from fastapi import HTTPException

from app.core.stripe_errors import (
    map_stripe_http_error,
    require_checkout_session_payload,
    stripe_transport_guard,
)


def _resp(code: int, body: str = '{"error":{"message":"secret leak"}}') -> httpx.Response:
    return httpx.Response(code, text=body)


def test_map_auth_401():
    exc = map_stripe_http_error(_resp(401), context="Stripe Checkout")
    assert isinstance(exc, HTTPException)
    assert exc.status_code == 503
    assert "authentification" in exc.detail.lower()
    assert "secret" not in exc.detail


def test_map_auth_403():
    exc = map_stripe_http_error(_resp(403))
    assert exc.status_code == 503


def test_map_rate_limit_429():
    exc = map_stripe_http_error(_resp(429), context="Stripe")
    assert exc.status_code == 503
    assert "débit" in exc.detail.lower() or "limite" in exc.detail.lower()


def test_map_client_400():
    exc = map_stripe_http_error(_resp(400))
    assert exc.status_code == 502
    assert "400" in exc.detail
    assert "secret" not in exc.detail


def test_map_server_500():
    exc = map_stripe_http_error(_resp(500))
    assert exc.status_code == 502


def test_transport_timeout():
    exc = stripe_transport_guard(httpx.TimeoutException("timed out"), context="Stripe Checkout")
    assert exc.status_code == 504
    assert "délai" in exc.detail.lower() or "attente" in exc.detail.lower()


def test_transport_connect():
    exc = stripe_transport_guard(httpx.ConnectError("fail"), context="Stripe")
    assert exc.status_code == 503


def test_require_session_ok():
    out = require_checkout_session_payload({"id": "cs_test_1", "url": "https://checkout.stripe.com/c/pay/cs_test_1"})
    assert out["checkout_session_id"] == "cs_test_1"
    assert out["checkout_url"].startswith("https://")


def test_require_session_incomplete():
    with pytest.raises(HTTPException) as ei:
        require_checkout_session_payload({"id": "cs_x"})
    assert ei.value.status_code == 502
