-- MON-AGENT — rôle applicatif PostgreSQL pour le runtime FastAPI (sous-ensemble)
-- Pour la configuration complète (app + readonly + migrator) :
--   psql -f scripts/configure_postgres_roles.sql
--
-- Exécuter une fois par environnement avec un rôle privilégié (DBA / owner).
-- Ne définit PAS de mot de passe : secret hors dépôt uniquement.

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'monty_app') THEN
    CREATE ROLE monty_app WITH
      LOGIN
      NOSUPERUSER
      NOCREATEDB
      NOCREATEROLE
      NOINHERIT
      NOREPLICATION
      NOBYPASSRLS;
  ELSE
    ALTER ROLE monty_app WITH
      LOGIN
      NOSUPERUSER
      NOCREATEDB
      NOCREATEROLE
      NOBYPASSRLS;
  END IF;
END
$$;

DO $$
BEGIN
  EXECUTE format('GRANT CONNECT ON DATABASE %I TO monty_app', current_database());
END
$$;

GRANT USAGE ON SCHEMA public TO monty_app;

GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO monty_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO monty_app;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO monty_app;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO monty_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO monty_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT EXECUTE ON FUNCTIONS TO monty_app;

COMMENT ON ROLE monty_app IS
  'Runtime MON-AGENT: NOSUPERUSER NOBYPASSRLS. Tenant via set_config(app.current_*).';
