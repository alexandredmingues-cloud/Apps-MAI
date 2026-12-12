-- 0032 — notification de dépôt documentaire par un compte portail.
-- Le rôle BUYER/SELLER ne peut pas insérer directement dans agency_notifications
-- (policy RLS réservée aux rôles agence). Cette RPC SECURITY DEFINER vérifie
-- l'appartenance active puis écrit la notification côté agence.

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
BEGIN
  IF NOT EXISTS (
    SELECT 1
    FROM agency_memberships AS m
    JOIN users AS u ON u.id = m.user_id
    WHERE m.agency_id = p_agency_id
      AND m.user_id = p_user_id
      AND m.status = 'ACTIVE'
      AND u.is_active
  ) THEN
    RAISE EXCEPTION 'Document notification refused: inactive membership'
      USING ERRCODE = '42501';
  END IF;

  INSERT INTO agency_notifications (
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

ALTER FUNCTION public.monty_client_document_notify(uuid, uuid, text, text, text) OWNER TO monty_auth;
REVOKE ALL ON FUNCTION public.monty_client_document_notify(uuid, uuid, text, text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.monty_client_document_notify(uuid, uuid, text, text, text) TO monty_app, monty_service;
