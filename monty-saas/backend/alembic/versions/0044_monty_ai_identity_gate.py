"""0044 — A-43 : la branche d'identité des 7 policies Monty AI exige une adhésion ACTIVE."""

from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0044_monty_ai_identity_gate"
down_revision = "0043_agency_policy_role_gates"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute((Path(__file__).with_suffix(".sql")).read_text(encoding="utf-8"))


# Retour réel à l'état 0042 : la branche d'identité ne vérifie plus l'adhésion persistée.
# Ce n'est pas une restauration de sécurité — le downgrade ROUVRE A-43 (un jeton encore
# valide lit et écrit ses propres lignes Monty AI après suspension/suppression de
# l'adhésion). Il n'existe que pour rendre la chaîne Alembic réversible et réparable.
_DOWNGRADE_SQL = """\
DROP POLICY IF EXISTS monty_ai_conversations_tenant_rls ON public.monty_ai_conversations;
CREATE POLICY monty_ai_conversations_tenant_rls ON public.monty_ai_conversations
  FOR ALL
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        user_id = public.monty_current_user_id()::text
        OR (
          public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
        )
      )
    )
  )
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        user_id = public.monty_current_user_id()::text
        OR (
          public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
        )
      )
    )
  );

DROP POLICY IF EXISTS monty_ai_memories_tenant_select ON public.monty_ai_memories;
DROP POLICY IF EXISTS monty_ai_memories_tenant_insert ON public.monty_ai_memories;
DROP POLICY IF EXISTS monty_ai_memories_tenant_update ON public.monty_ai_memories;
DROP POLICY IF EXISTS monty_ai_memories_tenant_delete ON public.monty_ai_memories;

CREATE POLICY monty_ai_memories_tenant_select ON public.monty_ai_memories
  FOR SELECT
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        user_id = public.monty_current_user_id()::text
        OR (
          scope = 'AGENCY'
          AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
        )
      )
    )
  );

CREATE POLICY monty_ai_memories_tenant_insert ON public.monty_ai_memories
  FOR INSERT
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND user_id = public.monty_current_user_id()::text
      AND (
        scope <> 'AGENCY'
        OR (
          public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
        )
      )
    )
  );

CREATE POLICY monty_ai_memories_tenant_update ON public.monty_ai_memories
  FOR UPDATE
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        user_id = public.monty_current_user_id()::text
        OR (
          scope = 'AGENCY'
          AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
        )
      )
    )
  )
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        user_id = public.monty_current_user_id()::text
        OR (
          scope = 'AGENCY'
          AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
        )
      )
    )
  );

CREATE POLICY monty_ai_memories_tenant_delete ON public.monty_ai_memories
  FOR DELETE
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        user_id = public.monty_current_user_id()::text
        OR (
          scope = 'AGENCY'
          AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
        )
        OR (
          public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
        )
      )
    )
  );

DROP POLICY IF EXISTS monty_ai_audit_events_tenant_select ON public.monty_ai_audit_events;
DROP POLICY IF EXISTS monty_ai_audit_events_tenant_insert ON public.monty_ai_audit_events;

CREATE POLICY monty_ai_audit_events_tenant_select ON public.monty_ai_audit_events
  FOR SELECT
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        user_id = public.monty_current_user_id()::text
        OR (
          public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
        )
      )
    )
  );

CREATE POLICY monty_ai_audit_events_tenant_insert ON public.monty_ai_audit_events
  FOR INSERT
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND user_id = public.monty_current_user_id()::text
    )
  );
"""


def downgrade() -> None:
    op.execute(_DOWNGRADE_SQL)
