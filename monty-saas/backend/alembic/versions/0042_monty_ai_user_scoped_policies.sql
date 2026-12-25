-- 0042 — A-28 : les données Monty AI sont utilisateur-scopées, le partage exige une permission.
--
-- Contexte. La migration 0031 a remplacé les GUC bruts par le contexte signé, mais les
-- trois policies `monty_ai_*` se réduisaient à `agency_id = monty_current_agency_id()` :
-- tout membre de l'agence — un acheteur ou un vendeur du portail compris — lisait les
-- conversations, mémoires et événements d'audit de ses collègues, et pouvait les modifier
-- ou les supprimer. Le filtre par utilisateur n'existait que dans le repository
-- (`list_conversations` hors AGENCY_MANAGE, `list_memories` scope AGENCY) : défense
-- applicative, pas isolation RLS. Mesuré par les revues 08 et 09 de la PR #127 et
-- reproduit par la sonde A-37 (2026-12-25).
--
-- Matrice retenue (D-2026-12-25-02) :
--   * `monty_ai_conversations` : l'auteur seul ; DIRECTOR/ADMIN de l'agence en
--     supervision (AGENCY_MANAGE, le seul droit que le repository applique).
--   * `monty_ai_memories` : l'auteur seul ; les mémoires `scope='AGENCY'` restent
--     partagées, mais réservées au staff qui porte `AI_ASSISTANT_PRO` (DIRECTOR, ADMIN,
--     AGENT) — un client ne lit plus la connaissance interne de l'agence.
--   * `monty_ai_audit_events` : append-only. Lecture de l'agence réservée à
--     DIRECTOR/ADMIN (`GET /admin/monty-ai/metrics` exige AGENCY_MANAGE), l'auteur voit
--     ses propres événements, personne ne peut réécrire ni supprimer une trace.
--
-- Le partage — c'est-à-dire la lecture d'une ligne d'un autre utilisateur — exige donc
-- le rôle SIGNÉ et le rôle PERSISTÉ (adhésion ACTIVE), comme la migration 0041. Un jeton
-- dont l'adhésion est suspendue, supprimée ou rétrogradée perd le partage immédiatement,
-- sans attendre l'expiration du jeton (TTL 3600 s). L'accès à SES PROPRES lignes ne
-- dépend que de l'identité signée : les clients du tenant public partagent le même
-- `agency_id` et n'ont aucune raison de perdre leur historique.
--
-- `user_id` est un `varchar(120)` depuis 0010 : toute comparaison avec l'identité signée
-- passe par `monty_current_user_id()::text`, sinon PostgreSQL lève
-- `operator does not exist: character varying = uuid` (piège reproduit par la revue 08).
--
-- Migration additive et idempotente : aucune table, colonne, donnée ni privilège modifié ;
-- seules les trois policies A-28 sont remplacées. Hors périmètre, inchangé : les 13
-- policies sans porte de rôle de la migration 0031 (`monty_ai_pending_actions` compris),
-- qui relèvent de A-37.

-- -----------------------------------------------------------------------------
-- 1. monty_ai_conversations : l'auteur, ou la direction de l'agence.
-- -----------------------------------------------------------------------------
ALTER TABLE public.monty_ai_conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.monty_ai_conversations FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS monty_ai_conversations_tenant_rls ON public.monty_ai_conversations;
CREATE POLICY monty_ai_conversations_tenant_rls ON public.monty_ai_conversations
  FOR ALL
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        user_id = public.monty_current_user_id()::text
        OR (
          public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
        )
      )
    )
  )
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        user_id = public.monty_current_user_id()::text
        OR (
          public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
        )
      )
    )
  );

-- -----------------------------------------------------------------------------
-- 2. monty_ai_memories : l'auteur ; `scope='AGENCY'` pour le staff porteur d'AI_PRO.
--    Une policy par commande : lire n'est pas écrire.
-- -----------------------------------------------------------------------------
ALTER TABLE public.monty_ai_memories ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.monty_ai_memories FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS monty_ai_memories_tenant_rls ON public.monty_ai_memories;
DROP POLICY IF EXISTS monty_ai_memories_tenant_select ON public.monty_ai_memories;
DROP POLICY IF EXISTS monty_ai_memories_tenant_insert ON public.monty_ai_memories;
DROP POLICY IF EXISTS monty_ai_memories_tenant_update ON public.monty_ai_memories;
DROP POLICY IF EXISTS monty_ai_memories_tenant_delete ON public.monty_ai_memories;

CREATE POLICY monty_ai_memories_tenant_select ON public.monty_ai_memories
  FOR SELECT
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        user_id = public.monty_current_user_id()::text
        OR (
          scope = 'AGENCY'
          AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
        )
      )
    )
  );

CREATE POLICY monty_ai_memories_tenant_insert ON public.monty_ai_memories
  FOR INSERT
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND user_id = public.monty_current_user_id()::text
      AND (
        scope <> 'AGENCY'
        OR (
          public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
        )
      )
    )
  );

CREATE POLICY monty_ai_memories_tenant_update ON public.monty_ai_memories
  FOR UPDATE
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        user_id = public.monty_current_user_id()::text
        OR (
          scope = 'AGENCY'
          AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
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
        user_id = public.monty_current_user_id()::text
        OR (
          scope = 'AGENCY'
          AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
        )
      )
    )
  );

CREATE POLICY monty_ai_memories_tenant_delete ON public.monty_ai_memories
  FOR DELETE
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        user_id = public.monty_current_user_id()::text
        OR (
          scope = 'AGENCY'
          AND public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text, 'AGENT'::text])
        )
        OR (
          public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
        )
      )
    )
  );

-- -----------------------------------------------------------------------------
-- 3. monty_ai_audit_events : append-only, lecture direction + auteur.
--    Aucune policy UPDATE ni DELETE pour le rôle runtime : la trace ne se réécrit pas.
-- -----------------------------------------------------------------------------
ALTER TABLE public.monty_ai_audit_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.monty_ai_audit_events FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS monty_ai_audit_events_tenant_rls ON public.monty_ai_audit_events;
DROP POLICY IF EXISTS monty_ai_audit_events_tenant_select ON public.monty_ai_audit_events;
DROP POLICY IF EXISTS monty_ai_audit_events_tenant_insert ON public.monty_ai_audit_events;

CREATE POLICY monty_ai_audit_events_tenant_select ON public.monty_ai_audit_events
  FOR SELECT
  USING (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND (
        user_id = public.monty_current_user_id()::text
        OR (
          public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
        )
      )
    )
  );

CREATE POLICY monty_ai_audit_events_tenant_insert ON public.monty_ai_audit_events
  FOR INSERT
  WITH CHECK (
    public.monty_is_super_admin()
    OR (
      agency_id = public.monty_current_agency_id()
      AND user_id = public.monty_current_user_id()::text
    )
  );
