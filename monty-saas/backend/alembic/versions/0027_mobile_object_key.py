"""Clé d'objet persistée pour les releases APK (porté de #21 0014)."""
from __future__ import annotations
import pathlib
from alembic import op

revision = "0027_mobile_object_key"
down_revision = "0026_auth_session_revalidation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(pathlib.Path(__file__).with_suffix(".sql").read_text(encoding="utf-8"))


def downgrade() -> None:
    # Forward-only : la colonne est nécessaire aux téléchargements après redémarrage.
    pass
