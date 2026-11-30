"""Le downgrade est volontairement interdit : il supprimerait le plafond du rang issu du rôle signé et réintroduirait une escalade de privilèges. Utiliser une restauration revue ou une migration corrective forward-only."""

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
