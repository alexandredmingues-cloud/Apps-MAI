from __future__ import annotations

import uuid

from fastapi import Depends, Header, HTTPException, Request, status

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


def client_ip(request: Request, settings: Settings) -> str:
    """IP cliente fiable : les en-têtes proxy ne sont lus que si le déploiement le déclare."""
    if settings.trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            first = forwarded.split(",", 1)[0].strip()
            if first:
                return first
        real_ip = request.headers.get("x-real-ip", "").strip()
        if real_ip:
            return real_ip
    return request.client.host if request.client else "unknown"


def enforce_auth_rate_limit(
    request: Request,
    settings: Settings,
    *,
    scope: str,
    identity: str,
    max_requests: int,
    window_seconds: int,
) -> None:
    """Limite les tentatives d'authentification par IP et, pour le login, par compte."""
    if not settings.auth_rate_limit_enabled:
        return
    decision = _rate_limiter.check_and_consume(
        f"auth:{scope}:{identity}",
        max_requests=max_requests,
        window_seconds=window_seconds,
    )
    if not decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Trop de tentatives. Réessayez dans quelques minutes.",
            headers={"Retry-After": str(decision.retry_after_seconds)},
        )



def enforce_public_lead_rate_limit(request: Request, settings: Settings) -> None:
    """Protège l'ingestion publique contre le spam, par IP cliente."""
    identity = client_ip(request, settings)
    decision = _rate_limiter.check_and_consume(
        f"public-lead:{identity}",
        max_requests=5,
        window_seconds=600,
    )
    if not decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Trop de demandes envoyées. Réessayez dans quelques minutes.",
            headers={"Retry-After": str(decision.retry_after_seconds)},
        )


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


async def _revalidate_session(ctx: TenantContext, sf, settings: Settings) -> bool:
    """Vérifie que le compte et le rôle du JWT sont toujours valides en base.

    Les jetons `fb:` (Firebase mobile) sont revalidés via l'e-mail vérifié porté par le JWT :
    une appartenance supprimée ou un rôle changé invalide la session. Les identifiants
    non UUID de développement ne sont acceptés que hors production.
    """
    if sf is None:
        # En production, une session doit être revalidée contre l'état persistant
        # (compte actif, appartenance et rôle). Sans base, refuser l'accès plutôt
        # que conserver des droits potentiellement révoqués.
        return not settings.is_production
    if ctx.user_id.startswith("fb:"):
        if not ctx.email:
            return False
        from app.db.postgres_repositories import PostgresAuthRepository

        return await PostgresAuthRepository(sf).validate_firebase_session(
            email=ctx.email,
            agency_id=ctx.agency_id,
            role=ctx.role.value,
        )
    try:
        uuid.UUID(ctx.user_id)
        uuid.UUID(ctx.agency_id)
    except (TypeError, ValueError):
        if settings.is_production:
            return False
        return True
    from app.db.postgres_repositories import PostgresAuthRepository

    return await PostgresAuthRepository(sf).validate_session(
        user_id=ctx.user_id,
        agency_id=ctx.agency_id,
        role=ctx.role.value,
    )


async def get_current_tenant(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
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
            email=str(payload.get("email") or ""),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Session invalide ou expirée : {exc}",
        ) from exc

    try:
        still_valid = await _revalidate_session(ctx, sf, settings)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Vérification de session temporairement indisponible.",
        ) from exc
    if not still_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session révoquée ou rôle modifié : reconnectez-vous.",
        )

    rl = _rate_limiter.check_and_consume(f"api:{ctx.agency_id}:{ctx.user_id}", max_requests=120, window_seconds=60)
    if not rl.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Trop de requêtes. Réessayez dans {rl.retry_after_seconds}s.",
        )
    return ctx


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_optional_tenant(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
    sf=Depends(get_db_session_factory),
) -> TenantContext | None:
    """Retourne le tenant pour un Bearer valide, ou None si aucun en-tête n'est fourni.

    Un en-tête présent mais inexploitable ne retombe jamais en anonyme : cela
    contournerait la distinction authentifié/anonyme sur les routes publiques.
    """
    if authorization is None or not authorization.strip():
        return None
    scheme, _, raw_token = authorization.partition(" ")
    token = raw_token.strip()
    if scheme.lower() != "bearer" or not token:
        raise _unauthorized("En-tête Authorization invalide : schéma Bearer et jeton requis.")
    try:
        payload = decode_access_token(token, settings.effective_jwt_secret)
        ctx = TenantContext(
            user_id=str(payload["sub"]),
            agency_id=str(payload["aid"]),
            role=MontyRole(payload["role"]),
            email=str(payload.get("email") or ""),
        )
    except Exception as exc:
        raise _unauthorized("Session invalide ou expirée.") from exc

    if sf is None and settings.is_production:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Vérification de session indisponible : persistance obligatoire en production.",
        )
    try:
        still_valid = await _revalidate_session(ctx, sf, settings)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Vérification de session temporairement indisponible.",
        ) from exc
    if not still_valid:
        raise _unauthorized("Session révoquée ou rôle modifié : reconnectez-vous.")
    return ctx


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
