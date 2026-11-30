"""Add French notary book & transmissions, RNIC copropriété passes, module notifications, feature flags, and client portal storage."""

from __future__ import annotations

import pathlib

from alembic import op

revision = "0009_notaries_rnic"
down_revision = "0008_portfolio_leads"
branch_labels = None
depends_on = None


def upgrade() -> None:
    sql_path = pathlib.Path(__file__).with_suffix(".sql")
    op.execute(sql_path.read_text(encoding="utf-8"))


def _previous_submit_public_lead_sql() -> str:
    """Reconstruit la version 0008 de monty_submit_public_lead depuis son fichier SQL d'origine."""
    previous_sql = pathlib.Path(__file__).with_name("0008_portfolio_pipeline_and_public_leads.sql")
    text = previous_sql.read_text(encoding="utf-8")
    start = text.index("CREATE OR REPLACE FUNCTION monty_submit_public_lead(")
    terminator = "$$ LANGUAGE plpgsql SECURITY DEFINER;"
    end = text.index(terminator, start) + len(terminator)
    return text[start:end]


def downgrade() -> None:
    op.execute(
        """
        DROP FUNCTION IF EXISTS monty_auth_register_client(citext, text, varchar, varchar, varchar);
        DROP TABLE IF EXISTS client_documents;
        DROP TABLE IF EXISTS client_portal_favorites;
        DROP TABLE IF EXISTS agency_feature_flags;
        DROP TABLE IF EXISTS agency_notifications;
        DROP TABLE IF EXISTS rnic_access_passes;
        DROP TABLE IF EXISTS notary_transmissions;
        DROP TABLE IF EXISTS agency_notary_contacts;
        """
    )
    # 0009 a élargi lead_kind avec VISIT_REQUEST : on remet la contrainte 0008 sans perdre de lignes.
    # FORCE RLS s'applique aussi au propriétaire de la table : on le neutralise le temps de la migration.
    op.execute(
        """
        ALTER TABLE public_inbound_leads NO FORCE ROW LEVEL SECURITY;
        UPDATE public_inbound_leads
        SET lead_kind = 'BUYER_CONCIERGE'
        WHERE lead_kind = 'VISIT_REQUEST';
        ALTER TABLE public_inbound_leads DROP CONSTRAINT IF EXISTS public_inbound_leads_lead_kind_check;
        ALTER TABLE public_inbound_leads ADD CONSTRAINT public_inbound_leads_lead_kind_check
          CHECK (lead_kind IN ('BUYER_CONCIERGE', 'SEARCH_ALERT', 'SELLER_VALUATION'));
        ALTER TABLE public_inbound_leads FORCE ROW LEVEL SECURITY;
        """
    )
    # 0009 a redéfini monty_submit_public_lead : on restaure la version 0008.
    op.execute(_previous_submit_public_lead_sql())
