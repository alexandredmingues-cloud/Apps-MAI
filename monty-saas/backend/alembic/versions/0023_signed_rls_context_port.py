"""Le downgrade est volontairement interdit : revenir aux GUC non signés réintroduirait une usurpation d'identité tenant. Utiliser une restauration de sauvegarde revue ou une migration corrective forward-only."""

from __future__ import annotations

import pathlib

from alembic import op

revision = "0023_signed_rls_context_port"
down_revision = "0022_rls_residual_fixes"
branch_labels = None
depends_on = None

_SQL_FILE = pathlib.Path(__file__).with_name("0023_signed_rls_context_port.sql")

def upgrade() -> None:
    op.execute(_SQL_FILE.read_text(encoding="utf-8"))


def downgrade() -> None:
    raise RuntimeError(
        "Migration forward-only: downgrade would restore weaker authorization or unsigned RLS context. "
        "Restore a reviewed database snapshot or apply a reviewed forward migration instead."
    )
