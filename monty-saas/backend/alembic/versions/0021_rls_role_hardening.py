"""Durcissement des rôles et des écritures RLS (audit SECURITY §14).

Contenu : voir `0021_rls_role_hardening.sql`.

Le downgrade restaure la sémantique des policies de 0020 (service via GUC, super-admin)
sans jamais réintroduire les privilèges `PUBLIC` ni supprimer les rôles PostgreSQL :
les rôles sont de l'infrastructure de cluster, partagée par d'autres bases.
"""

from __future__ import annotations

import pathlib

from alembic import op

revision = "0021_rls_role_hardening"
down_revision = "0020_rls_service_policies"
branch_labels = None
depends_on = None

_SQL_FILE = pathlib.Path(__file__).with_name("0021_rls_role_hardening.sql")

_DOWNGRADE_SQL = """
CREATE OR REPLACE FUNCTION monty_is_service_role() RETURNS boolean AS $$
  SELECT COALESCE(NULLIF(current_setting('app.current_role', true), ''), '') = 'SERVICE';
$$ LANGUAGE sql STABLE;

ALTER TABLE seller_pack_orders DROP CONSTRAINT IF EXISTS seller_pack_orders_amount_euro_check;

-- seller_pack_orders
DROP POLICY IF EXISTS tenant_select_seller_pack_orders ON seller_pack_orders;
DROP POLICY IF EXISTS tenant_insert_seller_pack_orders ON seller_pack_orders;
DROP POLICY IF EXISTS tenant_update_seller_pack_orders ON seller_pack_orders;
DROP POLICY IF EXISTS tenant_delete_seller_pack_orders ON seller_pack_orders;

CREATE POLICY tenant_select_seller_pack_orders ON seller_pack_orders
  FOR SELECT USING (
    monty_is_service_role() OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
    OR buyer_user_id = monty_current_user_id()::text
  );
CREATE POLICY tenant_insert_seller_pack_orders ON seller_pack_orders
  FOR INSERT WITH CHECK (
    monty_is_service_role() OR monty_is_super_admin() OR agency_id = monty_current_agency_id()
  );
CREATE POLICY tenant_update_seller_pack_orders ON seller_pack_orders
  FOR UPDATE USING (
    monty_is_service_role() OR monty_is_super_admin() OR agency_id = monty_current_agency_id()
  ) WITH CHECK (
    monty_is_service_role() OR monty_is_super_admin() OR agency_id = monty_current_agency_id()
  );
CREATE POLICY tenant_delete_seller_pack_orders ON seller_pack_orders
  FOR DELETE USING (monty_is_service_role() OR monty_is_super_admin());

-- agency_memberships
DROP POLICY IF EXISTS tenant_select_agency_memberships ON agency_memberships;
DROP POLICY IF EXISTS tenant_insert_agency_memberships ON agency_memberships;
DROP POLICY IF EXISTS tenant_update_agency_memberships ON agency_memberships;
DROP POLICY IF EXISTS tenant_delete_agency_memberships ON agency_memberships;

CREATE POLICY tenant_select_agency_memberships ON agency_memberships
  FOR SELECT USING (
    monty_is_service_role() OR monty_is_super_admin() OR agency_id = monty_current_agency_id()
  );
CREATE POLICY tenant_insert_agency_memberships ON agency_memberships
  FOR INSERT WITH CHECK (
    monty_is_service_role() OR monty_is_super_admin() OR agency_id = monty_current_agency_id()
  );
CREATE POLICY tenant_update_agency_memberships ON agency_memberships
  FOR UPDATE USING (
    monty_is_service_role() OR monty_is_super_admin() OR agency_id = monty_current_agency_id()
  ) WITH CHECK (
    monty_is_service_role() OR monty_is_super_admin() OR agency_id = monty_current_agency_id()
  );
CREATE POLICY tenant_delete_agency_memberships ON agency_memberships
  FOR DELETE USING (
    monty_is_service_role() OR monty_is_super_admin() OR agency_id = monty_current_agency_id()
  );

-- agency_invites
DROP POLICY IF EXISTS tenant_select_agency_invites ON agency_invites;
DROP POLICY IF EXISTS tenant_insert_agency_invites ON agency_invites;
DROP POLICY IF EXISTS tenant_update_agency_invites ON agency_invites;
DROP POLICY IF EXISTS tenant_delete_agency_invites ON agency_invites;

CREATE POLICY tenant_select_agency_invites ON agency_invites
  FOR SELECT USING (
    monty_is_service_role() OR monty_is_super_admin() OR agency_id = monty_current_agency_id()
  );
CREATE POLICY tenant_insert_agency_invites ON agency_invites
  FOR INSERT WITH CHECK (
    monty_is_service_role() OR monty_is_super_admin() OR agency_id = monty_current_agency_id()
  );
CREATE POLICY tenant_update_agency_invites ON agency_invites
  FOR UPDATE USING (
    monty_is_service_role() OR monty_is_super_admin() OR agency_id = monty_current_agency_id()
  ) WITH CHECK (
    monty_is_service_role() OR monty_is_super_admin() OR agency_id = monty_current_agency_id()
  );
CREATE POLICY tenant_delete_agency_invites ON agency_invites
  FOR DELETE USING (
    monty_is_service_role() OR monty_is_super_admin() OR agency_id = monty_current_agency_id()
  );

-- rnic_access_passes
DROP POLICY IF EXISTS tenant_select_rnic_access_passes ON rnic_access_passes;
DROP POLICY IF EXISTS tenant_insert_rnic_access_passes ON rnic_access_passes;
DROP POLICY IF EXISTS tenant_update_rnic_access_passes ON rnic_access_passes;
DROP POLICY IF EXISTS tenant_delete_rnic_access_passes ON rnic_access_passes;

CREATE POLICY tenant_select_rnic_access_passes ON rnic_access_passes
  FOR SELECT USING (
    monty_is_service_role() OR monty_is_super_admin()
    OR (user_id IS NOT NULL AND user_id = monty_current_user_id())
  );
CREATE POLICY tenant_insert_rnic_access_passes ON rnic_access_passes
  FOR INSERT WITH CHECK (
    monty_is_service_role() OR monty_is_super_admin()
    OR (user_id IS NOT NULL AND user_id = monty_current_user_id())
  );
CREATE POLICY tenant_update_rnic_access_passes ON rnic_access_passes
  FOR UPDATE USING (
    monty_is_service_role() OR monty_is_super_admin()
    OR (user_id IS NOT NULL AND user_id = monty_current_user_id())
  ) WITH CHECK (
    monty_is_service_role() OR monty_is_super_admin()
    OR (user_id IS NOT NULL AND user_id = monty_current_user_id())
  );
CREATE POLICY tenant_delete_rnic_access_passes ON rnic_access_passes
  FOR DELETE USING (monty_is_service_role() OR monty_is_super_admin());

-- stripe_webhook_events
DROP POLICY IF EXISTS tenant_select_stripe_webhook_events ON stripe_webhook_events;
DROP POLICY IF EXISTS tenant_insert_stripe_webhook_events ON stripe_webhook_events;
DROP POLICY IF EXISTS tenant_update_stripe_webhook_events ON stripe_webhook_events;
DROP POLICY IF EXISTS tenant_delete_stripe_webhook_events ON stripe_webhook_events;

CREATE POLICY tenant_select_stripe_webhook_events ON stripe_webhook_events
  FOR SELECT USING (monty_is_service_role() OR monty_is_super_admin());
CREATE POLICY tenant_insert_stripe_webhook_events ON stripe_webhook_events
  FOR INSERT WITH CHECK (monty_is_service_role() OR monty_is_super_admin());
CREATE POLICY tenant_update_stripe_webhook_events ON stripe_webhook_events
  FOR UPDATE USING (monty_is_service_role() OR monty_is_super_admin())
  WITH CHECK (monty_is_service_role() OR monty_is_super_admin());
CREATE POLICY tenant_delete_stripe_webhook_events ON stripe_webhook_events
  FOR DELETE USING (monty_is_service_role() OR monty_is_super_admin());

DROP FUNCTION IF EXISTS monty_role_rank(text);
"""


def upgrade() -> None:
    op.execute(_SQL_FILE.read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute(_DOWNGRADE_SQL)
