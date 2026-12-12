-- 0038 — fail-closed public lead routing.
-- Agencies must explicitly opt in before anonymous forms can route leads to their CRM.
ALTER TABLE public.agencies
  ADD COLUMN IF NOT EXISTS accepts_public_leads boolean NOT NULL DEFAULT false;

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

  -- Public routing is opt-in per agency. A missing agency stays in the
  -- neutral public inbound queue; never guess a business tenant.
  IF p_agency_id IS NOT NULL THEN
    SELECT a.id INTO v_agency_id
    FROM public.agencies AS a
    WHERE a.id = p_agency_id
      AND a.is_public_client_tenant = false
      AND a.accepts_public_leads = true
      AND a.subscription_status <> 'CANCELED';
    IF v_agency_id IS NULL THEN
      RAISE EXCEPTION 'Agence cible inconnue ou non habilitée à recevoir des prospects publics.'
        USING ERRCODE = '22023';
    END IF;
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
