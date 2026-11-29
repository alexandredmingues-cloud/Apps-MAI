from __future__ import annotations

import hashlib

from fastapi import Depends, Header, HTTPException, Request, status

from app.core.config import Settings, load_settings
from app.core.rbac import MontyRole, Permission, TenantContext
from app.core.security import SlidingWindowRateLimiter, decode_access_token
from app.db.session import get_session_factory

_rate_limiter = SlidingWindowRateLimiter(redis_url=load_settings().redis_url)
_auth_limiter = SlidingWindowRateLimiter(redis_url=load_settings().redis_url)

# (tentatives, fenêtre) — par IP d'appel puis par compte visé.
_AUTH_IP_LIMITS: dict[str, tuple[int, int]] = {
    "login": (30, 60),
    "register": (10, 3600),
    "invite_claim": (10, 300),
    "firebase_exchange": (30, 60),
}
_AUTH_ACCOUNT_LIMITS: dict[str, tuple[int, int]] = {
    "login": (5, 300),
    "register": (5, 3600),
    "invite_claim": (5, 300),
}


def get_settings() -> Settings:
    return load_settings()


def get_db_session_factory(settings: Settings = Depends(get_settings)):
    return get_session_factory(settings.database_url)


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


def client_ip(request: Request, settings: Settings) -> str:
    """IP appelante : X-Forwarded-For uniquement si le déploiement déclare un proxy de confiance."""
    if settings.trust_proxy_headers:
        forwarded = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
        if forwarded:
            return forwarded
    return request.client.host if request.client else "unknown"


def enforce_auth_rate_limit(
    request: Request,
    settings: Settings,
    scope: str,
    account: str = "",
    *,
    limiter: SlidingWindowRateLimiter | None = None,
) -> None:
    """Anti brute-force / création de comptes en masse sur les points d'entrée non authentifiés."""
    if not settings.auth_rate_limit_enabled:
        return
    rl_impl = limiter or _auth_limiter
    ip_limit = _AUTH_IP_LIMITS.get(scope)
    if ip_limit:
        decision = rl_impl.check_and_consume(
            f"auth:{scope}:ip:{client_ip(request, settings)}",
            max_requests=ip_limit[0],
            window_seconds=ip_limit[1],
        )
        if not decision.allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Trop de tentatives. Réessayez dans {decision.retry_after_seconds}s.",
                headers={"Retry-After": str(decision.retry_after_seconds)},
            )
    account_limit = _AUTH_ACCOUNT_LIMITS.get(scope)
    if account_limit and account:
        digest = hashlib.sha256(account.strip().lower().encode("utf-8")).hexdigest()[:32]
        decision = rl_impl.check_and_consume(
            f"auth:{scope}:acct:{digest}",
            max_requests=account_limit[0],
            window_seconds=account_limit[1],
        )
        if not decision.allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Trop de tentatives sur ce compte. Réessayez dans {decision.retry_after_seconds}s.",
                headers={"Retry-After": str(decision.retry_after_seconds)},
            )
