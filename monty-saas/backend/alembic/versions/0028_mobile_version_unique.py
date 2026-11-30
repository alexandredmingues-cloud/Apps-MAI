"""Unicité des versions APK sans suppression d'historique (porté de #5 0018)."""
from __future__ import annotations
import pathlib
from alembic import op

revision = "0028_mobile_version_unique"
down_revision = "0027_mobile_object_key"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(pathlib.Path(__file__).with_suffix(".sql").read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS uq_mobile_app_releases_package_version;")
