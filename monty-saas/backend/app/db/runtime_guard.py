"""Garde de démarrage : le rôle PostgreSQL runtime ne doit jamais contourner la RLS.

Un rôle `SUPERUSER` ou `BYPASSRLS` ignore toutes les policies : la RLS multi-tenant
serait décorative. On refuse donc de démarrer en production dans ce cas.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import Settings
from app.db.session import normalize_async_pg_url

logger = logging.getLogger("monty.db.guard")

_RUNTIME_ROLE_SQL = text(
    """
    SELECT current_user AS role_name, r.rolsuper, r.rolbypassrls
    FROM pg_roles r
    WHERE r.rolname = current_user
    """
)


class UnsafeRuntimeRoleError(RuntimeError):
    """Rôle runtime capable de contourner la RLS (superuser / BYPASSRLS)."""


async def verify_runtime_role(settings: Settings) -> dict[str, Any]:
    """Vérifie le rôle du pool applicatif ; lève en production s'il contourne la RLS."""
    url = normalize_async_pg_url(settings.database_url)
    if not url:
        return {"checked": False, "reason": "DATABASE_URL absent"}

    # Sans secret HMAC, aucun contexte RLS signé ne peut être émis : en production,
    # toutes les lectures tenant échoueraient fermées (0 ligne) sans explication.
    try:
        settings.effective_rls_context_secret
    except RuntimeError as exc:
        if settings.is_production:
            raise UnsafeRuntimeRoleError(f"Contexte RLS signé non configuré : {exc}") from exc
        logger.warning("Contexte RLS signé non configuré : %s", exc)

    engine = create_async_engine(url)
    try:
        async with engine.connect() as conn:
            row = (await conn.execute(_RUNTIME_ROLE_SQL)).first()
    except Exception as exc:  # pragma: no cover - dépend de l'infrastructure
        if settings.is_production:
            raise UnsafeRuntimeRoleError(
                f"Vérification du rôle runtime impossible en production : {exc}"
            ) from exc
        logger.warning("Vérification du rôle runtime impossible : %s", exc)
        return {"checked": False, "reason": str(exc)}
    finally:
        await engine.dispose()

    role_name = str(row[0]) if row else "unknown"
    is_superuser = bool(row[1]) if row else False
    bypass_rls = bool(row[2]) if row else False
    report: dict[str, Any] = {
        "checked": True,
        "role": role_name,
        "superuser": is_superuser,
        "bypassrls": bypass_rls,
    }

    if is_superuser or bypass_rls:
        message = (
            f"Rôle runtime '{role_name}' avec superuser={is_superuser} bypassrls={bypass_rls} : "
            "la RLS multi-tenant est contournée. Utiliser le rôle applicatif 'monty_app' "
            "(NOSUPERUSER NOBYPASSRLS) et réserver les rôles privilégiés aux migrations/service."
        )
        if settings.is_production:
            raise UnsafeRuntimeRoleError(message)
        logger.critical("%s (toléré hors production)", message)

    if settings.is_production and not settings.service_database_url:
        raise UnsafeRuntimeRoleError(
            "SERVICE_DATABASE_URL manquant en production : le pool 'monty_service' est requis "
            "pour les webhooks/fulfillment (le GUC app.current_role n'est plus une exception)."
        )
    return report
