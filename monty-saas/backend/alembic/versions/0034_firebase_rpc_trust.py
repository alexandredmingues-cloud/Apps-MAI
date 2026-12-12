"""0034 — Firebase exchange no longer trusts a caller-provided verified flag."""

from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0034_firebase_rpc_trust"
down_revision = "0033_users_rls_hardening"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute((Path(__file__).with_suffix(".sql")).read_text(encoding="utf-8"))


def downgrade() -> None:
    raise RuntimeError(
        "0034 is forward-only: downgrade would restore caller-controlled Firebase identity linking."
    )
