"""0041 — A-35 : le partage agence-large exige un rôle staff persisté et ACTIF."""

from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0041_persisted_role_tenant"
down_revision = "0040_demotion_rank_revocation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute((Path(__file__).with_suffix(".sql")).read_text(encoding="utf-8"))


# Restaure les 18 définitions d'origine (état 0040) : la porte staff ne dépend plus que
# du rôle signé. Les expressions sont celles de `pg_policies` au moment de l'écriture.
_DOWNGRADE_SQL = """\
DROP POLICY IF EXISTS tenant_isolation_private_notes ON advisor_private_notes;
CREATE POLICY tenant_isolation_private_notes ON advisor_private_notes FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])) OR (author_user_id = monty_current_user_id())))));

DROP POLICY IF EXISTS tenant_isolation_agency_feature_flags ON agency_feature_flags;
CREATE POLICY tenant_isolation_agency_feature_flags ON agency_feature_flags FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])))));

DROP POLICY IF EXISTS tenant_isolation_agency_notary_contacts ON agency_notary_contacts;
CREATE POLICY tenant_isolation_agency_notary_contacts ON agency_notary_contacts FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])))));

DROP POLICY IF EXISTS tenant_isolation_agency_notifications ON agency_notifications;
CREATE POLICY tenant_isolation_agency_notifications ON agency_notifications FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])))));

DROP POLICY IF EXISTS tenant_isolation_audit_logs ON audit_logs;
CREATE POLICY tenant_isolation_audit_logs ON audit_logs FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])))));

DROP POLICY IF EXISTS tenant_isolation_buyer_dossiers ON buyer_dossiers;
CREATE POLICY tenant_isolation_buyer_dossiers ON buyer_dossiers FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])) OR ((monty_current_role() = 'BUYER'::text) AND (portal_user_id = monty_current_user_id()))))));

DROP POLICY IF EXISTS tenant_isolation_client_documents ON client_documents;
CREATE POLICY tenant_isolation_client_documents ON client_documents FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((owner_user_id = monty_current_user_id()) OR (monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text]))))));

DROP POLICY IF EXISTS tenant_isolation_exchanges ON contact_exchanges;
CREATE POLICY tenant_isolation_exchanges ON contact_exchanges FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])))));

DROP POLICY IF EXISTS tenant_isolation_crm_contacts ON crm_contacts;
CREATE POLICY tenant_isolation_crm_contacts ON crm_contacts FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])))));

DROP POLICY IF EXISTS tenant_isolation_dvf ON dvf_valuations;
CREATE POLICY tenant_isolation_dvf ON dvf_valuations FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])))));

DROP POLICY IF EXISTS tenant_isolation_tasks ON follow_up_tasks;
CREATE POLICY tenant_isolation_tasks ON follow_up_tasks FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])))));

DROP POLICY IF EXISTS tenant_isolation_notary_transmissions ON notary_transmissions;
CREATE POLICY tenant_isolation_notary_transmissions ON notary_transmissions FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])))));

DROP POLICY IF EXISTS tenant_isolation_offers ON offers;
CREATE POLICY tenant_isolation_offers ON offers FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])) OR (EXISTS ( SELECT 1
   FROM buyer_dossiers b
  WHERE ((b.id = offers.buyer_dossier_id) AND (b.portal_user_id = monty_current_user_id())))) OR (EXISTS ( SELECT 1
   FROM properties p
  WHERE ((p.id = offers.property_id) AND (p.seller_user_id = monty_current_user_id()))))))));

DROP POLICY IF EXISTS tenant_isolation_properties ON properties;
CREATE POLICY tenant_isolation_properties ON properties FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])) OR ((monty_current_role() = 'BUYER'::text) AND ((publication_status)::text = 'PUBLIEE'::text)) OR ((monty_current_role() = 'SELLER'::text) AND (seller_user_id = monty_current_user_id()))))));

DROP POLICY IF EXISTS tenant_isolation_public_inbound_leads ON public_inbound_leads;
CREATE POLICY tenant_isolation_public_inbound_leads ON public_inbound_leads FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND (monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])))));

DROP POLICY IF EXISTS tenant_isolation_seller_docs ON seller_documents;
CREATE POLICY tenant_isolation_seller_docs ON seller_documents FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])) OR (EXISTS ( SELECT 1
   FROM seller_dossiers sd
  WHERE ((sd.id = seller_documents.seller_dossier_id) AND (sd.seller_user_id = monty_current_user_id()))))))));

DROP POLICY IF EXISTS tenant_isolation_seller_dossiers ON seller_dossiers;
CREATE POLICY tenant_isolation_seller_dossiers ON seller_dossiers FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])) OR ((monty_current_role() = 'SELLER'::text) AND (seller_user_id = monty_current_user_id()))))));

DROP POLICY IF EXISTS tenant_isolation_visits ON visits;
CREATE POLICY tenant_isolation_visits ON visits FOR ALL
  USING ((monty_is_super_admin() OR ((agency_id = monty_current_agency_id()) AND ((monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])) OR ((monty_current_role() = 'BUYER'::text) AND (shared_with_client = true) AND (EXISTS ( SELECT 1
   FROM buyer_dossiers b
  WHERE ((b.id = visits.buyer_dossier_id) AND (b.portal_user_id = monty_current_user_id()))))) OR ((monty_current_role() = 'SELLER'::text) AND (shared_with_client = true) AND (EXISTS ( SELECT 1
   FROM properties p
  WHERE ((p.id = visits.property_id) AND (p.seller_user_id = monty_current_user_id())))))))));
"""


def downgrade() -> None:
    op.execute(_DOWNGRADE_SQL)
    op.execute("DROP FUNCTION IF EXISTS public.monty_persisted_role();")
