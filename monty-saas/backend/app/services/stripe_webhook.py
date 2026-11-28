"""Stripe webhook event parsing and payment validation helpers."""

from __future__ import annotations

from typing import Any


def is_paid_eur_one_time_session(session: dict[str, Any], expected_amount_euro: int) -> bool:
    """True only for a completed one-time EUR payment of the exact server-side price."""
    try:
        expected_cents = int(expected_amount_euro) * 100
        actual_cents = int(session.get("amount_total") or 0)
    except (TypeError, ValueError):
        return False
    return (
        expected_cents > 0
        and session.get("mode") == "payment"
        and session.get("payment_status") == "paid"
        and str(session.get("currency") or "").lower() == "eur"
        and actual_cents == expected_cents
    )


def extract_event_core(event: dict[str, Any]) -> tuple[str, str, dict[str, Any], dict[str, Any]]:
    """Return (event_id, event_type, object, metadata). Raises ValueError if incomplete."""
    event_id = str(event.get("id") or "").strip()
    event_type = str(event.get("type") or "").strip()
    if not event_id or not event_type:
        raise ValueError("Événement Stripe incomplet (id/type requis).")
    obj = event.get("data", {}).get("object", {}) or {}
    if not isinstance(obj, dict):
        obj = {}
    metadata = obj.get("metadata", {}) or {}
    if not isinstance(metadata, dict):
        metadata = {}
    return event_id, event_type, obj, metadata


def subscription_status_for_event(event_type: str, current: str = "ACTIVE") -> str:
    """Map Stripe subscription lifecycle events to agency subscription_status."""
    if event_type in (
        "checkout.session.completed",
        "invoice.payment_succeeded",
        "customer.subscription.updated",
    ):
        return "ACTIVE"
    if event_type == "invoice.payment_failed":
        return "PAST_DUE"
    if event_type == "customer.subscription.deleted":
        return "CANCELED"
    return current


# Events the platform actively acts on for SaaS subscriptions.
HANDLED_SAAS_EVENTS = frozenset(
    {
        "checkout.session.completed",
        "invoice.payment_succeeded",
        "invoice.payment_failed",
        "customer.subscription.deleted",
        "customer.subscription.updated",
    }
)
