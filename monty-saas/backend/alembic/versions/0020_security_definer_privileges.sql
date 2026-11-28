-- Harden SECURITY DEFINER auth helpers: no PUBLIC execute, fixed search_path,
-- and explicit grants for the runtime role when present.
-- Idempotent: safe to re-run on environments that already revoked PUBLIC.

DO $$
DECLARE
  r record;
BEGIN
  FOR r IN
    SELECT p.oid::regprocedure AS sig
    FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public'
      AND p.proname IN (
        'monty_auth_validate_session',
        'monty_auth_firebase_exchange',
        'monty_current_agency_id',
        'monty_current_user_id',
        'monty_current_role',
        'monty_is_super_admin'
      )
  LOOP
    EXECUTE format('REVOKE ALL ON FUNCTION %s FROM PUBLIC', r.sig);
    EXECUTE format('ALTER FUNCTION %s SET search_path = public, pg_temp', r.sig);
  END LOOP;
END
$$;

-- GUC helpers are invoked by RLS policies for every table-access role.
-- They only read session GUCs and must remain executable after REVOKE PUBLIC
-- on SECURITY DEFINER auth routines.
GRANT EXECUTE ON FUNCTION monty_current_agency_id() TO PUBLIC;
GRANT EXECUTE ON FUNCTION monty_current_user_id() TO PUBLIC;
GRANT EXECUTE ON FUNCTION monty_current_role() TO PUBLIC;
GRANT EXECUTE ON FUNCTION monty_is_super_admin() TO PUBLIC;

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'monty_app') THEN
    GRANT EXECUTE ON FUNCTION monty_auth_validate_session(uuid, uuid, varchar) TO monty_app;
    GRANT EXECUTE ON FUNCTION monty_auth_firebase_exchange(varchar, citext, boolean, uuid) TO monty_app;
    GRANT EXECUTE ON FUNCTION monty_current_agency_id() TO monty_app;
    GRANT EXECUTE ON FUNCTION monty_current_user_id() TO monty_app;
    GRANT EXECUTE ON FUNCTION monty_current_role() TO monty_app;
    GRANT EXECUTE ON FUNCTION monty_is_super_admin() TO monty_app;
  END IF;
END
$$;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public' AND p.proname = 'monty_auth_validate_session'
  ) THEN
    RAISE EXCEPTION '0020 integrity: monty_auth_validate_session missing (0015)';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public'
      AND c.relname = 'seller_pack_orders'
      AND c.relrowsecurity
      AND c.relforcerowsecurity
  ) THEN
    RAISE EXCEPTION '0020 integrity: seller_pack_orders must FORCE RLS (0017)';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public'
      AND c.relname = 'rnic_access_passes'
      AND c.relrowsecurity
      AND c.relforcerowsecurity
  ) THEN
    RAISE EXCEPTION '0020 integrity: rnic_access_passes must FORCE RLS (0017)';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM pg_indexes
    WHERE schemaname = 'public'
      AND indexname = 'uq_mobile_app_releases_package_version'
  ) THEN
    RAISE EXCEPTION '0020 integrity: unique index from 0018 missing';
  END IF;
END
$$;
