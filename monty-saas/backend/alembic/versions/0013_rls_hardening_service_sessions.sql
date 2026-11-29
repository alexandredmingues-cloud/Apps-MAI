-- Monty SaaS — Migration 0013 (durcissement RLS, non destructive et réversible)
-- 1. Casts UUID défensifs : un contexte non-UUID (ex. `fb:<uid>` Firebase, dev-session) renvoie NULL
--    au lieu de faire échouer toutes les politiques RLS (comportement fail-closed).
-- 2. FORCE ROW LEVEL SECURITY sur les tables qui n'avaient que ENABLE (bypass possible pour le rôle propriétaire).
-- 3. RLS sur `rnic_access_passes` (jetons d'accès + e-mails acheteurs) et `seller_pack_orders`
--    (e-mails acheteurs + statut de paiement) qui étaient totalement exposées.
--    Le code serveur (webhooks Stripe, vérification de paiement) ouvre une session de service
--    qui positionne `app.current_role = 'SERVICE'` ; c'est la seule porte non-propriétaire.

CREATE OR REPLACE FUNCTION monty_current_agency_id() RETURNS uuid AS $$
  SELECT CASE
    WHEN current_setting('app.current_agency_id', true)
         ~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    THEN current_setting('app.current_agency_id', true)::uuid
    ELSE NULL
  END;
$$ LANGUAGE sql STABLE;

CREATE OR REPLACE FUNCTION monty_current_user_id() RETURNS uuid AS $$
  SELECT CASE
    WHEN current_setting('app.current_user_id', true)
         ~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    THEN current_setting('app.current_user_id', true)::uuid
    ELSE NULL
  END;
$$ LANGUAGE sql STABLE;

-- 2. FORCE RLS (aucune table multi-tenant ne doit échapper aux politiques pour son propriétaire)
ALTER TABLE agency_memberships FORCE ROW LEVEL SECURITY;
ALTER TABLE agency_invites FORCE ROW LEVEL SECURITY;
ALTER TABLE news_sources FORCE ROW LEVEL SECURITY;
ALTER TABLE news_articles FORCE ROW LEVEL SECURITY;
ALTER TABLE monty_ai_memories FORCE ROW LEVEL SECURITY;
ALTER TABLE monty_ai_conversations FORCE ROW LEVEL SECURITY;
ALTER TABLE monty_ai_pending_actions FORCE ROW LEVEL SECURITY;
ALTER TABLE monty_ai_audit_events FORCE ROW LEVEL SECURITY;
ALTER TABLE agency_module_flags FORCE ROW LEVEL SECURITY;
ALTER TABLE lead_keyword_rules FORCE ROW LEVEL SECURITY;
ALTER TABLE monty_price_index_configs FORCE ROW LEVEL SECURITY;
ALTER TABLE monty_price_index_history FORCE ROW LEVEL SECURITY;

-- 2b. Marketplace public : la politique créée en 0004 (`publication_status = 'PUBLIEE'` seul)
--     exposait TOUTES les annonces publiées de TOUTES les agences à toute session tenant.
--     Elle est désormais réservée aux sessions anonymes (portail public).
DROP POLICY IF EXISTS public_marketplace_read_published ON properties;
CREATE POLICY public_marketplace_read_published ON properties
  FOR SELECT
  USING (
    publication_status = 'PUBLIEE'
    AND monty_current_agency_id() IS NULL
    AND monty_current_role() = 'ANONYMOUS'
  );

-- 3. Pass RNIC particuliers : accès limité au titulaire, aux super-admins et au service serveur
--    Correction : `stripe_session_id` était UNIQUE avec DEFAULT '' -> le 2e pass sans session
--    Stripe violait la contrainte. L'unicité ne doit s'appliquer qu'aux vraies sessions.
ALTER TABLE rnic_access_passes DROP CONSTRAINT IF EXISTS rnic_access_passes_stripe_session_id_key;
CREATE UNIQUE INDEX IF NOT EXISTS idx_rnic_passes_stripe_session_unique
  ON rnic_access_passes (stripe_session_id)
  WHERE stripe_session_id <> '';

ALTER TABLE rnic_access_passes ENABLE ROW LEVEL SECURITY;
ALTER TABLE rnic_access_passes FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_rnic_passes ON rnic_access_passes;
CREATE POLICY tenant_isolation_rnic_passes ON rnic_access_passes
  FOR ALL
  USING (
    monty_is_super_admin()
    OR monty_current_role() = 'SERVICE'
    OR (user_id IS NOT NULL AND user_id = monty_current_user_id())
  )
  WITH CHECK (
    monty_is_super_admin()
    OR monty_current_role() = 'SERVICE'
    OR (user_id IS NOT NULL AND user_id = monty_current_user_id())
  );

-- 4. Commandes Pack Vendeur : accès limité à l'acheteur, aux super-admins et au service serveur
ALTER TABLE seller_pack_orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE seller_pack_orders FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_seller_pack_orders ON seller_pack_orders;
CREATE POLICY tenant_isolation_seller_pack_orders ON seller_pack_orders
  FOR ALL
  USING (
    monty_is_super_admin()
    OR monty_current_role() = 'SERVICE'
    OR (
      buyer_user_id <> ''
      AND buyer_user_id = COALESCE(current_setting('app.current_user_id', true), '')
    )
  )
  WITH CHECK (
    monty_is_super_admin()
    OR monty_current_role() = 'SERVICE'
    OR (
      buyer_user_id <> ''
      AND buyer_user_id = COALESCE(current_setting('app.current_user_id', true), '')
    )
  );
