-- Pré-vol avant démarrage de l'API (base existante) :
--   psql "$ADMIN_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/preflight_db_roles.sql
--
-- Échoue (exit != 0) si les rôles créés par la migration 0021 n'ont pas été initialisés
-- par scripts/init_db_roles.sql : la migration crée les rôles sans mot de passe, un
-- déploiement qui migre une base existante doit donc exécuter init_db_roles.sql AVANT
-- de démarrer l'API (sinon monty_app ne peut pas se connecter).

\set ON_ERROR_STOP on

DO $$
DECLARE
  v_missing text[] := ARRAY[]::text[];
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_roles
    WHERE rolname = 'monty_app' AND rolcanlogin AND NOT rolsuper AND NOT rolbypassrls
  ) THEN
    v_missing := v_missing || 'monty_app (LOGIN, NOSUPERUSER, NOBYPASSRLS)';
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM pg_roles WHERE rolname = 'monty_service' AND rolcanlogin AND NOT rolsuper AND rolbypassrls AND rolpassword IS NOT NULL
  ) THEN
    v_missing := v_missing || 'monty_service (LOGIN, BYPASSRLS)';
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM pg_roles WHERE rolname = 'monty_auth' AND NOT rolcanlogin AND NOT rolsuper AND rolbypassrls
  ) THEN
    v_missing := v_missing || 'monty_auth (NOLOGIN, BYPASSRLS)';
  END IF;

  IF array_length(v_missing, 1) IS NOT NULL THEN
    RAISE EXCEPTION
      'Rôles non initialisés : %. Exécuter scripts/init_db_roles.sql avec un rôle administrateur, puis relancer l''API.',
      array_to_string(v_missing, ', ');
  END IF;

  IF EXISTS (
    SELECT 1
    FROM pg_auth_members m
    JOIN pg_roles r ON r.oid = m.member
    JOIN pg_roles g ON g.oid = m.roleid
    WHERE r.rolname = 'monty_app' AND g.rolname IN ('monty_service', 'monty_auth')
  ) THEN
    RAISE EXCEPTION 'monty_app ne doit jamais hériter de monty_service/monty_auth (REVOKE manquant).';
  END IF;

  IF EXISTS (
    SELECT 1 FROM pg_roles WHERE rolname = 'monty_app' AND rolpassword IS NULL
  ) THEN
    RAISE EXCEPTION
      'Le rôle monty_app n''a pas de mot de passe : exécuter scripts/init_db_roles.sql (MONTY_APP_PASSWORD).';
  END IF;

  -- Contexte RLS signé (migration 0023) : schéma privé + secret provisionné.
  IF to_regclass('monty_private.rls_context_secrets') IS NOT NULL THEN
    IF NOT EXISTS (SELECT 1 FROM monty_private.rls_context_secrets WHERE singleton) THEN
      RAISE EXCEPTION
        'Secret du contexte RLS absent : exécuter SELECT monty_set_rls_context_secret(''<32+ caractères>'') en superuser.';
    END IF;
    IF has_schema_privilege('monty_app', 'monty_private', 'USAGE')
       OR has_table_privilege('monty_app', 'monty_private.rls_context_secrets', 'SELECT') THEN
      RAISE EXCEPTION 'monty_app ne doit pas pouvoir lire monty_private (secret HMAC).';
    END IF;
  END IF;

  RAISE NOTICE 'Rôles runtime conformes : monty_app, monty_service, monty_auth.';
END $$;
