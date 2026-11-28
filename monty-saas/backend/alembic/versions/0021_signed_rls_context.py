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
    # Do not restore caller-controlled authorization GUCs on downgrade.
    # A downgrade must preserve the fail-closed security boundary.
    pass
