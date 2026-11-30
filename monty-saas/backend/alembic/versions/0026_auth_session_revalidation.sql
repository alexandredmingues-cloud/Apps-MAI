-- 0026 — revalidation de session et échange Firebase (porté de #5 0015).
-- Aucune policy ne fait confiance à app.auth_validation : les fonctions
-- SECURITY DEFINER (monty_auth, BYPASSRLS) lisent directement les memberships.
ALTER TABLE users ADD COLUMN IF NOT EXISTS firebase_uid varchar(128);
CREATE UNIQUE INDEX IF NOT EXISTS uq_users_firebase_uid
  ON users (firebase_uid) WHERE firebase_uid IS NOT NULL;

CREATE OR REPLACE FUNCTION monty_auth_validate_session(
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
  FROM users AS u
  LEFT JOIN agency_memberships AS m
    ON m.user_id = u.id AND m.agency_id = p_agency_id
  WHERE u.id = p_user_id;
END;
$$ LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public, pg_temp;

COMMENT ON FUNCTION monty_auth_validate_session(uuid, uuid, varchar) IS
  'Returns current account and membership state for JWT revalidation; never returns credentials.';

CREATE OR REPLACE FUNCTION monty_auth_firebase_exchange(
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
  FROM users AS u
  WHERE u.firebase_uid = p_firebase_uid;

  IF v_user_id IS NULL AND p_email_verified AND p_email IS NOT NULL THEN
    UPDATE users AS u
       SET firebase_uid = p_firebase_uid, updated_at = now()
     WHERE u.email = p_email AND u.firebase_uid IS NULL
     RETURNING u.id INTO v_user_id;
  END IF;

  IF v_user_id IS NULL THEN
    RETURN;
  END IF;

  RETURN QUERY
  SELECT u.id, m.agency_id, m.role, a.name, u.display_name, u.email::text, u.is_active
  FROM users AS u
  JOIN agency_memberships AS m ON m.user_id = u.id
  JOIN agencies AS a ON a.id = m.agency_id
  WHERE u.id = v_user_id
    AND m.status = 'ACTIVE'
    AND (
      m.agency_id = p_agency_id
      OR (p_agency_id IS NULL AND (
        SELECT count(*) FROM agency_memberships AS active_m
        WHERE active_m.user_id = u.id AND active_m.status = 'ACTIVE'
      ) = 1)
    );
END;
$$ LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public, pg_temp;

COMMENT ON FUNCTION monty_auth_firebase_exchange(varchar, citext, boolean, uuid) IS
  'Links only verified Firebase emails to existing SaaS users and returns role/agency from an active membership.';

-- ACL minimales : propriétaire monty_auth (BYPASSRLS), aucun EXECUTE PUBLIC.
ALTER FUNCTION monty_auth_validate_session(uuid, uuid, varchar) OWNER TO monty_auth;
REVOKE ALL ON FUNCTION monty_auth_validate_session(uuid, uuid, varchar) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION monty_auth_validate_session(uuid, uuid, varchar) TO monty_app, monty_service;
ALTER FUNCTION monty_auth_validate_session(uuid, uuid, varchar) SET search_path = pg_catalog, public, pg_temp;

ALTER FUNCTION monty_auth_firebase_exchange(varchar, citext, boolean, uuid) OWNER TO monty_auth;
REVOKE ALL ON FUNCTION monty_auth_firebase_exchange(varchar, citext, boolean, uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION monty_auth_firebase_exchange(varchar, citext, boolean, uuid) TO monty_app, monty_service;
ALTER FUNCTION monty_auth_firebase_exchange(varchar, citext, boolean, uuid) SET search_path = pg_catalog, public, pg_temp;
