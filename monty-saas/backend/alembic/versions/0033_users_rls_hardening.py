"""0033 — RLS de la table users et retrait des écritures directes du rôle runtime."""

from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0033_users_rls_hardening"
down_revision = "0032_client_doc_notify_rpc"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute((Path(__file__).with_suffix(".sql")).read_text(encoding="utf-8"))


def downgrade() -> None:
    raise RuntimeError(
        "0033 is forward-only: downgrade would expose every tenant's users table to monty_app."
    )
