"""Traçabilité des mutations DVF officielles et journal des imports (réversible)."""
from __future__ import annotations

import pathlib

from alembic import op

revision = "0032_dvf_provenance_import"
down_revision = "0031_signed_rls_policy_residuals"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(pathlib.Path(__file__).with_suffix(".sql").read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute(
        """
        DROP INDEX IF EXISTS idx_dvf_import_runs_sector_year;
        DROP TABLE IF EXISTS dvf_import_runs;
        DROP INDEX IF EXISTS idx_dvf_cache_collected;
        DROP INDEX IF EXISTS idx_dvf_cache_commune_year;
        DROP INDEX IF EXISTS idx_dvf_cache_validation;
        ALTER TABLE dvf_mutations_cache
            DROP CONSTRAINT IF EXISTS dvf_data_kind_chk,
            DROP CONSTRAINT IF EXISTS dvf_validation_status_chk,
            DROP COLUMN IF EXISTS updated_at,
            DROP COLUMN IF EXISTS data_kind,
            DROP COLUMN IF EXISTS validation_status,
            DROP COLUMN IF EXISTS land_surface_m2,
            DROP COLUMN IF EXISTS rooms,
            DROP COLUMN IF EXISTS cadastral_refs,
            DROP COLUMN IF EXISTS code_postal,
            DROP COLUMN IF EXISTS code_insee,
            DROP COLUMN IF EXISTS nature_mutation,
            DROP COLUMN IF EXISTS data_year,
            DROP COLUMN IF EXISTS collected_at,
            DROP COLUMN IF EXISTS source_url,
            DROP COLUMN IF EXISTS source_dataset;
        """
    )
