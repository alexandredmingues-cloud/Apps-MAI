"""Traduction des refus RLS (SQLSTATE 42501) en refus HTTP explicites.

Une policy qui refuse une écriture lève `InsufficientPrivilege` côté pilote. Laissée
remonter, cette exception devient un HTTP 500 alors que le refus est un refus
d'autorisation : la route doit répondre 403, jamais 500.
"""

from __future__ import annotations


def is_rls_privilege_error(exc: BaseException) -> bool:
    """Détecte un refus RLS (SQLSTATE 42501) à travers SQLAlchemy, asyncpg ou psycopg."""
    try:
        from psycopg.errors import InsufficientPrivilege as _InsufficientPrivilege
    except Exception:  # psycopg absent (déploiement asyncpg seul) : on se rabat sur le code SQLSTATE
        _InsufficientPrivilege = None  # type: ignore[assignment]
    seen: set[int] = set()
    current: BaseException | None = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if _InsufficientPrivilege is not None and isinstance(current, _InsufficientPrivilege):
            return True
        if getattr(current, "sqlstate", None) == "42501":
            return True
        if getattr(current, "pgcode", None) == "42501":
            return True
        if getattr(current, "code", None) == "42501":
            return True
        current = getattr(current, "orig", None) or current.__cause__ or current.__context__
    return False
