"""Revoke PUBLIC execute on SECURITY DEFINER helpers and verify 0015–0018 integrity."""
from __future__ import annotations

import pathlib

from alembic import op

revision = "0020_security_definer_privileges"
down_revision = "0019_rls_remaining_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(pathlib.Path(__file__).with_suffix(".sql").read_text(encoding="utf-8"))


def downgrade() -> None:
    # Restoring PUBLIC execute would weaken security; leave REVOKE in place on downgrade.
    pass
