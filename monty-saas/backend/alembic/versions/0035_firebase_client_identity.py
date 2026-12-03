"""0035 — Firebase clients use real internal UUIDs instead of fb:/sentinel IDs."""

from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0035_firebase_client_identity"
down_revision = "0034_firebase_rpc_trust"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute((Path(__file__).with_suffix(".sql")).read_text(encoding="utf-8"))


def downgrade() -> None:
    raise RuntimeError(
        "0035 is forward-only: downgrade would restore non-UUID Firebase identities rejected by RLS."
    )
