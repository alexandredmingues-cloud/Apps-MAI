-- 0024 — Derniers résidus RLS de l'audit SECURITY §17.
--
-- P0 : `monty_current_role_rank()` plafonne le rang de la membership par le rôle **signé**
--      (LEAST). Un jeton AGENT avec une membership DIRECTOR vaut 20, pas 40.
-- P1 : `monty_auth_claim_invite` refuse qu'une session authentifiée réclame une invitation
--      adressée à une *autre* adresse (créerait un compte au mot de passe vide).

-- -----------------------------------------------------------------------------
-- 1. Rang plafonné par le rôle signé (audit §17 P0)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION monty_current_role_rank() RETURNS integer AS $$
  SELECT CASE
    WHEN monty_current_role() = 'SUPER_ADMIN' THEN 100
    ELSE LEAST(
      COALESCE((
        SELECT monty_role_rank(m.role)
        FROM agency_memberships m
        WHERE m.user_id = monty_current_user_id()
          AND m.agency_id = monty_current_agency_id()
          AND m.status = 'ACTIVE'
          AND upper(m.role) <> 'SUPER_ADMIN'
      ), 0),
      monty_role_rank(monty_current_role())
    )
  END;
$$ LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, public, pg_temp;

CREATE OR REPLACE FUNCTION monty_role_rank_for_policy() RETURNS integer AS $$
  SELECT monty_current_role_rank();
$$ LANGUAGE sql STABLE;

-- -----------------------------------------------------------------------------
-- 2. claim_invite : une session authentifiée ne crée pas de compte tiers
-- -----------------------------------------------------------------------------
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
    -- Session authentifiée + aucune adresse correspondante : on refuserait de créer un
    -- compte qui ne serait pas celui de l'appelant (mot de passe inconnu, usurpation).
    IF v_authenticated IS NOT NULL THEN
      RAISE EXCEPTION
        'Cette invitation est destinée à une autre adresse e-mail que celle de votre compte.';
    END IF;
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
-- 3. Propriété et privilèges (re-affirmés : les fonctions restent à monty_auth)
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
