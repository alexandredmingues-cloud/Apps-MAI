from __future__ import annotations

import uuid

from fastapi import Depends, Header, HTTPException, status

from app.core.config import Settings, load_settings
from app.core.rbac import MontyRole, Permission, TenantContext
from app.core.security import SlidingWindowRateLimiter, decode_access_token
from app.db.session import get_session_factory

_rate_limiter = SlidingWindowRateLimiter(redis_url=load_settings().redis_url)


def get_settings() -> Settings:
    return load_settings()


def get_db_session_factory(settings: Settings = Depends(get_settings)):
    factory = get_session_factory(settings.database_url)
    if factory is None:
        # Fail-closed : en production, aucun router ne doit silencieusement basculer en mémoire.
        if settings.is_production:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Base PostgreSQL non configurée : le repli mémoire est interdit en production.",
            )
        return None
    return factory


def use_postgres_tenant_store(sf: object, agency_id: str) -> bool:
    """Choisit PostgreSQL ou, hors production uniquement, le store mémoire.

    En production, un identifiant d'agence non UUID ne doit jamais faire retomber un routeur
    sur un store mémoire : on échoue explicitement en 503.
    """
    if sf is not None:
        try:
            uuid.UUID(str(agency_id))
            return True
        except (TypeError, ValueError):
            pass
    if load_settings().is_production:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Persistance PostgreSQL obligatoire en production : repli mémoire interdit.",
        )
    return False


def get_current_tenant(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> TenantContext:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentification Bearer requise.",
        )
    token = authorization.removeprefix("Bearer ").strip()
    try:
        payload = decode_access_token(token, settings.effective_jwt_secret)
        role = MontyRole(payload["role"])
        ctx = TenantContext(
            user_id=str(payload["sub"]),
            agency_id=str(payload["aid"]),
            role=role,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Session invalide ou expirée : {exc}",
        ) from exc

    rl = _rate_limiter.check_and_consume(f"api:{ctx.agency_id}:{ctx.user_id}", max_requests=120, window_seconds=60)
    if not rl.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Trop de requêtes. Réessayez dans {rl.retry_after_seconds}s.",
        )
    return ctx


def get_optional_tenant(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> TenantContext | None:
    """Retourne le tenant si un jeton Bearer valide est fourni, sinon None (routes publiques)."""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.removeprefix("Bearer ").strip()
    try:
        payload = decode_access_token(token, settings.effective_jwt_secret)
        return TenantContext(
            user_id=str(payload["sub"]),
            agency_id=str(payload["aid"]),
            role=MontyRole(payload["role"]),
        )
    except Exception:
        return None


def check_ai_rate_limit(ctx: TenantContext) -> None:
    rl = _rate_limiter.check_and_consume(f"ai:{ctx.agency_id}:{ctx.user_id}", max_requests=20, window_seconds=60)
    if not rl.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Quota horaire assistant IA dépassé. Réessayez dans {rl.retry_after_seconds}s.",
        )


def require_permission(permission: Permission):
    def _dep(ctx: TenantContext = Depends(get_current_tenant)) -> TenantContext:
        try:
            ctx.require_permission(permission)
        except PermissionError as exc:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
        return ctx

    return _dep
