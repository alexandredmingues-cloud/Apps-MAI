-- Assertions de moindre privilège exécutées après `alembic upgrade head`.
-- Échoue avec ON_ERROR_STOP si un grant global a réintroduit un droit interdit.
\set ON_ERROR_STOP on

DO $$
DECLARE
  v_bad text;
  v_table text;
  v_allowed text[] := ARRAY[
    'monty_auth_claim_invite',
    'monty_auth_email_exists',
    'monty_auth_firebase_exchange',
    'monty_auth_firebase_resolve_client',
    'monty_auth_lookup_login',
    'monty_auth_mark_login',
    'monty_auth_register_agency',
    'monty_auth_register_client',
    'monty_auth_validate_session',
    'monty_can_read_user',
    'monty_client_document_notify',
    'monty_current_agency_id',
    'monty_current_role',
    'monty_current_role_rank',
    'monty_current_user_id',
    'monty_has_scope',
    'monty_is_current_rnic_pass',
    'monty_is_service_role',
    'monty_is_super_admin',
    'monty_role_rank',
    'monty_role_rank_for_policy',
    'monty_submit_public_lead'
  ];
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_roles
    WHERE rolname = 'monty_app'
      AND rolcanlogin AND NOT rolsuper AND NOT rolbypassrls
      AND NOT rolcreatedb AND NOT rolcreaterole
  ) THEN
    RAISE EXCEPTION 'monty_app doit être LOGIN, NOSUPERUSER, NOBYPASSRLS, NOCREATEDB, NOCREATEROLE';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM pg_roles
    WHERE rolname = 'monty_service'
      AND rolcanlogin AND NOT rolsuper AND rolbypassrls
  ) THEN
    RAISE EXCEPTION 'monty_service doit être LOGIN, NOSUPERUSER, BYPASSRLS';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM pg_roles
    WHERE rolname = 'monty_auth'
      AND NOT rolcanlogin AND NOT rolsuper AND rolbypassrls
  ) THEN
    RAISE EXCEPTION 'monty_auth doit être NOLOGIN, NOSUPERUSER, BYPASSRLS';
  END IF;

  IF EXISTS (
    SELECT 1
    FROM pg_auth_members m
    JOIN pg_roles member ON member.oid = m.member
    JOIN pg_roles granted ON granted.oid = m.roleid
    WHERE member.rolname = 'monty_app'
      AND granted.rolname IN ('monty_service', 'monty_auth')
  ) THEN
    RAISE EXCEPTION 'monty_app ne doit hériter ni de monty_service ni de monty_auth';
  END IF;

  IF has_schema_privilege('monty_app', 'public', 'CREATE') THEN
    RAISE EXCEPTION 'monty_app ne doit pas pouvoir créer des objets dans public';
  END IF;
  IF NOT has_schema_privilege('monty_app', 'public', 'USAGE') THEN
    RAISE EXCEPTION 'monty_app doit pouvoir utiliser le schéma public';
  END IF;

  SELECT string_agg(c.oid::regclass::text, ', ' ORDER BY c.oid::regclass::text)
    INTO v_bad
  FROM pg_class c
  JOIN pg_namespace n ON n.oid = c.relnamespace
  WHERE n.nspname = 'public'
    AND c.relkind IN ('r', 'p')
    AND (
      has_table_privilege('monty_app', c.oid, 'TRUNCATE')
      OR has_table_privilege('monty_app', c.oid, 'REFERENCES')
      OR has_table_privilege('monty_app', c.oid, 'TRIGGER')
    );
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'Privilèges excessifs (TRUNCATE/REFERENCES/TRIGGER) sur: %', v_bad;
  END IF;

  FOREACH v_table IN ARRAY ARRAY[
    'agent_governance_state',
    'country_jurisdiction_packs',
    'dvf_mutations_cache',
    'mobile_app_releases',
    'monty_ai_engine_configs',
    'whatsapp_consent_events'
  ] LOOP
    IF has_table_privilege('monty_app', format('public.%I', v_table), 'DELETE') THEN
      RAISE EXCEPTION 'monty_app conserve DELETE sur la table globale %', v_table;
    END IF;
  END LOOP;

  IF has_table_privilege('monty_app', 'public.users', 'INSERT')
     OR has_table_privilege('monty_app', 'public.users', 'UPDATE')
     OR has_table_privilege('monty_app', 'public.users', 'DELETE') THEN
    RAISE EXCEPTION 'monty_app ne doit pas écrire directement dans users';
  END IF;
  IF NOT has_table_privilege('monty_app', 'public.users', 'SELECT') THEN
    RAISE EXCEPTION 'monty_app doit pouvoir lire users sous RLS';
  END IF;

  SELECT string_agg(p.oid::regprocedure::text, ', ' ORDER BY p.oid::regprocedure::text)
    INTO v_bad
  FROM pg_proc p
  JOIN pg_namespace n ON n.oid = p.pronamespace
  WHERE n.nspname = 'public'
    AND left(p.proname, 6) = 'monty_'
    AND has_function_privilege('monty_app', p.oid, 'EXECUTE')
    AND NOT (p.proname = ANY (v_allowed));
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'Fonctions non allowlistées exécutables par monty_app: %', v_bad;
  END IF;

  IF has_function_privilege('monty_app', 'public.monty_set_rls_context_secret(text)', 'EXECUTE')
     OR has_function_privilege('monty_app', 'public.monty_verified_rls_payload()', 'EXECUTE')
     OR has_function_privilege(
          'monty_app',
          'public.monty_service_link_firebase_identity(varchar, citext, uuid)',
          'EXECUTE'
        ) THEN
    RAISE EXCEPTION 'monty_app ne doit pas exécuter les fonctions privées de contexte ou de service';
  END IF;

  IF NOT has_function_privilege(
       'monty_app',
       'public.monty_auth_validate_session(uuid, uuid, varchar)',
       'EXECUTE'
     ) THEN
    RAISE EXCEPTION 'monty_app doit exécuter la RPC de revalidation de session';
  END IF;
END $$;
