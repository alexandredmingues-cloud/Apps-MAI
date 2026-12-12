"""Replace residual raw tenant GUC policies with the signed RLS context."""
from pathlib import Path

from alembic import op

revision = "0031_signed_rls_policy_residuals"
down_revision = "0030_crm_contact_search_criteria"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(Path(__file__).with_suffix(".sql").read_text(encoding="utf-8"))


def downgrade() -> None:
    raise RuntimeError(
        "0031 is forward-only: downgrade would restore unsigned tenant GUC policies."
    )
