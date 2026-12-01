"""Persist role-specific buyer and seller property criteria on CRM contacts."""
from alembic import op

revision = "0030_crm_contact_search_criteria"
down_revision = "0029_dvf_geospatial_cache"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE crm_contacts
        ADD COLUMN IF NOT EXISTS search_criteria jsonb NOT NULL DEFAULT '{}'::jsonb;
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE crm_contacts DROP COLUMN IF EXISTS search_criteria;")
