"""0045 — A-44 : agrégat scalaire du plafond quotidien IA (SECURITY DEFINER)."""

from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0045_agent_daily_spend_rpc"
down_revision = "0044_monty_ai_identity_gate"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute((Path(__file__).with_suffix(".sql")).read_text(encoding="utf-8"))


# Retour réel à l'état 0044 : la fonction d'agrégat isolé disparaît. Ce downgrade
# ROUVRE A-44 (le plafond quotidien redevient inopposable aux rôles portail) ; il
# n'existe que pour rendre la chaîne Alembic réversible et réparable.
def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS public.monty_agent_daily_spend();")
