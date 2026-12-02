-- Contrôles de structure après `alembic upgrade head` (base vierge ou mise à jour).
\set ON_ERROR_STOP on

DO $$
DECLARE
  v_bad text;
  v_version text;
BEGIN
  SELECT version_num INTO v_version FROM alembic_version;
  IF v_version IS DISTINCT FROM '0037_certification_security' THEN
    RAISE EXCEPTION 'Révision Alembic attendue 0037_certification_security, trouvée %', v_version;
  END IF;
  IF (SELECT count(*) FROM alembic_version) <> 1 THEN
    RAISE EXCEPTION 'Alembic doit avoir une seule tête, trouvé % lignes', (SELECT count(*) FROM alembic_version);
  END IF;

  SELECT string_agg(c.relname, ', ' ORDER BY c.relname)
    INTO v_bad
  FROM pg_class c
  JOIN pg_namespace n ON n.oid = c.relnamespace
  WHERE n.nspname = 'public'
    AND c.relkind IN ('r', 'p')
    AND c.relname IN (
      'users', 'agency_memberships', 'agency_invites', 'client_documents',
      'agency_notifications', 'crm_contacts'
    )
    AND (NOT c.relrowsecurity OR NOT c.relforcerowsecurity);
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'RLS non forcée sur: %', v_bad;
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM pg_policies
    WHERE schemaname = 'public' AND tablename = 'users' AND policyname = 'users_select_tenant'
  ) THEN
    RAISE EXCEPTION 'Policy users_select_tenant absente';
  END IF;

  SELECT string_agg(p.oid::regprocedure::text, ', ' ORDER BY p.oid::regprocedure::text)
    INTO v_bad
  FROM pg_proc p
  JOIN pg_namespace n ON n.oid = p.pronamespace
  WHERE n.nspname = 'public'
    AND p.prosecdef
    AND (
      p.proconfig IS NULL
      OR NOT EXISTS (
        SELECT 1 FROM unnest(p.proconfig) AS cfg
        WHERE cfg LIKE 'search_path=%'
      )
    );
  IF v_bad IS NOT NULL THEN
    RAISE EXCEPTION 'SECURITY DEFINER sans search_path explicite: %', v_bad;
  END IF;

  IF EXISTS (
    SELECT 1 FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public'
      AND p.prosecdef
      AND p.proname LIKE 'monty_auth%'
      AND pg_get_userbyid(p.proowner) <> 'monty_auth'
  ) THEN
    RAISE EXCEPTION 'Une RPC monty_auth n''appartient pas à monty_auth';
  END IF;
END $$;
