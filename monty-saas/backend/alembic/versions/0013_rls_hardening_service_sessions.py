"""RLS hardening: defensive UUID context, FORCE RLS and service-scoped passes/orders."""

from __future__ import annotations

import pathlib

from alembic import op

revision = "0013_rls_hardening_service_sessions"
down_revision = "0012_v3_orchestrator_and_seller_orders"
branch_labels = None
depends_on = None


def upgrade() -> None:
    sql_path = pathlib.Path(__file__).with_suffix(".sql")
    op.execute(sql_path.read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute(
        """
        DROP POLICY IF EXISTS tenant_isolation_seller_pack_orders ON seller_pack_orders;
        ALTER TABLE seller_pack_orders DISABLE ROW LEVEL SECURITY;
        DROP POLICY IF EXISTS tenant_isolation_rnic_passes ON rnic_access_passes;
        ALTER TABLE rnic_access_passes DISABLE ROW LEVEL SECURITY;
        ALTER TABLE news_articles NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE monty_price_index_history NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE monty_price_index_configs NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE lead_keyword_rules NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE agency_module_flags NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE monty_ai_audit_events NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE monty_ai_pending_actions NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE monty_ai_conversations NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE monty_ai_memories NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE news_sources NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE agency_invites NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE agency_memberships NO FORCE ROW LEVEL SECURITY;
        CREATE OR REPLACE FUNCTION monty_current_agency_id() RETURNS uuid AS $$
          SELECT NULLIF(current_setting('app.current_agency_id', true), '')::uuid;
        $$ LANGUAGE sql STABLE;
        CREATE OR REPLACE FUNCTION monty_current_user_id() RETURNS uuid AS $$
          SELECT NULLIF(current_setting('app.current_user_id', true), '')::uuid;
        $$ LANGUAGE sql STABLE;
        """
    )
