"""Regression tests for migration 0021 signed-context integration.

These tests exercise the application code paths that previously relied on the
forgeable ``app.payment_processor`` / ``app.current_role`` GUCs. They assert
that every privileged flow now emits an HMAC-signed context with the expected
scope, and that a public endpoint never opens a database session from a
client-supplied agency id.
"""
from __future__ import annotations

import types
import uuid

import pytest

from app.api.v1 import ads_router
from app.core.rbac import MontyRole, TenantContext
from app.core.security import decode_access_token
from app.db.postgres_v3_orchestrator_repository import PostgresV3OrchestratorRepository
from app.db.session import normalize_sync_pg_url

RLS_SECRET = "unit-test-rls-context-secret-0123456789abcdef"


class _FakeMappings:
    def __init__(self, row):
        self._row = row

    def one(self):
        return self._row

    def first(self):
        return self._row

    def all(self):
        return [self._row]


class _FakeResult:
    def __init__(self, row=None):
        self._row = row

    def mappings(self):
        return _FakeMappings(self._row)


class _FakeTransaction:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class _FakeSession:
    def __init__(self):
        self.executions: list[tuple[str, dict]] = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    def begin(self):
        return _FakeTransaction()

    async def execute(self, statement, params=None):
        self.executions.append((str(statement), params or {}))
        return _FakeResult({"id": uuid.uuid4(), "order_id": "order-1", "status": "PAID"})


class _FakeFactory:
    def __init__(self):
        self.session = _FakeSession()

    def __call__(self):
        return self.session


@pytest.fixture(autouse=True)
def _fixed_rls_secret(monkeypatch):
    settings = types.SimpleNamespace(effective_rls_context_secret=RLS_SECRET)
    monkeypatch.setattr("app.db.session.load_settings", lambda: settings)
    return settings


def _signed_token(factory: _FakeFactory) -> dict:
    token = factory.session.executions[0][1]["token"]
    return decode_access_token(token, RLS_SECRET)


def test_sync_url_normalization_uses_declared_psycopg_driver():
    assert (
        normalize_sync_pg_url("postgresql://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        normalize_sync_pg_url("postgres://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        normalize_sync_pg_url("postgresql+asyncpg://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert normalize_sync_pg_url("sqlite:///local.db") == "sqlite:///local.db"


@pytest.mark.asyncio
async def test_seller_pack_order_uses_signed_payment_processor_scope():
    factory = _FakeFactory()
    repo = PostgresV3OrchestratorRepository(factory)

    await repo.create_seller_pack_order(
        order_id="order-1",
        dossier_id=str(uuid.uuid4()),
        property_id=str(uuid.uuid4()),
        buyer_user_id=str(uuid.uuid4()),
        buyer_email="buyer@example.fr",
        amount_euro=29,
        stripe_session_id="cs_test",
    )

    payload = _signed_token(factory)
    assert payload["scopes"] == ["payment_processor"]
    assert payload["role"] == "SYSTEM"
    assert payload["sub"] == "00000000-0000-0000-0000-000000000000"


@pytest.mark.asyncio
async def test_mark_seller_pack_order_paid_uses_signed_payment_processor_scope():
    factory = _FakeFactory()
    repo = PostgresV3OrchestratorRepository(factory)

    await repo.mark_seller_pack_order_paid(order_id="order-1", stripe_session_id="cs_test")

    payload = _signed_token(factory)
    assert payload["scopes"] == ["payment_processor"]
    assert payload["role"] == "SYSTEM"


@pytest.mark.asyncio
async def test_ads_admin_list_signs_the_authenticated_super_admin(monkeypatch):
    factory = _FakeFactory()
    ctx = TenantContext(
        user_id=str(uuid.uuid4()),
        agency_id=str(uuid.uuid4()),
        role=MontyRole.SUPER_ADMIN,
    )

    async def _session(_sf):
        return factory

    monkeypatch.setattr(ads_router, "_session", _session)

    result = await ads_router.list_ad_requests(ctx=ctx, sf=object())

    payload = _signed_token(factory)
    assert payload["role"] == "SUPER_ADMIN"
    assert payload["sub"] == ctx.user_id
    assert payload["aid"] == ctx.agency_id
    assert result["requests"][0]["status"] == "PAID"


@pytest.mark.asyncio
async def test_public_price_index_never_opens_a_db_session_without_a_tenant(monkeypatch):
    def _forbidden(*_args, **_kwargs):
        raise AssertionError("unauthenticated price-index request must not open a DB session")

    monkeypatch.setattr(
        "app.api.v1.price_index_router.PostgresV3OrchestratorRepository", _forbidden
    )
    from app.api.v1.price_index_router import PriceIndexEvaluateRequest, evaluate_monty_price_index

    body = PriceIndexEvaluateRequest(
        agency_id=str(uuid.uuid4()),
        city="Montpellier",
        asking_price_euro=250000,
        surface_m2=60,
        comparables=[],
    )

    result = await evaluate_monty_price_index(body=body, ctx=None, sf=object())

    assert str(result["history_record_id"]).startswith("mpi-")
    assert result["display_badge"] is False
