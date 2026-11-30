-- 0025 — sous-ensemble sûr de #21 0013, sans GUC brut ni policies rnic/seller.
-- Les helpers monty_current_* restent ceux de 0023 (contexte signé).
ALTER TABLE agency_memberships FORCE ROW LEVEL SECURITY;
ALTER TABLE agency_invites FORCE ROW LEVEL SECURITY;
ALTER TABLE news_sources FORCE ROW LEVEL SECURITY;
ALTER TABLE news_articles FORCE ROW LEVEL SECURITY;
ALTER TABLE monty_ai_memories FORCE ROW LEVEL SECURITY;
ALTER TABLE monty_ai_conversations FORCE ROW LEVEL SECURITY;
ALTER TABLE monty_ai_pending_actions FORCE ROW LEVEL SECURITY;
ALTER TABLE monty_ai_audit_events FORCE ROW LEVEL SECURITY;
ALTER TABLE agency_module_flags FORCE ROW LEVEL SECURITY;
ALTER TABLE lead_keyword_rules FORCE ROW LEVEL SECURITY;
ALTER TABLE monty_price_index_configs FORCE ROW LEVEL SECURITY;
ALTER TABLE monty_price_index_history FORCE ROW LEVEL SECURITY;

-- Le portail public ne doit voir que les annonces publiées en session anonyme.
DROP POLICY IF EXISTS public_marketplace_read_published ON properties;
CREATE POLICY public_marketplace_read_published ON properties
  FOR SELECT
  USING (
    publication_status = 'PUBLIEE'
    AND monty_current_agency_id() IS NULL
    AND monty_current_role() = 'ANONYMOUS'
  );
