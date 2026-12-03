-- 0035 — Firebase clients get a real internal UUID and never link an existing e-mail.
--
-- Before this migration the Firebase exchange issued a JWT whose `sub` was `fb:<uid>`
-- and whose `aid` was the non-UUID sentinel `agency-france-reseau`. The signed RLS
-- context rejects both, so Firebase users could not use any tenant-scoped table.
-- This RPC creates a BUYER/SELLER account with a real users.id and agency_id. It
-- deliberately refuses to attach a firebase_uid to an existing e-mail: that remains
-- a service-only operation (0034).

CREATE OR REPLACE FUNCTION public.monty_auth_firebase_resolve_client(
  p_firebase_uid varchar(128),
  p_email citext,
  p_display_name varchar(120),
  p_role varchar(30),
  p_country_code varchar(2)
) RETURNS TABLE(
  user_id uuid,
  agency_id uuid,
  agency_name varchar(120),
  role varchar(30)
) AS $$
DECLARE
  v_uid uuid;
  v_aid uuid;
  v_aname varchar(120);
  v_role varchar(30);
  v_name varchar(120);
BEGIN
  v_role := upper(trim(COALESCE(p_role, 'BUYER')));
  IF v_role NOT IN ('BUYER', 'SELLER') THEN
    RAISE EXCEPTION 'Rôle Firebase autorisé uniquement : BUYER ou SELLER.'
      USING ERRCODE = '22023';
  END IF;
  IF p_firebase_uid IS NULL OR btrim(p_firebase_uid) = ''
     OR p_email IS NULL OR position('@' IN p_email::text) < 2 THEN
    RETURN;
  END IF;

  -- Un e-mail déjà présent n'est jamais rattaché ici : le compte existant doit
  -- se connecter, ou un opérateur de service doit faire le rattachement (0034).
  IF EXISTS (SELECT 1 FROM public.users WHERE email = p_email) THEN
    RETURN;
  END IF;

  SELECT u.id INTO v_uid
  FROM public.users AS u
  WHERE u.firebase_uid = p_firebase_uid;

  IF v_uid IS NOT NULL THEN
    SELECT m.agency_id, a.name, m.role
      INTO v_aid, v_aname, v_role
    FROM public.agency_memberships AS m
    JOIN public.agencies AS a ON a.id = m.agency_id
    WHERE m.user_id = v_uid AND m.status = 'ACTIVE'
      AND m.role IN ('BUYER', 'SELLER')
    ORDER BY m.created_at ASC
    LIMIT 1;
    IF v_aid IS NOT NULL THEN
      RETURN QUERY SELECT v_uid, v_aid, v_aname, v_role;
    END IF;
    RETURN;
  END IF;

  SELECT a.id, a.name INTO v_aid, v_aname
  FROM public.agencies AS a
  WHERE a.country_code = COALESCE(NULLIF(p_country_code, ''), 'FR')
  ORDER BY a.created_at ASC
  LIMIT 1;

  IF v_aid IS NULL THEN
    SELECT a.id, a.name INTO v_aid, v_aname
    FROM public.agencies AS a
    ORDER BY a.created_at ASC
    LIMIT 1;
  END IF;

  IF v_aid IS NULL THEN
    INSERT INTO public.agencies (name, slug, city, country_code, plan_code, subscription_status, seat_limit)
    VALUES ('Monty Réseau France', 'monty-reseau-france', 'Lyon',
            COALESCE(NULLIF(p_country_code, ''), 'FR'), 'NETWORK', 'ACTIVE', 50)
    RETURNING id, name INTO v_aid, v_aname;
  END IF;

  v_name := COALESCE(NULLIF(btrim(p_display_name), ''), split_part(p_email::text, '@', 1));

  INSERT INTO public.users (email, password_hash, display_name, firebase_uid)
  VALUES (
    p_email,
    crypt(encode(gen_random_bytes(32), 'hex'), gen_salt('bf')),
    v_name,
    p_firebase_uid
  )
  RETURNING id INTO v_uid;

  INSERT INTO public.agency_memberships (agency_id, user_id, role, status)
  VALUES (v_aid, v_uid, v_role, 'ACTIVE');

  RETURN QUERY SELECT v_uid, v_aid, v_aname, v_role;
END;
$$ LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public, pg_temp;

ALTER FUNCTION public.monty_auth_firebase_resolve_client(varchar, citext, varchar, varchar, varchar)
  OWNER TO monty_auth;
REVOKE ALL ON FUNCTION public.monty_auth_firebase_resolve_client(varchar, citext, varchar, varchar, varchar)
  FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.monty_auth_firebase_resolve_client(varchar, citext, varchar, varchar, varchar)
  TO monty_app, monty_service;
