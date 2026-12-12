"""0037 — independent public client tenant and signed-context document RPC."""

from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0037_public_client_tenant"
down_revision = "0036_global_no_runtime_delete"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute((Path(__file__).with_suffix(".sql")).read_text(encoding="utf-8"))


def downgrade() -> None:
    raise RuntimeError(
        "0037 is forward-only: downgrade would re-enable implicit client attachment "
        "to the first business agency and caller-controlled document notifications."
    )
