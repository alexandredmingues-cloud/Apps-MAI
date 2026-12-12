-- Migration 0023 : port du contexte RLS signé (audit SECURITY §16, P0-1/P0-2/P0-3)
--
-- Les helpers d'autorisation ne lisent plus aucun GUC brut (`app.current_user_id`,
-- `app.current_agency_id`, `app.current_role`). L'identité provient d'un jeton HMAC
-- émis par l'API (`app.rls_context_token`) et vérifié par `monty_verified_rls_payload()`
-- (SECURITY DEFINER, secret stocké dans `monty_private` et illisible par `monty_app`).
-- Un `SET app.current_user_id = <DIRECTOR>` (injection SQL) n'a donc plus aucun effet.
--
-- Porté depuis `fix/signed-rls-context-regressions-2026-11-29`
-- (`0021_signed_rls_context.sql`, `app/db/session.py`), sans collision de révision.
-- Idempotent.

-- -----------------------------------------------------------------------------
-- 1. Secret HMAC + vérification du jeton
-- -----------------------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE SCHEMA IF NOT EXISTS monty_private;
REVOKE ALL ON SCHEMA monty_private FROM PUBLIC;

CREATE TABLE IF NOT EXISTS monty_private.rls_context_secrets (
  singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
  secret text NOT NULL CHECK (length(secret) >= 32),
  updated_at timestamptz NOT NULL DEFAULT now()
);
REVOKE ALL ON monty_private.rls_context_secrets FROM PUBLIC;

-- Le propriétaire est le rôle des RPC SECURITY DEFINER : lui seul peut lire le secret.
-- Sur Supabase, le rôle postgres n'est pas SUPERUSER mais dispose de CREATEROLE et
-- BYPASSRLS. Ces deux capacités sont précisément nécessaires pour créer les rôles
-- 0021 ; le rôle de migration peut donc recevoir l'appartenance à monty_auth qu'il
-- vient de créer. Un migrateur moins privilégié reste refusé.
DO $$
DECLARE
  v_session_role text := session_user;
  v_is_superuser boolean;
  v_can_create_roles boolean;
  v_can_bypass_rls boolean;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'monty_auth') THEN
    RAISE EXCEPTION
      '0023: rôle monty_auth absent — exécuter scripts/init_db_roles.sql avant les migrations.';
  END IF;

  SELECT r.rolsuper, r.rolcreaterole, r.rolbypassrls
    INTO v_is_superuser, v_can_create_roles, v_can_bypass_rls
  FROM pg_catalog.pg_roles AS r
  WHERE r.rolname = v_session_role;

  IF NOT COALESCE(v_is_superuser, false) THEN
    IF NOT (COALESCE(v_can_create_roles, false) AND COALESCE(v_can_bypass_rls, false)) THEN
      RAISE EXCEPTION
        '0023: le rôle de migration doit être superuser ou disposer de CREATEROLE et BYPASSRLS.';
    END IF;

    -- PostgreSQL 16+ distingue ADMIN, INHERIT et SET. Le créateur d'un rôle
    -- CREATEROLE reçoit ADMIN OPTION mais SET FALSE par défaut : MEMBER ne suffit
    -- donc pas pour ALTER ... OWNER. On exige explicitement le droit SET.
    IF NOT pg_has_role(v_session_role, 'monty_auth', 'SET') THEN
      BEGIN
        EXECUTE format(
          'GRANT monty_auth TO %I WITH SET TRUE, INHERIT FALSE',
          v_session_role
        );
      EXCEPTION WHEN insufficient_privilege THEN
        RAISE EXCEPTION
          '0023: impossible d''activer SET ROLE monty_auth pour le rôle de migration. '
          'Accorder explicitement ADMIN OPTION et SET OPTION sur monty_auth.';
      END;
    END IF;

    IF NOT pg_has_role(v_session_role, 'monty_auth', 'SET') THEN
      RAISE EXCEPTION
        '0023: le rôle de migration doit pouvoir SET ROLE monty_auth pour transférer monty_private.';
    END IF;
  END IF;
END $$;

ALTER SCHEMA monty_private OWNER TO monty_auth;
ALTER TABLE monty_private.rls_context_secrets OWNER TO monty_auth;

-- Provisionnement hors ligne réservé au superuser ou au rôle d'administration
-- Supabase (CREATEROLE + BYPASSRLS) membre de monty_auth. La fonction n'est
-- exécutable que sous monty_auth ; monty_app et monty_service n'y ont aucun accès.
CREATE OR REPLACE FUNCTION public.monty_set_rls_context_secret(p_secret text)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
DECLARE
  v_is_superuser boolean;
  v_can_create_roles boolean;
  v_can_bypass_rls boolean;
BEGIN
  SELECT r.rolsuper, r.rolcreaterole, r.rolbypassrls
    INTO v_is_superuser, v_can_create_roles, v_can_bypass_rls
  FROM pg_catalog.pg_roles AS r
  WHERE r.rolname = session_user;

  IF NOT COALESCE(v_is_superuser, false)
     AND NOT (
       COALESCE(v_can_create_roles, false)
       AND COALESCE(v_can_bypass_rls, false)
       AND pg_has_role(session_user, 'monty_auth', 'SET')
     ) THEN
    RAISE EXCEPTION
      'Only a PostgreSQL superuser or an authorized CREATEROLE+BYPASSRLS migration role may provision the RLS context secret'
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

-- Retourne les claims vérifiés, ou NULL si le jeton est absent, malformé, expiré ou
-- non signé. La comparaison de signature accumule les différences (temps constant).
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
    SELECT 1 FROM unnest(v_parts) AS u(part) WHERE u.part = ''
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
     OR (v_payload ? 'rnic_pass_hash' AND COALESCE(v_payload->>'rnic_pass_hash', '') !~ '^[0-9a-f]{64}$')
     OR COALESCE(v_payload->>'exp', '') !~ '^[0-9]{1,12}$'
     OR COALESCE(v_payload->>'iat', '') !~ '^[0-9]{1,12}$' THEN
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

-- -----------------------------------------------------------------------------
-- 2. Helpers d'autorisation : source unique = payload vérifié
-- -----------------------------------------------------------------------------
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
AS $$
  SELECT COALESCE(
    public.monty_verified_rls_payload()->'scopes' ? p_scope,
    false
  );
$$;

CREATE OR REPLACE FUNCTION public.monty_is_current_rnic_pass(p_token text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, public, monty_private, extensions, pg_temp
AS $$
  SELECT p_token IS NOT NULL
     AND encode(digest(p_token, 'sha256'), 'hex') =
         public.monty_verified_rls_payload()->>'rnic_pass_hash';
$$;

-- -----------------------------------------------------------------------------
-- 3. Rang : identité signée + appartenance persistée (aucun GUC)
-- -----------------------------------------------------------------------------
-- Rang = appartenance persistée (plafonnée par le rôle signé) ; un jeton signé
-- SUPER_ADMIN (plateforme / jobs système) vaut 100. Aucun GUC n'est lu.
CREATE OR REPLACE FUNCTION monty_current_role_rank() RETURNS integer AS $$
  SELECT GREATEST(
    COALESCE((
      SELECT monty_role_rank(m.role)
      FROM agency_memberships m
      WHERE m.user_id = monty_current_user_id()
        AND m.agency_id = monty_current_agency_id()
        AND m.status = 'ACTIVE'
        AND upper(m.role) <> 'SUPER_ADMIN'
    ), 0),
    CASE WHEN monty_current_role() = 'SUPER_ADMIN' THEN 100 ELSE 0 END
  );
$$ LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, public, pg_temp;

CREATE OR REPLACE FUNCTION monty_role_rank_for_policy() RETURNS integer AS $$
  SELECT monty_current_role_rank();
$$ LANGUAGE sql STABLE;

-- P1 §16-5 : un ADMIN ne doit pas pouvoir supprimer une invitation DIRECTOR.
DROP POLICY IF EXISTS tenant_delete_agency_invites ON agency_invites;
CREATE POLICY tenant_delete_agency_invites ON agency_invites
  FOR DELETE
  USING (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank_for_policy() >= 30
      AND monty_role_rank_for_policy() > monty_role_rank(role)
    )
  );

-- -----------------------------------------------------------------------------
-- 4. `claim_invite` : e-mail obligatoire et refus de prise de contrôle de compte
-- -----------------------------------------------------------------------------
DROP FUNCTION IF EXISTS monty_auth_claim_invite(varchar, text, varchar, citext);

CREATE OR REPLACE FUNCTION monty_auth_claim_invite(
  p_invite_code varchar(64),
  p_password_hash text,
  p_display_name varchar(120),
  p_email citext
) RETURNS TABLE(user_id uuid, agency_id uuid, role varchar(30), email text) AS $$
DECLARE
  v_inv agency_invites%ROWTYPE;
  v_user_id uuid;
  v_code_hash text;
  v_authenticated uuid;
BEGIN
  IF p_email IS NULL OR length(btrim(p_email::text)) < 5 THEN
    RAISE EXCEPTION 'Adresse e-mail du destinataire obligatoire.';
  END IF;

  v_code_hash := encode(digest(btrim(p_invite_code), 'sha256'), 'hex');

  SELECT i.* INTO v_inv
  FROM agency_invites i
  WHERE i.invite_code_hash = v_code_hash
    AND i.used_at IS NULL
    AND i.expires_at > now()
  FOR UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Invitation introuvable, déjà utilisée ou expirée.';
  END IF;

  IF lower(btrim(p_email::text)) <> lower(v_inv.target_email::text) THEN
    RAISE EXCEPTION 'Cette invitation est destinée à une autre adresse e-mail.';
  END IF;

  -- Identité établie par le contexte signé (NULL pour un appel public).
  v_authenticated := monty_current_user_id();

  SELECT u.id INTO v_user_id FROM users u WHERE u.email = v_inv.target_email;

  IF v_user_id IS NOT NULL THEN
    -- Un compte existant ne peut être réclamé que par une session authentifiée
    -- portant le même `sub` : jamais de JWT pour un compte tiers.
    IF v_authenticated IS DISTINCT FROM v_user_id THEN
      RAISE EXCEPTION 'Ce compte existe déjà : authentifiez-vous avant de réclamer cette invitation.';
    END IF;
    IF EXISTS (
      SELECT 1 FROM agency_memberships m
      WHERE m.agency_id = v_inv.agency_id
        AND m.user_id = v_user_id
        AND m.status = 'ACTIVE'
    ) THEN
      RAISE EXCEPTION 'Ce compte est déjà membre actif de cette agence.';
    END IF;
  ELSE
    INSERT INTO users (email, password_hash, display_name, is_active)
    VALUES (
      v_inv.target_email,
      p_password_hash,
      COALESCE(NULLIF(p_display_name, ''), v_inv.target_name, 'Membre Monty'),
      true
    )
    RETURNING users.id INTO v_user_id;
  END IF;

  UPDATE agency_memberships m
  SET role = v_inv.role, status = 'ACTIVE', updated_at = now()
  WHERE m.agency_id = v_inv.agency_id
    AND m.user_id = v_user_id;

  IF NOT FOUND THEN
    INSERT INTO agency_memberships (agency_id, user_id, role, status)
    VALUES (v_inv.agency_id, v_user_id, v_inv.role, 'ACTIVE');
  END IF;

  UPDATE agency_invites AS ai
  SET used_at = now(), claimed_by_user_id = v_user_id
  WHERE ai.id = v_inv.id;

  RETURN QUERY SELECT v_user_id, v_inv.agency_id, v_inv.role, v_inv.target_email::text;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, public, pg_temp;

-- -----------------------------------------------------------------------------
-- 5. Propriété et privilèges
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
        'monty_current_agency_id',
        'monty_current_user_id',
        'monty_current_role',
        'monty_is_super_admin',
        'monty_has_scope',
        'monty_is_current_rnic_pass',
        'monty_current_role_rank',
        'monty_role_rank_for_policy',
        'monty_auth_claim_invite'
      )
  LOOP
    EXECUTE format('ALTER FUNCTION %s OWNER TO monty_auth', v_sig);
    EXECUTE format('REVOKE ALL ON FUNCTION %s FROM PUBLIC', v_sig);
    EXECUTE format('GRANT EXECUTE ON FUNCTION %s TO monty_app, monty_service', v_sig);
  END LOOP;
END $$;

ALTER FUNCTION public.monty_verified_rls_payload() OWNER TO monty_auth;
ALTER FUNCTION public.monty_set_rls_context_secret(text) OWNER TO monty_auth;

DO $$
DECLARE v_role text;
BEGIN
  FOREACH v_role IN ARRAY ARRAY['monty_app', 'monty_service'] LOOP
    IF EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = v_role) THEN
      EXECUTE format('REVOKE ALL ON SCHEMA monty_private FROM %I', v_role);
      EXECUTE format('REVOKE ALL ON TABLE monty_private.rls_context_secrets FROM %I', v_role);
      EXECUTE format(
        'REVOKE ALL ON FUNCTION public.monty_set_rls_context_secret(text), public.monty_verified_rls_payload() FROM %I',
        v_role
      );
    END IF;
  END LOOP;
END $$;

-- -----------------------------------------------------------------------------
-- 6. Intégrité
-- -----------------------------------------------------------------------------
DO $$
BEGIN
  IF to_regprocedure('public.monty_verified_rls_payload()') IS NULL
     OR to_regprocedure('public.monty_has_scope(text)') IS NULL
     OR to_regprocedure('public.monty_is_current_rnic_pass(text)') IS NULL
     OR to_regprocedure('monty_auth_claim_invite(varchar,text,varchar,citext)') IS NULL THEN
    RAISE EXCEPTION '0023 integrity: signed RLS context helpers are missing';
  END IF;
  IF EXISTS (
    SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public'
      AND p.proname IN ('monty_current_agency_id', 'monty_current_user_id', 'monty_current_role')
      AND pg_get_functiondef(p.oid) ILIKE '%app.current_%'
  ) THEN
    RAISE EXCEPTION '0023 integrity: a context helper still reads a raw GUC';
  END IF;
END $$;
