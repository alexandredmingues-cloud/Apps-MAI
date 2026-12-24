-- 0040 — A-33 : révocation effective des privilèges RLS après rétrogradation d'un membre.
--
-- Deux policies ne consultaient que le rôle SIGNÉ du JWT (`monty_current_role()`), sans
-- le plafonner par l'appartenance persistée :
--   * `tenant_isolation_ai_usage`      (0001, table `ai_usage_logs`) ;
--   * `tenant_isolation_client_favorites` (0009, table `client_portal_favorites`).
-- Un jeton DIRECTOR émis avant une rétrogradation persistée (DIRECTOR -> AGENT/BUYER,
-- ou adhésion suspendue/supprimée) conservait donc le partage agence-large jusqu'à son
-- expiration (TTL 3600 s). On aligne ces deux policies sur `monty_role_rank_for_policy()`
-- (0022/0024), qui dérive le rang de l'appartenance ACTIVE persistée et le plafonne par
-- le rôle signé (`LEAST(appartenance, rôle signé)`).
--
-- Migration additive et idempotente : aucune table, colonne ni donnée n'est modifiée ;
-- seules les deux policies sont redéfinies. Le chemin SUPER_ADMIN signé reste inchangé
-- (`monty_is_super_admin()`). Aucun privilège n'est accordé.
--
-- Seuils : ADMIN = 30, DIRECTOR = 40, AGENT = 20, BUYER/SELLER/ASSISTANT = 10 (0021).
--   * favorites : partage intra-agence réservé au staff -> rang >= 30 (comme avant : DIRECTOR/ADMIN) ;
--   * ai_usage  : accès des membres opérationnels -> rang >= 20 (comme avant : DIRECTOR/ADMIN/AGENT).

-- 1. client_portal_favorites — le partage dépend du rang effectif persisté.
DROP POLICY IF EXISTS tenant_isolation_client_favorites ON client_portal_favorites;
CREATE POLICY tenant_isolation_client_favorites ON client_portal_favorites
  USING (
    monty_is_super_admin() OR (
      agency_id = monty_current_agency_id()
      AND (
        user_id = monty_current_user_id()
        OR monty_role_rank_for_policy() >= 30
      )
    )
  );

-- 2. ai_usage_logs — accès réservé aux membres opérationnels effectifs.
DROP POLICY IF EXISTS tenant_isolation_ai_usage ON ai_usage_logs;
CREATE POLICY tenant_isolation_ai_usage ON ai_usage_logs
  USING (
    monty_is_super_admin() OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank_for_policy() >= 20
    )
  );
