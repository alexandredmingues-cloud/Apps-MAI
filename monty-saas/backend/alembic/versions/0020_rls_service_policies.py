"""RLS des tables d'autorisation et de paiement (propositions SECURITY).

Applique `docs/security/RLS_PROPOSALS.sql` (branche SECURITY) :
ENABLE + FORCE ROW LEVEL SECURITY sur `seller_pack_orders`, `agency_memberships`,
`agency_invites`, `rnic_access_passes`, `stripe_webhook_events`, policies
SELECT/INSERT/UPDATE/DELETE avec `WITH CHECK`, helper `monty_is_service_role()`.

Rejoue aussi les RPC d'authentification qui lisent ces tables : sous FORCE RLS le
propriétaire SECURITY DEFINER est soumis aux policies, donc `monty_auth_lookup_login`
et `monty_auth_claim_invite` élèvent explicitement leur contexte (comme 0004 corrigé).
"""

from __future__ import annotations

import pathlib

from alembic import op

revision = "0020_rls_service_policies"
down_revision = "0015_harden_functions"
branch_labels = None
depends_on = None

_FUNCTION_SOURCES = (
    ("0004_v2_crm_marketplace_sync.sql", "monty_auth_lookup_login"),
    ("0004_v2_crm_marketplace_sync.sql", "monty_auth_claim_invite"),
)


def _extract_function(sql_file: str, function_name: str) -> str:
    text = pathlib.Path(__file__).with_name(sql_file).read_text(encoding="utf-8")
    start = text.index(f"CREATE OR REPLACE FUNCTION {function_name}(")
    terminator = "$$ LANGUAGE plpgsql SECURITY DEFINER;"
    end = text.index(terminator, start) + len(terminator)
    return text[start:end]


def upgrade() -> None:
    op.execute(pathlib.Path(__file__).with_suffix(".sql").read_text(encoding="utf-8"))
    for sql_file, function_name in _FUNCTION_SOURCES:
        op.execute(_extract_function(sql_file, function_name))


_POLICY_TABLES = (
    "seller_pack_orders",
    "agency_memberships",
    "agency_invites",
    "rnic_access_passes",
    "stripe_webhook_events",
)


def downgrade() -> None:
    """Retire les policies et le FORCE RLS ; conserve les RPC élevées (jamais de régression)."""
    drops = []
    for table in _POLICY_TABLES:
        for command in ("select", "insert", "update", "delete"):
            drops.append(f"DROP POLICY IF EXISTS tenant_{command}_{table} ON {table};")
        drops.append(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table};")
    drops.append("DROP POLICY IF EXISTS tenant_isolation_memberships ON agency_memberships;")
    drops.append("DROP POLICY IF EXISTS tenant_isolation_invites ON agency_invites;")
    op.execute(
        "\n".join(
            [
                *drops,
                """
        ALTER TABLE stripe_webhook_events NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE stripe_webhook_events DISABLE ROW LEVEL SECURITY;

        ALTER TABLE rnic_access_passes NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE rnic_access_passes DISABLE ROW LEVEL SECURITY;

        ALTER TABLE seller_pack_orders NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE seller_pack_orders DISABLE ROW LEVEL SECURITY;
        DROP INDEX IF EXISTS idx_seller_pack_orders_agency;
        ALTER TABLE seller_pack_orders DROP COLUMN IF EXISTS agency_id;

        ALTER TABLE agency_invites NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE agency_invites ENABLE ROW LEVEL SECURITY;
        CREATE POLICY tenant_isolation_invites ON agency_invites
          USING (monty_is_super_admin() OR agency_id = monty_current_agency_id());

        ALTER TABLE agency_memberships NO FORCE ROW LEVEL SECURITY;
        ALTER TABLE agency_memberships ENABLE ROW LEVEL SECURITY;
        CREATE POLICY tenant_isolation_memberships ON agency_memberships
          USING (monty_is_super_admin() OR agency_id = monty_current_agency_id());

        DROP FUNCTION IF EXISTS monty_is_service_role();
        """,
            ]
        )
    )
