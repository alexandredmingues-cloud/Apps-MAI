"""0043 — A-37 : porte de rôle sur les 10 policies tenant restées agence-large."""

from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0043_agency_policy_role_gates"
down_revision = "0042_monty_ai_user_scoped"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute((Path(__file__).with_suffix(".sql")).read_text(encoding="utf-8"))


# Retour réel à l'état 0031 : les 10 policies redeviennent agence-large. Ce n'est pas une
# restauration de sécurité — le downgrade ROUVRE A-37 (un membre portail lit et modifie
# l'agence entière). Il n'existe que pour rendre la chaîne Alembic réversible et réparable.
_DOWNGRADE_SQL = """\
DROP POLICY IF EXISTS agency_module_flags_tenant_select ON public.agency_module_flags;
DROP POLICY IF EXISTS agency_module_flags_tenant_write ON public.agency_module_flags;
CREATE POLICY agency_module_flags_tenant_rls ON public.agency_module_flags
  FOR ALL
  USING (agency_id = public.monty_current_agency_id())
  WITH CHECK (agency_id = public.monty_current_agency_id());

DROP POLICY IF EXISTS monty_price_index_configs_tenant_select ON public.monty_price_index_configs;
DROP POLICY IF EXISTS monty_price_index_configs_tenant_write ON public.monty_price_index_configs;
CREATE POLICY monty_price_index_configs_tenant_rls ON public.monty_price_index_configs
  FOR ALL
  USING (agency_id = public.monty_current_agency_id())
  WITH CHECK (agency_id = public.monty_current_agency_id());

DROP POLICY IF EXISTS tenant_isolation_agent_logs ON public.agent_execution_logs;
DROP POLICY IF EXISTS agent_execution_logs_tenant_insert_own ON public.agent_execution_logs;
CREATE POLICY tenant_isolation_agent_logs ON public.agent_execution_logs
  FOR ALL
  USING (agency_id = public.monty_current_agency_id())
  WITH CHECK (agency_id = public.monty_current_agency_id());

DROP POLICY IF EXISTS tenant_isolation_authorized_feeds ON public.authorized_listing_feeds;
CREATE POLICY tenant_isolation_authorized_feeds ON public.authorized_listing_feeds
  FOR ALL
  USING (agency_id = public.monty_current_agency_id())
  WITH CHECK (agency_id = public.monty_current_agency_id());

DROP POLICY IF EXISTS tenant_isolation_authorized_feed_items ON public.authorized_feed_items;
CREATE POLICY tenant_isolation_authorized_feed_items ON public.authorized_feed_items
  FOR ALL
  USING (agency_id = public.monty_current_agency_id())
  WITH CHECK (agency_id = public.monty_current_agency_id());

DROP POLICY IF EXISTS lead_keyword_rules_tenant_rls ON public.lead_keyword_rules;
CREATE POLICY lead_keyword_rules_tenant_rls ON public.lead_keyword_rules
  FOR ALL
  USING (agency_id = public.monty_current_agency_id())
  WITH CHECK (agency_id = public.monty_current_agency_id());

DROP POLICY IF EXISTS tenant_isolation_pre_etat ON public.pre_etat_date_dossiers;
CREATE POLICY tenant_isolation_pre_etat ON public.pre_etat_date_dossiers
  FOR ALL
  USING (agency_id = public.monty_current_agency_id())
  WITH CHECK (agency_id = public.monty_current_agency_id());

DROP POLICY IF EXISTS tenant_isolation_scout_proposals ON public.scout_proposals;
CREATE POLICY tenant_isolation_scout_proposals ON public.scout_proposals
  FOR ALL
  USING (agency_id = public.monty_current_agency_id())
  WITH CHECK (agency_id = public.monty_current_agency_id());

DROP POLICY IF EXISTS monty_ai_pending_actions_tenant_select ON public.monty_ai_pending_actions;
DROP POLICY IF EXISTS monty_ai_pending_actions_tenant_insert ON public.monty_ai_pending_actions;
DROP POLICY IF EXISTS monty_ai_pending_actions_tenant_update ON public.monty_ai_pending_actions;
DROP POLICY IF EXISTS monty_ai_pending_actions_tenant_delete ON public.monty_ai_pending_actions;
CREATE POLICY monty_ai_pending_actions_tenant_rls ON public.monty_ai_pending_actions
  FOR ALL
  USING (agency_id = public.monty_current_agency_id())
  WITH CHECK (agency_id = public.monty_current_agency_id());

DROP POLICY IF EXISTS monty_price_index_history_tenant_select ON public.monty_price_index_history;
DROP POLICY IF EXISTS monty_price_index_history_tenant_insert ON public.monty_price_index_history;
DROP POLICY IF EXISTS monty_price_index_history_tenant_delete ON public.monty_price_index_history;
CREATE POLICY monty_price_index_history_tenant_rls ON public.monty_price_index_history
  FOR ALL
  USING (agency_id = public.monty_current_agency_id())
  WITH CHECK (agency_id = public.monty_current_agency_id());
"""


def downgrade() -> None:
    op.execute(_DOWNGRADE_SQL)
