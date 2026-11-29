"""Réapplique les fonctions SECURITY DEFINER corrigées aux bases déjà migrées.

Contexte : les bases créées avant ce correctif possèdent les versions défectueuses de
`monty_auth_register_agency` (0004), `monty_auth_register_client` et
`monty_submit_public_lead` (0009). Les définitions corrigées vivent dans les fichiers SQL
d'origine ; cette révision les rejoue de façon idempotente.
"""

from __future__ import annotations

import pathlib

from alembic import op

revision = "0013_harden_functions"
down_revision = "0012_v3_seller_orders"
branch_labels = None
depends_on = None

_FUNCTION_SOURCES = (
    ("0004_v2_crm_marketplace_sync.sql", "monty_auth_register_agency"),
    ("0009_notaries_rnic_interconnections.sql", "monty_auth_register_client"),
    ("0009_notaries_rnic_interconnections.sql", "monty_submit_public_lead"),
)


def _extract_function(sql_file: str, function_name: str) -> str:
    text = pathlib.Path(__file__).with_name(sql_file).read_text(encoding="utf-8")
    start = text.index(f"CREATE OR REPLACE FUNCTION {function_name}(")
    terminator = "$$ LANGUAGE plpgsql SECURITY DEFINER;"
    end = text.index(terminator, start) + len(terminator)
    return text[start:end]


def upgrade() -> None:
    for sql_file, function_name in _FUNCTION_SOURCES:
        op.execute(_extract_function(sql_file, function_name))
    op.execute(
        """
        ALTER TABLE public_inbound_leads DROP CONSTRAINT IF EXISTS public_inbound_leads_lead_kind_check;
        ALTER TABLE public_inbound_leads ADD CONSTRAINT public_inbound_leads_lead_kind_check
          CHECK (lead_kind IN ('BUYER_CONCIERGE', 'SEARCH_ALERT', 'SELLER_VALUATION', 'VISIT_REQUEST'));
        """
    )


def downgrade() -> None:
    """Aucune action : restaurer les définitions défectueuses réintroduirait les bugs corrigés."""
    pass
