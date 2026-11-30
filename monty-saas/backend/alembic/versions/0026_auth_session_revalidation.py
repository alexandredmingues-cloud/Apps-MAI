"""Revalidation de session et échange Firebase (porté de #5 0015, sans bypass GUC)."""
from __future__ import annotations
import pathlib
from alembic import op

revision = "0026_auth_session_revalidation"
down_revision = "0025_rls_force_marketplace"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(pathlib.Path(__file__).with_suffix(".sql").read_text(encoding="utf-8"))


def downgrade() -> None:
    # On conserve firebase_uid (données de liaison) ; seules les fonctions sont retirées.
    op.execute("DROP FUNCTION IF EXISTS monty_auth_firebase_exchange(varchar, citext, boolean, uuid);")
    op.execute("DROP FUNCTION IF EXISTS monty_auth_validate_session(uuid, uuid, varchar);")
    op.execute("DROP INDEX IF EXISTS uq_users_firebase_uid;")
