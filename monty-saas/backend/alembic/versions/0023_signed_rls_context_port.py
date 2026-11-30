"""Port du contexte RLS signé (audit SECURITY §16) : plus aucun GUC brut d'autorisation.

Contenu : voir `0023_signed_rls_context_port.sql`.
Le downgrade restaure les helpers GUC de 0022 (identité non signée), l'ancienne policy
DELETE des invitations et la signature 4 arguments avec `p_email` optionnel.
"""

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
