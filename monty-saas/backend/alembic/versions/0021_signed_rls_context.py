"""Replace forgeable RLS session flags with short-lived signed database context."""
from __future__ import annotations

import pathlib

from alembic import op

revision = "0021_signed_rls_context"
down_revision = "0020_security_definer_privileges"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(pathlib.Path(__file__).with_suffix(".sql").read_text(encoding="utf-8"))


def downgrade() -> None:
    # Restoring caller-controlled authorization GUCs would reopen the RLS bypass
    # that this migration closes. Fail explicitly instead of reporting a silent
    # successful downgrade that leaves the schema in an ambiguous security state.
    raise RuntimeError(
        "Migration 0021 is intentionally irreversible: create and validate a "
        "forward security migration instead of downgrading signed RLS context."
    )
