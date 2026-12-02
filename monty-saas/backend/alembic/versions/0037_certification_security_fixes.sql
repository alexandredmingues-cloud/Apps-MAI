-- 0037 — certification : identité signée pour les notifications documentaires
-- et rattachement Firebase limité à l'agence publique explicitement configurée.
--
-- 0032 acceptait p_user_id/p_agency_id fournis par l'appelant : un rôle runtime
-- pouvait notifier une autre agence, ou usurper un collègue de la même agence.
-- 0035 retombait sur la première agence privée disponible (ou en créait une) :
-- un particulier Firebase pouvait donc être rattaché à une agence arbitraire.
--
-- Cette migration remplace les deux fonctions sans modifier leur signature.

CREATE OR REPLACE FUNCTION public.monty_client_document_notify(
  p_agency_id uuid,
  p_user_id uuid,
  p_document_id text,
  p_title text,
  p_file_name text
) RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public, pg_temp
AS $$
DECLARE
  v_user_id uuid := public.monty_current_user_id();
  v_agency_id uuid := public.monty_current_agency_id();
BEGIN
  IF v_user_id IS NULL OR v_agency_id IS NULL
     OR p_user_id IS DISTINCT FROM v_user_id
     OR p_agency_id IS DISTINCT FROM v_agency_id THEN
    RAISE EXCEPTION 'Document notification refused: signed tenant context mismatch'
      USING ERRCODE = '42501';
  END IF;

  IF NOT EXISTS (
    SELECT 1
    FROM public.client_documents AS d
    WHERE d.id::text = p_document_id
      AND d.agency_id = v_agency_id
      AND d.owner_user_id = v_user_id
  ) THEN
    RAISE EXCEPTION 'Document notification refused: document does not belong to the caller'
      USING ERRCODE = '42501';
  END IF;

  IF NOT EXISTS (
    SELECT 1
    FROM public.agency_memberships AS m
    JOIN public.users AS u ON u.id = m.user_id
    WHERE m.agency_id = v_agency_id
      AND m.user_id = v_user_id
      AND m.status = 'ACTIVE'
      AND u.is_active
  ) THEN
    RAISE EXCEPTION 'Document notification refused: inactive membership'
      USING ERRCODE = '42501';
  END IF;

  INSERT INTO public.agency_notifications (
    agency_id, event_type, severity, title, detail, link_section, target_id
  ) VALUES (
    v_agency_id,
    'CLIENT_DOCUMENT_UPLOADED',
    'INFO',
    left('Nouvelle pièce client déposée : ' || COALESCE(p_title, ''), 200),
    left('Fichier ' || COALESCE(p_file_name, ''), 280),
    'documents',
    COALESCE(p_document_id, '')
  );
END;
$$;

ALTER FUNCTION public.monty_client_document_notify(uuid, uuid, text, text, text) OWNER TO monty_auth;
REVOKE ALL ON FUNCTION public.monty_client_document_notify(uuid, uuid, text, text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.monty_client_document_notify(uuid, uuid, text, text, text)
  TO monty_app, monty_service;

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
  WHERE u.firebase_uid = p_firebase_uid
    AND u.is_active;

  IF v_uid IS NOT NULL THEN
    SELECT m.agency_id, a.name, m.role
      INTO v_aid, v_aname, v_role
    FROM public.agency_memberships AS m
    JOIN public.agencies AS a ON a.id = m.agency_id
    WHERE m.user_id = v_uid
      AND m.status = 'ACTIVE'
      AND m.role IN ('BUYER', 'SELLER')
      AND a.subscription_status = 'ACTIVE'
    ORDER BY m.created_at ASC
    LIMIT 1;
    IF v_aid IS NOT NULL THEN
      RETURN QUERY SELECT v_uid, v_aid, v_aname, v_role;
    END IF;
    RETURN;
  END IF;

  -- Aucun fallback vers une agence privée ou la première agence disponible :
  -- seule l'agence publique explicitement configurée peut accueillir un nouveau
  -- particulier Firebase. Son absence est un refus, pas une création implicite.
  SELECT a.id, a.name INTO v_aid, v_aname
  FROM public.agencies AS a
  WHERE a.slug = 'monty-reseau-france'
    AND a.plan_code = 'NETWORK'
    AND a.subscription_status = 'ACTIVE'
    AND a.country_code = COALESCE(NULLIF(p_country_code, ''), 'FR')
  LIMIT 1;

  IF v_aid IS NULL THEN
    RAISE EXCEPTION 'PUBLIC_AGENCY_NOT_CONFIGURED'
      USING ERRCODE = 'P0001';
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
