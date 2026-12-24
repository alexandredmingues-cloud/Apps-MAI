"""0040 — A-33 : effective revocation of RLS sharing after a persisted demotion."""

from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0040_demotion_rank_revocation"
down_revision = "0039_neutral_lead_assign"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute((Path(__file__).with_suffix(".sql")).read_text(encoding="utf-8"))


def downgrade() -> None:
    # Restaure les définitions d'origine (0009 pour favorites, 0001 pour ai_usage) :
    # le partage dépend à nouveau du seul rôle signé.
    op.execute(
        """
        DROP POLICY IF EXISTS tenant_isolation_client_favorites ON client_portal_favorites;
        CREATE POLICY tenant_isolation_client_favorites ON client_portal_favorites
          USING (
            monty_is_super_admin() OR (
              agency_id = monty_current_agency_id()
              AND (
                user_id = monty_current_user_id()
                OR monty_current_role() IN ('DIRECTOR', 'ADMIN')
              )
            )
          );
        """
    )
    op.execute(
        """
        DROP POLICY IF EXISTS tenant_isolation_ai_usage ON ai_usage_logs;
        CREATE POLICY tenant_isolation_ai_usage ON ai_usage_logs
          USING (
            monty_is_super_admin() OR (
              agency_id = monty_current_agency_id()
              AND monty_current_role() IN ('DIRECTOR', 'ADMIN', 'AGENT')
            )
          );
        """
    )
