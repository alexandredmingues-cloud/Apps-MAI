-- P0: replace caller-controlled PostgreSQL GUC authorization with signed,
-- short-lived application-issued context tokens. Runtime roles cannot read or
-- change the HMAC secret. All authorization helpers fail closed on invalid tokens.

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE SCHEMA IF NOT EXISTS monty_private;
REVOKE ALL ON SCHEMA monty_private FROM PUBLIC;

CREATE TABLE IF NOT EXISTS monty_private.rls_context_secrets (
  singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
  secret text NOT NULL CHECK (length(secret) >= 32),
  updated_at timestamptz NOT NULL DEFAULT now()
);
REVOKE ALL ON monty_private.rls_context_secrets FROM PUBLIC;

CREATE OR REPLACE FUNCTION public.monty_set_rls_context_secret(p_secret text)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
DECLARE
  v_is_superuser boolean;
BEGIN
  SELECT r.rolsuper INTO v_is_superuser
  FROM pg_catalog.pg_roles AS r
  WHERE r.rolname = session_user;

  IF NOT COALESCE(v_is_superuser, false) THEN
    RAISE EXCEPTION 'Only a PostgreSQL superuser may provision the RLS context secret'
      USING ERRCODE = '42501';
  END IF;
  IF p_secret IS NULL OR length(p_secret) < 32 THEN
    RAISE EXCEPTION 'RLS context secret must contain at least 32 characters'
      USING ERRCODE = '22023';
  END IF;

  INSERT INTO monty_private.rls_context_secrets(singleton, secret, updated_at)
  VALUES (true, p_secret, now())
  ON CONFLICT (singleton) DO UPDATE
    SET secret = EXCLUDED.secret, updated_at = now();
END;
$$;
REVOKE ALL ON FUNCTION public.monty_set_rls_context_secret(text) FROM PUBLIC;
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'postgres') THEN
    GRANT EXECUTE ON FUNCTION public.monty_set_rls_context_secret(text) TO postgres;
  END IF;
END
$$;

-- Returns verified claims only. Invalid, expired, malformed or unsigned tokens
-- return NULL. Signature comparison accumulates XOR differences across all bytes.
CREATE OR REPLACE FUNCTION public.monty_verified_rls_payload()
RETURNS jsonb
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
DECLARE
  v_token text;
  v_parts text[];
  v_header jsonb;
  v_payload jsonb;
  v_secret text;
  v_expected bytea;
  v_actual bytea;
  v_diff integer;
  v_exp bigint;
  v_iat bigint;
  v_sig_segment text;
BEGIN
  v_token := current_setting('app.rls_context_token', true);
  IF v_token IS NULL OR length(v_token) > 8192 THEN
    RETURN NULL;
  END IF;

  v_parts := string_to_array(v_token, '.');
  IF array_length(v_parts, 1) <> 3 OR EXISTS (
    SELECT 1 FROM unnest(v_parts) AS part WHERE part = ''
  ) THEN
    RETURN NULL;
  END IF;

  SELECT s.secret INTO v_secret
  FROM monty_private.rls_context_secrets AS s
  WHERE s.singleton = true;
  IF v_secret IS NULL THEN
    RETURN NULL;
  END IF;

  v_expected := hmac(
    convert_to(v_parts[1] || '.' || v_parts[2], 'UTF8'),
    convert_to(v_secret, 'UTF8'),
    'sha256'
  );
  v_sig_segment := translate(v_parts[3], '-_', '+/');
  v_sig_segment := v_sig_segment || repeat('=', (4 - length(v_sig_segment) % 4) % 4);
  v_actual := decode(v_sig_segment, 'base64');
  IF length(v_expected) <> 32 OR length(v_actual) <> 32 THEN
    RETURN NULL;
  END IF;

  SELECT COALESCE(bit_or(get_byte(v_expected, g.i) # get_byte(v_actual, g.i)), 0)
    INTO v_diff
  FROM generate_series(0, 31) AS g(i);
  IF v_diff <> 0 THEN
    RETURN NULL;
  END IF;

  v_header := convert_from(
    decode(
      translate(v_parts[1], '-_', '+/') ||
        repeat('=', (4 - length(v_parts[1]) % 4) % 4),
      'base64'
    ),
    'UTF8'
  )::jsonb;
  IF v_header->>'alg' <> 'HS256' OR v_header->>'typ' <> 'JWT' THEN
    RETURN NULL;
  END IF;

  v_payload := convert_from(
    decode(
      translate(v_parts[2], '-_', '+/') ||
        repeat('=', (4 - length(v_parts[2]) % 4) % 4),
      'base64'
    ),
    'UTF8'
  )::jsonb;

  IF COALESCE(v_payload->>'sub', '') !~*
       '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
     OR COALESCE(v_payload->>'aid', '') !~*
       '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
     OR COALESCE(v_payload->>'role', '') NOT IN (
       'SUPER_ADMIN', 'DIRECTOR', 'ADMIN', 'AGENT', 'ASSISTANT',
       'BUYER', 'SELLER', 'SYSTEM'
     )
     OR jsonb_typeof(COALESCE(v_payload->'scopes', '[]'::jsonb)) <> 'array'
     OR (v_payload ? 'rnic_pass_hash' AND COALESCE(v_payload->>'rnic_pass_hash', '') !~ '^[0-9a-f]{64}
    RETURN NULL;
  END IF;

  v_exp := (v_payload->>'exp')::bigint;
  v_iat := (v_payload->>'iat')::bigint;
  IF v_iat <= 0
     OR v_exp <= v_iat
     OR v_exp <= extract(epoch FROM statement_timestamp())::bigint
     OR v_iat > extract(epoch FROM statement_timestamp())::bigint + 30
     OR v_exp - v_iat > 600 THEN
    RETURN NULL;
  END IF;

  RETURN v_payload;
EXCEPTION WHEN OTHERS THEN
  RETURN NULL;
END;
$$;
REVOKE ALL ON FUNCTION public.monty_verified_rls_payload() FROM PUBLIC;

CREATE OR REPLACE FUNCTION public.monty_current_agency_id()
RETURNS uuid
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT NULLIF(public.monty_verified_rls_payload()->>'aid', '')::uuid;
$$;

CREATE OR REPLACE FUNCTION public.monty_current_user_id()
RETURNS uuid
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT NULLIF(public.monty_verified_rls_payload()->>'sub', '')::uuid;
$$;

CREATE OR REPLACE FUNCTION public.monty_current_role()
RETURNS text
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT COALESCE(public.monty_verified_rls_payload()->>'role', 'ANONYMOUS');
$$;

CREATE OR REPLACE FUNCTION public.monty_is_super_admin()
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT public.monty_current_role() = 'SUPER_ADMIN';
$$;

CREATE OR REPLACE FUNCTION public.monty_has_scope(p_scope text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $
  SELECT COALESCE(
    public.monty_verified_rls_payload()->'scopes' ? p_scope,
    false
  );
$;

CREATE OR REPLACE FUNCTION public.monty_is_current_rnic_pass(p_token text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $
  SELECT p_token IS NOT NULL
     AND encode(digest(p_token, 'sha256'), 'hex') =
         public.monty_verified_rls_payload()->>'rnic_pass_hash';
$;

REVOKE ALL ON FUNCTION public.monty_current_agency_id() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_current_user_id() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_current_role() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_is_super_admin() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_has_scope(text) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_is_current_rnic_pass(text) FROM PUBLIC;

-- Grant only to explicitly provisioned API roles. Never restore PUBLIC execute.
DO $$
DECLARE v_role text;
BEGIN
  FOREACH v_role IN ARRAY ARRAY['monty_app', 'mon_agent_app'] LOOP
    IF EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = v_role) THEN
      EXECUTE format(
        'GRANT EXECUTE ON FUNCTION public.monty_current_agency_id(), public.monty_current_user_id(), public.monty_current_role(), public.monty_is_super_admin(), public.monty_has_scope(text), public.monty_is_current_rnic_pass(text) TO %I',
        v_role
      );
    END IF;
  END LOOP;
END
$$;

-- The membership lookup functions run as their tightly controlled owner.
-- row_security=off makes a missing BYPASSRLS capability fail closed instead
-- of silently returning a partial membership view. Remove the old forgeable flag.
CREATE OR REPLACE FUNCTION public.monty_auth_validate_session(
  p_user_id uuid,
  p_agency_id uuid,
  p_role varchar(30)
) RETURNS TABLE(
  is_active boolean,
  is_super_admin boolean,
  membership_role varchar(30),
  membership_status varchar(20)
) AS $$
BEGIN
  RETURN QUERY
  SELECT u.is_active, u.is_super_admin, m.role, m.status
  FROM public.users AS u
  LEFT JOIN public.agency_memberships AS m
    ON m.user_id = u.id AND m.agency_id = p_agency_id
  WHERE u.id = p_user_id;
END;
$$ LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
SET row_security = off;

CREATE OR REPLACE FUNCTION public.monty_auth_firebase_exchange(
  p_firebase_uid varchar(128),
  p_email citext,
  p_email_verified boolean,
  p_agency_id uuid
) RETURNS TABLE(
  user_id uuid,
  agency_id uuid,
  role varchar(30),
  agency_name varchar(120),
  display_name varchar(120),
  email text,
  is_active boolean
) AS $$
DECLARE
  v_user_id uuid;
BEGIN
  SELECT u.id INTO v_user_id
  FROM public.users AS u
  WHERE u.firebase_uid = p_firebase_uid;

  IF v_user_id IS NULL AND p_email_verified AND p_email IS NOT NULL THEN
    UPDATE public.users AS u
       SET firebase_uid = p_firebase_uid, updated_at = now()
     WHERE u.email = p_email AND u.firebase_uid IS NULL
     RETURNING u.id INTO v_user_id;
  END IF;

  IF v_user_id IS NULL THEN
    RETURN;
  END IF;

  RETURN QUERY
  SELECT u.id, m.agency_id, m.role, a.name, u.display_name, u.email::text, u.is_active
  FROM public.users AS u
  JOIN public.agency_memberships AS m ON m.user_id = u.id
  JOIN public.agencies AS a ON a.id = m.agency_id
  WHERE u.id = v_user_id
    AND m.status = 'ACTIVE'
    AND (
      m.agency_id = p_agency_id
      OR (p_agency_id IS NULL AND (
        SELECT count(*) FROM public.agency_memberships AS active_m
        WHERE active_m.user_id = u.id AND active_m.status = 'ACTIVE'
      ) = 1)
    );
END;
$$ LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
SET row_security = off;

DROP POLICY IF EXISTS tenant_isolation_memberships ON public.agency_memberships;
CREATE POLICY tenant_isolation_memberships ON public.agency_memberships
  USING (
    public.monty_is_super_admin()
    OR agency_id = public.monty_current_agency_id()
  )
  WITH CHECK (
    public.monty_is_super_admin()
    OR agency_id = public.monty_current_agency_id()
  );

-- Replace every legacy direct read of app.current_agency_id with signed claims.
DO $$
DECLARE v_table text; v_policy text;
BEGIN
  FOREACH v_table IN ARRAY ARRAY[
    'agent_execution_logs', 'scout_proposals', 'pre_etat_date_dossiers',
    'authorized_listing_feeds', 'authorized_feed_items',
    'monty_ai_memories', 'monty_ai_conversations', 'monty_ai_pending_actions',
    'monty_ai_audit_events', 'agency_module_flags', 'lead_keyword_rules',
    'monty_price_index_configs', 'monty_price_index_history'
  ] LOOP
    IF to_regclass(format('public.%I', v_table)) IS NOT NULL THEN
      FOR v_policy IN
        SELECT policyname FROM pg_catalog.pg_policies
        WHERE schemaname = 'public' AND tablename = v_table
          AND (qual ILIKE '%app.current_agency_id%' OR with_check ILIKE '%app.current_agency_id%')
      LOOP
        EXECUTE format('DROP POLICY %I ON public.%I', v_policy, v_table);
      END LOOP;
      EXECUTE format(
        'DROP POLICY IF EXISTS %I ON public.%I',
        v_table || '_signed_context_rls', v_table
      );
      EXECUTE format(
        'CREATE POLICY %I ON public.%I FOR ALL USING (agency_id = public.monty_current_agency_id()) WITH CHECK (agency_id = public.monty_current_agency_id())',
        v_table || '_signed_context_rls', v_table
      );
    END IF;
  END LOOP;
END
$$;

-- Replace forgeable payment/RNIC flags and bearer-token GUCs with signed claims.
DROP POLICY IF EXISTS payment_processor_only_seller_pack_orders ON public.seller_pack_orders;
CREATE POLICY payment_processor_only_seller_pack_orders ON public.seller_pack_orders
  FOR ALL
  USING (public.monty_has_scope('payment_processor') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('payment_processor') OR public.monty_is_super_admin());

DROP POLICY IF EXISTS rnic_pass_owner_or_payment_processor ON public.rnic_access_passes;
CREATE POLICY rnic_pass_owner_or_payment_processor ON public.rnic_access_passes
  FOR ALL
  USING (
    public.monty_has_scope('payment_processor')
    OR public.monty_is_super_admin()
    OR (user_id IS NOT NULL AND user_id = public.monty_current_user_id())
    OR public.monty_is_current_rnic_pass(pass_token)
  )
  WITH CHECK (
    public.monty_has_scope('payment_processor')
    OR public.monty_is_super_admin()
  );

DROP POLICY IF EXISTS stripe_webhook_payment_processor ON public.stripe_webhook_events;
CREATE POLICY stripe_webhook_payment_processor ON public.stripe_webhook_events
  FOR ALL
  USING (public.monty_has_scope('payment_processor') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('payment_processor') OR public.monty_is_super_admin());

DROP POLICY IF EXISTS whatsapp_consent_processor_only ON public.whatsapp_consent_events;
CREATE POLICY whatsapp_consent_processor_only ON public.whatsapp_consent_events
  FOR ALL
  USING (public.monty_has_scope('messaging_processor') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('messaging_processor') OR public.monty_is_super_admin());

DROP POLICY IF EXISTS dvf_cache_pro_read ON public.dvf_mutations_cache;
CREATE POLICY dvf_cache_pro_read ON public.dvf_mutations_cache
  FOR SELECT
  USING (
    public.monty_has_scope('dvf_read')
    OR public.monty_is_super_admin()
    OR public.monty_current_role() IN ('DIRECTOR', 'ADMIN', 'AGENT', 'ASSISTANT')
  );

DROP POLICY IF EXISTS dvf_cache_super_write ON public.dvf_mutations_cache;
CREATE POLICY dvf_cache_super_write ON public.dvf_mutations_cache
  FOR ALL
  USING (public.monty_has_scope('dvf_sync') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('dvf_sync') OR public.monty_is_super_admin());

DROP POLICY IF EXISTS agent_governance_pro_read ON public.agent_governance_state;
CREATE POLICY agent_governance_pro_read ON public.agent_governance_state
  FOR SELECT
  USING (
    public.monty_has_scope('governance_read')
    OR public.monty_is_super_admin()
    OR public.monty_current_role() IN ('DIRECTOR', 'ADMIN', 'AGENT')
  );

DROP POLICY IF EXISTS agent_governance_super_write ON public.agent_governance_state;
CREATE POLICY agent_governance_super_write ON public.agent_governance_state
  FOR ALL
  USING (public.monty_has_scope('governance_manage') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('governance_manage') OR public.monty_is_super_admin());

-- Ensure the API roles can invoke the two existing, deliberately narrow auth routines.
DO $$
DECLARE v_role text;
BEGIN
  FOREACH v_role IN ARRAY ARRAY['monty_app', 'mon_agent_app'] LOOP
    IF EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = v_role) THEN
      EXECUTE format(
        'GRANT EXECUTE ON FUNCTION public.monty_auth_validate_session(uuid, uuid, varchar), public.monty_auth_firebase_exchange(varchar, citext, boolean, uuid) TO %I',
        v_role
      );
    END IF;
  END LOOP;
END
$$;

-- The migration must not silently proceed if the core signed-context helpers are absent.
DO $$
BEGIN
  IF to_regprocedure('public.monty_verified_rls_payload()') IS NULL
     OR to_regprocedure('public.monty_has_scope(text)') IS NULL
     OR to_regprocedure('public.monty_is_current_rnic_pass(text)') IS NULL THEN
    RAISE EXCEPTION '0021 integrity: signed RLS context helpers are missing';
  END IF;
END
$$;
)
     OR COALESCE(v_payload->>'exp', '') !~ '^[0-9]{1,12}
    RETURN NULL;
  END IF;

  v_exp := (v_payload->>'exp')::bigint;
  v_iat := (v_payload->>'iat')::bigint;
  IF v_exp <= extract(epoch FROM statement_timestamp())::bigint
     OR v_iat > extract(epoch FROM statement_timestamp())::bigint + 30
     OR v_exp - v_iat > 600 THEN
    RETURN NULL;
  END IF;

  RETURN v_payload;
EXCEPTION WHEN OTHERS THEN
  RETURN NULL;
END;
$$;
REVOKE ALL ON FUNCTION public.monty_verified_rls_payload() FROM PUBLIC;

CREATE OR REPLACE FUNCTION public.monty_current_agency_id()
RETURNS uuid
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT NULLIF(public.monty_verified_rls_payload()->>'aid', '')::uuid;
$$;

CREATE OR REPLACE FUNCTION public.monty_current_user_id()
RETURNS uuid
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT NULLIF(public.monty_verified_rls_payload()->>'sub', '')::uuid;
$$;

CREATE OR REPLACE FUNCTION public.monty_current_role()
RETURNS text
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT COALESCE(public.monty_verified_rls_payload()->>'role', 'ANONYMOUS');
$$;

CREATE OR REPLACE FUNCTION public.monty_is_super_admin()
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT public.monty_current_role() = 'SUPER_ADMIN';
$$;

CREATE OR REPLACE FUNCTION public.monty_has_scope(p_scope text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $
  SELECT COALESCE(
    public.monty_verified_rls_payload()->'scopes' ? p_scope,
    false
  );
$;

CREATE OR REPLACE FUNCTION public.monty_is_current_rnic_pass(p_token text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $
  SELECT p_token IS NOT NULL
     AND encode(digest(p_token, 'sha256'), 'hex') =
         public.monty_verified_rls_payload()->>'rnic_pass_hash';
$;

REVOKE ALL ON FUNCTION public.monty_current_agency_id() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_current_user_id() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_current_role() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_is_super_admin() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_has_scope(text) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_is_current_rnic_pass(text) FROM PUBLIC;

-- Grant only to explicitly provisioned API roles. Never restore PUBLIC execute.
DO $$
DECLARE v_role text;
BEGIN
  FOREACH v_role IN ARRAY ARRAY['monty_app', 'mon_agent_app'] LOOP
    IF EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = v_role) THEN
      EXECUTE format(
        'GRANT EXECUTE ON FUNCTION public.monty_current_agency_id(), public.monty_current_user_id(), public.monty_current_role(), public.monty_is_super_admin(), public.monty_has_scope(text), public.monty_is_current_rnic_pass(text) TO %I',
        v_role
      );
    END IF;
  END LOOP;
END
$$;

-- The membership lookup functions run as their tightly controlled owner.
-- row_security=off makes a missing BYPASSRLS capability fail closed instead
-- of silently returning a partial membership view. Remove the old forgeable flag.
CREATE OR REPLACE FUNCTION public.monty_auth_validate_session(
  p_user_id uuid,
  p_agency_id uuid,
  p_role varchar(30)
) RETURNS TABLE(
  is_active boolean,
  is_super_admin boolean,
  membership_role varchar(30),
  membership_status varchar(20)
) AS $$
BEGIN
  RETURN QUERY
  SELECT u.is_active, u.is_super_admin, m.role, m.status
  FROM public.users AS u
  LEFT JOIN public.agency_memberships AS m
    ON m.user_id = u.id AND m.agency_id = p_agency_id
  WHERE u.id = p_user_id;
END;
$$ LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
SET row_security = off;

CREATE OR REPLACE FUNCTION public.monty_auth_firebase_exchange(
  p_firebase_uid varchar(128),
  p_email citext,
  p_email_verified boolean,
  p_agency_id uuid
) RETURNS TABLE(
  user_id uuid,
  agency_id uuid,
  role varchar(30),
  agency_name varchar(120),
  display_name varchar(120),
  email text,
  is_active boolean
) AS $$
DECLARE
  v_user_id uuid;
BEGIN
  SELECT u.id INTO v_user_id
  FROM public.users AS u
  WHERE u.firebase_uid = p_firebase_uid;

  IF v_user_id IS NULL AND p_email_verified AND p_email IS NOT NULL THEN
    UPDATE public.users AS u
       SET firebase_uid = p_firebase_uid, updated_at = now()
     WHERE u.email = p_email AND u.firebase_uid IS NULL
     RETURNING u.id INTO v_user_id;
  END IF;

  IF v_user_id IS NULL THEN
    RETURN;
  END IF;

  RETURN QUERY
  SELECT u.id, m.agency_id, m.role, a.name, u.display_name, u.email::text, u.is_active
  FROM public.users AS u
  JOIN public.agency_memberships AS m ON m.user_id = u.id
  JOIN public.agencies AS a ON a.id = m.agency_id
  WHERE u.id = v_user_id
    AND m.status = 'ACTIVE'
    AND (
      m.agency_id = p_agency_id
      OR (p_agency_id IS NULL AND (
        SELECT count(*) FROM public.agency_memberships AS active_m
        WHERE active_m.user_id = u.id AND active_m.status = 'ACTIVE'
      ) = 1)
    );
END;
$$ LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
SET row_security = off;

DROP POLICY IF EXISTS tenant_isolation_memberships ON public.agency_memberships;
CREATE POLICY tenant_isolation_memberships ON public.agency_memberships
  USING (
    public.monty_is_super_admin()
    OR agency_id = public.monty_current_agency_id()
  )
  WITH CHECK (
    public.monty_is_super_admin()
    OR agency_id = public.monty_current_agency_id()
  );

-- Replace every legacy direct read of app.current_agency_id with signed claims.
DO $$
DECLARE v_table text; v_policy text;
BEGIN
  FOREACH v_table IN ARRAY ARRAY[
    'agent_execution_logs', 'scout_proposals', 'pre_etat_date_dossiers',
    'authorized_listing_feeds', 'authorized_feed_items',
    'monty_ai_memories', 'monty_ai_conversations', 'monty_ai_pending_actions',
    'monty_ai_audit_events', 'agency_module_flags', 'lead_keyword_rules',
    'monty_price_index_configs', 'monty_price_index_history'
  ] LOOP
    IF to_regclass(format('public.%I', v_table)) IS NOT NULL THEN
      FOR v_policy IN
        SELECT policyname FROM pg_catalog.pg_policies
        WHERE schemaname = 'public' AND tablename = v_table
          AND (qual ILIKE '%app.current_agency_id%' OR with_check ILIKE '%app.current_agency_id%')
      LOOP
        EXECUTE format('DROP POLICY %I ON public.%I', v_policy, v_table);
      END LOOP;
      EXECUTE format(
        'CREATE POLICY %I ON public.%I FOR ALL USING (agency_id = public.monty_current_agency_id()) WITH CHECK (agency_id = public.monty_current_agency_id())',
        v_table || '_signed_context_rls', v_table
      );
    END IF;
  END LOOP;
END
$$;

-- Replace forgeable payment/RNIC flags and bearer-token GUCs with signed claims.
DROP POLICY IF EXISTS payment_processor_only_seller_pack_orders ON public.seller_pack_orders;
CREATE POLICY payment_processor_only_seller_pack_orders ON public.seller_pack_orders
  FOR ALL
  USING (public.monty_has_scope('payment_processor') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('payment_processor') OR public.monty_is_super_admin());

DROP POLICY IF EXISTS rnic_pass_owner_or_payment_processor ON public.rnic_access_passes;
CREATE POLICY rnic_pass_owner_or_payment_processor ON public.rnic_access_passes
  FOR ALL
  USING (
    public.monty_has_scope('payment_processor')
    OR public.monty_is_super_admin()
    OR (user_id IS NOT NULL AND user_id = public.monty_current_user_id())
    OR public.monty_is_current_rnic_pass(pass_token)
  )
  WITH CHECK (
    public.monty_has_scope('payment_processor')
    OR public.monty_is_super_admin()
  );

DROP POLICY IF EXISTS stripe_webhook_payment_processor ON public.stripe_webhook_events;
CREATE POLICY stripe_webhook_payment_processor ON public.stripe_webhook_events
  FOR ALL
  USING (public.monty_has_scope('payment_processor') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('payment_processor') OR public.monty_is_super_admin());

DROP POLICY IF EXISTS whatsapp_consent_processor_only ON public.whatsapp_consent_events;
CREATE POLICY whatsapp_consent_processor_only ON public.whatsapp_consent_events
  FOR ALL
  USING (public.monty_has_scope('messaging_processor') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('messaging_processor') OR public.monty_is_super_admin());

DROP POLICY IF EXISTS dvf_cache_pro_read ON public.dvf_mutations_cache;
CREATE POLICY dvf_cache_pro_read ON public.dvf_mutations_cache
  FOR SELECT
  USING (
    public.monty_has_scope('dvf_read')
    OR public.monty_is_super_admin()
    OR public.monty_current_role() IN ('DIRECTOR', 'ADMIN', 'AGENT', 'ASSISTANT')
  );

DROP POLICY IF EXISTS dvf_cache_super_write ON public.dvf_mutations_cache;
CREATE POLICY dvf_cache_super_write ON public.dvf_mutations_cache
  FOR ALL
  USING (public.monty_has_scope('dvf_sync') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('dvf_sync') OR public.monty_is_super_admin());

DROP POLICY IF EXISTS agent_governance_pro_read ON public.agent_governance_state;
CREATE POLICY agent_governance_pro_read ON public.agent_governance_state
  FOR SELECT
  USING (
    public.monty_has_scope('governance_read')
    OR public.monty_is_super_admin()
    OR public.monty_current_role() IN ('DIRECTOR', 'ADMIN', 'AGENT')
  );

DROP POLICY IF EXISTS agent_governance_super_write ON public.agent_governance_state;
CREATE POLICY agent_governance_super_write ON public.agent_governance_state
  FOR ALL
  USING (public.monty_has_scope('governance_manage') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('governance_manage') OR public.monty_is_super_admin());

-- Ensure the API roles can invoke the two existing, deliberately narrow auth routines.
DO $$
DECLARE v_role text;
BEGIN
  FOREACH v_role IN ARRAY ARRAY['monty_app', 'mon_agent_app'] LOOP
    IF EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = v_role) THEN
      EXECUTE format(
        'GRANT EXECUTE ON FUNCTION public.monty_auth_validate_session(uuid, uuid, varchar), public.monty_auth_firebase_exchange(varchar, citext, boolean, uuid) TO %I',
        v_role
      );
    END IF;
  END LOOP;
END
$$;

-- The migration must not silently proceed if the core signed-context helpers are absent.
DO $$
BEGIN
  IF to_regprocedure('public.monty_verified_rls_payload()') IS NULL
     OR to_regprocedure('public.monty_has_scope(text)') IS NULL
     OR to_regprocedure('public.monty_is_current_rnic_pass(text)') IS NULL THEN
    RAISE EXCEPTION '0021 integrity: signed RLS context helpers are missing';
  END IF;
END
$$;

     OR COALESCE(v_payload->>'iat', '') !~ '^[0-9]{1,12}
    RETURN NULL;
  END IF;

  v_exp := (v_payload->>'exp')::bigint;
  v_iat := (v_payload->>'iat')::bigint;
  IF v_exp <= extract(epoch FROM statement_timestamp())::bigint
     OR v_iat > extract(epoch FROM statement_timestamp())::bigint + 30
     OR v_exp - v_iat > 600 THEN
    RETURN NULL;
  END IF;

  RETURN v_payload;
EXCEPTION WHEN OTHERS THEN
  RETURN NULL;
END;
$$;
REVOKE ALL ON FUNCTION public.monty_verified_rls_payload() FROM PUBLIC;

CREATE OR REPLACE FUNCTION public.monty_current_agency_id()
RETURNS uuid
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT NULLIF(public.monty_verified_rls_payload()->>'aid', '')::uuid;
$$;

CREATE OR REPLACE FUNCTION public.monty_current_user_id()
RETURNS uuid
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT NULLIF(public.monty_verified_rls_payload()->>'sub', '')::uuid;
$$;

CREATE OR REPLACE FUNCTION public.monty_current_role()
RETURNS text
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT COALESCE(public.monty_verified_rls_payload()->>'role', 'ANONYMOUS');
$$;

CREATE OR REPLACE FUNCTION public.monty_is_super_admin()
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT public.monty_current_role() = 'SUPER_ADMIN';
$$;

CREATE OR REPLACE FUNCTION public.monty_has_scope(p_scope text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $
  SELECT COALESCE(
    public.monty_verified_rls_payload()->'scopes' ? p_scope,
    false
  );
$;

CREATE OR REPLACE FUNCTION public.monty_is_current_rnic_pass(p_token text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $
  SELECT p_token IS NOT NULL
     AND encode(digest(p_token, 'sha256'), 'hex') =
         public.monty_verified_rls_payload()->>'rnic_pass_hash';
$;

REVOKE ALL ON FUNCTION public.monty_current_agency_id() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_current_user_id() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_current_role() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_is_super_admin() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_has_scope(text) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_is_current_rnic_pass(text) FROM PUBLIC;

-- Grant only to explicitly provisioned API roles. Never restore PUBLIC execute.
DO $$
DECLARE v_role text;
BEGIN
  FOREACH v_role IN ARRAY ARRAY['monty_app', 'mon_agent_app'] LOOP
    IF EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = v_role) THEN
      EXECUTE format(
        'GRANT EXECUTE ON FUNCTION public.monty_current_agency_id(), public.monty_current_user_id(), public.monty_current_role(), public.monty_is_super_admin(), public.monty_has_scope(text), public.monty_is_current_rnic_pass(text) TO %I',
        v_role
      );
    END IF;
  END LOOP;
END
$$;

-- The membership lookup functions run as their tightly controlled owner.
-- row_security=off makes a missing BYPASSRLS capability fail closed instead
-- of silently returning a partial membership view. Remove the old forgeable flag.
CREATE OR REPLACE FUNCTION public.monty_auth_validate_session(
  p_user_id uuid,
  p_agency_id uuid,
  p_role varchar(30)
) RETURNS TABLE(
  is_active boolean,
  is_super_admin boolean,
  membership_role varchar(30),
  membership_status varchar(20)
) AS $$
BEGIN
  RETURN QUERY
  SELECT u.is_active, u.is_super_admin, m.role, m.status
  FROM public.users AS u
  LEFT JOIN public.agency_memberships AS m
    ON m.user_id = u.id AND m.agency_id = p_agency_id
  WHERE u.id = p_user_id;
END;
$$ LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
SET row_security = off;

CREATE OR REPLACE FUNCTION public.monty_auth_firebase_exchange(
  p_firebase_uid varchar(128),
  p_email citext,
  p_email_verified boolean,
  p_agency_id uuid
) RETURNS TABLE(
  user_id uuid,
  agency_id uuid,
  role varchar(30),
  agency_name varchar(120),
  display_name varchar(120),
  email text,
  is_active boolean
) AS $$
DECLARE
  v_user_id uuid;
BEGIN
  SELECT u.id INTO v_user_id
  FROM public.users AS u
  WHERE u.firebase_uid = p_firebase_uid;

  IF v_user_id IS NULL AND p_email_verified AND p_email IS NOT NULL THEN
    UPDATE public.users AS u
       SET firebase_uid = p_firebase_uid, updated_at = now()
     WHERE u.email = p_email AND u.firebase_uid IS NULL
     RETURNING u.id INTO v_user_id;
  END IF;

  IF v_user_id IS NULL THEN
    RETURN;
  END IF;

  RETURN QUERY
  SELECT u.id, m.agency_id, m.role, a.name, u.display_name, u.email::text, u.is_active
  FROM public.users AS u
  JOIN public.agency_memberships AS m ON m.user_id = u.id
  JOIN public.agencies AS a ON a.id = m.agency_id
  WHERE u.id = v_user_id
    AND m.status = 'ACTIVE'
    AND (
      m.agency_id = p_agency_id
      OR (p_agency_id IS NULL AND (
        SELECT count(*) FROM public.agency_memberships AS active_m
        WHERE active_m.user_id = u.id AND active_m.status = 'ACTIVE'
      ) = 1)
    );
END;
$$ LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
SET row_security = off;

DROP POLICY IF EXISTS tenant_isolation_memberships ON public.agency_memberships;
CREATE POLICY tenant_isolation_memberships ON public.agency_memberships
  USING (
    public.monty_is_super_admin()
    OR agency_id = public.monty_current_agency_id()
  )
  WITH CHECK (
    public.monty_is_super_admin()
    OR agency_id = public.monty_current_agency_id()
  );

-- Replace every legacy direct read of app.current_agency_id with signed claims.
DO $$
DECLARE v_table text; v_policy text;
BEGIN
  FOREACH v_table IN ARRAY ARRAY[
    'agent_execution_logs', 'scout_proposals', 'pre_etat_date_dossiers',
    'authorized_listing_feeds', 'authorized_feed_items',
    'monty_ai_memories', 'monty_ai_conversations', 'monty_ai_pending_actions',
    'monty_ai_audit_events', 'agency_module_flags', 'lead_keyword_rules',
    'monty_price_index_configs', 'monty_price_index_history'
  ] LOOP
    IF to_regclass(format('public.%I', v_table)) IS NOT NULL THEN
      FOR v_policy IN
        SELECT policyname FROM pg_catalog.pg_policies
        WHERE schemaname = 'public' AND tablename = v_table
          AND (qual ILIKE '%app.current_agency_id%' OR with_check ILIKE '%app.current_agency_id%')
      LOOP
        EXECUTE format('DROP POLICY %I ON public.%I', v_policy, v_table);
      END LOOP;
      EXECUTE format(
        'CREATE POLICY %I ON public.%I FOR ALL USING (agency_id = public.monty_current_agency_id()) WITH CHECK (agency_id = public.monty_current_agency_id())',
        v_table || '_signed_context_rls', v_table
      );
    END IF;
  END LOOP;
END
$$;

-- Replace forgeable payment/RNIC flags and bearer-token GUCs with signed claims.
DROP POLICY IF EXISTS payment_processor_only_seller_pack_orders ON public.seller_pack_orders;
CREATE POLICY payment_processor_only_seller_pack_orders ON public.seller_pack_orders
  FOR ALL
  USING (public.monty_has_scope('payment_processor') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('payment_processor') OR public.monty_is_super_admin());

DROP POLICY IF EXISTS rnic_pass_owner_or_payment_processor ON public.rnic_access_passes;
CREATE POLICY rnic_pass_owner_or_payment_processor ON public.rnic_access_passes
  FOR ALL
  USING (
    public.monty_has_scope('payment_processor')
    OR public.monty_is_super_admin()
    OR (user_id IS NOT NULL AND user_id = public.monty_current_user_id())
    OR public.monty_is_current_rnic_pass(pass_token)
  )
  WITH CHECK (
    public.monty_has_scope('payment_processor')
    OR public.monty_is_super_admin()
  );

DROP POLICY IF EXISTS stripe_webhook_payment_processor ON public.stripe_webhook_events;
CREATE POLICY stripe_webhook_payment_processor ON public.stripe_webhook_events
  FOR ALL
  USING (public.monty_has_scope('payment_processor') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('payment_processor') OR public.monty_is_super_admin());

DROP POLICY IF EXISTS whatsapp_consent_processor_only ON public.whatsapp_consent_events;
CREATE POLICY whatsapp_consent_processor_only ON public.whatsapp_consent_events
  FOR ALL
  USING (public.monty_has_scope('messaging_processor') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('messaging_processor') OR public.monty_is_super_admin());

DROP POLICY IF EXISTS dvf_cache_pro_read ON public.dvf_mutations_cache;
CREATE POLICY dvf_cache_pro_read ON public.dvf_mutations_cache
  FOR SELECT
  USING (
    public.monty_has_scope('dvf_read')
    OR public.monty_is_super_admin()
    OR public.monty_current_role() IN ('DIRECTOR', 'ADMIN', 'AGENT', 'ASSISTANT')
  );

DROP POLICY IF EXISTS dvf_cache_super_write ON public.dvf_mutations_cache;
CREATE POLICY dvf_cache_super_write ON public.dvf_mutations_cache
  FOR ALL
  USING (public.monty_has_scope('dvf_sync') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('dvf_sync') OR public.monty_is_super_admin());

DROP POLICY IF EXISTS agent_governance_pro_read ON public.agent_governance_state;
CREATE POLICY agent_governance_pro_read ON public.agent_governance_state
  FOR SELECT
  USING (
    public.monty_has_scope('governance_read')
    OR public.monty_is_super_admin()
    OR public.monty_current_role() IN ('DIRECTOR', 'ADMIN', 'AGENT')
  );

DROP POLICY IF EXISTS agent_governance_super_write ON public.agent_governance_state;
CREATE POLICY agent_governance_super_write ON public.agent_governance_state
  FOR ALL
  USING (public.monty_has_scope('governance_manage') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('governance_manage') OR public.monty_is_super_admin());

-- Ensure the API roles can invoke the two existing, deliberately narrow auth routines.
DO $$
DECLARE v_role text;
BEGIN
  FOREACH v_role IN ARRAY ARRAY['monty_app', 'mon_agent_app'] LOOP
    IF EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = v_role) THEN
      EXECUTE format(
        'GRANT EXECUTE ON FUNCTION public.monty_auth_validate_session(uuid, uuid, varchar), public.monty_auth_firebase_exchange(varchar, citext, boolean, uuid) TO %I',
        v_role
      );
    END IF;
  END LOOP;
END
$$;

-- The migration must not silently proceed if the core signed-context helpers are absent.
DO $$
BEGIN
  IF to_regprocedure('public.monty_verified_rls_payload()') IS NULL
     OR to_regprocedure('public.monty_has_scope(text)') IS NULL
     OR to_regprocedure('public.monty_is_current_rnic_pass(text)') IS NULL THEN
    RAISE EXCEPTION '0021 integrity: signed RLS context helpers are missing';
  END IF;
END
$$;
 THEN
    RETURN NULL;
  END IF;

  v_exp := (v_payload->>'exp')::bigint;
  v_iat := (v_payload->>'iat')::bigint;
  IF v_exp <= extract(epoch FROM statement_timestamp())::bigint
     OR v_iat > extract(epoch FROM statement_timestamp())::bigint + 30
     OR v_exp - v_iat > 600 THEN
    RETURN NULL;
  END IF;

  RETURN v_payload;
EXCEPTION WHEN OTHERS THEN
  RETURN NULL;
END;
$$;
REVOKE ALL ON FUNCTION public.monty_verified_rls_payload() FROM PUBLIC;

CREATE OR REPLACE FUNCTION public.monty_current_agency_id()
RETURNS uuid
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT NULLIF(public.monty_verified_rls_payload()->>'aid', '')::uuid;
$$;

CREATE OR REPLACE FUNCTION public.monty_current_user_id()
RETURNS uuid
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT NULLIF(public.monty_verified_rls_payload()->>'sub', '')::uuid;
$$;

CREATE OR REPLACE FUNCTION public.monty_current_role()
RETURNS text
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT COALESCE(public.monty_verified_rls_payload()->>'role', 'ANONYMOUS');
$$;

CREATE OR REPLACE FUNCTION public.monty_is_super_admin()
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT public.monty_current_role() = 'SUPER_ADMIN';
$$;

CREATE OR REPLACE FUNCTION public.monty_has_scope(p_scope text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $
  SELECT COALESCE(
    public.monty_verified_rls_payload()->'scopes' ? p_scope,
    false
  );
$;

CREATE OR REPLACE FUNCTION public.monty_is_current_rnic_pass(p_token text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $
  SELECT p_token IS NOT NULL
     AND encode(digest(p_token, 'sha256'), 'hex') =
         public.monty_verified_rls_payload()->>'rnic_pass_hash';
$;

REVOKE ALL ON FUNCTION public.monty_current_agency_id() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_current_user_id() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_current_role() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_is_super_admin() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_has_scope(text) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.monty_is_current_rnic_pass(text) FROM PUBLIC;

-- Grant only to explicitly provisioned API roles. Never restore PUBLIC execute.
DO $$
DECLARE v_role text;
BEGIN
  FOREACH v_role IN ARRAY ARRAY['monty_app', 'mon_agent_app'] LOOP
    IF EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = v_role) THEN
      EXECUTE format(
        'GRANT EXECUTE ON FUNCTION public.monty_current_agency_id(), public.monty_current_user_id(), public.monty_current_role(), public.monty_is_super_admin(), public.monty_has_scope(text), public.monty_is_current_rnic_pass(text) TO %I',
        v_role
      );
    END IF;
  END LOOP;
END
$$;

-- The membership lookup functions run as their tightly controlled owner.
-- row_security=off makes a missing BYPASSRLS capability fail closed instead
-- of silently returning a partial membership view. Remove the old forgeable flag.
CREATE OR REPLACE FUNCTION public.monty_auth_validate_session(
  p_user_id uuid,
  p_agency_id uuid,
  p_role varchar(30)
) RETURNS TABLE(
  is_active boolean,
  is_super_admin boolean,
  membership_role varchar(30),
  membership_status varchar(20)
) AS $$
BEGIN
  RETURN QUERY
  SELECT u.is_active, u.is_super_admin, m.role, m.status
  FROM public.users AS u
  LEFT JOIN public.agency_memberships AS m
    ON m.user_id = u.id AND m.agency_id = p_agency_id
  WHERE u.id = p_user_id;
END;
$$ LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
SET row_security = off;

CREATE OR REPLACE FUNCTION public.monty_auth_firebase_exchange(
  p_firebase_uid varchar(128),
  p_email citext,
  p_email_verified boolean,
  p_agency_id uuid
) RETURNS TABLE(
  user_id uuid,
  agency_id uuid,
  role varchar(30),
  agency_name varchar(120),
  display_name varchar(120),
  email text,
  is_active boolean
) AS $$
DECLARE
  v_user_id uuid;
BEGIN
  SELECT u.id INTO v_user_id
  FROM public.users AS u
  WHERE u.firebase_uid = p_firebase_uid;

  IF v_user_id IS NULL AND p_email_verified AND p_email IS NOT NULL THEN
    UPDATE public.users AS u
       SET firebase_uid = p_firebase_uid, updated_at = now()
     WHERE u.email = p_email AND u.firebase_uid IS NULL
     RETURNING u.id INTO v_user_id;
  END IF;

  IF v_user_id IS NULL THEN
    RETURN;
  END IF;

  RETURN QUERY
  SELECT u.id, m.agency_id, m.role, a.name, u.display_name, u.email::text, u.is_active
  FROM public.users AS u
  JOIN public.agency_memberships AS m ON m.user_id = u.id
  JOIN public.agencies AS a ON a.id = m.agency_id
  WHERE u.id = v_user_id
    AND m.status = 'ACTIVE'
    AND (
      m.agency_id = p_agency_id
      OR (p_agency_id IS NULL AND (
        SELECT count(*) FROM public.agency_memberships AS active_m
        WHERE active_m.user_id = u.id AND active_m.status = 'ACTIVE'
      ) = 1)
    );
END;
$$ LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
SET row_security = off;

DROP POLICY IF EXISTS tenant_isolation_memberships ON public.agency_memberships;
CREATE POLICY tenant_isolation_memberships ON public.agency_memberships
  USING (
    public.monty_is_super_admin()
    OR agency_id = public.monty_current_agency_id()
  )
  WITH CHECK (
    public.monty_is_super_admin()
    OR agency_id = public.monty_current_agency_id()
  );

-- Replace every legacy direct read of app.current_agency_id with signed claims.
DO $$
DECLARE v_table text; v_policy text;
BEGIN
  FOREACH v_table IN ARRAY ARRAY[
    'agent_execution_logs', 'scout_proposals', 'pre_etat_date_dossiers',
    'authorized_listing_feeds', 'authorized_feed_items',
    'monty_ai_memories', 'monty_ai_conversations', 'monty_ai_pending_actions',
    'monty_ai_audit_events', 'agency_module_flags', 'lead_keyword_rules',
    'monty_price_index_configs', 'monty_price_index_history'
  ] LOOP
    IF to_regclass(format('public.%I', v_table)) IS NOT NULL THEN
      FOR v_policy IN
        SELECT policyname FROM pg_catalog.pg_policies
        WHERE schemaname = 'public' AND tablename = v_table
          AND (qual ILIKE '%app.current_agency_id%' OR with_check ILIKE '%app.current_agency_id%')
      LOOP
        EXECUTE format('DROP POLICY %I ON public.%I', v_policy, v_table);
      END LOOP;
      EXECUTE format(
        'CREATE POLICY %I ON public.%I FOR ALL USING (agency_id = public.monty_current_agency_id()) WITH CHECK (agency_id = public.monty_current_agency_id())',
        v_table || '_signed_context_rls', v_table
      );
    END IF;
  END LOOP;
END
$$;

-- Replace forgeable payment/RNIC flags and bearer-token GUCs with signed claims.
DROP POLICY IF EXISTS payment_processor_only_seller_pack_orders ON public.seller_pack_orders;
CREATE POLICY payment_processor_only_seller_pack_orders ON public.seller_pack_orders
  FOR ALL
  USING (public.monty_has_scope('payment_processor') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('payment_processor') OR public.monty_is_super_admin());

DROP POLICY IF EXISTS rnic_pass_owner_or_payment_processor ON public.rnic_access_passes;
CREATE POLICY rnic_pass_owner_or_payment_processor ON public.rnic_access_passes
  FOR ALL
  USING (
    public.monty_has_scope('payment_processor')
    OR public.monty_is_super_admin()
    OR (user_id IS NOT NULL AND user_id = public.monty_current_user_id())
    OR public.monty_is_current_rnic_pass(pass_token)
  )
  WITH CHECK (
    public.monty_has_scope('payment_processor')
    OR public.monty_is_super_admin()
  );

DROP POLICY IF EXISTS stripe_webhook_payment_processor ON public.stripe_webhook_events;
CREATE POLICY stripe_webhook_payment_processor ON public.stripe_webhook_events
  FOR ALL
  USING (public.monty_has_scope('payment_processor') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('payment_processor') OR public.monty_is_super_admin());

DROP POLICY IF EXISTS whatsapp_consent_processor_only ON public.whatsapp_consent_events;
CREATE POLICY whatsapp_consent_processor_only ON public.whatsapp_consent_events
  FOR ALL
  USING (public.monty_has_scope('messaging_processor') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('messaging_processor') OR public.monty_is_super_admin());

DROP POLICY IF EXISTS dvf_cache_pro_read ON public.dvf_mutations_cache;
CREATE POLICY dvf_cache_pro_read ON public.dvf_mutations_cache
  FOR SELECT
  USING (
    public.monty_has_scope('dvf_read')
    OR public.monty_is_super_admin()
    OR public.monty_current_role() IN ('DIRECTOR', 'ADMIN', 'AGENT', 'ASSISTANT')
  );

DROP POLICY IF EXISTS dvf_cache_super_write ON public.dvf_mutations_cache;
CREATE POLICY dvf_cache_super_write ON public.dvf_mutations_cache
  FOR ALL
  USING (public.monty_has_scope('dvf_sync') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('dvf_sync') OR public.monty_is_super_admin());

DROP POLICY IF EXISTS agent_governance_pro_read ON public.agent_governance_state;
CREATE POLICY agent_governance_pro_read ON public.agent_governance_state
  FOR SELECT
  USING (
    public.monty_has_scope('governance_read')
    OR public.monty_is_super_admin()
    OR public.monty_current_role() IN ('DIRECTOR', 'ADMIN', 'AGENT')
  );

DROP POLICY IF EXISTS agent_governance_super_write ON public.agent_governance_state;
CREATE POLICY agent_governance_super_write ON public.agent_governance_state
  FOR ALL
  USING (public.monty_has_scope('governance_manage') OR public.monty_is_super_admin())
  WITH CHECK (public.monty_has_scope('governance_manage') OR public.monty_is_super_admin());

-- Ensure the API roles can invoke the two existing, deliberately narrow auth routines.
DO $$
DECLARE v_role text;
BEGIN
  FOREACH v_role IN ARRAY ARRAY['monty_app', 'mon_agent_app'] LOOP
    IF EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = v_role) THEN
      EXECUTE format(
        'GRANT EXECUTE ON FUNCTION public.monty_auth_validate_session(uuid, uuid, varchar), public.monty_auth_firebase_exchange(varchar, citext, boolean, uuid) TO %I',
        v_role
      );
    END IF;
  END LOOP;
END
$$;

-- The migration must not silently proceed if the core signed-context helpers are absent.
DO $$
BEGIN
  IF to_regprocedure('public.monty_verified_rls_payload()') IS NULL
     OR to_regprocedure('public.monty_has_scope(text)') IS NULL
     OR to_regprocedure('public.monty_is_current_rnic_pass(text)') IS NULL THEN
    RAISE EXCEPTION '0021 integrity: signed RLS context helpers are missing';
  END IF;
END
$$;
