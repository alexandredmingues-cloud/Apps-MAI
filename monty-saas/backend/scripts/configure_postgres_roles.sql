-- =============================================================================
-- MON-AGENT — Configuration des rôles PostgreSQL (idempotent)
-- =============================================================================
-- Exécuter avec un rôle privilégié (superuser ou owner de la base).
-- Ne définit AUCUN mot de passe : secrets hors dépôt uniquement.
--
-- Rôles créés :
--   monty_app       LOGIN  — runtime FastAPI (NOBYPASSRLS)
--   monty_readonly  LOGIN  — lectures / reporting (NOBYPASSRLS)
--   monty_migrator  LOGIN  — migrations Alembic (NOBYPASSRLS, CREATE sur public)
--
-- Les rôles métier (DIRECTOR, AGENT, …) restent dans app/core/rbac.py + GUCs.
-- =============================================================================

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'monty_app') THEN
    CREATE ROLE monty_app WITH
      LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
      NOINHERIT NOREPLICATION NOBYPASSRLS;
  ELSE
    ALTER ROLE monty_app WITH
      LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
      NOBYPASSRLS;
  END IF;

  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'monty_readonly') THEN
    CREATE ROLE monty_readonly WITH
      LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
      NOINHERIT NOREPLICATION NOBYPASSRLS;
  ELSE
    ALTER ROLE monty_readonly WITH
      LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
      NOBYPASSRLS;
  END IF;

  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'monty_migrator') THEN
    CREATE ROLE monty_migrator WITH
      LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
      NOINHERIT NOREPLICATION NOBYPASSRLS;
  ELSE
    ALTER ROLE monty_migrator WITH
      LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
      NOBYPASSRLS;
  END IF;
END
$$;

COMMENT ON ROLE monty_app IS
  'Runtime MON-AGENT FastAPI: NOSUPERUSER NOBYPASSRLS. Tenant via set_config(app.current_*).';
COMMENT ON ROLE monty_readonly IS
  'Lecture seule MON-AGENT: SELECT + EXECUTE helpers RLS. Pas d''écriture.';
COMMENT ON ROLE monty_migrator IS
  'Migrations Alembic: CREATE sur public, sans BYPASSRLS ni SUPERUSER.';

DO $$
BEGIN
  EXECUTE format('GRANT CONNECT ON DATABASE %I TO monty_app, monty_readonly, monty_migrator', current_database());
END
$$;

GRANT USAGE ON SCHEMA public TO monty_app, monty_readonly, monty_migrator;
GRANT CREATE ON SCHEMA public TO monty_migrator;

GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO monty_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO monty_app;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO monty_app;

GRANT SELECT ON ALL TABLES IN SCHEMA public TO monty_readonly;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO monty_readonly;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO monty_readonly;

GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO monty_migrator;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO monty_migrator;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO monty_migrator;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO monty_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO monty_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT EXECUTE ON FUNCTIONS TO monty_app;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT ON TABLES TO monty_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO monty_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT EXECUTE ON FUNCTIONS TO monty_readonly;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO monty_migrator;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO monty_migrator;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT EXECUTE ON FUNCTIONS TO monty_migrator;

DO $$
BEGIN
  IF EXISTS (
    SELECT 1 FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public' AND p.proname = 'monty_auth_validate_session'
  ) THEN
    GRANT EXECUTE ON FUNCTION monty_auth_validate_session(uuid, uuid, varchar) TO monty_app, monty_migrator;
  END IF;
  IF EXISTS (
    SELECT 1 FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public' AND p.proname = 'monty_auth_firebase_exchange'
  ) THEN
    GRANT EXECUTE ON FUNCTION monty_auth_firebase_exchange(varchar, citext, boolean, uuid) TO monty_app, monty_migrator;
  END IF;
  IF EXISTS (
    SELECT 1 FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public' AND p.proname = 'monty_current_agency_id'
  ) THEN
    GRANT EXECUTE ON FUNCTION monty_current_agency_id() TO monty_app, monty_readonly, monty_migrator;
    GRANT EXECUTE ON FUNCTION monty_current_user_id() TO monty_app, monty_readonly, monty_migrator;
    GRANT EXECUTE ON FUNCTION monty_current_role() TO monty_app, monty_readonly, monty_migrator;
    GRANT EXECUTE ON FUNCTION monty_is_super_admin() TO monty_app, monty_readonly, monty_migrator;
  END IF;
END
$$;
