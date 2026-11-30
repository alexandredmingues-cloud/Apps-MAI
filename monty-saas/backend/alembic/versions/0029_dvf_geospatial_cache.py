"""Coordonnées et provenance des mutations DVF pour les comparables géolocalisés."""
from __future__ import annotations
import pathlib
from alembic import op

revision = "0029_dvf_geospatial_cache"
down_revision = "0028_mobile_version_unique"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(pathlib.Path(__file__).with_suffix(".sql").read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute(
        "DROP INDEX IF EXISTS idx_dvf_cache_geo;"
        "DROP INDEX IF EXISTS idx_dvf_cache_sector_type_date;"
        "ALTER TABLE dvf_mutations_cache"
        " DROP COLUMN IF EXISTS latitude,"
        " DROP COLUMN IF EXISTS longitude,"
        " DROP COLUMN IF EXISTS source,"
        " DROP COLUMN IF EXISTS address_label;"
    )
