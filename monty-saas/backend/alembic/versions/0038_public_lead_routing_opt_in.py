"""0038 — opt-in, fail-closed routing for anonymous public leads."""

from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0038_public_lead_routing_opt_in"
down_revision = "0037_public_client_tenant"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute((Path(__file__).with_suffix(".sql")).read_text(encoding="utf-8"))


def downgrade() -> None:
    raise RuntimeError(
        "0038 is forward-only: downgrade would restore implicit public lead routing."
    )
