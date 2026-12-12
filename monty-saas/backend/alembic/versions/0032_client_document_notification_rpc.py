"""0032 — notification de dépôt documentaire via RPC SECURITY DEFINER."""

from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0032_client_doc_notify_rpc"
down_revision = "0031_signed_rls_policy_residuals"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute((Path(__file__).with_suffix(".sql")).read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute(
        "DROP FUNCTION IF EXISTS public.monty_client_document_notify(uuid, uuid, text, text, text);"
    )
