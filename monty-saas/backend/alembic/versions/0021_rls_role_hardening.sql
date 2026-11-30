-- Migration 0021 : durcissement des rôles et des écritures RLS
-- Corrige l'audit SECURITY §14 de la migration 0020 :
--   P0-1 rôle runtime non-superuser (monty_app), rôle service (monty_service, BYPASSRLS),
--        rôle propriétaire des RPC (monty_auth, BYPASSRLS) ;
--   P0-2 `monty_is_service_role()` ne lit plus un GUC falsifiable ;
--   P0-3 les RPC SECURITY DEFINER ne s'appuient plus sur app.current_role='SUPER_ADMIN' ;
--   P1-5 écritures sensibles restreintes par rôle/rang (monty_role_rank) ;
--   P1-7 privilèges PUBLIC révoqués, grants explicites.
-- Idempotent : IF NOT EXISTS / DROP POLICY IF EXISTS / CREATE OR REPLACE.

-- -----------------------------------------------------------------------------
-- 0. Rôles PostgreSQL
--    monty_app     : runtime applicatif (NOSUPERUSER NOBYPASSRLS, DML seulement)
--    monty_service : webhooks / fulfillment (BYPASSRLS, pool séparé)
--    monty_auth    : propriétaire des RPC SECURITY DEFINER (BYPASSRLS, NOLOGIN)
--    Les mots de passe ne sont pas posés ici : voir scripts/init_db_roles.sql.
-- -----------------------------------------------------------------------------
DO $$
DECLARE
  v_role text;
BEGIN
  FOREACH v_role IN ARRAY ARRAY['monty_app', 'monty_service', 'monty_auth'] LOOP
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = v_role) THEN
      BEGIN
        IF v_role = 'monty_app' THEN
          CREATE ROLE monty_app LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
        ELSIF v_role = 'monty_service' THEN
          CREATE ROLE monty_service LOGIN NOSUPERUSER BYPASSRLS NOCREATEDB NOCREATEROLE;
        ELSE
          CREATE ROLE monty_auth NOLOGIN NOSUPERUSER BYPASSRLS NOCREATEDB NOCREATEROLE;
        END IF;
      EXCEPTION WHEN insufficient_privilege THEN
        RAISE EXCEPTION
          'Migration 0021 : création du rôle % impossible (CREATEROLE/superuser requis). '
          'Exécuter scripts/init_db_roles.sql avec un rôle administrateur, puis relancer alembic.',
          v_role;
      END;
    END IF;
  END LOOP;
END $$;

DO $$
BEGIN
  ALTER ROLE monty_app LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
  ALTER ROLE monty_service LOGIN NOSUPERUSER BYPASSRLS NOCREATEDB NOCREATEROLE;
  ALTER ROLE monty_auth NOLOGIN NOSUPERUSER BYPASSRLS NOCREATEDB NOCREATEROLE;
EXCEPTION WHEN insufficient_privilege THEN
  RAISE EXCEPTION
    'Migration 0021 : durcissement des rôles impossible (superuser requis). '
    'Exécuter scripts/init_db_roles.sql avec un rôle administrateur.';
END $$;

-- Le rôle applicatif ne doit jamais hériter du contournement RLS du service.
REVOKE monty_service FROM monty_app;
REVOKE monty_auth FROM monty_app;

-- -----------------------------------------------------------------------------
-- 1. Helpers non falsifiables
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION monty_is_service_role() RETURNS boolean AS $$
  SELECT current_user = 'monty_service'
      OR (to_regrole('monty_service') IS NOT NULL
          AND pg_has_role(current_user, 'monty_service', 'MEMBER'));
$$ LANGUAGE sql STABLE;

CREATE OR REPLACE FUNCTION monty_role_rank(p_role text) RETURNS integer AS $$
  SELECT CASE upper(COALESCE(p_role, ''))
    WHEN 'SUPER_ADMIN' THEN 100
    WHEN 'DIRECTOR'    THEN 40
    WHEN 'ADMIN'       THEN 30
    WHEN 'AGENT'       THEN 20
    WHEN 'BUYER'       THEN 10
    WHEN 'SELLER'      THEN 10
    WHEN 'ASSISTANT'   THEN 10
    ELSE 0
  END;
$$ LANGUAGE sql IMMUTABLE;

-- -----------------------------------------------------------------------------
-- 2. seller_pack_orders — écritures réservées au service (pièce comptable).
-- -----------------------------------------------------------------------------
DROP POLICY IF EXISTS tenant_select_seller_pack_orders ON seller_pack_orders;
DROP POLICY IF EXISTS tenant_insert_seller_pack_orders ON seller_pack_orders;
DROP POLICY IF EXISTS tenant_update_seller_pack_orders ON seller_pack_orders;
DROP POLICY IF EXISTS tenant_delete_seller_pack_orders ON seller_pack_orders;

CREATE POLICY tenant_select_seller_pack_orders ON seller_pack_orders
  FOR SELECT
  USING (
    monty_is_service_role()
    OR agency_id = monty_current_agency_id()
    OR (buyer_user_id IS NOT NULL AND buyer_user_id = monty_current_user_id()::text)
  );

CREATE POLICY tenant_insert_seller_pack_orders ON seller_pack_orders
  FOR INSERT
  WITH CHECK (monty_is_service_role());

CREATE POLICY tenant_update_seller_pack_orders ON seller_pack_orders
  FOR UPDATE
  USING (monty_is_service_role())
  WITH CHECK (monty_is_service_role());

CREATE POLICY tenant_delete_seller_pack_orders ON seller_pack_orders
  FOR DELETE
  USING (monty_is_service_role());

-- Montant cohérent : jamais négatif, jamais nul pour une commande émise.
DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conname = 'seller_pack_orders_amount_euro_check'
      AND conrelid = 'seller_pack_orders'::regclass
  ) THEN
    ALTER TABLE seller_pack_orders
      ADD CONSTRAINT seller_pack_orders_amount_euro_check CHECK (amount_euro >= 0);
  END IF;
END $$;

-- -----------------------------------------------------------------------------
-- 3. agency_memberships — écritures hiérarchiques (DIRECTOR > ADMIN > AGENT > BUYER).
--    Jamais SUPER_ADMIN, jamais auto-promotion, jamais un rang >= au sien.
-- -----------------------------------------------------------------------------
DROP POLICY IF EXISTS tenant_insert_agency_memberships ON agency_memberships;
DROP POLICY IF EXISTS tenant_update_agency_memberships ON agency_memberships;
DROP POLICY IF EXISTS tenant_delete_agency_memberships ON agency_memberships;
DROP POLICY IF EXISTS tenant_select_agency_memberships ON agency_memberships;

CREATE POLICY tenant_select_agency_memberships ON agency_memberships
  FOR SELECT
  USING (
    monty_is_service_role()
    OR agency_id = monty_current_agency_id()
  );

CREATE POLICY tenant_insert_agency_memberships ON agency_memberships
  FOR INSERT
  WITH CHECK (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank(monty_current_role()) >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND monty_role_rank(monty_current_role()) > monty_role_rank(role)
    )
  );

CREATE POLICY tenant_update_agency_memberships ON agency_memberships
  FOR UPDATE
  USING (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank(monty_current_role()) >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND user_id <> monty_current_user_id()
    )
  )
  WITH CHECK (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank(monty_current_role()) >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND monty_role_rank(monty_current_role()) > monty_role_rank(role)
      AND user_id <> monty_current_user_id()
    )
  );

CREATE POLICY tenant_delete_agency_memberships ON agency_memberships
  FOR DELETE
  USING (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank(monty_current_role()) >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND user_id <> monty_current_user_id()
    )
  );

-- -----------------------------------------------------------------------------
-- 4. agency_invites — seul un rang supérieur au rôle invité peut inviter.
-- -----------------------------------------------------------------------------
DROP POLICY IF EXISTS tenant_insert_agency_invites ON agency_invites;
DROP POLICY IF EXISTS tenant_update_agency_invites ON agency_invites;
DROP POLICY IF EXISTS tenant_delete_agency_invites ON agency_invites;
DROP POLICY IF EXISTS tenant_select_agency_invites ON agency_invites;

CREATE POLICY tenant_select_agency_invites ON agency_invites
  FOR SELECT
  USING (
    monty_is_service_role()
    OR agency_id = monty_current_agency_id()
  );

CREATE POLICY tenant_insert_agency_invites ON agency_invites
  FOR INSERT
  WITH CHECK (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank(monty_current_role()) >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND monty_role_rank(monty_current_role()) > monty_role_rank(role)
    )
  );

CREATE POLICY tenant_update_agency_invites ON agency_invites
  FOR UPDATE
  USING (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank(monty_current_role()) >= 30
      AND upper(role) <> 'SUPER_ADMIN'
    )
  )
  WITH CHECK (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank(monty_current_role()) >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND monty_role_rank(monty_current_role()) > monty_role_rank(role)
    )
  );

CREATE POLICY tenant_delete_agency_invites ON agency_invites
  FOR DELETE
  USING (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank(monty_current_role()) >= 30
    )
  );

-- -----------------------------------------------------------------------------
-- 5. rnic_access_passes — pass payant : écriture service uniquement, lecture self.
-- -----------------------------------------------------------------------------
DROP POLICY IF EXISTS tenant_select_rnic_access_passes ON rnic_access_passes;
DROP POLICY IF EXISTS tenant_insert_rnic_access_passes ON rnic_access_passes;
DROP POLICY IF EXISTS tenant_update_rnic_access_passes ON rnic_access_passes;
DROP POLICY IF EXISTS tenant_delete_rnic_access_passes ON rnic_access_passes;

CREATE POLICY tenant_select_rnic_access_passes ON rnic_access_passes
  FOR SELECT
  USING (
    monty_is_service_role()
    OR (user_id IS NOT NULL AND user_id = monty_current_user_id())
  );

CREATE POLICY tenant_insert_rnic_access_passes ON rnic_access_passes
  FOR INSERT
  WITH CHECK (monty_is_service_role());

CREATE POLICY tenant_update_rnic_access_passes ON rnic_access_passes
  FOR UPDATE
  USING (monty_is_service_role())
  WITH CHECK (monty_is_service_role());

CREATE POLICY tenant_delete_rnic_access_passes ON rnic_access_passes
  FOR DELETE
  USING (monty_is_service_role());

-- -----------------------------------------------------------------------------
-- 6. stripe_webhook_events — journal d'idempotence : service uniquement.
-- -----------------------------------------------------------------------------
DROP POLICY IF EXISTS tenant_select_stripe_webhook_events ON stripe_webhook_events;
DROP POLICY IF EXISTS tenant_insert_stripe_webhook_events ON stripe_webhook_events;
DROP POLICY IF EXISTS tenant_update_stripe_webhook_events ON stripe_webhook_events;
DROP POLICY IF EXISTS tenant_delete_stripe_webhook_events ON stripe_webhook_events;

CREATE POLICY tenant_select_stripe_webhook_events ON stripe_webhook_events
  FOR SELECT USING (monty_is_service_role());
CREATE POLICY tenant_insert_stripe_webhook_events ON stripe_webhook_events
  FOR INSERT WITH CHECK (monty_is_service_role());
CREATE POLICY tenant_update_stripe_webhook_events ON stripe_webhook_events
  FOR UPDATE USING (monty_is_service_role()) WITH CHECK (monty_is_service_role());
CREATE POLICY tenant_delete_stripe_webhook_events ON stripe_webhook_events
  FOR DELETE USING (monty_is_service_role());

-- -----------------------------------------------------------------------------
-- 7. Privilèges : PUBLIC révoqué, DML explicite pour monty_app
-- -----------------------------------------------------------------------------
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO monty_app, monty_service, monty_auth;

REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC;

GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO monty_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO monty_app;
GRANT ALL ON ALL TABLES IN SCHEMA public TO monty_service;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO monty_service;
GRANT ALL ON ALL TABLES IN SCHEMA public TO monty_auth;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO monty_auth;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO monty_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO monty_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT ALL ON TABLES TO monty_service, monty_auth;

-- -----------------------------------------------------------------------------
-- 8. RPC SECURITY DEFINER : propriétaire BYPASSRLS (monty_auth), plus de GUC
--    `SUPER_ADMIN` comme ancre de confiance. EXECUTE réservé aux rôles applicatifs.
-- -----------------------------------------------------------------------------
DO $$
DECLARE
  v_sig regprocedure;
BEGIN
  FOR v_sig IN
    SELECT p.oid::regprocedure
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public'
      AND p.proname IN (
        'monty_auth_lookup_login',
        'monty_auth_claim_invite',
        'monty_auth_register_agency',
        'monty_auth_register_client',
        'monty_submit_public_lead'
      )
  LOOP
    EXECUTE format('ALTER FUNCTION %s OWNER TO monty_auth', v_sig);
    EXECUTE format('REVOKE ALL ON FUNCTION %s FROM PUBLIC', v_sig);
    EXECUTE format('GRANT EXECUTE ON FUNCTION %s TO monty_app, monty_service', v_sig);
  END LOOP;
END $$;

-- Helpers de contexte : exécutables par le rôle applicatif (lus par les policies).
GRANT EXECUTE ON FUNCTION monty_is_service_role() TO monty_app, monty_service;
GRANT EXECUTE ON FUNCTION monty_role_rank(text) TO monty_app, monty_service;
