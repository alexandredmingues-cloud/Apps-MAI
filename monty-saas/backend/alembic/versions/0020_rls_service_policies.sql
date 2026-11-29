-- Migration 0020 : RLS des tables d'autorisation et de paiement
-- Source : propositions SECURITY (docs/security/RLS_PROPOSALS.sql), adaptées en migration.
-- Idempotent : IF NOT EXISTS / DROP POLICY IF EXISTS / CREATE OR REPLACE.
-- Une policy explicite par commande (SELECT/INSERT/UPDATE/DELETE), toutes avec WITH CHECK.

-- -----------------------------------------------------------------------------
-- 0. Helper « rôle de service » (webhooks / fulfillment server-side)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION monty_is_service_role() RETURNS boolean AS $$
  SELECT COALESCE(NULLIF(current_setting('app.current_role', true), ''), '') = 'SERVICE';
$$ LANGUAGE sql STABLE;

-- -----------------------------------------------------------------------------
-- 1. seller_pack_orders — aucune RLS, aucune colonne tenant.
--    Ajout de agency_id, backfill depuis seller_dossiers, policies agence/acheteur/service.
-- -----------------------------------------------------------------------------
ALTER TABLE seller_pack_orders
  ADD COLUMN IF NOT EXISTS agency_id uuid REFERENCES agencies(id) ON DELETE SET NULL;

UPDATE seller_pack_orders spo
SET agency_id = sd.agency_id
FROM seller_dossiers sd
WHERE spo.agency_id IS NULL
  AND sd.id::text = spo.dossier_id;

CREATE INDEX IF NOT EXISTS idx_seller_pack_orders_agency
  ON seller_pack_orders (agency_id);

ALTER TABLE seller_pack_orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE seller_pack_orders FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_isolation_seller_pack_orders ON seller_pack_orders;
DROP POLICY IF EXISTS tenant_select_seller_pack_orders ON seller_pack_orders;
DROP POLICY IF EXISTS tenant_insert_seller_pack_orders ON seller_pack_orders;
DROP POLICY IF EXISTS tenant_update_seller_pack_orders ON seller_pack_orders;
DROP POLICY IF EXISTS tenant_delete_seller_pack_orders ON seller_pack_orders;

-- L'acheteur lit sa commande, jamais celle d'une autre agence ni d'un autre acheteur.
CREATE POLICY tenant_select_seller_pack_orders ON seller_pack_orders
  FOR SELECT
  USING (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
    OR buyer_user_id = monty_current_user_id()::text
  );

-- Seuls le service et l'agence propriétaire écrivent : un acheteur ne crée pas de commande.
CREATE POLICY tenant_insert_seller_pack_orders ON seller_pack_orders
  FOR INSERT
  WITH CHECK (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
  );

CREATE POLICY tenant_update_seller_pack_orders ON seller_pack_orders
  FOR UPDATE
  USING (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
  )
  WITH CHECK (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
  );

-- Pièce comptable : aucune suppression par un tenant.
CREATE POLICY tenant_delete_seller_pack_orders ON seller_pack_orders
  FOR DELETE
  USING (monty_is_service_role() OR monty_is_super_admin());

-- -----------------------------------------------------------------------------
-- 2. agency_memberships — table d'autorisation : FORCE RLS (le propriétaire
--    contournait la policy existante).
-- -----------------------------------------------------------------------------
ALTER TABLE agency_memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE agency_memberships FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_isolation_memberships ON agency_memberships;
DROP POLICY IF EXISTS tenant_select_agency_memberships ON agency_memberships;
DROP POLICY IF EXISTS tenant_insert_agency_memberships ON agency_memberships;
DROP POLICY IF EXISTS tenant_update_agency_memberships ON agency_memberships;
DROP POLICY IF EXISTS tenant_delete_agency_memberships ON agency_memberships;

CREATE POLICY tenant_select_agency_memberships ON agency_memberships
  FOR SELECT
  USING (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
  );

CREATE POLICY tenant_insert_agency_memberships ON agency_memberships
  FOR INSERT
  WITH CHECK (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
  );

CREATE POLICY tenant_update_agency_memberships ON agency_memberships
  FOR UPDATE
  USING (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
  )
  WITH CHECK (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
  );

CREATE POLICY tenant_delete_agency_memberships ON agency_memberships
  FOR DELETE
  USING (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
  );

-- -----------------------------------------------------------------------------
-- 3. agency_invites — table d'autorisation : FORCE RLS.
--    Les RPC SECURITY DEFINER (login, claim) élèvent leur contexte explicitement.
-- -----------------------------------------------------------------------------
ALTER TABLE agency_invites ENABLE ROW LEVEL SECURITY;
ALTER TABLE agency_invites FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_isolation_invites ON agency_invites;
DROP POLICY IF EXISTS tenant_select_agency_invites ON agency_invites;
DROP POLICY IF EXISTS tenant_insert_agency_invites ON agency_invites;
DROP POLICY IF EXISTS tenant_update_agency_invites ON agency_invites;
DROP POLICY IF EXISTS tenant_delete_agency_invites ON agency_invites;

CREATE POLICY tenant_select_agency_invites ON agency_invites
  FOR SELECT
  USING (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
  );

CREATE POLICY tenant_insert_agency_invites ON agency_invites
  FOR INSERT
  WITH CHECK (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
  );

CREATE POLICY tenant_update_agency_invites ON agency_invites
  FOR UPDATE
  USING (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
  )
  WITH CHECK (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
  );

CREATE POLICY tenant_delete_agency_invites ON agency_invites
  FOR DELETE
  USING (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
  );

-- -----------------------------------------------------------------------------
-- 4. rnic_access_passes — aucune RLS. Pass nominatif : titulaire ou service.
-- -----------------------------------------------------------------------------
ALTER TABLE rnic_access_passes ENABLE ROW LEVEL SECURITY;
ALTER TABLE rnic_access_passes FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_isolation_rnic_access_passes ON rnic_access_passes;
DROP POLICY IF EXISTS tenant_select_rnic_access_passes ON rnic_access_passes;
DROP POLICY IF EXISTS tenant_insert_rnic_access_passes ON rnic_access_passes;
DROP POLICY IF EXISTS tenant_update_rnic_access_passes ON rnic_access_passes;
DROP POLICY IF EXISTS tenant_delete_rnic_access_passes ON rnic_access_passes;

CREATE POLICY tenant_select_rnic_access_passes ON rnic_access_passes
  FOR SELECT
  USING (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR (user_id IS NOT NULL AND user_id = monty_current_user_id())
  );

CREATE POLICY tenant_insert_rnic_access_passes ON rnic_access_passes
  FOR INSERT
  WITH CHECK (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR (user_id IS NOT NULL AND user_id = monty_current_user_id())
  );

CREATE POLICY tenant_update_rnic_access_passes ON rnic_access_passes
  FOR UPDATE
  USING (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR (user_id IS NOT NULL AND user_id = monty_current_user_id())
  )
  WITH CHECK (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR (user_id IS NOT NULL AND user_id = monty_current_user_id())
  );

CREATE POLICY tenant_delete_rnic_access_passes ON rnic_access_passes
  FOR DELETE
  USING (monty_is_service_role() OR monty_is_super_admin());

-- -----------------------------------------------------------------------------
-- 5. stripe_webhook_events — aucune RLS. Journal d'idempotence : service + super-admin.
-- -----------------------------------------------------------------------------
ALTER TABLE stripe_webhook_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE stripe_webhook_events FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_isolation_stripe_webhook_events ON stripe_webhook_events;
DROP POLICY IF EXISTS tenant_select_stripe_webhook_events ON stripe_webhook_events;
DROP POLICY IF EXISTS tenant_insert_stripe_webhook_events ON stripe_webhook_events;
DROP POLICY IF EXISTS tenant_update_stripe_webhook_events ON stripe_webhook_events;
DROP POLICY IF EXISTS tenant_delete_stripe_webhook_events ON stripe_webhook_events;

CREATE POLICY tenant_select_stripe_webhook_events ON stripe_webhook_events
  FOR SELECT
  USING (monty_is_service_role() OR monty_is_super_admin());

CREATE POLICY tenant_insert_stripe_webhook_events ON stripe_webhook_events
  FOR INSERT
  WITH CHECK (monty_is_service_role() OR monty_is_super_admin());

CREATE POLICY tenant_update_stripe_webhook_events ON stripe_webhook_events
  FOR UPDATE
  USING (monty_is_service_role() OR monty_is_super_admin())
  WITH CHECK (monty_is_service_role() OR monty_is_super_admin());

CREATE POLICY tenant_delete_stripe_webhook_events ON stripe_webhook_events
  FOR DELETE
  USING (monty_is_service_role() OR monty_is_super_admin());
