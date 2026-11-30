"""Plafond du rang par le rôle signé (audit SECURITY §17).

Contenu : voir `0024_role_rank_cap.sql`.
Le downgrade restaure les corps de 0023 (rang = GREATEST(membership, SUPER_ADMIN signé),
claim sans garde « adresse d'un tiers »).
"""

from __future__ import annotations

import pathlib

from alembic import op

revision = "0024_role_rank_cap"
down_revision = "0023_signed_rls_context_port"
branch_labels = None
depends_on = None

_SQL_FILE = pathlib.Path(__file__).with_name("0024_role_rank_cap.sql")

def upgrade() -> None:
    op.execute(_SQL_FILE.read_text(encoding="utf-8"))


def downgrade() -> None:
    raise RuntimeError(
        "Migration forward-only: downgrade would restore weaker authorization or unsigned RLS context. "
        "Restore a reviewed database snapshot or apply a reviewed forward migration instead."
    )
