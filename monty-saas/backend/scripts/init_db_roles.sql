-- Initialisation des rôles PostgreSQL MON-AGENT (à exécuter avec un rôle administrateur).
--
--   psql "$ADMIN_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/init_db_roles.sql
--
-- Rôles :
--   monty_app     runtime applicatif  (NOSUPERUSER NOBYPASSRLS, DML seulement)
--   monty_service webhooks/fulfillment (BYPASSRLS, pool séparé, jamais membre de monty_app)
--   monty_auth    propriétaire des RPC SECURITY DEFINER (BYPASSRLS, NOLOGIN)
--
-- Les mots de passe viennent de MONTY_APP_PASSWORD / MONTY_SERVICE_PASSWORD
-- (aucun mot de passe par défaut : deux secrets de 32 caractères minimum sont obligatoires).
-- La migration alembic 0021 crée les rôles sans mot de passe ; ce script pose les
-- secrets et (re)applique les grants, y compris sur les tables créées après coup.

\set ON_ERROR_STOP on

\getenv app_password MONTY_APP_PASSWORD
\if :{?app_password}
\else
  \echo 'ERREUR: MONTY_APP_PASSWORD est obligatoire.'
  \quit 1
\endif
SELECT length(:'app_password') >= 32 AS app_password_ok \gset
\if :app_password_ok
\else
  \echo 'ERREUR: MONTY_APP_PASSWORD doit contenir au moins 32 caractères.'
  \quit 1
\endif

\getenv service_password MONTY_SERVICE_PASSWORD
\if :{?service_password}
\else
  \echo 'ERREUR: MONTY_SERVICE_PASSWORD est obligatoire.'
  \quit 1
\endif
SELECT length(:'service_password') >= 32 AS service_password_ok \gset
\if :service_password_ok
\else
  \echo 'ERREUR: MONTY_SERVICE_PASSWORD doit contenir au moins 32 caractères.'
  \quit 1
\endif

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'monty_app') THEN
    CREATE ROLE monty_app LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'monty_service') THEN
    CREATE ROLE monty_service LOGIN NOSUPERUSER BYPASSRLS NOCREATEDB NOCREATEROLE;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'monty_auth') THEN
    CREATE ROLE monty_auth NOLOGIN NOSUPERUSER BYPASSRLS NOCREATEDB NOCREATEROLE;
  END IF;
END $$;

ALTER ROLE monty_app NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE PASSWORD :'app_password';
ALTER ROLE monty_service NOSUPERUSER BYPASSRLS NOCREATEDB NOCREATEROLE PASSWORD :'service_password';
ALTER ROLE monty_auth NOLOGIN NOSUPERUSER BYPASSRLS NOCREATEDB NOCREATEROLE;

-- Isolation des rôles : l'applicatif n'hérite jamais du contournement RLS.
REVOKE monty_service FROM monty_app;
REVOKE monty_auth FROM monty_app;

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

-- Ce script est documenté comme rejouable après `alembic upgrade head` (« y compris sur
-- les tables créées après coup »). Les GRANT ci-dessus rouvriraient alors ce que les
-- migrations 0033 (`users` en lecture seule) et 0036 (pas de DELETE sur les tables
-- globales) ont fermé : on réapplique ces deux restrictions. Les tables peuvent ne pas
-- exister encore (script lancé à l'init d'un cluster vide), d'où le test to_regclass.
DO $$
DECLARE
  v_global_table text;
BEGIN
  IF to_regclass('public.users') IS NOT NULL THEN
    REVOKE INSERT, UPDATE, DELETE ON TABLE public.users FROM monty_app;
  END IF;

  FOREACH v_global_table IN ARRAY ARRAY[
    'agent_governance_state',
    'country_jurisdiction_packs',
    'dvf_mutations_cache',
    'mobile_app_releases',
    'monty_ai_engine_configs',
    'whatsapp_consent_events'
  ] LOOP
    IF to_regclass('public.' || v_global_table) IS NOT NULL THEN
      EXECUTE format('REVOKE DELETE ON TABLE public.%I FROM monty_app', v_global_table);
    END IF;
  END LOOP;
END $$;

-- Les RPC d'authentification et le schéma privé du contexte RLS (monty_private,
-- migration 0023) appartiennent à monty_auth (BYPASSRLS) : le rôle de migration doit
-- pouvoir changer leur propriétaire (superuser, ou GRANT monty_auth TO
-- <role_de_migration> exécuté par un administrateur).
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
