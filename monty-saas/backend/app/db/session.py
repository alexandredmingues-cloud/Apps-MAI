from __future__ import annotations

from contextlib import asynccontextmanager
import hashlib
from functools import lru_cache
import os
from typing import AsyncIterator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import load_settings
from app.core.rbac import TenantContext
from app.core.security import create_access_token


def normalize_async_pg_url(raw_url: str) -> str:
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+asyncpg://", 1)
    if raw_url.startswith("postgresql://"):
        return raw_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return raw_url


def normalize_sync_pg_url(raw_url: str) -> str:
    """Normalize a PostgreSQL URL for Alembic's synchronous psycopg 3 driver.

    Render and Supabase both expose plain ``postgresql://`` URLs. SQLAlchemy
    would otherwise select psycopg2, which is not a declared dependency, so
    ``alembic upgrade head`` fails before the service starts.
    """
    if raw_url.startswith("postgresql+asyncpg://"):
        return raw_url.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1)
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+psycopg://", 1)
    if raw_url.startswith("postgresql://"):
        return raw_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return raw_url


def get_engine_pool_options() -> dict[str, int | float | bool]:
    """Pool PostgreSQL configurable par instance, avec bornes pour éviter l'épuisement des connexions."""
    def bounded_int(name: str, default: int, minimum: int, maximum: int) -> int:
        raw = os.environ.get(name, str(default)).strip()
        try:
            value = int(raw)
        except ValueError as exc:
            raise RuntimeError(f"{name} doit être un entier.") from exc
        if not minimum <= value <= maximum:
            raise RuntimeError(f"{name} doit être compris entre {minimum} et {maximum}.")
        return value

    def bounded_float(name: str, default: float, minimum: float, maximum: float) -> float:
        raw = os.environ.get(name, str(default)).strip()
        try:
            value = float(raw)
        except ValueError as exc:
            raise RuntimeError(f"{name} doit être un nombre.") from exc
        if not minimum <= value <= maximum:
            raise RuntimeError(f"{name} doit être compris entre {minimum} et {maximum}.")
        return value

    return {
        "pool_pre_ping": True,
        "pool_size": bounded_int("DB_POOL_SIZE", 10, 1, 50),
        "max_overflow": bounded_int("DB_MAX_OVERFLOW", 20, 0, 100),
        "pool_timeout": bounded_float("DB_POOL_TIMEOUT_SECONDS", 30.0, 1.0, 120.0),
        "pool_recycle": bounded_int("DB_POOL_RECYCLE_SECONDS", 1800, 60, 86400),
    }

def build_engine(database_url: str | None = None) -> AsyncEngine | None:
    url = normalize_async_pg_url(database_url or load_settings().database_url)
    if not url:
        return None
    return create_async_engine(url, **get_engine_pool_options())


@lru_cache(maxsize=4)
def _cached_session_factory(normalized_url: str) -> async_sessionmaker[AsyncSession]:
    engine = create_async_engine(normalized_url, **get_engine_pool_options())
    return async_sessionmaker(engine, expire_on_commit=False)


def get_session_factory(database_url: str | None = None) -> async_sessionmaker[AsyncSession] | None:
    raw = database_url if database_url is not None else load_settings().database_url
    url = normalize_async_pg_url(raw)
    if not url:
        return None
    return _cached_session_factory(url)


async def set_rls_context(
    session: AsyncSession,
    *,
    user_id: str,
    agency_id: str,
    role: str,
    scopes: tuple[str, ...] | list[str] = (),
    rnic_pass_token: str | None = None,
    ttl_seconds: int = 300,
) -> None:
    """Injecte un contexte RLS signé, vérifiable par PostgreSQL et non falsifiable par un GUC brut."""
    settings = load_settings()
    token = create_access_token(
        subject_user_id=user_id,
        agency_id=agency_id,
        role=role,
        secret=settings.effective_rls_context_secret,
        ttl_seconds=ttl_seconds,
        scopes=scopes,
        rnic_pass_hash=(hashlib.sha256(rnic_pass_token.strip().encode("utf-8")).hexdigest() if rnic_pass_token and rnic_pass_token.strip() else None),
    )
    await session.execute(
        text("SELECT set_config('app.rls_context_token', :token, true)"),
        {"token": token},
    )


@asynccontextmanager
async def tenant_db_session(
    session_factory: async_sessionmaker[AsyncSession],
    ctx: TenantContext,
) -> AsyncIterator[AsyncSession]:
    """
    Ouvre une transaction et injecte un jeton de contexte signé.
    Les anciennes variables app.current_* ne sont plus des sources d'autorisation.
    """
    async with session_factory() as session:
        async with session.begin():
            await set_rls_context(
                session,
                user_id=ctx.user_id,
                agency_id=ctx.agency_id,
                role=ctx.role.value,
            )
            yield session
