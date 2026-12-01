"""Persist structured buyer search criteria and seller property details."""

from __future__ import annotations

from alembic import op

revision = "0030_crm_real_estate_profiles"
down_revision = "0029_dvf_geospatial_cache"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE crm_contacts
          ADD COLUMN buyer_criteria jsonb NOT NULL DEFAULT '{}'::jsonb,
          ADD COLUMN seller_property jsonb NOT NULL DEFAULT '{}'::jsonb;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        ALTER TABLE crm_contacts
          DROP COLUMN IF EXISTS buyer_criteria,
          DROP COLUMN IF EXISTS seller_property;
        """
    )
