-- 0033 — RLS sur la table globale `users` et suppression des écritures directes.
--
-- `users` était la seule table d'identité sans RLS : le rôle runtime `monty_app`
-- pouvait lire, modifier ou supprimer tous les comptes de toutes les agences.
-- Les RPC d'authentification restent propriétaires `monty_auth` (BYPASSRLS).

ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.users FORCE ROW LEVEL SECURITY;

-- Évite la récursion de policy : l'appartenance est lue par une fonction
-- SECURITY DEFINER, pas par une sous-requête soumise à la RLS de memberships.
CREATE OR REPLACE FUNCTION public.monty_can_read_user(p_user_id uuid)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, public, pg_temp
AS $$
  SELECT EXISTS (
    SELECT 1
    FROM public.agency_memberships AS m
    WHERE m.user_id = p_user_id
      AND m.agency_id = public.monty_current_agency_id()
      AND m.status = 'ACTIVE'
      AND public.monty_role_rank_for_policy() >= 30
  );
$$;

ALTER FUNCTION public.monty_can_read_user(uuid) OWNER TO monty_auth;
REVOKE ALL ON FUNCTION public.monty_can_read_user(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.monty_can_read_user(uuid) TO monty_app, monty_service;

DROP POLICY IF EXISTS users_select_tenant ON public.users;
CREATE POLICY users_select_tenant ON public.users
  FOR SELECT
  USING (
    public.monty_is_service_role()
    OR public.monty_is_super_admin()
    OR id = public.monty_current_user_id()
    OR public.monty_can_read_user(id)
  );

-- Aucune policy INSERT/UPDATE/DELETE : avec FORCE RLS, ces opérations sont refusées
-- au rôle runtime. Les RPC SECURITY DEFINER de `monty_auth` restent seules autorisées.
REVOKE INSERT, UPDATE, DELETE ON TABLE public.users FROM monty_app;
GRANT SELECT ON TABLE public.users TO monty_app;

-- Vérification d'unicité sans exposer la table au rôle runtime.
CREATE OR REPLACE FUNCTION public.monty_auth_email_exists(p_email citext)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, public, pg_temp
AS $$
  SELECT EXISTS (SELECT 1 FROM public.users WHERE email = p_email);
$$;

ALTER FUNCTION public.monty_auth_email_exists(citext) OWNER TO monty_auth;
REVOKE ALL ON FUNCTION public.monty_auth_email_exists(citext) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.monty_auth_email_exists(citext) TO monty_app, monty_service;

-- Le login met à jour `last_login_at` via une RPC, sans rendre `users` inscriptible.
CREATE OR REPLACE FUNCTION public.monty_auth_mark_login(p_user_id uuid)
RETURNS void
LANGUAGE sql
SECURITY DEFINER
SET search_path = pg_catalog, public, pg_temp
AS $$
  UPDATE public.users
     SET last_login_at = now(), updated_at = now()
   WHERE id = p_user_id;
$$;

ALTER FUNCTION public.monty_auth_mark_login(uuid) OWNER TO monty_auth;
REVOKE ALL ON FUNCTION public.monty_auth_mark_login(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.monty_auth_mark_login(uuid) TO monty_app, monty_service;
