-- =============================================================================
-- STATUT : SUPERSEDED par `0021_rls_role_hardening` (b3672a1), `0022_rls_residual_fixes`
--          (e4f4127), `0023_signed_rls_context_port` (7cda52f) puis
--          `0024_role_rank_cap` (5300a64, branche agent/backend-api-storage).
--          Les policies durcies sont implémentées dans 0021/0022/0023/0024 :
--            * rôles monty_app / monty_service / monty_auth ;
--            * monty_is_service_role() basé sur current_user (plus de GUC SERVICE) ;
--            * contexte RLS signé HMAC (monty_verified_rls_payload, secret monty_private) ;
--            * monty_current_role_rank() = LEAST(membership, rôle signé) (0024) ;
--            * claim authentifié pour un compte existant + refus des adresses tierces ;
--            * invite_code_hash (sha256), invite_code effacé, SELECT restreint, e-mail
--              obligatoire, takeover d'un compte existant bloqué ;
--            * écritures memberships/invites hiérarchiques, seller/rnic/stripe service-only ;
--            * sonde de mismatch du secret + advisory lock de migration ;
--            * REVOKE PUBLIC + grants explicites.
--          Ce fichier reste une référence historique : NE PAS l'appliquer sur une
--          base au niveau >= 0024.
--          Résidus non bloquants : voir docs/agent-reports/SECURITY.md §18 (PASS) —
--          downgrade affaibli, advisory lock sans timeout, provisioning du secret.
-- =============================================================================
-- MON-AGENT — Propositions RLS (SECURITY) — NE PAS EXÉCUTER TEL QUEL EN PROD
-- =============================================================================
-- Objet : fermer les trous d'isolation multi-tenant identifiés par l'audit
--         SECURITY sur les tables suivantes :
--           * seller_pack_orders
--           * agency_memberships
--           * agency_invites
--           * rnic_access_passes
--           * stripe_webhook_events
--
-- Périmètre : ce fichier est une PROPOSITION destinée à BACKEND, qui possède
--             les migrations Alembic. Aucune migration n'est modifiée ici.
--
-- Pré-requis / conventions :
--   * Les fonctions monty_current_agency_id(), monty_current_user_id(),
--     monty_current_role(), monty_is_super_admin() existent (migration 0001).
--   * Le contexte tenant est posé par transaction via
--     set_config('app.current_agency_id'|'app.current_user_id'|'app.current_role', ...).
--   * FORCE ROW LEVEL SECURITY s'applique AUSSI au propriétaire de la table.
--     Les écritures de service (webhooks Stripe, fulfillment) doivent donc soit
--     utiliser un rôle PostgreSQL avec BYPASSRLS, soit poser
--     set_config('app.current_role','SERVICE', true) dans leur transaction.
--   * Ce script est idempotent (IF NOT EXISTS / DROP POLICY IF EXISTS) et doit
--     être exécuté dans une transaction unique, après sauvegarde.
-- =============================================================================

BEGIN;

-- -----------------------------------------------------------------------------
-- 0. Helper « rôle de service » (webhooks / fulfillment server-side)
--    À créer une seule fois. Ne modifie pas les helpers existants.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION monty_is_service_role() RETURNS boolean AS $$
  SELECT COALESCE(NULLIF(current_setting('app.current_role', true), ''), '') = 'SERVICE';
$$ LANGUAGE sql STABLE;

-- -----------------------------------------------------------------------------
-- 1. agency_memberships — table d'autorisation : FORCE RLS obligatoire
--    (aujourd'hui : ENABLE sans FORCE -> le propriétaire contourne la policy)
-- -----------------------------------------------------------------------------
ALTER TABLE agency_memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE agency_memberships FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_isolation_memberships ON agency_memberships;
CREATE POLICY tenant_isolation_memberships ON agency_memberships
  FOR ALL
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

-- -----------------------------------------------------------------------------
-- 2. agency_invites — table d'autorisation : FORCE RLS obligatoire
--    Lecture/écriture réservées aux membres de l'agence (les RPC
--    SECURITY DEFINER de claim/login restent hors RLS).
-- -----------------------------------------------------------------------------
ALTER TABLE agency_invites ENABLE ROW LEVEL SECURITY;
ALTER TABLE agency_invites FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_isolation_invites ON agency_invites;
CREATE POLICY tenant_isolation_invites ON agency_invites
  FOR ALL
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

-- -----------------------------------------------------------------------------
-- 3. seller_pack_orders — aucune RLS aujourd'hui, et pas de colonne tenant.
--    On ajoute agency_id (nullable), on backfille depuis seller_dossiers,
--    puis on applique une policy agence + acheteur + service.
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
CREATE POLICY tenant_isolation_seller_pack_orders ON seller_pack_orders
  FOR ALL
  USING (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
    OR buyer_user_id = monty_current_user_id()::text
  )
  WITH CHECK (
    monty_is_service_role()
    OR monty_is_super_admin()
    OR agency_id = monty_current_agency_id()
  );

-- -----------------------------------------------------------------------------
-- 4. rnic_access_passes — aucune RLS aujourd'hui.
--    Pass nominatif : lecture par le titulaire (user_id) ou le service.
--    L'achat peut précéder la création du compte (user_id NULL) -> accès
--    uniquement via le service / la RPC de vérification.
-- -----------------------------------------------------------------------------
ALTER TABLE rnic_access_passes ENABLE ROW LEVEL SECURITY;
ALTER TABLE rnic_access_passes FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_isolation_rnic_access_passes ON rnic_access_passes;
CREATE POLICY tenant_isolation_rnic_access_passes ON rnic_access_passes
  FOR ALL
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

-- -----------------------------------------------------------------------------
-- 5. stripe_webhook_events — aucune RLS aujourd'hui (idempotence webhooks).
--    Aucune donnée métier ne doit être lisible par un tenant : service +
--    super-admin uniquement.
-- -----------------------------------------------------------------------------
ALTER TABLE stripe_webhook_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE stripe_webhook_events FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_isolation_stripe_webhook_events ON stripe_webhook_events;
CREATE POLICY tenant_isolation_stripe_webhook_events ON stripe_webhook_events
  FOR ALL
  USING (
    monty_is_service_role()
    OR monty_is_super_admin()
  )
  WITH CHECK (
    monty_is_service_role()
    OR monty_is_super_admin()
  );

COMMIT;

-- =============================================================================
-- VÉRIFICATION POST-MIGRATION (à exécuter manuellement)
-- =============================================================================
-- 1) Aucune table cible ne doit rester sans RLS ni sans FORCE :
--    SELECT c.relname, c.relrowsecurity AS rls_enabled, c.relforcerowsecurity AS rls_forced
--    FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
--    WHERE n.nspname = 'public'
--      AND c.relname IN ('seller_pack_orders','agency_memberships','agency_invites',
--                        'rnic_access_passes','stripe_webhook_events');
--    Attendu : rls_enabled = true ET rls_forced = true pour les 5 tables.
--
-- 2) Aucune policy ne doit être absente :
--    SELECT tablename, policyname FROM pg_policies
--    WHERE tablename IN ('seller_pack_orders','agency_memberships','agency_invites',
--                        'rnic_access_passes','stripe_webhook_events')
--    ORDER BY tablename;
--
-- 3) Test d'isolation (session tenant A) :
--    BEGIN;
--    SELECT set_config('app.current_agency_id', '<agency_A_uuid>', true);
--    SELECT set_config('app.current_role', 'AGENT', true);
--    SELECT count(*) FROM agency_memberships;  -- uniquement l'agence A
--    SELECT count(*) FROM seller_pack_orders;  -- uniquement l'agence A
--    ROLLBACK;
--
-- 4) Test service (webhook Stripe) :
--    BEGIN;
--    SELECT set_config('app.current_role', 'SERVICE', true);
--    INSERT INTO stripe_webhook_events(event_id, event_type) VALUES ('evt_test','test');
--    ROLLBACK;
--
-- ROLLBACK / DÉSACTIVATION D'URGENCE (si régression service) :
--   ALTER TABLE seller_pack_orders NO FORCE ROW LEVEL SECURITY;
--   ALTER TABLE agency_memberships NO FORCE ROW LEVEL SECURITY;
--   ALTER TABLE agency_invites NO FORCE ROW LEVEL SECURITY;
--   ALTER TABLE rnic_access_passes DISABLE ROW LEVEL SECURITY;
--   ALTER TABLE stripe_webhook_events DISABLE ROW LEVEL SECURITY;
-- =============================================================================
