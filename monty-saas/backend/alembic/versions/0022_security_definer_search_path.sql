-- 0022: close remaining SECURITY DEFINER search_path and PUBLIC EXECUTE gaps.
-- These routines are invoked by FastAPI repositories, not directly by browser clients.
-- Keep execution limited to the server-side runtime roles.

SET LOCAL search_path = pg_catalog, public;

REVOKE CREATE ON SCHEMA public FROM PUBLIC;

DO $$
DECLARE
  v_role text;
BEGIN
  FOREACH v_role IN ARRAY ARRAY[
    'anon', 'authenticated', 'service_role', 'monty_app', 'mon_agent_app'
  ] LOOP
    IF EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = v_role) THEN
      EXECUTE format('REVOKE CREATE ON SCHEMA public FROM %I', v_role);
    END IF;
  END LOOP;
END
$$;

DO $$
DECLARE
  v_expected text[] := ARRAY[
    'monty_auth_register_agency',
    'monty_auth_lookup_login',
    'monty_auth_claim_invite',
    'monty_submit_public_lead',
    'monty_auth_register_client'
  ];
  v_function record;
  v_role text;
  v_found integer;
BEGIN
  SELECT count(DISTINCT p.proname)
    INTO v_found
  FROM pg_catalog.pg_proc AS p
  JOIN pg_catalog.pg_namespace AS n ON n.oid = p.pronamespace
  WHERE n.nspname = 'public'
    AND p.prosecdef
    AND p.proname = ANY(v_expected);

  IF v_found <> cardinality(v_expected) THEN
    RAISE EXCEPTION
      '0022 integrity: expected 5 SECURITY DEFINER routines, found %',
      v_found;
  END IF;

  FOR v_function IN
    SELECT p.oid::regprocedure AS signature
    FROM pg_catalog.pg_proc AS p
    JOIN pg_catalog.pg_namespace AS n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public'
      AND p.prosecdef
      AND p.proname = ANY(v_expected)
  LOOP
    EXECUTE format(
      'ALTER FUNCTION %s SET search_path = pg_catalog, public, pg_temp',
      v_function.signature
    );
    EXECUTE format(
      'REVOKE ALL ON FUNCTION %s FROM PUBLIC',
      v_function.signature
    );

    FOREACH v_role IN ARRAY ARRAY['anon', 'authenticated', 'service_role'] LOOP
      IF EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = v_role) THEN
        EXECUTE format(
          'REVOKE ALL ON FUNCTION %s FROM %I',
          v_function.signature,
          v_role
        );
      END IF;
    END LOOP;

    FOREACH v_role IN ARRAY ARRAY['monty_app', 'mon_agent_app'] LOOP
      IF EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = v_role) THEN
        EXECUTE format(
          'GRANT EXECUTE ON FUNCTION %s TO %I',
          v_function.signature,
          v_role
        );
      END IF;
    END LOOP;
  END LOOP;
END
$$;

-- Fail the migration rather than silently leaving a definer routine exposed.
DO $$
DECLARE
  v_expected text[] := ARRAY[
    'monty_auth_register_agency',
    'monty_auth_lookup_login',
    'monty_auth_claim_invite',
    'monty_submit_public_lead',
    'monty_auth_register_client'
  ];
BEGIN
  IF EXISTS (
    SELECT 1
    FROM pg_catalog.pg_proc AS p
    JOIN pg_catalog.pg_namespace AS n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public'
      AND p.prosecdef
      AND p.proname = ANY(v_expected)
      AND (
        NOT COALESCE(
          p.proconfig @> ARRAY['search_path=pg_catalog, public, pg_temp'],
          false
        )
        OR EXISTS (
          SELECT 1
          FROM aclexplode(COALESCE(p.proacl, acldefault('f', p.proowner))) AS acl
          WHERE acl.grantee = 0 AND acl.privilege_type = 'EXECUTE'
        )
      )
  ) THEN
    RAISE EXCEPTION '0022 integrity: SECURITY DEFINER path or PUBLIC EXECUTE remains unsafe';
  END IF;

  IF EXISTS (
    SELECT 1
    FROM pg_catalog.pg_namespace AS n
    CROSS JOIN LATERAL aclexplode(
      COALESCE(n.nspacl, acldefault('n', n.nspowner))
    ) AS acl
    WHERE n.nspname = 'public'
      AND acl.grantee = 0
      AND acl.privilege_type = 'CREATE'
  ) THEN
    RAISE EXCEPTION '0022 integrity: PUBLIC still has CREATE on schema public';
  END IF;

  IF EXISTS (
    SELECT 1
    FROM pg_catalog.pg_roles AS r
    WHERE r.rolname = ANY(ARRAY['anon', 'authenticated', 'service_role', 'monty_app', 'mon_agent_app'])
      AND has_schema_privilege(r.oid, 'public', 'CREATE')
  ) THEN
    RAISE EXCEPTION '0022 integrity: an API/Supabase role still has CREATE on schema public';
  END IF;

  IF EXISTS (
    SELECT 1
    FROM pg_catalog.pg_roles AS r
    JOIN pg_catalog.pg_proc AS p ON p.proname = ANY(v_expected)
    JOIN pg_catalog.pg_namespace AS n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public'
      AND r.rolname = ANY(ARRAY['anon', 'authenticated', 'service_role'])
      AND has_function_privilege(r.oid, p.oid, 'EXECUTE')
  ) THEN
    RAISE EXCEPTION '0022 integrity: an unauthenticated Supabase role can execute a server-only routine';
  END IF;

  IF EXISTS (
    SELECT 1
    FROM pg_catalog.pg_roles AS r
    JOIN pg_catalog.pg_proc AS p ON p.proname = ANY(v_expected)
    JOIN pg_catalog.pg_namespace AS n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public'
      AND r.rolname = ANY(ARRAY['monty_app', 'mon_agent_app'])
      AND NOT has_function_privilege(r.oid, p.oid, 'EXECUTE')
  ) THEN
    RAISE EXCEPTION '0022 integrity: a configured runtime role lacks required function execution';
  END IF;
END
$$;
