"""Plafond du rang par le rôle signé (audit SECURITY §17).

Contenu : voir `0024_role_rank_cap.sql`.
Le downgrade restaure les corps de 0023 (rang = GREATEST(membership, SUPER_ADMIN signé),
claim sans garde « adresse d'un tiers »).
"""

from __future__ import annotations

import pathlib

from alembic import op

revision = "0024_role_rank_cap"
down_revision = "0023_signed_rls_context_port"
branch_labels = None
depends_on = None

_SQL_FILE = pathlib.Path(__file__).with_name("0024_role_rank_cap.sql")

_DOWNGRADE_SQL = """
-- 1. Rang non plafonné (état 0023)
CREATE OR REPLACE FUNCTION monty_current_role_rank() RETURNS integer AS $$
  SELECT GREATEST(
    COALESCE((
      SELECT monty_role_rank(m.role)
      FROM agency_memberships m
      WHERE m.user_id = monty_current_user_id()
        AND m.agency_id = monty_current_agency_id()
        AND m.status = 'ACTIVE'
        AND upper(m.role) <> 'SUPER_ADMIN'
    ), 0),
    CASE WHEN monty_current_role() = 'SUPER_ADMIN' THEN 100 ELSE 0 END
  );
$$ LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, public, pg_temp;

CREATE OR REPLACE FUNCTION monty_role_rank_for_policy() RETURNS integer AS $$
  SELECT monty_current_role_rank();
$$ LANGUAGE sql STABLE;

-- 2. claim_invite sans la garde « adresse d'un tiers » (état 0023)
CREATE OR REPLACE FUNCTION monty_auth_claim_invite(
  p_invite_code varchar(64),
  p_password_hash text,
  p_display_name varchar(120),
  p_email citext
) RETURNS TABLE(user_id uuid, agency_id uuid, role varchar(30), email text) AS $$
DECLARE
  v_inv agency_invites%ROWTYPE;
  v_user_id uuid;
  v_code_hash text;
  v_authenticated uuid;
BEGIN
  IF p_email IS NULL OR length(btrim(p_email::text)) < 5 THEN
    RAISE EXCEPTION 'Adresse e-mail du destinataire obligatoire.';
  END IF;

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

  IF lower(btrim(p_email::text)) <> lower(v_inv.target_email::text) THEN
    RAISE EXCEPTION 'Cette invitation est destinée à une autre adresse e-mail.';
  END IF;

  v_authenticated := monty_current_user_id();

  SELECT u.id INTO v_user_id FROM users u WHERE u.email = v_inv.target_email;

  IF v_user_id IS NOT NULL THEN
    IF v_authenticated IS DISTINCT FROM v_user_id THEN
      RAISE EXCEPTION 'Ce compte existe déjà : authentifiez-vous avant de réclamer cette invitation.';
    END IF;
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
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, public, pg_temp;
"""


def upgrade() -> None:
    op.execute(_SQL_FILE.read_text(encoding="utf-8"))


def downgrade() -> None:
    op.execute(_DOWNGRADE_SQL)
