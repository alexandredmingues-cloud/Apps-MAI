"""Harden remaining SECURITY DEFINER routines and public schema privileges."""
from __future__ import annotations

import pathlib

from alembic import op

revision = "0022_security_definer_search_path"
down_revision = "0021_signed_rls_context"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        pathlib.Path(__file__).with_suffix(".sql").read_text(encoding="utf-8")
    )


def downgrade() -> None:
    # Do not restore PUBLIC EXECUTE or an unsafe SECURITY DEFINER search_path.
    pass
