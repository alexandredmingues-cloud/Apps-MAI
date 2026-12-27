-- 0044 — A-43 : une ligne propre ne survit pas à la révocation de l'adhésion.
--
-- Contexte mesuré (CTO sur 0042 à la tête 68d292a ; QA PostgreSQL 17.12 + monty_app le
-- 2026-12-26). La migration 0042 a utilisateur-scopé les trois tables Monty AI, mais la
-- branche d'identité `user_id = monty_current_user_id()::text` ne vérifiait que le claim
-- SIGNÉ. Sept policies étaient concernées :
--   * monty_ai_conversations_tenant_rls (FOR ALL) ;
--   * monty_ai_memories_tenant_select / _insert / _update / _delete ;
--   * monty_ai_audit_events_tenant_select / _insert.
-- Après suspension PUIS suppression de l'adhésion, un jeton BUYER encore valide (TTL
-- 3600 s) lisait et écrivait encore SES PROPRES lignes sur ces trois tables. Les tables
-- corrigées par A-42 (monty_ai_pending_actions, monty_price_index_history) retombaient
-- déjà à zéro. Le défaut est une perte de révocation intra-agence, pas un élargissement :
-- l'agence reste adossée à `monty_current_agency_id()` et aucune fuite inter-agences n'a
-- été mesurée.
--
-- Correctif. On n'élargit RIEN et on ne réécrit pas 0042 : les sept policies sont
-- redéfinies avec un CONJONCTIF supplémentaire sur la seule branche d'identité,
-- `public.monty_persisted_role() IS NOT NULL` (même motif que la policy
-- monty_ai_pending_actions de 0043 / A-42). `monty_persisted_role()` rend le rôle de
-- l'adhésion ACTIVE persistée pour (utilisateur, agence) du contexte signé, ou NULL.
--   * les branches staff (DIRECTOR/ADMIN sur les conversations et l'audit,
--     DIRECTOR/ADMIN/AGENT sur les mémoires `scope='AGENCY'`) et la matrice métier
--     (AGENCY_MANAGE, AI_ASSISTANT_PRO) sont conservées à l'identique ; elles portent
--     déjà leur propre exigence de rôle persisté ;
--   * le chemin plateforme `monty_is_super_admin()` reste inchangé ;
--   * `user_id` est un `varchar(120)` : la comparaison reste `::text` des deux côtés
--     (`operator does not exist: character varying = uuid` sinon).
--
-- Migration additive et idempotente : aucune table, colonne, donnée ni privilège modifié ;
-- seules les sept policies sont redéfinies.

-- -----------------------------------------------------------------------------
-- 0. Garde-fou : la porte s'appuie sur la fonction de 0041.
-- -----------------------------------------------------------------------------
DO $$
BEGIN
  IF to_regprocedure('public.monty_persisted_role()') IS NULL THEN
    RAISE EXCEPTION 'A-43: monty_persisted_role() absente — 0041 doit précéder 0044.';
  END IF;
END
$$;

-- -----------------------------------------------------------------------------
-- 1. monty_ai_conversations : l'auteur (adhésion ACTIVE), ou la direction.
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
        (
          user_id = public.monty_current_user_id()::text
          AND public.monty_persisted_role() IS NOT NULL
        )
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
        (
          user_id = public.monty_current_user_id()::text
          AND public.monty_persisted_role() IS NOT NULL
        )
        OR (
          public.monty_current_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
          AND public.monty_persisted_role() = ANY (ARRAY['DIRECTOR'::text, 'ADMIN'::text])
        )
      )
    )
  );

-- -----------------------------------------------------------------------------
-- 2. monty_ai_memories : l'auteur (adhésion ACTIVE) ; `scope='AGENCY'` pour le staff
--    porteur d'AI_ASSISTANT_PRO. Une policy par commande : lire n'est pas écrire.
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
        (
          user_id = public.monty_current_user_id()::text
          AND public.monty_persisted_role() IS NOT NULL
        )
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
      AND public.monty_persisted_role() IS NOT NULL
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
        (
          user_id = public.monty_current_user_id()::text
          AND public.monty_persisted_role() IS NOT NULL
        )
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
        (
          user_id = public.monty_current_user_id()::text
          AND public.monty_persisted_role() IS NOT NULL
        )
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
        (
          user_id = public.monty_current_user_id()::text
          AND public.monty_persisted_role() IS NOT NULL
        )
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
-- 3. monty_ai_audit_events : append-only, lecture direction + auteur (adhésion ACTIVE).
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
        (
          user_id = public.monty_current_user_id()::text
          AND public.monty_persisted_role() IS NOT NULL
        )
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
      AND public.monty_persisted_role() IS NOT NULL
    )
  );
