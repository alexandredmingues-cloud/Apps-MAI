-- 0045 — A-44 : le plafond quotidien IA redevient opposable aux rôles portail (BUYER/SELLER).
--
-- Contexte mesuré (PostgreSQL 17.12, schéma 0044, rôle monty_app NOSUPERUSER/NOBYPASSRLS,
-- contexte HMAC signé, chemin applicatif réel `TestClient` + `PostgresV2OpsRepository`).
-- `get_daily_spend(ctx)` agrégeait `agent_execution_logs` par une requête SELECT directe.
-- Or 0043 réserve la lecture de cette table à DIRECTOR/ADMIN/AGENT (+ super admin) et
-- n'accorde aux rôles portail qu'un INSERT de leur propre ligne. Pour BUYER/SELLER,
-- `SUM(cost_euro)` rendait donc TOUJOURS 0 : `POST /agents/run` réamorçait le compteur
-- en mémoire à 0 avant `run_agent`, et le plafond `ai_daily_budget_euro` ne pouvait plus
-- s'opposer à aucune exécution successive. Mesure AVANT (budget 0,07 €, coût préexistant
-- 0,05 €, deux appels dvf_analyst à 0,018 €) : BUYER et SELLER obtenaient HTTP 200 deux
-- fois, l'agrégat passant de 0,05 à 0,086 € au-delà du plafond ; DIRECTOR/AGENT étaient
-- bien refusés (429) au second appel.
--
-- Correctif à moindre privilège : un agrégat isolé en SECURITY DEFINER.
--   * la fonction ne prend AUCUN paramètre : l'agence et l'utilisateur sont lus depuis le
--     contexte HMAC SIGNÉ (`monty_current_agency_id()` / `monty_current_user_id()`), donc
--     un appelant ne peut pas choisir une autre agence ni injecter un identifiant ;
--   * elle exige une adhésion ACTIVE (ou le chemin plateforme `monty_is_super_admin()`),
--     cohérent avec 0043/0044 : un membre suspendu/supprimé retombe à 0 ;
--   * elle ne rend QU'UN SCALAIRE (la somme du jour), jamais de ligne ni de détail :
--     la policy SELECT de `agent_execution_logs` n'est NI modifiée NI élargie ;
--   * propriétaire `monty_auth` (BYPASSRLS), `search_path` figé, `EXECUTE` réservé au
--     rôle runtime `monty_app`, révocable (`REVOKE ALL ... FROM PUBLIC`).
--
-- Migration additive et idempotente : aucune table, colonne, donnée, policy ni privilège
-- existant modifié ; seule une fonction de lecture est créée.

-- -----------------------------------------------------------------------------
-- 0. Garde-fous : les helpers du contexte signé doivent exister (0001/0023).
-- -----------------------------------------------------------------------------
DO $$
BEGIN
  IF to_regprocedure('public.monty_current_agency_id()') IS NULL
     OR to_regprocedure('public.monty_current_user_id()') IS NULL
     OR to_regprocedure('public.monty_is_super_admin()') IS NULL THEN
    RAISE EXCEPTION 'A-44: helpers du contexte RLS signé absents — 0023 doit précéder 0045.';
  END IF;
END
$$;

-- -----------------------------------------------------------------------------
-- 1. Agrégat scalaire isolé du plafond quotidien.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.monty_agent_daily_spend()
RETURNS numeric
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, public, pg_temp
AS $$
  SELECT COALESCE(SUM(l.cost_euro), 0)::numeric
  FROM public.agent_execution_logs AS l
  WHERE l.agency_id = public.monty_current_agency_id()
    AND l.created_at >= date_trunc('day', now())
    AND (
      public.monty_is_super_admin()
      OR EXISTS (
        SELECT 1
        FROM public.agency_memberships AS m
        WHERE m.agency_id = public.monty_current_agency_id()
          AND m.user_id = public.monty_current_user_id()
          AND m.status = 'ACTIVE'
      )
    );
$$;

ALTER FUNCTION public.monty_agent_daily_spend() OWNER TO monty_auth;
REVOKE ALL ON FUNCTION public.monty_agent_daily_spend() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.monty_agent_daily_spend() TO monty_app;

COMMENT ON FUNCTION public.monty_agent_daily_spend() IS
  'A-44: somme scalaire du coût IA du jour pour l''agence du contexte signé, réservée au rôle runtime.';
