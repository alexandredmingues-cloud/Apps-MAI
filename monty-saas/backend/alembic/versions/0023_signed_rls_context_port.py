"""Port du contexte RLS signé (audit SECURITY §16) : plus aucun GUC brut d'autorisation.

Contenu : voir `0023_signed_rls_context_port.sql`.
Le downgrade restaure les helpers GUC de 0022 (identité non signée), l'ancienne policy
DELETE des invitations et la signature 4 arguments avec `p_email` optionnel.
"""

from __future__ import annotations

import pathlib

from alembic import op

revision = "0023_signed_rls_context_port"
down_revision = "0022_rls_residual_fixes"
branch_labels = None
depends_on = None

_SQL_FILE = pathlib.Path(__file__).with_name("0023_signed_rls_context_port.sql")

_DOWNGRADE_SQL = """
-- 1. Retour aux helpers GUC (état 0022)
CREATE OR REPLACE FUNCTION public.monty_current_agency_id() RETURNS uuid AS $$
  SELECT NULLIF(current_setting('app.current_agency_id', true), '')::uuid;
$$ LANGUAGE sql STABLE;

CREATE OR REPLACE FUNCTION public.monty_current_user_id() RETURNS uuid AS $$
  SELECT NULLIF(current_setting('app.current_user_id', true), '')::uuid;
$$ LANGUAGE sql STABLE;

CREATE OR REPLACE FUNCTION public.monty_current_role() RETURNS text AS $$
  SELECT COALESCE(NULLIF(current_setting('app.current_role', true), ''), 'ANONYMOUS');
$$ LANGUAGE sql STABLE;

CREATE OR REPLACE FUNCTION public.monty_is_super_admin() RETURNS boolean AS $$
  SELECT public.monty_current_role() = 'SUPER_ADMIN';
$$ LANGUAGE sql STABLE;

CREATE OR REPLACE FUNCTION monty_current_role_rank() RETURNS integer AS $$
  SELECT COALESCE((
    SELECT monty_role_rank(m.role)
    FROM agency_memberships m
    WHERE m.user_id = monty_current_user_id()
      AND m.agency_id = monty_current_agency_id()
      AND m.status = 'ACTIVE'
      AND upper(m.role) <> 'SUPER_ADMIN'
  ), 0);
$$ LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public, pg_temp;

-- 2. Policy DELETE des invitations sans contrôle de rang (état 0022)
DROP POLICY IF EXISTS tenant_delete_agency_invites ON agency_invites;
CREATE POLICY tenant_delete_agency_invites ON agency_invites
  FOR DELETE
  USING (
    monty_is_service_role()
    OR (agency_id = monty_current_agency_id() AND monty_role_rank_for_policy() >= 30)
  );

-- 3. claim_invite 4 arguments, e-mail optionnel (état 0022)
DROP FUNCTION IF EXISTS monty_auth_claim_invite(varchar, text, varchar, citext);

CREATE OR REPLACE FUNCTION monty_auth_claim_invite(
  p_invite_code varchar(64),
  p_password_hash text,
  p_display_name varchar(120),
  p_email citext DEFAULT NULL
) RETURNS TABLE(user_id uuid, agency_id uuid, role varchar(30), email text) AS $$
DECLARE
  v_inv agency_invites%ROWTYPE;
  v_user_id uuid;
  v_code_hash text;
BEGIN
  v_code_hash := encode(digest(btrim(p_invite_code), 'sha256'), 'hex');

  SELECT i.* INTO v_inv
  FROM agency_invites i
  WHERE i.invite_code_hash = v_code_hash
    AND i.used_at IS NULL
    AND i.expires_at > now()
  FOR UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Invitation introuvable, déjà utilisée ou expirée.';
  END IF;

  IF p_email IS NOT NULL AND lower(p_email::text) <> lower(v_inv.target_email::text) THEN
    RAISE EXCEPTION 'Cette invitation est destinée à une autre adresse e-mail.';
  END IF;

  SELECT u.id INTO v_user_id FROM users u WHERE u.email = v_inv.target_email;

  IF v_user_id IS NOT NULL THEN
    IF EXISTS (
      SELECT 1 FROM agency_memberships m
      WHERE m.agency_id = v_inv.agency_id
        AND m.user_id = v_user_id
        AND m.status = 'ACTIVE'
    ) THEN
      RAISE EXCEPTION 'Ce compte est déjà membre actif de cette agence.';
    END IF;
  ELSE
    INSERT INTO users (email, password_hash, display_name, is_active)
    VALUES (
      v_inv.target_email,
      p_password_hash,
      COALESCE(NULLIF(p_display_name, ''), v_inv.target_name, 'Membre Monty'),
      true
    )
    RETURNING users.id INTO v_user_id;
  END IF;

  UPDATE agency_memberships m
  SET role = v_inv.role, status = 'ACTIVE', updated_at = now()
  WHERE m.agency_id = v_inv.agency_id
    AND m.user_id = v_user_id;

  IF NOT FOUND THEN
    INSERT INTO agency_memberships (agency_id, user_id, role, status)
    VALUES (v_inv.agency_id, v_user_id, v_inv.role, 'ACTIVE');
  END IF;

  UPDATE agency_invites AS ai
  SET used_at = now(), claimed_by_user_id = v_user_id
  WHERE ai.id = v_inv.id;

  RETURN QUERY SELECT v_user_id, v_inv.agency_id, v_inv.role, v_inv.target_email::text;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp;

ALTER FUNCTION monty_auth_claim_invite(varchar, text, varchar, citext) OWNER TO monty_auth;
REVOKE ALL ON FUNCTION monty_auth_claim_invite(varchar, text, varchar, citext) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION monty_auth_claim_invite(varchar, text, varchar, citext) TO monty_app, monty_service;

-- 4. Suppression du mécanisme signé
DROP FUNCTION IF EXISTS public.monty_is_current_rnic_pass(text);
DROP FUNCTION IF EXISTS public.monty_has_scope(text);
DROP FUNCTION IF EXISTS public.monty_verified_rls_payload();
DROP FUNCTION IF EXISTS public.monty_set_rls_context_secret(text);
DROP SCHEMA IF EXISTS monty_private CASCADE;
"""


def upgrade() -> None:
    op.execute(_SQL_FILE.read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute(_DOWNGRADE_SQL)
