"""Clé d'objet persistée pour les versions APK (téléchargement après redémarrage)."""

from __future__ import annotations

import pathlib

from alembic import op

revision = "0014_mobile_release_object_key"
down_revision = "0013_rls_hardening_service_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    sql_path = pathlib.Path(__file__).with_suffix(".sql")
    op.execute(sql_path.read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_mobile_releases_object_key;")
    op.execute("ALTER TABLE mobile_app_releases DROP COLUMN IF EXISTS object_key;")
