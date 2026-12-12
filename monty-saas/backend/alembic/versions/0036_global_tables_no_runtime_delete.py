"""0036 — no DELETE for the runtime role on global tables without RLS."""

from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0036_global_no_runtime_delete"
down_revision = "0035_firebase_client_identity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute((Path(__file__).with_suffix(".sql")).read_text(encoding="utf-8"))


def downgrade() -> None:
    raise RuntimeError(
        "0036 is forward-only: downgrade would restore DELETE on global audit/config tables."
    )
