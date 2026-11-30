"""FORCE RLS sur les tables oubliées + policy marketplace anonyme (sous-ensemble sûr de #21)."""
from __future__ import annotations
import pathlib
from alembic import op

revision = "0025_rls_force_marketplace"
down_revision = "0024_role_rank_cap"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(pathlib.Path(__file__).with_suffix(".sql").read_text(encoding="utf-8"))


def downgrade() -> None:
    # Forward-only : ne jamais restaurer une policy marketplace plus permissive.
    pass
