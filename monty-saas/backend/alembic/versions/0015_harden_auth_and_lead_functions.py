"""Réapplique les fonctions SECURITY DEFINER corrigées aux bases déjà migrées.

Contexte : les bases créées avant ce correctif possèdent les versions défectueuses de
`monty_auth_register_agency` (0004), `monty_auth_register_client` et
`monty_submit_public_lead` (0009). Les définitions corrigées vivent dans les fichiers SQL
d'origine ; cette révision les rejoue de façon idempotente.

Chaînage : cette révision est la 0015 de la chaîne intégrée. Les migrations 0013/0014
appartiennent à d'autres branches (publicité, durcissement RLS) ; tant qu'elles ne sont pas
présentes dans l'arborescence, la révision se chaîne après 0012 pour que la branche reste
migrable seule. Dès qu'elles sont présentes, elle s'ajoute après la dernière (0014) et la
chaîne reste linéaire (une seule tête).
"""

from __future__ import annotations

import pathlib

from alembic import op

revision = "0015_harden_functions"
_INTEGRATION_PARENTS = (
    "0014_mobile_release_object_key",
    "0014_rls_hardening",
    "0013_rls_hardening_service_sessions",
    "0013_brand_advertising",
)
_BASE_PARENT = "0012_v3_seller_orders"
_VERSIONS_DIR = pathlib.Path(__file__).resolve().parent


def resolve_down_revision(versions_dir: pathlib.Path | None = None) -> str:
    """Parent immédiat : dernière migration d'intégration présente, sinon 0012."""
    directory = versions_dir if versions_dir is not None else _VERSIONS_DIR
    for candidate in _INTEGRATION_PARENTS:
        if (directory / f"{candidate}.py").exists():
            return candidate
    return _BASE_PARENT


down_revision = resolve_down_revision()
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
