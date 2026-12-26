-- 0043 — A-37 : les 10 policies tenant restées agence-large exigent une porte de rôle.
--
-- Contexte mesuré (PostgreSQL 17, schéma 0042, rôle monty_app NOSUPERUSER/NOBYPASSRLS).
-- Sur ces 10 tables, la policy unique 0031 se réduisait à
--   USING (agency_id = monty_current_agency_id()) WITH CHECK (même expression)
-- donc un membre portail de l'agence (BUYER, SELLER) et un jeton DIRECTOR émis avant une
-- rétrogradation persistée lisaient ET modifiaient l'agence entière (cf. STATUS cycle 00-92).
-- Les 3 tables Monty AI (conversations, mémoires, audit) ne sont pas concernées : 0042 les a
-- déjà resserrées.
--
-- Principe : ON N'ÉLARGIT RIEN. Chaque policy est resserrée vers le rôle que les routes
-- réellement exposées exigent déjà, en conservant l'intersection rôle SIGNÉ / rôle PERSISTÉ
-- de 0041 (`monty_persisted_role()` rend le rôle de l'adhésion ACTIVE, NULL sinon).
-- Le chemin plateforme `monty_is_super_admin()` est inchangé.
--
-- Matrice appliquée (justifiée par les routes et le RBAC de `app/core/rbac.py`) :
--   * agency_module_flags, monty_price_index_configs
--       - SELECT : tout membre dont l'adhésion est ACTIVE, quel que soit son rôle, parce que
--         `/price-index/evaluate` et la route d'administration des drapeaux lisent la
--         configuration pour tout membre authentifié : un filtre de rôle casserait ces
--         parcours légitimes.
--         `monty_current_agency_id()` n'est qu'un claim SIGNÉ : la lecture exige donc une
--         adhésion persistée ACTIVE (`monty_persisted_role() IS NOT NULL`), sinon un jeton
--         encore valide lit ces deux tables après suspension ou suppression de l'adhésion
--         (A-42, décision D-2026-12-26-01).
--         Chemin SANS `ctx` (`get_active_module_flags` → `list_module_flags(agency_id)`) :
--         le contexte synthétique porte `sub='public-reader'`, que `monty_verified_rls_payload`
--         rejette (UUID attendu) → contexte ANONYME → 0 ligne, donc les valeurs par défaut.
--         Comportement PRÉ-EXISTANT (identique à 0042), non introduit ni corrigé ici.
--       - INSERT/UPDATE/DELETE : DIRECTOR/ADMIN (seuls porteurs de AGENCY_MANAGE).
--   * agent_execution_logs : lecture et supervision DIRECTOR/ADMIN/AGENT (données
--     d'exploitation des agents IA) ; INSERT de SA PROPRE ligne par tout membre ACTIVE
--     (`POST /agents/run` journalise l'exécution de l'appelant, cf. section 4).
--   * authorized_listing_feeds, authorized_feed_items, lead_keyword_rules,
--     pre_etat_date_dossiers, scout_proposals : DIRECTOR/ADMIN/AGENT/ASSISTANT
--     (routes `/leads/keywords` CRM_READ, `/pre-etat-date` PROPERTY_WRITE,
--      feux partenaires PROPERTY_READ, `scout` CRM_READ/CRM_WRITE).
--   * monty_ai_pending_actions : portée utilisateur, comme les tables de 0042.
--       `requested_by_user_id` (varchar(120), sans FK — cf. A-32) est comparé en ::text.
--       Lecture/écriture de ses propres lignes, ou supervision DIRECTOR/ADMIN/AGENT.
--       La branche d'identité exige elle aussi une adhésion ACTIVE : un membre retiré ne
--       conserve pas l'accès à ses propres lignes (A-42).
--   * monty_price_index_history : portée utilisateur sur `evaluated_by`.
--       `/price-index/evaluate` est ouvert à tout membre authentifié et journalise
--       l'évaluation du demandeur : INSERT de sa propre ligne, SELECT de ses propres
--       lignes, DELETE réservé au staff. Aucun UPDATE (journal append-only).
--       Même exigence d'adhésion ACTIVE sur la branche d'identité (A-42).
--
-- Migration additive et idempotente : aucune table, colonne, donnée ni privilège modifié ;
-- seules les policies nommées ci-dessous sont redéfinies.

-- -----------------------------------------------------------------------------
-- 1. Draps de rôle réutilisés (aucune fonction nouvelle).
--    `monty_persisted_role()` est créée par 0041 ; on vérifie sa présence pour échouer tôt.
-- -----------------------------------------------------------------------------
DO $$
BEGIN
  IF to_regprocedure('public.monty_persisted_role()') IS NULL THEN
    RAISE EXCEPTION 'A-37: monty_persisted_role() absente — 0041 doit précéder 0043.';
  END IF;
END
$$;

-- -----------------------------------------------------------------------------
-- 2. agency_module_flags — lecture membre, écriture DIRECTOR/ADMIN.
-- -----------------------------------------------------------------------------
DROP POLICY IF EXISTS agency_module_flags_tenant_rls ON public.agency_module_flags;
DROP POLICY IF EXISTS agency_module_flags_tenant_select ON public.agency_module_flags;
DROP POLICY IF EXISTS agency_module_flags_tenant_write ON public.agency_module_flags;

CREATE POLICY agency_module_flags_tenant_select ON public.agency_module_flags
  FOR SELECT
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_persisted_role() IS NOT NULL
    )
  );

CREATE POLICY agency_module_flags_tenant_write ON public.agency_module_flags
  FOR ALL
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
    )
  )
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
    )
  );

-- -----------------------------------------------------------------------------
-- 3. monty_price_index_configs — lecture membre, écriture DIRECTOR/ADMIN.
-- -----------------------------------------------------------------------------
DROP POLICY IF EXISTS monty_price_index_configs_tenant_rls ON public.monty_price_index_configs;
DROP POLICY IF EXISTS monty_price_index_configs_tenant_select ON public.monty_price_index_configs;
DROP POLICY IF EXISTS monty_price_index_configs_tenant_write ON public.monty_price_index_configs;

CREATE POLICY monty_price_index_configs_tenant_select ON public.monty_price_index_configs
  FOR SELECT
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_persisted_role() IS NOT NULL
    )
  );

CREATE POLICY monty_price_index_configs_tenant_write ON public.monty_price_index_configs
  FOR ALL
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
    )
  )
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
    )
  );

-- -----------------------------------------------------------------------------
-- 4. agent_execution_logs — lecture et supervision DIRECTOR/ADMIN/AGENT,
--    écriture de SA PROPRE ligne par tout membre ACTIVE.
--    `POST /agents/run` est ouvert à tout tenant authentifié et `run_agent` accepte
--    `AI_ASSISTANT_CLIENT`, que `app/core/rbac.py` accorde à BUYER et SELLER : le journal
--    de l'exécution est donc écrit par un membre portail. Sans la branche d'identité
--    ci-dessous, cet INSERT lève 42501 et la route répond 500 (régression mesurée à
--    0043 : 1 ligne à 0042, refus au head). La branche n'ouvre rien : elle épingle
--    `agency_id` ET `actor_user_id` à l'appelant, et exige une adhésion ACTIVE.
-- -----------------------------------------------------------------------------
DROP POLICY IF EXISTS tenant_isolation_agent_logs ON public.agent_execution_logs;
DROP POLICY IF EXISTS agent_execution_logs_tenant_insert_own ON public.agent_execution_logs;
CREATE POLICY tenant_isolation_agent_logs ON public.agent_execution_logs
  FOR ALL
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
    )
  )
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
    )
  );

CREATE POLICY agent_execution_logs_tenant_insert_own ON public.agent_execution_logs
  FOR INSERT
  WITH CHECK (
    agency_id = public.monty_current_agency_id()
    AND actor_user_id = public.monty_current_user_id()
    AND public.monty_persisted_role() IS NOT NULL
  );

-- -----------------------------------------------------------------------------
-- 5. authorized_listing_feeds / authorized_feed_items — staff complet.
-- -----------------------------------------------------------------------------
DROP POLICY IF EXISTS tenant_isolation_authorized_feeds ON public.authorized_listing_feeds;
CREATE POLICY tenant_isolation_authorized_feeds ON public.authorized_listing_feeds
  FOR ALL
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
    )
  )
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
    )
  );

DROP POLICY IF EXISTS tenant_isolation_authorized_feed_items ON public.authorized_feed_items;
CREATE POLICY tenant_isolation_authorized_feed_items ON public.authorized_feed_items
  FOR ALL
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
    )
  )
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
    )
  );

-- -----------------------------------------------------------------------------
-- 6. lead_keyword_rules — staff complet.
-- -----------------------------------------------------------------------------
DROP POLICY IF EXISTS lead_keyword_rules_tenant_rls ON public.lead_keyword_rules;
CREATE POLICY lead_keyword_rules_tenant_rls ON public.lead_keyword_rules
  FOR ALL
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
    )
  )
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
    )
  );

-- -----------------------------------------------------------------------------
-- 7. pre_etat_date_dossiers — staff complet.
-- -----------------------------------------------------------------------------
DROP POLICY IF EXISTS tenant_isolation_pre_etat ON public.pre_etat_date_dossiers;
CREATE POLICY tenant_isolation_pre_etat ON public.pre_etat_date_dossiers
  FOR ALL
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
    )
  )
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
    )
  );

-- -----------------------------------------------------------------------------
-- 8. scout_proposals — staff complet.
-- -----------------------------------------------------------------------------
DROP POLICY IF EXISTS tenant_isolation_scout_proposals ON public.scout_proposals;
CREATE POLICY tenant_isolation_scout_proposals ON public.scout_proposals
  FOR ALL
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
    )
  )
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text, 'ASSISTANT'::text])
    )
  );

-- -----------------------------------------------------------------------------
-- 9. monty_ai_pending_actions — portée utilisateur (même modèle que 0042).
-- -----------------------------------------------------------------------------
DROP POLICY IF EXISTS monty_ai_pending_actions_tenant_rls ON public.monty_ai_pending_actions;
DROP POLICY IF EXISTS monty_ai_pending_actions_tenant_select ON public.monty_ai_pending_actions;
DROP POLICY IF EXISTS monty_ai_pending_actions_tenant_insert ON public.monty_ai_pending_actions;
DROP POLICY IF EXISTS monty_ai_pending_actions_tenant_update ON public.monty_ai_pending_actions;
DROP POLICY IF EXISTS monty_ai_pending_actions_tenant_delete ON public.monty_ai_pending_actions;

CREATE POLICY monty_ai_pending_actions_tenant_select ON public.monty_ai_pending_actions
  FOR SELECT
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        (
          requested_by_user_id = public.monty_current_user_id()::text
          AND public.monty_persisted_role() IS NOT NULL
        )
        OR (
          public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
        )
      )
    )
  );

CREATE POLICY monty_ai_pending_actions_tenant_insert ON public.monty_ai_pending_actions
  FOR INSERT
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND requested_by_user_id = public.monty_current_user_id()::text
      AND public.monty_persisted_role() IS NOT NULL
    )
  );

CREATE POLICY monty_ai_pending_actions_tenant_update ON public.monty_ai_pending_actions
  FOR UPDATE
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        (
          requested_by_user_id = public.monty_current_user_id()::text
          AND public.monty_persisted_role() IS NOT NULL
        )
        OR (
          public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
        )
      )
    )
  )
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        (
          requested_by_user_id = public.monty_current_user_id()::text
          AND public.monty_persisted_role() IS NOT NULL
        )
        OR (
          public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
        )
      )
    )
  );

CREATE POLICY monty_ai_pending_actions_tenant_delete ON public.monty_ai_pending_actions
  FOR DELETE
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        (
          requested_by_user_id = public.monty_current_user_id()::text
          AND public.monty_persisted_role() IS NOT NULL
        )
        OR (
          public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
        )
      )
    )
  );

-- -----------------------------------------------------------------------------
-- 10. monty_price_index_history — portée utilisateur (evaluated_by), append-only
--     pour les rôles non staff.
-- -----------------------------------------------------------------------------
DROP POLICY IF EXISTS monty_price_index_history_tenant_rls ON public.monty_price_index_history;
DROP POLICY IF EXISTS monty_price_index_history_tenant_select ON public.monty_price_index_history;
DROP POLICY IF EXISTS monty_price_index_history_tenant_insert ON public.monty_price_index_history;
DROP POLICY IF EXISTS monty_price_index_history_tenant_delete ON public.monty_price_index_history;

CREATE POLICY monty_price_index_history_tenant_select ON public.monty_price_index_history
  FOR SELECT
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        (
          evaluated_by = public.monty_current_user_id()::text
          AND public.monty_persisted_role() IS NOT NULL
        )
        OR (
          public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
        )
      )
    )
  );

CREATE POLICY monty_price_index_history_tenant_insert ON public.monty_price_index_history
  FOR INSERT
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND evaluated_by = public.monty_current_user_id()::text
      AND public.monty_persisted_role() IS NOT NULL
    )
  );

CREATE POLICY monty_price_index_history_tenant_delete ON public.monty_price_index_history
  FOR DELETE
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
      AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
    )
  );
