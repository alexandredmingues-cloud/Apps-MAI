-- 0034 — retire la confiance dans p_email_verified pour le rattachement Firebase.
--
-- L'ancienne RPC `monty_auth_firebase_exchange` acceptait un booléen fourni par
-- l'appelant et pouvait rattacher un firebase_uid à n'importe quel compte dont
-- l'e-mail était connu. Le rôle runtime pouvait donc usurper une identité en
-- appelant directement la fonction SECURITY DEFINER.
--
-- 1. L'échange public ne résout plus que par `firebase_uid` déjà rattaché.
-- 2. Le rattachement e-mail devient une opération de service explicite, exécutable
--    uniquement par `monty_service`, après vérification côté serveur.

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
BEGIN
  -- p_email et p_email_verified restent dans la signature pour compatibilité,
  -- mais ne participent plus à aucune décision de rattachement.
  IF p_firebase_uid IS NULL OR btrim(p_firebase_uid) = '' THEN
    RETURN;
  END IF;

  RETURN QUERY
  SELECT u.id, m.agency_id, m.role, a.name, u.display_name, u.email::text, u.is_active
  FROM public.users AS u
  JOIN public.agency_memberships AS m ON m.user_id = u.id
  JOIN public.agencies AS a ON a.id = m.agency_id
  WHERE u.firebase_uid = p_firebase_uid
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
SET search_path = pg_catalog, public, pg_temp;

ALTER FUNCTION public.monty_auth_firebase_exchange(varchar, citext, boolean, uuid) OWNER TO monty_auth;
REVOKE ALL ON FUNCTION public.monty_auth_firebase_exchange(varchar, citext, boolean, uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.monty_auth_firebase_exchange(varchar, citext, boolean, uuid)
  TO monty_app, monty_service;

-- Rattachement réservé au pool de service, qui ne partage pas le rôle runtime.
CREATE OR REPLACE FUNCTION public.monty_service_link_firebase_identity(
  p_firebase_uid varchar(128),
  p_email citext,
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
  IF p_firebase_uid IS NULL OR btrim(p_firebase_uid) = ''
     OR p_email IS NULL OR p_agency_id IS NULL THEN
    RETURN;
  END IF;

  SELECT u.id INTO v_user_id
  FROM public.users AS u
  WHERE u.firebase_uid = p_firebase_uid;

  IF v_user_id IS NULL THEN
    SELECT u.id INTO v_user_id
    FROM public.users AS u
    JOIN public.agency_memberships AS m ON m.user_id = u.id
    WHERE u.email = p_email
      AND u.firebase_uid IS NULL
      AND m.agency_id = p_agency_id
      AND m.status = 'ACTIVE';

    IF v_user_id IS NOT NULL THEN
      UPDATE public.users
         SET firebase_uid = p_firebase_uid, updated_at = now()
       WHERE id = v_user_id
         AND firebase_uid IS NULL
       RETURNING id INTO v_user_id;
    END IF;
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
    AND m.agency_id = p_agency_id
    AND m.status = 'ACTIVE';
END;
$$ LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public, pg_temp;

ALTER FUNCTION public.monty_service_link_firebase_identity(varchar, citext, uuid) OWNER TO monty_auth;
REVOKE ALL ON FUNCTION public.monty_service_link_firebase_identity(varchar, citext, uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.monty_service_link_firebase_identity(varchar, citext, uuid)
  TO monty_service;
