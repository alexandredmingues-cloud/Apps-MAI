-- 0041 — A-35 : le partage agence-large exige un rôle staff PERSISTÉ et ACTIF.
--
-- Contexte. La migration 0040 a fait dépendre du rang effectif persisté les deux policies
-- `tenant_isolation_client_favorites` (0009) et `tenant_isolation_ai_usage` (0001). Elle
-- laissait 18 autres policies tenant filtrer le partage agence-large sur le seul rôle
-- SIGNÉ du jeton (`monty_current_role()`), donc un jeton DIRECTOR émis avant une
-- rétrogradation persistée (DIRECTOR -> BUYER, adhésion SUSPENDED ou supprimée)
-- conservait la lecture agence-large jusqu'à l'expiration du jeton (TTL 3600 s).
--
-- Correctif. On n'élargit RIEN : chaque porte de rôle staff existante reçoit un CONJONCTIF
-- supplémentaire, `monty_persisted_role() = ANY (<même liste>)`, où
-- `monty_persisted_role()` rend le rôle de l'adhésion ACTIVE persistée pour
-- (utilisateur, agence) du contexte signé, ou NULL. La porte d'origine est conservée :
-- le privilège effectif est l'INTERSECTION du rôle signé et du rôle persisté.
--   * aucun rôle nouveau n'est admis (le rang 10 est ambigu : ASSISTANT est staff,
--     BUYER/SELLER ne le sont pas, donc un seuil de rang ne conviendrait pas) ;
--   * aucune branche portail n'est touchée : `monty_current_role() = 'BUYER'`,
--     `= 'SELLER'`, `= 'ANONYMOUS'` restent adossées à l'identité (`monty_current_user_id()`)
--     et ne dépendent pas de l'appartenance ;
--   * le chemin `monty_is_super_admin()` (rôle plateforme signé) reste inchangé.
--
-- Policies FOR ALL sans WITH CHECK : le USING sert aussi de WITH CHECK, donc le
-- resserrement vaut pour les écritures autant que pour les lectures.
--
-- Hors périmètre, inchangé et documenté : `properties.public_marketplace_read_published`
-- (ANONYMOUS) et les policies `news_articles` / `news_sources`, qui ne portent pas
-- d'agence et restent adossées au rôle signé.
--
-- Migration additive et idempotente : aucune table, colonne, donnée ni privilège modifié ;
-- seules les 18 policies tenant sont redéfinies et une fonction de lecture est ajoutée.

-- -----------------------------------------------------------------------------
-- 1. Helper : rôle staff réellement persisté (adhésion ACTIVE) du contexte signé.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.monty_persisted_role() RETURNS text AS $$
  SELECT upper(m.role)
  FROM public.agency_memberships m
  WHERE m.user_id = public.monty_current_user_id()
    AND m.agency_id = public.monty_current_agency_id()
    AND m.status = 'ACTIVE'
    AND upper(m.role) <> 'SUPER_ADMIN'
  LIMIT 1;
$$ LANGUAGE sql STABLE SECURITY DEFINER
   SET search_path = 'pg_catalog', 'public', 'monty_private', 'extensions', 'pg_temp';

ALTER FUNCTION public.monty_persisted_role() OWNER TO monty_auth;
REVOKE ALL ON FUNCTION public.monty_persisted_role() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.monty_persisted_role() TO monty_app, monty_service;

-- -----------------------------------------------------------------------------
-- 2. Les 18 policies tenant : la porte staff exige aussi le rôle persisté.
-- -----------------------------------------------------------------------------

-- advisor_private_notes : 2 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_private_notes ON advisor_private_notes;
CREATE POLICY tenant_isolation_private_notes ON advisor_private_notes FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text]))) AND (((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text]))) OR (author_user_id = monty_current_user_id())))));

-- agency_feature_flags : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_agency_feature_flags ON agency_feature_flags;
CREATE POLICY tenant_isolation_agency_feature_flags ON agency_feature_flags FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]))))));

-- agency_notary_contacts : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_agency_notary_contacts ON agency_notary_contacts;
CREATE POLICY tenant_isolation_agency_notary_contacts ON agency_notary_contacts FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]))))));

-- agency_notifications : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_agency_notifications ON agency_notifications;
CREATE POLICY tenant_isolation_agency_notifications ON agency_notifications FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]))))));

-- audit_logs : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_audit_logs ON audit_logs;
CREATE POLICY tenant_isolation_audit_logs ON audit_logs FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text]))))));

-- buyer_dossiers : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_buyer_dossiers ON buyer_dossiers;
CREATE POLICY tenant_isolation_buyer_dossiers ON buyer_dossiers FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]))) OR ((monty_current_role() = 'BUYER'::text) AND (portal_user_id = monty_current_user_id()))))));

-- client_documents : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_client_documents ON client_documents;
CREATE POLICY tenant_isolation_client_documents ON client_documents FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((owner_user_id = monty_current_user_id()) OR ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])))))));

-- contact_exchanges : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_exchanges ON contact_exchanges;
CREATE POLICY tenant_isolation_exchanges ON contact_exchanges FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]))))));

-- crm_contacts : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_crm_contacts ON crm_contacts;
CREATE POLICY tenant_isolation_crm_contacts ON crm_contacts FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]))))));

-- dvf_valuations : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_dvf ON dvf_valuations;
CREATE POLICY tenant_isolation_dvf ON dvf_valuations FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text]))))));

-- follow_up_tasks : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_tasks ON follow_up_tasks;
CREATE POLICY tenant_isolation_tasks ON follow_up_tasks FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]))))));

-- notary_transmissions : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_notary_transmissions ON notary_transmissions;
CREATE POLICY tenant_isolation_notary_transmissions ON notary_transmissions FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]))))));

-- offers : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_offers ON offers;
CREATE POLICY tenant_isolation_offers ON offers FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text]))) OR (EXISTS ( SELECT 1
   FROM buyer_dossiers b
  WHERE ((b.id = offers.buyer_dossier_id) AND (b.portal_user_id = monty_current_user_id())))) OR (EXISTS ( SELECT 1
   FROM properties p
  WHERE ((p.id = offers.property_id) AND (p.seller_user_id = monty_current_user_id()))))))));

-- properties : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_properties ON properties;
CREATE POLICY tenant_isolation_properties ON properties FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]))) OR ((monty_current_role() = 'BUYER'::text) AND ((publication_status)::text = 'PUBLIEE'::text)) OR ((monty_current_role() = 'SELLER'::text) AND (seller_user_id = monty_current_user_id()))))));

-- public_inbound_leads : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_public_inbound_leads ON public_inbound_leads;
CREATE POLICY tenant_isolation_public_inbound_leads ON public_inbound_leads FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]))))));

-- seller_documents : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_seller_docs ON seller_documents;
CREATE POLICY tenant_isolation_seller_docs ON seller_documents FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]))) OR (EXISTS ( SELECT 1
   FROM seller_dossiers sd
  WHERE ((sd.id = seller_documents.seller_dossier_id) AND (sd.seller_user_id = monty_current_user_id()))))))));

-- seller_dossiers : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_seller_dossiers ON seller_dossiers;
CREATE POLICY tenant_isolation_seller_dossiers ON seller_dossiers FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]))) OR ((monty_current_role() = 'SELLER'::text) AND (seller_user_id = monty_current_user_id()))))));

-- visits : 1 porte(s) de role staff
DROP POLICY IF EXISTS tenant_isolation_visits ON visits;
CREATE POLICY tenant_isolation_visits ON visits FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]) AND monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]))) OR ((monty_current_role() = 'BUYER'::text) AND (shared_with_client = true) AND (EXISTS ( SELECT 1
   FROM buyer_dossiers b
  WHERE ((b.id = visits.buyer_dossier_id) AND (b.portal_user_id = monty_current_user_id()))))) OR ((monty_current_role() = 'SELLER'::text) AND (shared_with_client = true) AND (EXISTS ( SELECT 1
   FROM properties p
  WHERE ((p.id = visits.property_id) AND (p.seller_user_id = monty_current_user_id())))))))));
