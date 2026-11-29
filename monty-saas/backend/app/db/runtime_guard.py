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
from app.db.session import normalize_async_pg_url, set_rls_context

logger = logging.getLogger("monty.db.guard")

_RUNTIME_ROLE_SQL = text(
    """
    SELECT current_user AS role_name, r.rolsuper, r.rolbypassrls
    FROM pg_roles r
    WHERE r.rolname = current_user
    """
)


_PROBE_USER_ID = "00000000-0000-0000-0000-00000000a1a1"
_PROBE_SQL = text("SELECT monty_current_user_id()::text")


class UnsafeRuntimeRoleError(RuntimeError):
    """Rôle runtime capable de contourner la RLS (superuser / BYPASSRLS)."""


async def _signed_context_matches_db(conn) -> bool:
    """Sonde : le jeton signé avec le secret de l'API est-il vérifié par la base ?

    Ne lit jamais le secret côté base (il est inaccessible au rôle applicatif) : on signe un
    jeton connu et on vérifie que `monty_current_user_id()` le restitue. Un écart de secret
    entre l'API et la base rendrait toutes les lectures tenant vides, silencieusement.
    """
    await conn.rollback()
    async with conn.begin():
        await set_rls_context(
            conn,
            user_id=_PROBE_USER_ID,
            agency_id=_PROBE_USER_ID,
            role="AGENT",
            ttl_seconds=60,
        )
        return str((await conn.execute(_PROBE_SQL)).scalar() or "") == _PROBE_USER_ID


async def verify_runtime_role(settings: Settings) -> dict[str, Any]:
    """Vérifie le rôle du pool applicatif ; lève en production s'il contourne la RLS."""
    url = normalize_async_pg_url(settings.database_url)
    if not url:
        if settings.is_production:
            raise UnsafeRuntimeRoleError(
                "DATABASE_URL manquant en production : le pool applicatif PostgreSQL est obligatoire."
            )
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
    signed_context_ok: bool | None = None
    try:
        async with engine.connect() as conn:
            row = (await conn.execute(_RUNTIME_ROLE_SQL)).first()
            if settings.is_production or row is not None:
                try:
                    signed_context_ok = await _signed_context_matches_db(conn)
                except Exception as exc:  # pragma: no cover - dépend de l'infrastructure
                    signed_context_ok = False
                    logger.warning("Sonde du contexte RLS signé impossible : %s", exc)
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
        "signed_context": signed_context_ok,
    }

    if signed_context_ok is False:
        message = (
            "Le secret RLS de l'API ne correspond pas à celui provisionné en base : toutes les "
            "lectures tenant seraient vides. Aligner RLS_CONTEXT_SECRET et le secret DB "
            "(scripts/provision_rls_context_secret.py)."
        )
        if settings.is_production:
            raise UnsafeRuntimeRoleError(message)
        logger.critical("%s (toléré hors production)", message)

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
