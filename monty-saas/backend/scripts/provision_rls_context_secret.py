"""Provisionne le secret HMAC du contexte RLS (migration 0023), côté base.

Idempotent. À exécuter après `alembic upgrade head` avec un superuser ou un rôle
d'administration compatible Supabase (CREATEROLE + BYPASSRLS), membre de
`monty_auth`. Le script passe explicitement sous `monty_auth` avant l'écriture.

    DATABASE_URL_SYNC=postgresql://... python scripts/provision_rls_context_secret.py

Le secret provient de `RLS_CONTEXT_SECRET` (ou, hors production, de `JWT_SECRET`) via
`load_settings().effective_rls_context_secret` : API et base partagent ainsi la même
valeur par construction, sans duplication de logique. Ne jamais afficher ni journaliser
le secret en clair.
"""

from __future__ import annotations

import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import psycopg  # noqa: E402

from app.core.config import load_settings  # noqa: E402

_DRIVER_PREFIXES = (
    "postgresql+asyncpg://",
    "postgresql+psycopg://",
    "postgres://",
    "postgresql://",
)


def _psycopg_dsn(raw: str) -> str:
    for prefix in _DRIVER_PREFIXES:
        if raw.startswith(prefix):
            return "postgresql://" + raw[len(prefix) :]
    return raw


def _masked(secret: str) -> str:
    return f"{secret[:4]}…{secret[-4:]} ({len(secret)} caractères)"


def main() -> int:
    settings = load_settings()
    dsn = _psycopg_dsn(
        os.environ.get("DATABASE_URL_SYNC", "").strip() or settings.database_url
    )
    if not dsn:
        print("DATABASE_URL_SYNC (ou DATABASE_URL) requis.", file=sys.stderr)
        return 1
    try:
        secret = settings.effective_rls_context_secret
    except RuntimeError as exc:
        print(f"Secret RLS invalide : {exc}", file=sys.stderr)
        return 1

    with psycopg.connect(dsn, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT to_regprocedure('public.monty_set_rls_context_secret(text)')")
            if cur.fetchone()[0] is None:
                print(
                    "Migration 0023 absente : exécuter `alembic upgrade head` avant le provisionnement.",
                    file=sys.stderr,
                )
                return 2
            # Le secret n'est modifiable qu'en assumant le rôle propriétaire dédié.
            # session_user reste le login d'administration et est vérifié dans la fonction.
            cur.execute("SET ROLE monty_auth")
            cur.execute("SELECT monty_set_rls_context_secret(%s)", (secret,))
    print(f"Secret du contexte RLS provisionné : {_masked(secret)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
