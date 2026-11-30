-- Migration 0022 : résidus RLS de l'audit SECURITY §15
--   1. codes d'invitation : hachés au repos, SELECT restreint, claim durci ;
--   2. rang non falsifiable : dérivé de agency_memberships, plus du GUC app.current_role ;
--   3. RPC SECURITY DEFINER réécrites (les bases 0020 conservaient set_config(SUPER_ADMIN)) ;
--   4. hiérarchie : un ADMIN ne peut ni démettre ni supprimer un DIRECTOR ;
--   5. lectures : un BUYER ne lit ni la commande d'un autre acheteur ni les appartenances ;
--   6. invitations/membreships lisibles par le staff (rang >= ADMIN) ou par soi-même.
-- Idempotent.

-- -----------------------------------------------------------------------------
-- 1. Rang non falsifiable
--    `monty_current_role_rank()` lit le rôle PERSISTÉ (agency_memberships) du couple
--    (app.current_user_id, app.current_agency_id). Un GUC `app.current_role` injecté
--    n'a plus aucun effet. SECURITY DEFINER + propriétaire BYPASSRLS (monty_auth)
--    ⇒ aucune récursion de policy sur agency_memberships.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION monty_current_role_rank() RETURNS integer AS $$
  SELECT COALESCE((
    SELECT monty_role_rank(m.role)
    FROM agency_memberships m
    WHERE m.user_id = monty_current_user_id()
      AND m.agency_id = monty_current_agency_id()
      AND m.status = 'ACTIVE'
      AND upper(m.role) <> 'SUPER_ADMIN'
  ), 0);
$$ LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public, pg_temp;

-- Nom exposé aux policies (le rang plateforme SUPER_ADMIN vaut 0 : il n'existe pas
-- d'appartenance SUPER_ADMIN, les opérations plateforme passent par le pool service).
CREATE OR REPLACE FUNCTION monty_role_rank_for_policy() RETURNS integer AS $$
  SELECT monty_current_role_rank();
$$ LANGUAGE sql STABLE;

-- -----------------------------------------------------------------------------
-- 2. Codes d'invitation : hachés au repos
--    `invite_code` devient nullable et est vidé : le code en clair n'existe plus qu'à
--    la création (retourné par l'API depuis la valeur générée côté application).
--    `invite_code_hash` = sha256(hex) du code, seule valeur consultée par claim.
-- -----------------------------------------------------------------------------
ALTER TABLE agency_invites ADD COLUMN IF NOT EXISTS invite_code_hash text;

UPDATE agency_invites
SET invite_code_hash = encode(digest(invite_code, 'sha256'), 'hex')
WHERE invite_code_hash IS NULL
  AND invite_code IS NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS agency_invites_invite_code_hash_key
  ON agency_invites (invite_code_hash)
  WHERE invite_code_hash IS NOT NULL;

ALTER TABLE agency_invites ALTER COLUMN invite_code DROP NOT NULL;

-- Effacement du secret en clair au repos (les invitations en cours restent réclamables :
-- claim recalcule le hash à partir du code présenté par le destinataire).
UPDATE agency_invites SET invite_code = NULL WHERE invite_code IS NOT NULL;

-- -----------------------------------------------------------------------------
-- 3. Policies : lecture et écriture
-- -----------------------------------------------------------------------------
-- 3.1 agency_invites — plus aucun code lisible par un rôle tenant non staff.
DROP POLICY IF EXISTS tenant_select_agency_invites ON agency_invites;
DROP POLICY IF EXISTS tenant_insert_agency_invites ON agency_invites;
DROP POLICY IF EXISTS tenant_update_agency_invites ON agency_invites;
DROP POLICY IF EXISTS tenant_delete_agency_invites ON agency_invites;

CREATE POLICY tenant_select_agency_invites ON agency_invites
  FOR SELECT
  USING (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND (
        monty_role_rank_for_policy() >= 30
        OR invited_by_user_id = monty_current_user_id()
      )
    )
  );

CREATE POLICY tenant_insert_agency_invites ON agency_invites
  FOR INSERT
  WITH CHECK (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank_for_policy() >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND monty_role_rank_for_policy() > monty_role_rank(role)
    )
  );

CREATE POLICY tenant_update_agency_invites ON agency_invites
  FOR UPDATE
  USING (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank_for_policy() >= 30
      AND upper(role) <> 'SUPER_ADMIN'
    )
  )
  WITH CHECK (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank_for_policy() >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND monty_role_rank_for_policy() > monty_role_rank(role)
    )
  );

CREATE POLICY tenant_delete_agency_invites ON agency_invites
  FOR DELETE
  USING (
    monty_is_service_role()
    OR (agency_id = monty_current_agency_id() AND monty_role_rank_for_policy() >= 30)
  );

-- 3.2 agency_memberships — lecture staff/self, écriture strictement hiérarchique.
DROP POLICY IF EXISTS tenant_select_agency_memberships ON agency_memberships;
DROP POLICY IF EXISTS tenant_insert_agency_memberships ON agency_memberships;
DROP POLICY IF EXISTS tenant_update_agency_memberships ON agency_memberships;
DROP POLICY IF EXISTS tenant_delete_agency_memberships ON agency_memberships;

CREATE POLICY tenant_select_agency_memberships ON agency_memberships
  FOR SELECT
  USING (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND (
        monty_role_rank_for_policy() >= 30
        OR user_id = monty_current_user_id()
      )
    )
  );

CREATE POLICY tenant_insert_agency_memberships ON agency_memberships
  FOR INSERT
  WITH CHECK (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank_for_policy() >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND monty_role_rank_for_policy() > monty_role_rank(role)
    )
  );

CREATE POLICY tenant_update_agency_memberships ON agency_memberships
  FOR UPDATE
  USING (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank_for_policy() >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND monty_role_rank_for_policy() > monty_role_rank(role)
      AND user_id <> monty_current_user_id()
    )
  )
  WITH CHECK (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank_for_policy() >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND monty_role_rank_for_policy() > monty_role_rank(role)
      AND user_id <> monty_current_user_id()
    )
  );

CREATE POLICY tenant_delete_agency_memberships ON agency_memberships
  FOR DELETE
  USING (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank_for_policy() >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND monty_role_rank_for_policy() > monty_role_rank(role)
      AND user_id <> monty_current_user_id()
    )
  );

-- 3.3 seller_pack_orders — lecture staff ou acheteur nominatif uniquement.
DROP POLICY IF EXISTS tenant_select_seller_pack_orders ON seller_pack_orders;

CREATE POLICY tenant_select_seller_pack_orders ON seller_pack_orders
  FOR SELECT
  USING (
    monty_is_service_role()
    OR (buyer_user_id IS NOT NULL AND buyer_user_id = monty_current_user_id()::text)
    OR (agency_id = monty_current_agency_id() AND monty_role_rank_for_policy() >= 20)
  );

-- -----------------------------------------------------------------------------
-- 4. RPC SECURITY DEFINER — corps réappliqués sur les bases existantes
--    (0021 ne changeait que le propriétaire : les bases migrées depuis 0020
--    conservaient `set_config('app.current_role','SUPER_ADMIN')`).
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION monty_auth_register_agency(
  p_agency_name varchar(120),
  p_agency_slug varchar(140),
  p_city varchar(80),
  p_country_code varchar(2),
  p_email citext,
  p_password_hash text,
  p_display_name varchar(120)
) RETURNS TABLE(user_id uuid, agency_id uuid, role varchar(30)) AS $$
DECLARE
  v_agency_id uuid;
  v_user_id uuid;
BEGIN
  INSERT INTO agencies (name, slug, city, country_code, default_locale, plan_code, subscription_status, seat_limit)
  VALUES (
    p_agency_name,
    p_agency_slug,
    COALESCE(NULLIF(p_city, ''), 'Lyon'),
    COALESCE(NULLIF(p_country_code, ''), 'FR'),
    CASE WHEN p_country_code = 'PT' THEN 'pt-PT' ELSE 'fr-FR' END,
    'INDIVIDUAL',
    'TRIAL',
    1
  )
  RETURNING id INTO v_agency_id;

  INSERT INTO users (email, password_hash, display_name, is_active)
  VALUES (p_email, p_password_hash, p_display_name, true)
  RETURNING id INTO v_user_id;

  INSERT INTO agency_memberships (agency_id, user_id, role, status)
  VALUES (v_agency_id, v_user_id, 'DIRECTOR', 'ACTIVE');

  RETURN QUERY SELECT v_user_id, v_agency_id, 'DIRECTOR'::varchar(30);
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp;

CREATE OR REPLACE FUNCTION monty_auth_lookup_login(
  p_email citext
) RETURNS TABLE(
  user_id uuid,
  email text,
  display_name varchar(120),
  password_hash text,
  is_active boolean,
  is_super_admin boolean,
  agency_id uuid,
  role varchar(30)
) AS $$
BEGIN
  RETURN QUERY
  SELECT
    u.id,
    u.email::text,
    u.display_name,
    u.password_hash,
    u.is_active,
    u.is_super_admin,
    m.agency_id,
    m.role
  FROM users u
  JOIN agency_memberships m ON m.user_id = u.id AND m.status = 'ACTIVE'
  WHERE u.email = p_email
  ORDER BY m.created_at ASC
  LIMIT 1;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp;

-- L'ancienne signature 3 arguments (code en clair) est supprimée : un seul chemin,
-- celui qui vérifie le hash, l'expiration, l'usage unique et l'identité.
DROP FUNCTION IF EXISTS monty_auth_claim_invite(varchar, text, varchar);

CREATE OR REPLACE FUNCTION monty_auth_claim_invite(
  p_invite_code varchar(64),
  p_password_hash text,
  p_display_name varchar(120),
  p_email citext DEFAULT NULL
) RETURNS TABLE(user_id uuid, agency_id uuid, role varchar(30), email text) AS $$
DECLARE
  v_inv agency_invites%ROWTYPE;
  v_user_id uuid;
  v_code_hash text;
BEGIN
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

  IF p_email IS NOT NULL AND lower(p_email::text) <> lower(v_inv.target_email::text) THEN
    RAISE EXCEPTION 'Cette invitation est destinée à une autre adresse e-mail.';
  END IF;

  SELECT u.id INTO v_user_id FROM users u WHERE u.email = v_inv.target_email;

  IF v_user_id IS NOT NULL THEN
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
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp;

CREATE OR REPLACE FUNCTION monty_auth_register_client(
  p_email citext,
  p_password_hash text,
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
  v_clean_role varchar(30);
BEGIN
  v_clean_role := upper(trim(COALESCE(p_role, 'BUYER')));
  IF v_clean_role NOT IN ('BUYER', 'SELLER') THEN
    RAISE EXCEPTION 'Rôle client autorisé uniquement : BUYER ou SELLER.';
  END IF;

  SELECT a.id, a.name INTO v_aid, v_aname
  FROM agencies a
  WHERE a.country_code = COALESCE(NULLIF(p_country_code, ''), 'FR')
  ORDER BY a.created_at ASC
  LIMIT 1;

  IF v_aid IS NULL THEN
    SELECT a.id, a.name INTO v_aid, v_aname FROM agencies a ORDER BY a.created_at ASC LIMIT 1;
  END IF;

  IF v_aid IS NULL THEN
    INSERT INTO agencies (name, slug, city, country_code, plan_code, subscription_status, seat_limit)
    VALUES ('Monty Réseau France', 'monty-reseau-france', 'Lyon', COALESCE(NULLIF(p_country_code, ''), 'FR'), 'NETWORK', 'ACTIVE', 50)
    RETURNING agencies.id, agencies.name INTO v_aid, v_aname;
  END IF;

  INSERT INTO users (email, password_hash, display_name)
  VALUES (p_email, p_password_hash, p_display_name)
  RETURNING users.id INTO v_uid;

  INSERT INTO agency_memberships (agency_id, user_id, role, status)
  VALUES (v_aid, v_uid, v_clean_role, 'ACTIVE');

  RETURN QUERY SELECT v_uid, v_aid, v_aname, v_clean_role;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp;

CREATE OR REPLACE FUNCTION monty_submit_public_lead(
  p_agency_id uuid,
  p_lead_kind varchar(32),
  p_country_code varchar(2),
  p_full_name varchar(140),
  p_email citext,
  p_phone varchar(40),
  p_city varchar(120),
  p_budget_euro bigint,
  p_min_rooms integer,
  p_search_transport_mode varchar(24),
  p_max_travel_minutes integer,
  p_horizon varchar(80),
  p_property_title varchar(180),
  p_notes text,
  p_rgpd_consent_granted boolean
) RETURNS TABLE(
  lead_id uuid,
  agency_id uuid,
  crm_contact_id uuid,
  created_at timestamptz
) AS $$
DECLARE
  v_agency_id uuid;
  v_user_id uuid;
  v_contact_id uuid;
  v_lead_id uuid;
  v_created_at timestamptz;
  v_display_name varchar(140);
  v_contact_role varchar(40);
  v_phone_last9 varchar(12);
  v_task_title varchar(200);
BEGIN
  IF p_rgpd_consent_granted IS NOT TRUE THEN
    RAISE EXCEPTION 'Consentement RGPD explicite obligatoire (Art. 6.1.a).';
  END IF;
  IF length(trim(COALESCE(p_email::text, ''))) < 5 THEN
    RAISE EXCEPTION 'Adresse e-mail valide obligatoire.';
  END IF;

  IF p_agency_id IS NOT NULL THEN
    SELECT id INTO v_agency_id FROM agencies WHERE id = p_agency_id;
  END IF;
  IF v_agency_id IS NULL THEN
    SELECT id INTO v_agency_id
    FROM agencies
    WHERE country_code = COALESCE(NULLIF(p_country_code, ''), 'FR')
    ORDER BY agencies.created_at ASC
    LIMIT 1;
  END IF;
  IF v_agency_id IS NULL THEN
    SELECT id INTO v_agency_id FROM agencies ORDER BY agencies.created_at ASC LIMIT 1;
  END IF;

  v_display_name := COALESCE(NULLIF(trim(p_full_name), ''), split_part(p_email::text, '@', 1), 'Prospect Web');
  v_contact_role := CASE WHEN p_lead_kind = 'SELLER_VALUATION' THEN 'SELLER' ELSE 'BUYER' END;
  v_phone_last9 := right(regexp_replace(COALESCE(p_phone, ''), '[^0-9]', '', 'g'), 9);

  IF v_agency_id IS NOT NULL THEN
    SELECT user_id INTO v_user_id
    FROM agency_memberships
    WHERE agency_memberships.agency_id = v_agency_id AND status = 'ACTIVE'
    ORDER BY CASE role WHEN 'DIRECTOR' THEN 1 WHEN 'ADMIN' THEN 2 WHEN 'AGENT' THEN 3 ELSE 4 END, agency_memberships.created_at ASC
    LIMIT 1;

    IF v_user_id IS NOT NULL THEN
      INSERT INTO crm_contacts (
        agency_id, created_by_user_id, assigned_to_user_id,
        full_name, email, phone, phone_normalized_last9,
        contact_type, status, priority, source, country_code,
        budget_max, sector, desired_rooms_min, project_timeline,
        rgpd_consent_granted, rgpd_consent_date, rgpd_legal_basis, rgpd_retention_until
      ) VALUES (
        v_agency_id, v_user_id, v_user_id,
        v_display_name, p_email, COALESCE(p_phone, ''), v_phone_last9,
        v_contact_role, 'Nouveau', 'Élevé', 'Site Web Monty', COALESCE(NULLIF(p_country_code, ''), 'FR'),
        GREATEST(0, COALESCE(p_budget_euro, 0)), COALESCE(p_city, ''),
        GREATEST(1, COALESCE(p_min_rooms, 1)), COALESCE(p_horizon, ''),
        true, CURRENT_DATE, 'Consentement explicite (Art. 6.1.a)', (CURRENT_DATE + INTERVAL '36 months')::date
      )
      RETURNING id INTO v_contact_id;

      v_task_title := CASE
        WHEN p_lead_kind = 'SELLER_VALUATION' THEN 'Avis conseiller vendeur — ' || v_display_name
        WHEN p_lead_kind = 'SEARCH_ALERT' THEN 'Alerte recherche acquéreur — ' || v_display_name
        WHEN p_lead_kind = 'VISIT_REQUEST' THEN 'Demande RDV visite — ' || COALESCE(NULLIF(p_property_title, ''), v_display_name)
        ELSE 'Recherche guidée acquéreur — ' || v_display_name
      END;

      INSERT INTO follow_up_tasks (
        agency_id, contact_id, created_by_user_id, assigned_to_user_id,
        title, contact_name, reason, channel, due_at, priority, status, auto_generated
      ) VALUES (
        v_agency_id, v_contact_id, v_user_id, v_user_id,
        left(v_task_title, 200), v_display_name,
        left(COALESCE(NULLIF(p_notes, ''), 'Demande entrante depuis le site public Monty (' || COALESCE(p_city, '') || ').'), 400),
        'Email', now() + INTERVAL '4 hours', 'HIGH', 'OPEN', true
      );

      INSERT INTO agency_notifications (
        agency_id, event_type, severity, title, detail, link_section, target_id
      ) VALUES (
        v_agency_id, 'PUBLIC_LEAD_RECEIVED', 'HIGH',
        left(v_task_title, 200),
        left(v_display_name || ' (' || COALESCE(p_city, '') || ') — ' || COALESCE(NULLIF(p_notes, ''), 'Nouveau contact web RGPD'), 300),
        'crm', v_contact_id::text
      );
    END IF;
  END IF;

  INSERT INTO public_inbound_leads (
    agency_id, crm_contact_id, lead_kind, country_code,
    full_name, email, phone, city, budget_euro, min_rooms,
    search_transport_mode, max_travel_minutes, horizon, property_title, notes,
    rgpd_consent_granted, rgpd_consent_at, status
  ) VALUES (
    v_agency_id, v_contact_id, p_lead_kind, COALESCE(NULLIF(p_country_code, ''), 'FR'),
    v_display_name, p_email, COALESCE(p_phone, ''), COALESCE(p_city, ''),
    GREATEST(0, COALESCE(p_budget_euro, 0)), GREATEST(1, LEAST(30, COALESCE(p_min_rooms, 1))),
    COALESCE(NULLIF(p_search_transport_mode, ''), 'TRAM'),
    GREATEST(5, LEAST(240, COALESCE(p_max_travel_minutes, 30))),
    COALESCE(p_horizon, ''), COALESCE(p_property_title, ''), COALESCE(p_notes, ''),
    true, now(), 'NEW'
  )
  RETURNING id, public_inbound_leads.agency_id, public_inbound_leads.crm_contact_id, public_inbound_leads.created_at
  INTO v_lead_id, v_agency_id, v_contact_id, v_created_at;

  RETURN QUERY SELECT v_lead_id, v_agency_id, v_contact_id, v_created_at;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp;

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
        'monty_auth_lookup_login',
        'monty_auth_claim_invite',
        'monty_auth_register_agency',
        'monty_auth_register_client',
        'monty_submit_public_lead'
      )
  LOOP
    EXECUTE format('ALTER FUNCTION %s OWNER TO monty_auth', v_sig);
    EXECUTE format('REVOKE ALL ON FUNCTION %s FROM PUBLIC', v_sig);
    EXECUTE format('GRANT EXECUTE ON FUNCTION %s TO monty_app, monty_service', v_sig);
  END LOOP;
END $$;

ALTER FUNCTION monty_current_role_rank() OWNER TO monty_auth;
REVOKE ALL ON FUNCTION monty_current_role_rank() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION monty_current_role_rank() TO monty_app, monty_service;
REVOKE ALL ON FUNCTION monty_role_rank_for_policy() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION monty_role_rank_for_policy() TO monty_app, monty_service;

-- Le rôle applicatif n'a plus besoin de lire le secret : la colonne est un hash.
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO monty_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO monty_app;
GRANT ALL ON ALL TABLES IN SCHEMA public TO monty_service, monty_auth;
