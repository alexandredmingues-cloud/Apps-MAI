"""Unit tests — parsing and payment validation for Stripe webhooks."""

from __future__ import annotations

import hashlib
import hmac
import json
import time

import pytest

from app.core.security import verify_stripe_webhook_signature
from app.services.stripe_webhook import (
    extract_event_core,
    is_paid_eur_one_time_session,
    subscription_status_for_event,
)


def test_is_paid_eur_requires_exact_amount_and_paid():
    sess = {
        "mode": "payment",
        "payment_status": "paid",
        "currency": "eur",
        "amount_total": 2900,
    }
    assert is_paid_eur_one_time_session(sess, 29) is True
    assert is_paid_eur_one_time_session(sess, 19) is False
    sess["payment_status"] = "unpaid"
    assert is_paid_eur_one_time_session(sess, 29) is False


def test_extract_event_core_rejects_incomplete():
    with pytest.raises(ValueError):
        extract_event_core({"id": "evt_1"})
    eid, etype, obj, meta = extract_event_core(
        {
            "id": "evt_1",
            "type": "checkout.session.completed",
            "data": {"object": {"id": "cs_1", "metadata": {"order_type": "SELLER_PACK"}}},
        }
    )
    assert eid == "evt_1"
    assert etype == "checkout.session.completed"
    assert meta["order_type"] == "SELLER_PACK"


def test_subscription_status_mapping():
    assert subscription_status_for_event("invoice.payment_failed") == "PAST_DUE"
    assert subscription_status_for_event("customer.subscription.deleted") == "CANCELED"
    assert subscription_status_for_event("checkout.session.completed") == "ACTIVE"


def test_verify_signature_accepts_valid_payload():
    secret = "whsec_test_secret"
    payload = json.dumps(
        {"id": "evt_test", "type": "checkout.session.completed", "data": {"object": {}}}
    ).encode("utf-8")
    ts = int(time.time())
    signed = f"{ts}.".encode("ascii") + payload
    mac = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
    header = f"t={ts},v1={mac}"
    event = verify_stripe_webhook_signature(payload, header, secret)
    assert event["id"] == "evt_test"


def test_verify_signature_rejects_bad_mac():
    secret = "whsec_test_secret"
    payload = b'{"id":"evt_x","type":"checkout.session.completed","data":{"object":{}}}'
    ts = int(time.time())
    header = f"t={ts},v1={'0' * 64}"
    with pytest.raises(ValueError):
        verify_stripe_webhook_signature(payload, header, secret)
