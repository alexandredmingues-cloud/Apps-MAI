from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from functools import lru_cache
import hashlib
from typing import AsyncIterator
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import Settings, load_settings
from app.core.rbac import TenantContext
from app.core.security import create_access_token


def normalize_async_pg_url(raw_url: str) -> str:
    """Normalise une URL PostgreSQL/Supabase pour le driver asyncpg.

    - `postgres://` / `postgresql://` -> `postgresql+asyncpg://`
    - `sslmode=` (Supabase) -> `ssl=` (asyncpg n'accepte pas `sslmode` en kwarg)
    - pooler Supabase (port 6543) -> désactive le cache de requêtes préparées (mode transaction)
    """
    url = (raw_url or "").strip()
    if not url:
        return ""
    if url.startswith("postgres://"):
        url = "postgresql+asyncpg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://") :]
    if not url.startswith("postgresql+asyncpg://"):
        return url

    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    sslmode = query.pop("sslmode", None)
    if sslmode and "ssl" not in query:
        query["ssl"] = sslmode
    if "pooler.supabase.com" in (parts.hostname or "") and "prepared_statement_cache_size" not in query:
        query["prepared_statement_cache_size"] = "0"
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def build_engine(database_url: str | None = None) -> AsyncEngine | None:
    url = normalize_async_pg_url(database_url or load_settings().database_url)
    if not url:
        return None
    return create_async_engine(url, pool_pre_ping=True, pool_size=10, max_overflow=20)


@lru_cache(maxsize=4)
def _cached_session_factory(normalized_url: str) -> async_sessionmaker[AsyncSession]:
    engine = create_async_engine(normalized_url, pool_pre_ping=True, pool_size=10, max_overflow=20)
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
    """Injecte un contexte RLS signé (HMAC), vérifié par PostgreSQL.

    Les GUC `app.current_user_id` / `app.current_agency_id` / `app.current_role` ne sont
    plus des sources d'autorisation : un `SET` injecté ne change plus le rang.
    """
    settings = load_settings()
    token = create_access_token(
        subject_user_id=user_id,
        agency_id=agency_id,
        role=role,
        secret=settings.effective_rls_context_secret,
        ttl_seconds=ttl_seconds,
        scopes=scopes,
        rnic_pass_hash=(
            hashlib.sha256(rnic_pass_token.strip().encode("utf-8")).hexdigest()
            if rnic_pass_token and rnic_pass_token.strip()
            else None
        ),
    )
    await session.execute(
        text("SELECT set_config('app.rls_context_token', :token, true)"),
        {"token": token},
    )


def require_session_factory(settings: Settings) -> async_sessionmaker[AsyncSession]:
    """Exige une base configurée. Utilisé pour interdire tout repli mémoire en production."""
    factory = get_session_factory(settings.database_url)
    if factory is None:
        raise RuntimeError(
            "DATABASE_URL PostgreSQL est obligatoire en production : le repli mémoire est interdit."
        )
    return factory


async def verify_database_connectivity(settings: Settings, timeout_seconds: float | None = None) -> None:
    """Vérifie réellement que PostgreSQL répond avant d'accepter du trafic en production."""
    url = normalize_async_pg_url(settings.database_url)
    if not url:
        raise RuntimeError("DATABASE_URL absent : impossible de démarrer la production sans PostgreSQL.")
    timeout = (
        timeout_seconds
        if timeout_seconds is not None
        else settings.database_startup_check_timeout_seconds
    )
    engine = create_async_engine(url, pool_pre_ping=True)

    async def _ping() -> None:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))

    try:
        await asyncio.wait_for(_ping(), timeout=timeout)
    except Exception as exc:  # noqa: BLE001 - message d'exploitation volontairement synthétique
        raise RuntimeError(
            f"PostgreSQL injoignable au démarrage (timeout {timeout}s, erreur: {type(exc).__name__})."
        ) from exc
    finally:
        await engine.dispose()


@asynccontextmanager
async def tenant_db_session(
    session_factory: async_sessionmaker[AsyncSession],
    ctx: TenantContext,
) -> AsyncIterator[AsyncSession]:
    """Ouvre une transaction et injecte le contexte RLS signé de l'acteur."""
    async with session_factory() as session:
        async with session.begin():
            await set_rls_context(
                session,
                user_id=ctx.user_id,
                agency_id=ctx.agency_id,
                role=ctx.role.value,
            )
            yield session


def get_service_session_factory(
    fallback: async_sessionmaker[AsyncSession] | None = None,
) -> async_sessionmaker[AsyncSession] | None:
    """Factory du pool `SERVICE` (rôle PostgreSQL `monty_service`, BYPASSRLS).

    Le service n'est pas un GUC : il repose sur un rôle PostgreSQL distinct, donc il
    n'est pas falsifiable par `set_config('app.current_role', 'SERVICE')`.
    Hors production, à défaut de `SERVICE_DATABASE_URL`, on retombe sur le pool applicatif
    (utile en dev avec un rôle superuser) ; en production le garde de démarrage exige la
    configuration explicite.
    """
    url = normalize_async_pg_url(load_settings().service_database_url)
    if url:
        return _cached_session_factory(url)
    return fallback


@asynccontextmanager
async def service_db_session(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    """Session serveur (webhooks Stripe, fulfillment, passes RNIC) hors contexte tenant."""
    factory = get_service_session_factory(session_factory) or session_factory
    async with factory() as session:
        async with session.begin():
            yield session
