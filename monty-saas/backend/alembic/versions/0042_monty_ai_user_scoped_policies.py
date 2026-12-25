"""0042 — A-28 : conversations, mémoires et événements Monty AI utilisateur-scopés."""

from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0042_monty_ai_user_scoped"
down_revision = "0041_persisted_role_tenant"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute((Path(__file__).with_suffix(".sql")).read_text(encoding="utf-8"))


# Retour réel à l'état 0031 : les trois policies redeviennent agence-large. Ce n'est pas
# une restauration de sécurité — le downgrade ROUVRE A-28 (un membre lit les lignes de
# ses collègues). Il n'existe que pour rendre la chaîne Alembic réversible et réparable.
_DOWNGRADE_SQL = """\
DROP POLICY IF EXISTS monty_ai_conversations_tenant_rls ON public.monty_ai_conversations;
CREATE POLICY monty_ai_conversations_tenant_rls ON public.monty_ai_conversations
  FOR ALL
  USING (agency_id = public.monty_current_agency_id())
  WITH CHECK (agency_id = public.monty_current_agency_id());

DROP POLICY IF EXISTS monty_ai_memories_tenant_select ON public.monty_ai_memories;
DROP POLICY IF EXISTS monty_ai_memories_tenant_insert ON public.monty_ai_memories;
DROP POLICY IF EXISTS monty_ai_memories_tenant_update ON public.monty_ai_memories;
DROP POLICY IF EXISTS monty_ai_memories_tenant_delete ON public.monty_ai_memories;
DROP POLICY IF EXISTS monty_ai_memories_tenant_rls ON public.monty_ai_memories;
CREATE POLICY monty_ai_memories_tenant_rls ON public.monty_ai_memories
  FOR ALL
  USING (agency_id = public.monty_current_agency_id())
  WITH CHECK (agency_id = public.monty_current_agency_id());

DROP POLICY IF EXISTS monty_ai_audit_events_tenant_select ON public.monty_ai_audit_events;
DROP POLICY IF EXISTS monty_ai_audit_events_tenant_insert ON public.monty_ai_audit_events;
DROP POLICY IF EXISTS monty_ai_audit_events_tenant_rls ON public.monty_ai_audit_events;
CREATE POLICY monty_ai_audit_events_tenant_rls ON public.monty_ai_audit_events
  FOR ALL
  USING (agency_id = public.monty_current_agency_id())
  WITH CHECK (agency_id = public.monty_current_agency_id());
"""


def downgrade() -> None:
    op.execute(_DOWNGRADE_SQL)
