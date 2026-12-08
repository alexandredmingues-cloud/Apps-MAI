-- 0037 — public client tenant and signed-context document notification.
--
-- A self-registered BUYER/SELLER must never be attached to the first business
-- agency found in its country. Independent clients now belong to an explicit
-- system tenant, one per supported country. Those tenants are flagged with
-- `is_public_client_tenant` and are excluded from public lead routing.
--
-- The document notification RPC also stops trusting caller-supplied agency/user
-- identifiers: they must match the signed RLS context and the document owner.

ALTER TABLE public.agencies
  ADD COLUMN IF NOT EXISTS is_public_client_tenant boolean NOT NULL DEFAULT false;

INSERT INTO public.agencies (
  id, name, slug, city, country_code, default_locale, currency_code,
  plan_code, subscription_status, seat_limit, is_public_client_tenant
)
SELECT
  '00000000-0000-0000-0000-0000000000c1'::uuid,
  'MON-AGENT Particuliers France',
  'mon-agent-particuliers-fr',
  'Lyon',
  'FR',
  'fr-FR',
  'EUR',
  'INDIVIDUAL',
  'ACTIVE',
  500,
  true
WHERE NOT EXISTS (
  SELECT 1 FROM public.agencies
  WHERE id = '00000000-0000-0000-0000-0000000000c1'::uuid
);

INSERT INTO public.agencies (
  id, name, slug, city, country_code, default_locale, currency_code,
  plan_code, subscription_status, seat_limit, is_public_client_tenant
)
SELECT
  '00000000-0000-0000-0000-0000000000c2'::uuid,
  'MON-AGENT Particuliers Portugal',
  'mon-agent-particuliers-pt',
  'Lisboa',
  'PT',
  'pt-PT',
  'EUR',
  'INDIVIDUAL',
  'ACTIVE',
  500,
  true
WHERE NOT EXISTS (
  SELECT 1 FROM public.agencies
  WHERE id = '00000000-0000-0000-0000-0000000000c2'::uuid
);

-- A client registration creates an independent account in the public tenant.
-- It never inspects or joins a business agency.
CREATE OR REPLACE FUNCTION public.monty_auth_register_client(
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
  v_country varchar(2);
BEGIN
  v_clean_role := upper(trim(COALESCE(p_role, 'BUYER')));
  IF v_clean_role NOT IN ('BUYER', 'SELLER') THEN
    RAISE EXCEPTION 'Rôle client autorisé uniquement : BUYER ou SELLER.'
      USING ERRCODE = '22023';
  END IF;

  v_country := upper(COALESCE(NULLIF(trim(p_country_code), ''), 'FR'));
  v_aid := CASE
    WHEN v_country = 'PT' THEN '00000000-0000-0000-0000-0000000000c2'::uuid
    ELSE '00000000-0000-0000-0000-0000000000c1'::uuid
  END;

  SELECT a.name INTO v_aname
  FROM public.agencies AS a
  WHERE a.id = v_aid AND a.is_public_client_tenant;

  IF v_aname IS NULL THEN
    RAISE EXCEPTION 'Tenant public MON-AGENT introuvable pour le pays %.', v_country
      USING ERRCODE = '55000';
  END IF;

  INSERT INTO public.users (email, password_hash, display_name)
  VALUES (p_email, p_password_hash, p_display_name)
  RETURNING id INTO v_uid;

  INSERT INTO public.agency_memberships (agency_id, user_id, role, status)
  VALUES (v_aid, v_uid, v_clean_role, 'ACTIVE');

  RETURN QUERY SELECT v_uid, v_aid, v_aname, v_clean_role;
END;
$$ LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public, pg_temp;

ALTER FUNCTION public.monty_auth_register_client(citext, text, varchar, varchar, varchar)
  OWNER TO monty_auth;
REVOKE ALL ON FUNCTION public.monty_auth_register_client(citext, text, varchar, varchar, varchar)
  FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.monty_auth_register_client(citext, text, varchar, varchar, varchar)
  TO monty_app, monty_service;

-- New Firebase clients also land in the public tenant. Existing identities keep
-- their current active membership and are never re-routed implicitly.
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
  v_country varchar(2);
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

  v_country := upper(COALESCE(NULLIF(trim(p_country_code), ''), 'FR'));
  v_aid := CASE
    WHEN v_country = 'PT' THEN '00000000-0000-0000-0000-0000000000c2'::uuid
    ELSE '00000000-0000-0000-0000-0000000000c1'::uuid
  END;

  SELECT a.name INTO v_aname
  FROM public.agencies AS a
  WHERE a.id = v_aid AND a.is_public_client_tenant;

  IF v_aname IS NULL THEN
    RAISE EXCEPTION 'Tenant public MON-AGENT introuvable pour le pays %.', v_country
      USING ERRCODE = '55000';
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

-- The notification RPC is SECURITY DEFINER. It must not let a caller choose
-- another tenant or another user's document.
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
  v_ctx_agency uuid := public.monty_current_agency_id();
  v_ctx_user uuid := public.monty_current_user_id();
BEGIN
  IF v_ctx_agency IS NULL OR v_ctx_user IS NULL THEN
    RAISE EXCEPTION 'Document notification refused: missing signed tenant context'
      USING ERRCODE = '42501';
  END IF;

  IF p_agency_id IS DISTINCT FROM v_ctx_agency
     OR p_user_id IS DISTINCT FROM v_ctx_user THEN
    RAISE EXCEPTION 'Document notification refused: context mismatch'
      USING ERRCODE = '42501';
  END IF;

  IF NOT EXISTS (
    SELECT 1
    FROM public.client_documents AS d
    WHERE d.id::text = p_document_id
      AND d.agency_id = p_agency_id
      AND d.owner_user_id = p_user_id
  ) THEN
    RAISE EXCEPTION 'Document notification refused: document not owned by caller'
      USING ERRCODE = '42501';
  END IF;

  IF NOT EXISTS (
    SELECT 1
    FROM public.agency_memberships AS m
    JOIN public.users AS u ON u.id = m.user_id
    WHERE m.agency_id = p_agency_id
      AND m.user_id = p_user_id
      AND m.status = 'ACTIVE'
      AND u.is_active
  ) THEN
    RAISE EXCEPTION 'Document notification refused: inactive membership'
      USING ERRCODE = '42501';
  END IF;

  INSERT INTO public.agency_notifications (
    agency_id, event_type, severity, title, detail, link_section, target_id
  ) VALUES (
    p_agency_id,
    'CLIENT_DOCUMENT_UPLOADED',
    'INFO',
    left('Nouvelle pièce client déposée : ' || COALESCE(p_title, ''), 200),
    left('Fichier ' || COALESCE(p_file_name, ''), 280),
    'documents',
    COALESCE(p_document_id, '')
  );
END;
$$;

ALTER FUNCTION public.monty_client_document_notify(uuid, uuid, text, text, text)
  OWNER TO monty_auth;
REVOKE ALL ON FUNCTION public.monty_client_document_notify(uuid, uuid, text, text, text)
  FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.monty_client_document_notify(uuid, uuid, text, text, text)
  TO monty_app, monty_service;

-- Public leads must never be routed to the public client tenant. If no agency
-- is supplied, the historical first-business-agency routing is preserved.
CREATE OR REPLACE FUNCTION public.monty_submit_public_lead(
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
    SELECT id INTO v_agency_id
    FROM public.agencies
    WHERE id = p_agency_id AND is_public_client_tenant = false;
    IF v_agency_id IS NULL THEN
      RAISE EXCEPTION 'Agence cible inconnue ou non habilitée.'
        USING ERRCODE = '22023';
    END IF;
  END IF;

  IF v_agency_id IS NULL THEN
    SELECT id INTO v_agency_id
    FROM public.agencies
    WHERE country_code = COALESCE(NULLIF(p_country_code, ''), 'FR')
      AND is_public_client_tenant = false
    ORDER BY public.agencies.created_at ASC
    LIMIT 1;
  END IF;
  IF v_agency_id IS NULL THEN
    SELECT id INTO v_agency_id
    FROM public.agencies
    WHERE is_public_client_tenant = false
    ORDER BY public.agencies.created_at ASC
    LIMIT 1;
  END IF;

  v_display_name := COALESCE(NULLIF(trim(p_full_name), ''), split_part(p_email::text, '@', 1), 'Prospect Web');
  v_contact_role := CASE WHEN p_lead_kind = 'SELLER_VALUATION' THEN 'SELLER' ELSE 'BUYER' END;
  v_phone_last9 := right(regexp_replace(COALESCE(p_phone, ''), '[^0-9]', '', 'g'), 9);

  IF v_agency_id IS NOT NULL THEN
    SELECT user_id INTO v_user_id
    FROM public.agency_memberships
    WHERE agency_memberships.agency_id = v_agency_id AND status = 'ACTIVE'
    ORDER BY CASE role WHEN 'DIRECTOR' THEN 1 WHEN 'ADMIN' THEN 2 WHEN 'AGENT' THEN 3 ELSE 4 END, agency_memberships.created_at ASC
    LIMIT 1;

    IF v_user_id IS NOT NULL THEN
      INSERT INTO public.crm_contacts (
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

      INSERT INTO public.follow_up_tasks (
        agency_id, contact_id, created_by_user_id, assigned_to_user_id,
        title, contact_name, reason, channel, due_at, priority, status, auto_generated
      ) VALUES (
        v_agency_id, v_contact_id, v_user_id, v_user_id,
        left(v_task_title, 200), v_display_name,
        left(COALESCE(NULLIF(p_notes, ''), 'Demande entrante depuis le site public Monty (' || COALESCE(p_city, '') || ').'), 400),
        'Email', now() + INTERVAL '4 hours', 'HIGH', 'OPEN', true
      );

      INSERT INTO public.agency_notifications (
        agency_id, event_type, severity, title, detail, link_section, target_id
      ) VALUES (
        v_agency_id, 'PUBLIC_LEAD_RECEIVED', 'HIGH',
        left(v_task_title, 200),
        left(v_display_name || ' (' || COALESCE(p_city, '') || ') — ' || COALESCE(NULLIF(p_notes, ''), 'Nouveau contact web RGPD'), 300),
        'crm', v_contact_id::text
      );
    END IF;
  END IF;

  INSERT INTO public.public_inbound_leads (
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
$$ LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public, pg_temp;

ALTER FUNCTION public.monty_submit_public_lead(
  uuid, varchar, varchar, varchar, citext, varchar, varchar, bigint, integer,
  varchar, integer, varchar, varchar, text, boolean
) OWNER TO monty_auth;
REVOKE ALL ON FUNCTION public.monty_submit_public_lead(
  uuid, varchar, varchar, varchar, citext, varchar, varchar, bigint, integer,
  varchar, integer, varchar, varchar, text, boolean
) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.monty_submit_public_lead(
  uuid, varchar, varchar, varchar, citext, varchar, varchar, bigint, integer,
  varchar, integer, varchar, varchar, text, boolean
) TO monty_app, monty_service;
