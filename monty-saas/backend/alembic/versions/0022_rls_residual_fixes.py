"""Résidus RLS de l'audit SECURITY §15 (codes d'invitation, rang non falsifiable, RPC).

Contenu : voir `0022_rls_residual_fixes.sql`.

Le downgrade restaure les policies de 0021 (rang lu dans `app.current_role`) et la
signature 3 arguments de `monty_auth_claim_invite`. Il ne peut pas ressusciter les codes
d'invitation en clair effacés par l'upgrade : les invitations encore ouvertes restent
réclamables uniquement via le hash, jamais par un code redevenu lisible.
"""

from __future__ import annotations

import pathlib

from alembic import op

revision = "0022_rls_residual_fixes"
down_revision = "0021_rls_role_hardening"
branch_labels = None
depends_on = None

_SQL_FILE = pathlib.Path(__file__).with_name("0022_rls_residual_fixes.sql")

_DOWNGRADE_SQL = """
-- Policies 0021
DROP POLICY IF EXISTS tenant_select_agency_invites ON agency_invites;
DROP POLICY IF EXISTS tenant_insert_agency_invites ON agency_invites;
DROP POLICY IF EXISTS tenant_update_agency_invites ON agency_invites;
DROP POLICY IF EXISTS tenant_delete_agency_invites ON agency_invites;

CREATE POLICY tenant_select_agency_invites ON agency_invites
  FOR SELECT USING (
    monty_is_service_role() OR agency_id = monty_current_agency_id()
  );
CREATE POLICY tenant_insert_agency_invites ON agency_invites
  FOR INSERT WITH CHECK (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank(monty_current_role()) >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND monty_role_rank(monty_current_role()) > monty_role_rank(role)
    )
  );
CREATE POLICY tenant_update_agency_invites ON agency_invites
  FOR UPDATE USING (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank(monty_current_role()) >= 30
      AND upper(role) <> 'SUPER_ADMIN'
    )
  ) WITH CHECK (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank(monty_current_role()) >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND monty_role_rank(monty_current_role()) > monty_role_rank(role)
    )
  );
CREATE POLICY tenant_delete_agency_invites ON agency_invites
  FOR DELETE USING (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank(monty_current_role()) >= 30
    )
  );

DROP POLICY IF EXISTS tenant_select_agency_memberships ON agency_memberships;
DROP POLICY IF EXISTS tenant_insert_agency_memberships ON agency_memberships;
DROP POLICY IF EXISTS tenant_update_agency_memberships ON agency_memberships;
DROP POLICY IF EXISTS tenant_delete_agency_memberships ON agency_memberships;

CREATE POLICY tenant_select_agency_memberships ON agency_memberships
  FOR SELECT USING (
    monty_is_service_role() OR agency_id = monty_current_agency_id()
  );
CREATE POLICY tenant_insert_agency_memberships ON agency_memberships
  FOR INSERT WITH CHECK (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank(monty_current_role()) >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND monty_role_rank(monty_current_role()) > monty_role_rank(role)
    )
  );
CREATE POLICY tenant_update_agency_memberships ON agency_memberships
  FOR UPDATE USING (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank(monty_current_role()) >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND user_id <> monty_current_user_id()
    )
  ) WITH CHECK (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank(monty_current_role()) >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND monty_role_rank(monty_current_role()) > monty_role_rank(role)
      AND user_id <> monty_current_user_id()
    )
  );
CREATE POLICY tenant_delete_agency_memberships ON agency_memberships
  FOR DELETE USING (
    monty_is_service_role()
    OR (
      agency_id = monty_current_agency_id()
      AND monty_role_rank(monty_current_role()) >= 30
      AND upper(role) <> 'SUPER_ADMIN'
      AND user_id <> monty_current_user_id()
    )
  );

DROP POLICY IF EXISTS tenant_select_seller_pack_orders ON seller_pack_orders;
CREATE POLICY tenant_select_seller_pack_orders ON seller_pack_orders
  FOR SELECT USING (
    monty_is_service_role()
    OR agency_id = monty_current_agency_id()
    OR (buyer_user_id IS NOT NULL AND buyer_user_id = monty_current_user_id()::text)
  );

-- RPC : retour à la signature 3 arguments, mais la lecture reste basée sur le hash
-- (le code en clair a été effacé par l'upgrade : le relire rendrait les invitations
-- ouvertes non réclamables).
DROP FUNCTION IF EXISTS monty_auth_claim_invite(varchar, text, varchar, citext);

CREATE OR REPLACE FUNCTION monty_auth_claim_invite(
  p_invite_code varchar(64),
  p_password_hash text,
  p_display_name varchar(120)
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

  SELECT u.id INTO v_user_id FROM users u WHERE u.email = v_inv.target_email;
  IF v_user_id IS NULL THEN
    INSERT INTO users (email, password_hash, display_name, is_active)
    VALUES (v_inv.target_email, p_password_hash, COALESCE(NULLIF(p_display_name, ''), v_inv.target_name, 'Membre Monty'), true)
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

ALTER FUNCTION monty_auth_claim_invite(varchar, text, varchar) OWNER TO monty_auth;
REVOKE ALL ON FUNCTION monty_auth_claim_invite(varchar, text, varchar) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION monty_auth_claim_invite(varchar, text, varchar) TO monty_app, monty_service;

DROP FUNCTION IF EXISTS monty_role_rank_for_policy();
DROP FUNCTION IF EXISTS monty_current_role_rank();
"""


def upgrade() -> None:
    op.execute(_SQL_FILE.read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute(_DOWNGRADE_SQL)
