"""0039 — explicit platform-admin assignment of neutral public leads."""

from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0039_neutral_lead_assign"
down_revision = "0038_public_lead_routing_opt_in"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute((Path(__file__).with_suffix(".sql")).read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS public.monty_assign_neutral_public_lead(uuid, uuid, uuid);")
