-- 0031 — toutes les politiques tenant utilisent le contexte RLS HMAC signé.
-- Les anciennes policies 0005/0006/0007/0010/0011 lisaient directement
-- app.current_agency_id : un rôle SQL pouvait donc falsifier l'agence malgré 0023.
-- On conserve le même périmètre métier, mais la source d'identité devient
-- exclusivement public.monty_current_agency_id() (payload HMAC vérifié).
--
-- Migration forward-only : le downgrade réintroduirait des GUC non signés.

ALTER TABLE public.agent_execution_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.agent_execution_logs FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_agent_logs ON public.agent_execution_logs;
CREATE POLICY tenant_isolation_agent_logs ON public.agent_execution_logs
    FOR ALL
    USING (agency_id = public.monty_current_agency_id())
    WITH CHECK (agency_id = public.monty_current_agency_id());

ALTER TABLE public.scout_proposals ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scout_proposals FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_scout_proposals ON public.scout_proposals;
CREATE POLICY tenant_isolation_scout_proposals ON public.scout_proposals
    FOR ALL
    USING (agency_id = public.monty_current_agency_id())
    WITH CHECK (agency_id = public.monty_current_agency_id());

ALTER TABLE public.pre_etat_date_dossiers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.pre_etat_date_dossiers FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_pre_etat ON public.pre_etat_date_dossiers;
CREATE POLICY tenant_isolation_pre_etat ON public.pre_etat_date_dossiers
    FOR ALL
    USING (agency_id = public.monty_current_agency_id())
    WITH CHECK (agency_id = public.monty_current_agency_id());

ALTER TABLE public.authorized_listing_feeds ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.authorized_listing_feeds FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_authorized_feeds ON public.authorized_listing_feeds;
CREATE POLICY tenant_isolation_authorized_feeds ON public.authorized_listing_feeds
    FOR ALL
    USING (agency_id = public.monty_current_agency_id())
    WITH CHECK (agency_id = public.monty_current_agency_id());

ALTER TABLE public.authorized_feed_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.authorized_feed_items FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation_authorized_feed_items ON public.authorized_feed_items;
CREATE POLICY tenant_isolation_authorized_feed_items ON public.authorized_feed_items
    FOR ALL
    USING (agency_id = public.monty_current_agency_id())
    WITH CHECK (agency_id = public.monty_current_agency_id());

ALTER TABLE public.monty_ai_memories ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.monty_ai_memories FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS monty_ai_memories_tenant_rls ON public.monty_ai_memories;
CREATE POLICY monty_ai_memories_tenant_rls ON public.monty_ai_memories
    FOR ALL
    USING (agency_id = public.monty_current_agency_id())
    WITH CHECK (agency_id = public.monty_current_agency_id());

ALTER TABLE public.monty_ai_conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.monty_ai_conversations FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS monty_ai_conversations_tenant_rls ON public.monty_ai_conversations;
CREATE POLICY monty_ai_conversations_tenant_rls ON public.monty_ai_conversations
    FOR ALL
    USING (agency_id = public.monty_current_agency_id())
    WITH CHECK (agency_id = public.monty_current_agency_id());

ALTER TABLE public.monty_ai_pending_actions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.monty_ai_pending_actions FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS monty_ai_pending_actions_tenant_rls ON public.monty_ai_pending_actions;
CREATE POLICY monty_ai_pending_actions_tenant_rls ON public.monty_ai_pending_actions
    FOR ALL
    USING (agency_id = public.monty_current_agency_id())
    WITH CHECK (agency_id = public.monty_current_agency_id());

ALTER TABLE public.monty_ai_audit_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.monty_ai_audit_events FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS monty_ai_audit_events_tenant_rls ON public.monty_ai_audit_events;
CREATE POLICY monty_ai_audit_events_tenant_rls ON public.monty_ai_audit_events
    FOR ALL
    USING (agency_id = public.monty_current_agency_id())
    WITH CHECK (agency_id = public.monty_current_agency_id());

ALTER TABLE public.agency_module_flags ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.agency_module_flags FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS agency_module_flags_tenant_rls ON public.agency_module_flags;
CREATE POLICY agency_module_flags_tenant_rls ON public.agency_module_flags
    FOR ALL
    USING (agency_id = public.monty_current_agency_id())
    WITH CHECK (agency_id = public.monty_current_agency_id());

ALTER TABLE public.lead_keyword_rules ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.lead_keyword_rules FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS lead_keyword_rules_tenant_rls ON public.lead_keyword_rules;
CREATE POLICY lead_keyword_rules_tenant_rls ON public.lead_keyword_rules
    FOR ALL
    USING (agency_id = public.monty_current_agency_id())
    WITH CHECK (agency_id = public.monty_current_agency_id());

ALTER TABLE public.monty_price_index_configs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.monty_price_index_configs FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS monty_price_index_configs_tenant_rls ON public.monty_price_index_configs;
CREATE POLICY monty_price_index_configs_tenant_rls ON public.monty_price_index_configs
    FOR ALL
    USING (agency_id = public.monty_current_agency_id())
    WITH CHECK (agency_id = public.monty_current_agency_id());

ALTER TABLE public.monty_price_index_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.monty_price_index_history FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS monty_price_index_history_tenant_rls ON public.monty_price_index_history;
CREATE POLICY monty_price_index_history_tenant_rls ON public.monty_price_index_history
    FOR ALL
    USING (agency_id = public.monty_current_agency_id())
    WITH CHECK (agency_id = public.monty_current_agency_id());
