-- 0039 — explicit platform-admin assignment of neutral public leads.
-- Neutral leads (agency_id IS NULL) must never be routed implicitly. A platform
-- administrator can assign one to an agency that explicitly accepts public leads.
CREATE OR REPLACE FUNCTION public.monty_assign_neutral_public_lead(
  p_lead_id uuid,
  p_agency_id uuid,
  p_actor_user_id uuid
) RETURNS TABLE(
  assigned_lead_id uuid,
  assigned_agency_id uuid,
  assigned_contact_id uuid
) AS $$
DECLARE
  v_lead public.public_inbound_leads%ROWTYPE;
  v_user_id uuid;
  v_contact_id uuid;
  v_phone_last9 varchar(12);
  v_contact_role varchar(40);
  v_task_title varchar(200);
BEGIN
  SELECT * INTO v_lead
  FROM public.public_inbound_leads
  WHERE id = p_lead_id
  FOR UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Demande publique introuvable.' USING ERRCODE = 'P0002';
  END IF;
  IF v_lead.agency_id IS NOT NULL THEN
    RAISE EXCEPTION 'Demande publique déjà attribuée.' USING ERRCODE = '22023';
  END IF;
  IF v_lead.status NOT IN ('NEW', 'CONTACTED') THEN
    RAISE EXCEPTION 'Demande publique non attribuable dans son état actuel.' USING ERRCODE = '22023';
  END IF;

  PERFORM 1
  FROM public.agencies AS a
  WHERE a.id = p_agency_id
    AND a.is_public_client_tenant = false
    AND a.accepts_public_leads = true
    AND a.subscription_status <> 'CANCELED';
  IF NOT FOUND THEN
    RAISE EXCEPTION 'Agence cible inconnue ou non habilitée à recevoir des prospects publics.'
      USING ERRCODE = '22023';
  END IF;

  SELECT m.user_id INTO v_user_id
  FROM public.agency_memberships AS m
  WHERE m.agency_id = p_agency_id AND m.status = 'ACTIVE'
  ORDER BY CASE m.role WHEN 'DIRECTOR' THEN 1 WHEN 'ADMIN' THEN 2 WHEN 'AGENT' THEN 3 ELSE 4 END,
           m.created_at ASC
  LIMIT 1;
  IF v_user_id IS NULL THEN
    RAISE EXCEPTION 'Agence cible sans membre actif.' USING ERRCODE = '22023';
  END IF;

  v_contact_role := CASE WHEN v_lead.lead_kind = 'SELLER_VALUATION' THEN 'SELLER' ELSE 'BUYER' END;
  v_phone_last9 := right(regexp_replace(COALESCE(v_lead.phone, ''), '[^0-9]', '', 'g'), 9);

  INSERT INTO public.crm_contacts (
    agency_id, created_by_user_id, assigned_to_user_id,
    full_name, email, phone, phone_normalized_last9,
    contact_type, status, priority, source, country_code,
    budget_max, sector, desired_rooms_min, project_timeline,
    rgpd_consent_granted, rgpd_consent_date, rgpd_legal_basis, rgpd_retention_until
  ) VALUES (
    p_agency_id, v_user_id, v_user_id,
    v_lead.full_name, v_lead.email, v_lead.phone, v_phone_last9,
    v_contact_role, 'Nouveau', 'Élevé', 'Site Web Monty', v_lead.country_code,
    GREATEST(0, v_lead.budget_euro), v_lead.city,
    GREATEST(1, v_lead.min_rooms), v_lead.horizon,
    true, v_lead.rgpd_consent_at::date, 'Consentement explicite (Art. 6.1.a)',
    (v_lead.rgpd_consent_at::date + INTERVAL '36 months')::date
  )
  RETURNING id INTO v_contact_id;

  v_task_title := CASE
    WHEN v_lead.lead_kind = 'SELLER_VALUATION' THEN 'Avis conseiller vendeur — ' || v_lead.full_name
    WHEN v_lead.lead_kind = 'SEARCH_ALERT' THEN 'Alerte recherche acquéreur — ' || v_lead.full_name
    WHEN v_lead.lead_kind = 'VISIT_REQUEST' THEN 'Demande RDV visite — ' || COALESCE(NULLIF(v_lead.property_title, ''), v_lead.full_name)
    ELSE 'Recherche guidée acquéreur — ' || v_lead.full_name
  END;

  INSERT INTO public.follow_up_tasks (
    agency_id, contact_id, created_by_user_id, assigned_to_user_id,
    title, contact_name, reason, channel, due_at, priority, status, auto_generated
  ) VALUES (
    p_agency_id, v_contact_id, v_user_id, v_user_id,
    left(v_task_title, 200), v_lead.full_name,
    left(COALESCE(NULLIF(v_lead.notes, ''), 'Demande entrante depuis le site public Monty (' || COALESCE(v_lead.city, '') || ').'), 400),
    'Email', now() + INTERVAL '4 hours', 'HIGH', 'OPEN', true
  );

  INSERT INTO public.agency_notifications (
    agency_id, event_type, severity, title, detail, link_section, target_id
  ) VALUES (
    p_agency_id, 'PUBLIC_LEAD_RECEIVED', 'HIGH',
    left(v_task_title, 200),
    left(v_lead.full_name || ' (' || COALESCE(v_lead.city, '') || ') — ' || COALESCE(NULLIF(v_lead.notes, ''), 'Nouveau contact web RGPD'), 300),
    'crm', v_contact_id::text
  );

  INSERT INTO public.audit_logs (
    agency_id, actor_user_id, actor_role, action_type, target_type, target_id, detail
  ) VALUES (
    p_agency_id, p_actor_user_id, 'PLATFORM_ADMIN', 'PUBLIC_LEAD_ASSIGNED',
    'PUBLIC_INBOUND_LEAD', p_lead_id::text,
    left('Attribution explicite de la demande publique à l''agence ' || p_agency_id::text, 400)
  );

  UPDATE public.public_inbound_leads
  SET agency_id = p_agency_id,
      crm_contact_id = v_contact_id,
      updated_at = now()
  WHERE id = p_lead_id;

  RETURN QUERY SELECT p_lead_id, p_agency_id, v_contact_id;
END;
$$ LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public, pg_temp;

ALTER FUNCTION public.monty_assign_neutral_public_lead(uuid, uuid, uuid) OWNER TO monty_auth;
REVOKE ALL ON FUNCTION public.monty_assign_neutral_public_lead(uuid, uuid, uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.monty_assign_neutral_public_lead(uuid, uuid, uuid) TO monty_service;
