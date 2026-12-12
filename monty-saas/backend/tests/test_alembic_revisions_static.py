"""Tests statiques de cohérence des révisions Alembic et des fonctions SQL sensibles.

Ces tests ne nécessitent pas de base : ils verrouillent les invariants qui ont cassé
le déploiement (identifiants de révision > VARCHAR(32), downgrade incomplet, fonction
PL/pgSQL référençant une colonne inexistante ou ambiguë).
"""

from __future__ import annotations

import importlib.util
import pathlib
import sys
import tempfile
import unittest

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

VERSIONS_DIR = BACKEND_DIR / "alembic" / "versions"
ALEMBIC_VERSION_NUM_LEN = 32


def _revision_modules() -> list[pathlib.Path]:
    return sorted(p for p in VERSIONS_DIR.glob("0*.py"))


def _module_constants(path: pathlib.Path) -> dict[str, object]:
    """Charge le module de migration (down_revision peut être calculé, ex. 0015)."""
    module = _load_module(path)
    return {"revision": module.revision, "down_revision": module.down_revision}


def _load_module(path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(f"_migration_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _function_sql(sql_file: str, function_name: str) -> str:
    text = (VERSIONS_DIR / sql_file).read_text(encoding="utf-8")
    start = text.index(f"CREATE OR REPLACE FUNCTION {function_name}(")
    terminator = "$$ LANGUAGE plpgsql SECURITY DEFINER;"
    end = text.index(terminator, start) + len(terminator)
    return text[start:end]


class AlembicRevisionChainTests(unittest.TestCase):
    def test_every_revision_id_fits_default_version_num_column(self) -> None:
        for path in _revision_modules():
            revision = _module_constants(path).get("revision")
            self.assertIsInstance(revision, str, path.name)
            self.assertLessEqual(len(revision), ALEMBIC_VERSION_NUM_LEN, f"{path.name} → {revision}")

    def test_chain_is_linear_and_has_single_head(self) -> None:
        modules = [_module_constants(p) for p in _revision_modules()]
        revisions = {m["revision"]: m.get("down_revision") for m in modules}
        parents = [down for down in revisions.values() if down is not None]
        self.assertEqual(len(parents), len(set(parents)), "plusieurs révisions partagent le même parent")
        heads = set(revisions) - set(parents)
        self.assertEqual(len(heads), 1, f"têtes multiples détectées : {sorted(heads)}")
        for down in parents:
            self.assertIn(down, revisions, f"parent inconnu : {down}")

    def test_legacy_revision_ids_that_fit_are_preserved(self) -> None:
        # Renommer une révision déjà persistée casserait `alembic upgrade` sur les bases existantes.
        legacy_ids = {
            "0001_initial_multi_tenant_rls",
            "0002_dual_audience_news_hub",
            "0003_multi_country_jurisdiction",
            "0004_v2_crm_marketplace_sync",
            "0005_dvf_cache_and_v2_ops",
            "0006_authorized_listing_feeds",
            "0007_v2_dedup_and_kill_switch",
            "0011_monty_price_index",
        }
        revisions = {_module_constants(p)["revision"] for p in _revision_modules()}
        self.assertTrue(legacy_ids <= revisions, f"identifiants historiques disparus : {sorted(legacy_ids - revisions)}")

    def test_revision_files_match_sql_files(self) -> None:
        # 0013 rejoue des définitions extraites des fichiers SQL existants : pas de SQL propre.
        python_only = {"0015_harden_auth_and_lead_functions.py"}
        for path in _revision_modules():
            if path.name in python_only:
                continue
            self.assertTrue(path.with_suffix(".sql").exists(), f"SQL manquant pour {path.name}")


class MigrationFunctionContractTests(unittest.TestCase):
    def test_0009_downgrade_restores_constraint_and_function(self) -> None:
        module = _load_module(VERSIONS_DIR / "0009_notaries_rnic_interconnections.py")
        restored = module._previous_submit_public_lead_sql()
        self.assertIn("CREATE OR REPLACE FUNCTION monty_submit_public_lead(", restored)
        self.assertNotIn("agency_notifications", restored, "la version 0008 ne doit pas notifier")
        self.assertTrue(restored.rstrip().endswith("$$ LANGUAGE plpgsql SECURITY DEFINER;"))

        source = (VERSIONS_DIR / "0009_notaries_rnic_interconnections.py").read_text(encoding="utf-8")
        self.assertIn("public_inbound_leads_lead_kind_check", source)
        self.assertIn("'BUYER_CONCIERGE', 'SEARCH_ALERT', 'SELLER_VALUATION'", source)
        self.assertIn("NO FORCE ROW LEVEL SECURITY", source)

    def test_public_lead_function_has_no_ambiguous_or_missing_columns(self) -> None:
        for sql_file in (
            "0008_portfolio_pipeline_and_public_leads.sql",
            "0009_notaries_rnic_interconnections.sql",
        ):
            body = _function_sql(sql_file, "monty_submit_public_lead")
            self.assertNotIn("ORDER BY created_at", body, f"{sql_file}: ORDER BY created_at ambigu")
            self.assertNotIn("END, created_at ASC", body, f"{sql_file}: ORDER BY ambigu dans memberships")
            contact_insert = body[body.index("INSERT INTO crm_contacts") : body.index("RETURNING id INTO v_contact_id")]
            self.assertNotIn("\n        city,", contact_insert, f"{sql_file}: colonne crm_contacts.city inexistante")

    def test_security_definer_functions_do_not_trust_the_super_admin_guc(self) -> None:
        """[P0-3] L'ancre de confiance est le propriétaire BYPASSRLS, pas `app.current_role`."""
        for sql_file, function_name in (
            ("0004_v2_crm_marketplace_sync.sql", "monty_auth_register_agency"),
            ("0004_v2_crm_marketplace_sync.sql", "monty_auth_lookup_login"),
            ("0004_v2_crm_marketplace_sync.sql", "monty_auth_claim_invite"),
            ("0009_notaries_rnic_interconnections.sql", "monty_auth_register_client"),
            ("0009_notaries_rnic_interconnections.sql", "monty_submit_public_lead"),
        ):
            body = _function_sql(sql_file, function_name)
            self.assertIn("SECURITY DEFINER", body, function_name)
            self.assertNotIn("set_config('app.current_role'", body, function_name)
            self.assertNotIn("v_previous_role", body, function_name)

    def test_0015_reapplies_all_hardened_functions(self) -> None:
        module = _load_module(VERSIONS_DIR / "0015_harden_auth_and_lead_functions.py")
        self.assertEqual(module.revision, "0015_harden_functions")
        for sql_file, function_name in module._FUNCTION_SOURCES:
            extracted = module._extract_function(sql_file, function_name)
            self.assertIn(f"FUNCTION {function_name}(", extracted)
            self.assertIn("SECURITY DEFINER", extracted)


class RlsServicePoliciesMigrationTests(unittest.TestCase):
    """0020 : FORCE RLS, une policy par commande avec WITH CHECK, exception de service."""

    TABLES = (
        "seller_pack_orders",
        "agency_memberships",
        "agency_invites",
        "rnic_access_passes",
        "stripe_webhook_events",
    )

    def setUp(self) -> None:
        self.module = _load_module(VERSIONS_DIR / "0020_rls_service_policies.py")
        self.sql = (VERSIONS_DIR / "0020_rls_service_policies.sql").read_text(encoding="utf-8")

    def test_revision_chains_after_the_linearized_head(self) -> None:
        self.assertEqual(self.module.revision, "0020_rls_service_policies")
        self.assertEqual(self.module.down_revision, "0015_harden_functions")
        extracted = self.module._extract_function("0004_v2_crm_marketplace_sync.sql", "monty_auth_lookup_login")
        self.assertTrue(extracted.endswith("$$ LANGUAGE plpgsql SECURITY DEFINER;"))
        self.assertNotIn("set_config('app.current_role'", extracted)

    def test_forces_rls_on_every_target_table(self) -> None:
        for table in self.TABLES:
            self.assertIn(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;", self.sql, table)
            self.assertIn(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY;", self.sql, table)

    def test_defines_service_role_helper(self) -> None:
        self.assertIn("CREATE OR REPLACE FUNCTION monty_is_service_role()", self.sql)
        self.assertIn("= 'SERVICE'", self.sql)

    def test_one_policy_per_command_with_check(self) -> None:
        for table in self.TABLES:
            for command in ("select", "insert", "update", "delete"):
                self.assertIn(f"CREATE POLICY tenant_{command}_{table} ON {table}", self.sql, f"{table}/{command}")
        self.assertEqual(self.sql.count("WITH CHECK ("), 10)
        self.assertIn("DROP POLICY IF EXISTS tenant_select_seller_pack_orders", self.sql)

    def test_seller_pack_orders_gets_tenant_column_and_backfill(self) -> None:
        self.assertIn("ADD COLUMN IF NOT EXISTS agency_id uuid REFERENCES agencies(id)", self.sql)
        self.assertIn("UPDATE seller_pack_orders spo", self.sql)
        self.assertIn("idx_seller_pack_orders_agency", self.sql)

    def test_downgrade_drops_policies_and_force_rls(self) -> None:
        source = (VERSIONS_DIR / "0020_rls_service_policies.py").read_text(encoding="utf-8")
        downgrade = source[source.index("def downgrade()"):]
        self.assertIn('drops.append(f"DROP POLICY IF EXISTS tenant_{command}_{table} ON {table};")', downgrade)
        self.assertEqual(downgrade.count("_POLICY_TABLES"), 1)
        for table in self.TABLES:
            self.assertIn(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY;", downgrade, table)
        self.assertIn("DROP FUNCTION IF EXISTS monty_is_service_role();", downgrade)
        self.assertIn("DROP COLUMN IF EXISTS agency_id", downgrade)


class RlsRoleHardeningMigrationTests(unittest.TestCase):
    """0021 : rôles dédiés, service non falsifiable, policies d'écriture hiérarchiques."""

    def setUp(self) -> None:
        self.module = _load_module(VERSIONS_DIR / "0021_rls_role_hardening.py")
        self.sql = (VERSIONS_DIR / "0021_rls_role_hardening.sql").read_text(encoding="utf-8")

    def test_revision_chains_after_0020(self) -> None:
        self.assertEqual(self.module.revision, "0021_rls_role_hardening")
        self.assertEqual(self.module.down_revision, "0020_rls_service_policies")

    def test_creates_the_three_dedicated_roles(self) -> None:
        self.assertIn("CREATE ROLE monty_app LOGIN NOSUPERUSER NOBYPASSRLS", self.sql)
        self.assertIn("CREATE ROLE monty_service LOGIN NOSUPERUSER BYPASSRLS", self.sql)
        self.assertIn("CREATE ROLE monty_auth NOLOGIN NOSUPERUSER BYPASSRLS", self.sql)
        self.assertIn("REVOKE monty_service FROM monty_app", self.sql)
        self.assertIn("REVOKE monty_auth FROM monty_app", self.sql)

    def test_service_helper_no_longer_reads_a_guc(self) -> None:
        helper = self.sql[self.sql.index("FUNCTION monty_is_service_role()") : self.sql.index("monty_role_rank(p_role text)")]
        self.assertIn("current_user = 'monty_service'", helper)
        self.assertIn("pg_has_role", helper)
        self.assertNotIn("current_setting", helper)

    def test_role_rank_matches_the_python_scale(self) -> None:
        for role, rank in (("DIRECTOR", 40), ("ADMIN", 30), ("AGENT", 20), ("BUYER", 10)):
            self.assertIn(f"WHEN '{role}'", self.sql)
        self.assertIn("WHEN 'SUPER_ADMIN' THEN 100", self.sql)
        from app.core.rbac import MontyRole, role_rank

        self.assertEqual(role_rank(MontyRole.DIRECTOR), 40)
        self.assertEqual(role_rank(MontyRole.ADMIN), 30)

    def test_sensitive_writes_are_service_only(self) -> None:
        for table in ("seller_pack_orders", "rnic_access_passes", "stripe_webhook_events"):
            insert_policy = self.sql[
                self.sql.index(f"CREATE POLICY tenant_insert_{table} ON {table}") :
            ]
            insert_policy = insert_policy[: insert_policy.index(";")]
            self.assertIn("monty_is_service_role()", insert_policy, table)
            self.assertNotIn("monty_current_agency_id", insert_policy, table)

    def test_memberships_and_invites_use_the_rank_helper(self) -> None:
        for table in ("agency_memberships", "agency_invites"):
            for command in ("insert", "update", "delete"):
                marker = f"CREATE POLICY tenant_{command}_{table} ON {table}"
                self.assertIn(marker, self.sql, f"{table}/{command}")
        for command in ("insert", "update"):
            block = self.sql[self.sql.index(f"CREATE POLICY tenant_{command}_agency_memberships") :]
            block = block[: block.index(";")]
            self.assertIn("monty_role_rank(monty_current_role()) > monty_role_rank(role)", block)
            self.assertIn("upper(role) <> 'SUPER_ADMIN'", block)
        self.assertIn("user_id <> monty_current_user_id()", self.sql)

    def test_no_policy_trusts_the_super_admin_guc(self) -> None:
        policies = self.sql[self.sql.index("-- 2. seller_pack_orders") : self.sql.index("-- 7. Privilèges")]
        self.assertNotIn("monty_is_super_admin()", policies)

    def test_public_privileges_are_revoked(self) -> None:
        self.assertIn("REVOKE ALL ON SCHEMA public FROM PUBLIC", self.sql)
        self.assertIn("REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC", self.sql)
        self.assertIn("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO monty_app", self.sql)

    def test_auth_functions_are_reowned_and_execute_is_restricted(self) -> None:
        self.assertIn("ALTER FUNCTION %s OWNER TO monty_auth", self.sql)
        self.assertIn("REVOKE ALL ON FUNCTION %s FROM PUBLIC", self.sql)
        self.assertIn("GRANT EXECUTE ON FUNCTION %s TO monty_app, monty_service", self.sql)

    def test_downgrade_restores_0020_semantics_without_dropping_roles(self) -> None:
        source = (VERSIONS_DIR / "0021_rls_role_hardening.py").read_text(encoding="utf-8")
        downgrade = source[source.index("_DOWNGRADE_SQL"):]
        self.assertIn("current_setting('app.current_role'", downgrade)
        self.assertIn("DROP FUNCTION IF EXISTS monty_role_rank(text)", downgrade)
        self.assertNotIn("DROP ROLE", downgrade)
        self.assertNotIn("GRANT ALL ON ALL TABLES IN SCHEMA public TO PUBLIC", downgrade)


class RlsResidualFixesMigrationTests(unittest.TestCase):
    """0022 : codes d'invitation hachés, rang dérivé des appartenances, RPC réécrites."""

    def setUp(self) -> None:
        self.module = _load_module(VERSIONS_DIR / "0022_rls_residual_fixes.py")
        self.sql = (VERSIONS_DIR / "0022_rls_residual_fixes.sql").read_text(encoding="utf-8")

    def test_revision_chains_after_0021(self) -> None:
        self.assertEqual(self.module.revision, "0022_rls_residual_fixes")
        self.assertEqual(self.module.down_revision, "0021_rls_role_hardening")

    def test_invite_codes_are_hashed_at_rest(self) -> None:
        self.assertIn("ADD COLUMN IF NOT EXISTS invite_code_hash text", self.sql)
        self.assertIn("encode(digest(invite_code, 'sha256'), 'hex')", self.sql)
        self.assertIn("ALTER COLUMN invite_code DROP NOT NULL", self.sql)
        self.assertIn("UPDATE agency_invites SET invite_code = NULL", self.sql)

    def test_rank_comes_from_the_membership_table(self) -> None:
        body = self.sql[
            self.sql.index("FUNCTION monty_current_role_rank()") :
            self.sql.index("FUNCTION monty_role_rank_for_policy()")
        ]
        self.assertIn("FROM agency_memberships", body)
        self.assertIn("SECURITY DEFINER", body)
        self.assertIn("SET search_path", body)
        self.assertNotIn("monty_current_role()", body)

    def test_policies_never_read_the_role_guc(self) -> None:
        policies = self.sql[self.sql.index("-- 3. Policies") : self.sql.index("-- 4. RPC SECURITY DEFINER")]
        self.assertNotIn("monty_current_role()", policies)
        self.assertNotIn("monty_is_super_admin", policies)
        self.assertIn("monty_role_rank_for_policy()", policies)

    def test_invite_select_is_restricted_to_staff_or_the_inviter(self) -> None:
        block = self.sql[self.sql.index("CREATE POLICY tenant_select_agency_invites") :]
        block = block[: block.index(";")]
        self.assertIn("monty_role_rank_for_policy() >= 30", block)
        self.assertIn("invited_by_user_id = monty_current_user_id()", block)

    def test_membership_writes_require_a_strictly_higher_rank(self) -> None:
        for command in ("update", "delete"):
            block = self.sql[self.sql.index(f"CREATE POLICY tenant_{command}_agency_memberships") :]
            block = block[: block.index(";")]
            self.assertIn("monty_role_rank_for_policy() > monty_role_rank(role)", block, command)
            self.assertIn("user_id <> monty_current_user_id()", block, command)

    def test_seller_pack_orders_select_is_buyer_or_staff_only(self) -> None:
        block = self.sql[self.sql.index("CREATE POLICY tenant_select_seller_pack_orders") :]
        block = block[: block.index(";")]
        self.assertIn("buyer_user_id = monty_current_user_id()::text", block)
        self.assertIn("monty_role_rank_for_policy() >= 20", block)

    def test_rpc_bodies_are_reapplied_without_elevation(self) -> None:
        raw = self.sql[self.sql.index("-- 4. RPC SECURITY DEFINER") : self.sql.index("-- 5. Propriété")]
        bodies = "\n".join(line for line in raw.splitlines() if not line.strip().startswith("--"))
        for name in (
            "monty_auth_register_agency",
            "monty_auth_lookup_login",
            "monty_auth_claim_invite",
            "monty_auth_register_client",
            "monty_submit_public_lead",
        ):
            self.assertIn(f"CREATE OR REPLACE FUNCTION {name}", bodies, name)
        self.assertNotIn("set_config", bodies)
        self.assertNotIn("SUPER_ADMIN", bodies)
        self.assertNotIn("#variable_conflict", bodies)

    def test_claim_invite_checks_hash_expiry_single_use_and_identity(self) -> None:
        block = self.sql[self.sql.index("CREATE OR REPLACE FUNCTION monty_auth_claim_invite") :]
        block = block[: block.index("$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path")]
        self.assertIn("i.invite_code_hash = v_code_hash", block)
        self.assertIn("i.used_at IS NULL", block)
        self.assertIn("i.expires_at > now()", block)
        self.assertIn("FOR UPDATE", block)
        self.assertIn("autre adresse e-mail", block)
        self.assertIn("déjà membre actif", block)
        self.assertIn("DROP FUNCTION IF EXISTS monty_auth_claim_invite(varchar, text, varchar)", self.sql)

    def test_downgrade_restores_0021_without_dropping_roles(self) -> None:
        source = (VERSIONS_DIR / "0022_rls_residual_fixes.py").read_text(encoding="utf-8")
        downgrade = source[source.index("_DOWNGRADE_SQL"):]
        self.assertIn("monty_role_rank(monty_current_role())", downgrade)
        self.assertIn("DROP FUNCTION IF EXISTS monty_role_rank_for_policy()", downgrade)
        self.assertNotIn("DROP ROLE", downgrade)
        # P1 §16-4 : le downgrade doit continuer à lire le hash, pas le code effacé.
        self.assertIn("i.invite_code_hash = v_code_hash", downgrade)
        self.assertNotIn("WHERE i.invite_code = p_invite_code", downgrade)


class RlsSignedContextMigrationTests(unittest.TestCase):
    """0023 : contexte RLS signé (HMAC) — plus aucun GUC brut d'autorisation."""

    def setUp(self) -> None:
        self.module = _load_module(VERSIONS_DIR / "0023_signed_rls_context_port.py")
        self.sql = (VERSIONS_DIR / "0023_signed_rls_context_port.sql").read_text(encoding="utf-8")
        self.source = (VERSIONS_DIR / "0023_signed_rls_context_port.py").read_text(encoding="utf-8")

    def test_revision_chains_after_0022(self) -> None:
        self.assertEqual(self.module.revision, "0023_signed_rls_context_port")
        self.assertEqual(self.module.down_revision, "0022_rls_residual_fixes")

    def test_secret_is_private_and_superuser_only(self) -> None:
        self.assertIn("CREATE SCHEMA IF NOT EXISTS monty_private", self.sql)
        self.assertIn("REVOKE ALL ON SCHEMA monty_private FROM PUBLIC", self.sql)
        self.assertIn("monty_private.rls_context_secrets", self.sql)
        self.assertIn("Only a PostgreSQL superuser or an authorized CREATEROLE+BYPASSRLS migration role may provision the RLS context secret", self.sql)

    def test_payload_verification_is_hmac_and_fails_closed(self) -> None:
        body = self.sql[self.sql.index("FUNCTION public.monty_verified_rls_payload()") :]
        body = body[: body.index("REVOKE ALL ON FUNCTION public.monty_verified_rls_payload()")]
        self.assertIn("hmac(", body)
        self.assertIn("app.rls_context_token", body)
        self.assertIn("EXCEPTION WHEN OTHERS THEN", body)
        self.assertIn("RETURN NULL;", body)
        self.assertIn("v_exp - v_iat > 600", body)

    def test_identity_helpers_read_only_the_verified_payload(self) -> None:
        for name in ("monty_current_agency_id", "monty_current_user_id", "monty_current_role"):
            start = self.sql.index(f"FUNCTION public.{name}()")
            body = self.sql[start : start + 600]
            self.assertIn("monty_verified_rls_payload()", body, name)
            self.assertNotIn("current_setting('app.current_", body, name)
            self.assertIn("SECURITY DEFINER", body, name)

    def test_rank_helper_has_no_raw_guc(self) -> None:
        start = self.sql.index("FUNCTION monty_current_role_rank()")
        body = self.sql[start : start + 500]
        self.assertNotIn("current_setting('app.current_", body)
        self.assertIn("FROM agency_memberships", body)

    def test_claim_invite_email_is_required(self) -> None:
        start = self.sql.index("FUNCTION monty_auth_claim_invite(")
        body = self.sql[start : start + 400]
        self.assertIn("p_email citext\n)", body)
        self.assertNotIn("p_email citext DEFAULT", body)
        self.assertIn("Adresse e-mail du destinataire obligatoire", self.sql)

    def test_claim_invite_refuses_account_takeover(self) -> None:
        start = self.sql.index("FUNCTION monty_auth_claim_invite(")
        body = self.sql[start:]
        body = body[: body.index("$$ LANGUAGE plpgsql SECURITY DEFINER")]
        self.assertIn("v_authenticated IS DISTINCT FROM v_user_id", body)
        self.assertIn("authentifiez-vous", body)

    def test_invite_delete_requires_a_strictly_higher_rank(self) -> None:
        block = self.sql[self.sql.index("CREATE POLICY tenant_delete_agency_invites") :]
        block = block[: block.index(";")]
        self.assertIn("monty_role_rank_for_policy() > monty_role_rank(role)", block)

    def test_downgrade_is_refused_because_it_would_restore_unsigned_guc(self) -> None:
        with self.assertRaises(RuntimeError) as raised:
            self.module.downgrade()
        message = str(raised.exception)
        self.assertIn("forward-only", message)
        self.assertIn("unsigned RLS context", message)
        self.assertNotIn("_DOWNGRADE_SQL", self.source)


class MigrationParentResolutionTests(unittest.TestCase):
    """La 0015 doit rester migrable seule et se linéariser dès que 0013/0014 arrivent."""

    def setUp(self) -> None:
        self.module = _load_module(VERSIONS_DIR / "0015_harden_auth_and_lead_functions.py")

    def test_falls_back_to_0012_without_integration_migrations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.module.resolve_down_revision(pathlib.Path(tmp)), "0012_v3_seller_orders")

    def test_chains_after_brand_advertising_when_only_0013_is_present(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (pathlib.Path(tmp) / "0013_brand_advertising.py").write_text("revision = '0013_brand_advertising'", encoding="utf-8")
            self.assertEqual(self.module.resolve_down_revision(pathlib.Path(tmp)), "0013_brand_advertising")

    def test_chains_after_rls_hardening_when_0014_is_present(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (pathlib.Path(tmp) / "0013_brand_advertising.py").write_text("", encoding="utf-8")
            (pathlib.Path(tmp) / "0014_rls_hardening.py").write_text("", encoding="utf-8")
            self.assertEqual(self.module.resolve_down_revision(pathlib.Path(tmp)), "0014_rls_hardening")

    def test_chains_after_apk_storage_chain_when_0013_and_0014_are_present(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (pathlib.Path(tmp) / "0013_rls_hardening_service_sessions.py").write_text("", encoding="utf-8")
            (pathlib.Path(tmp) / "0014_mobile_release_object_key.py").write_text("", encoding="utf-8")
            self.assertEqual(self.module.resolve_down_revision(pathlib.Path(tmp)), "0014_mobile_release_object_key")

    def test_module_parent_matches_this_tree(self) -> None:
        self.assertEqual(self.module.down_revision, self.module.resolve_down_revision(VERSIONS_DIR))
        self.assertEqual(self.module.down_revision, "0012_v3_seller_orders", "cette branche ne contient pas 0013/0014")


class SignedRlsResidualPolicyMigrationTests(unittest.TestCase):
    """0031 remplace toutes les policies tenant restantes fondées sur un GUC brut."""

    POLICIES = (
        ("agent_execution_logs", "tenant_isolation_agent_logs"),
        ("scout_proposals", "tenant_isolation_scout_proposals"),
        ("pre_etat_date_dossiers", "tenant_isolation_pre_etat"),
        ("authorized_listing_feeds", "tenant_isolation_authorized_feeds"),
        ("authorized_feed_items", "tenant_isolation_authorized_feed_items"),
        ("monty_ai_memories", "monty_ai_memories_tenant_rls"),
        ("monty_ai_conversations", "monty_ai_conversations_tenant_rls"),
        ("monty_ai_pending_actions", "monty_ai_pending_actions_tenant_rls"),
        ("monty_ai_audit_events", "monty_ai_audit_events_tenant_rls"),
        ("agency_module_flags", "agency_module_flags_tenant_rls"),
        ("lead_keyword_rules", "lead_keyword_rules_tenant_rls"),
        ("monty_price_index_configs", "monty_price_index_configs_tenant_rls"),
        ("monty_price_index_history", "monty_price_index_history_tenant_rls"),
    )

    def setUp(self) -> None:
        self.module = _load_module(VERSIONS_DIR / "0031_signed_rls_policy_residuals.py")
        self.sql = (VERSIONS_DIR / "0031_signed_rls_policy_residuals.sql").read_text(encoding="utf-8")

    def test_revision_chains_after_crm_search_criteria(self) -> None:
        self.assertEqual(self.module.revision, "0031_signed_rls_policy_residuals")
        self.assertEqual(self.module.down_revision, "0030_crm_contact_search_criteria")
        self.assertLessEqual(len(self.module.revision), ALEMBIC_VERSION_NUM_LEN)

    def test_all_residual_tenant_policies_use_signed_context_and_force_rls(self) -> None:
        for table, policy in self.POLICIES:
            with self.subTest(table=table):
                self.assertIn(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY;", self.sql)
                self.assertIn(f"ALTER TABLE public.{table} FORCE ROW LEVEL SECURITY;", self.sql)
                self.assertIn(f"DROP POLICY IF EXISTS {policy} ON public.{table};", self.sql)
                marker = f"CREATE POLICY {policy} ON public.{table}"
                self.assertIn(marker, self.sql)
                body = self.sql.split(marker, 1)[1].split(";", 1)[0]
                self.assertIn("USING (agency_id = public.monty_current_agency_id())", body)
                self.assertIn("WITH CHECK (agency_id = public.monty_current_agency_id())", body)
                self.assertNotIn("current_setting", body)

    def test_migration_contains_no_raw_tenant_guc_policy(self) -> None:
        self.assertNotIn("current_setting(", self.sql)

    def test_downgrade_refuses_to_restore_unsigned_tenant_gucs(self) -> None:
        with self.assertRaises(RuntimeError) as raised:
            self.module.downgrade()
        self.assertIn("forward-only", str(raised.exception))
        self.assertIn("unsigned tenant GUC policies", str(raised.exception))


if __name__ == "__main__":
    unittest.main()


class RlsRoleRankCapMigrationTests(unittest.TestCase):
    """0024 : rang plafonné par le rôle signé (audit SECURITY §17 P0)."""

    def setUp(self) -> None:
        self.module = _load_module(VERSIONS_DIR / "0024_role_rank_cap.py")
        self.sql = (VERSIONS_DIR / "0024_role_rank_cap.sql").read_text(encoding="utf-8")
        self.source = (VERSIONS_DIR / "0024_role_rank_cap.py").read_text(encoding="utf-8")

    def test_revision_chains_after_0023(self) -> None:
        self.assertEqual(self.module.revision, "0024_role_rank_cap")
        self.assertEqual(self.module.down_revision, "0023_signed_rls_context_port")

    def test_rank_is_capped_by_the_signed_role(self) -> None:
        body = self.sql[self.sql.index("FUNCTION monty_current_role_rank()") :]
        body = body[: body.index("$$ LANGUAGE")]
        self.assertIn("WHEN monty_current_role() = 'SUPER_ADMIN' THEN 100", body)
        self.assertIn("LEAST(", body)
        self.assertIn("monty_role_rank(monty_current_role())", body)
        self.assertIn("FROM agency_memberships", body)
        self.assertNotIn("GREATEST(", body)

    def test_claim_refuses_a_foreign_address_for_authenticated_sessions(self) -> None:
        body = self.sql[self.sql.index("FUNCTION monty_auth_claim_invite(") :]
        body = body[: body.index("$$ LANGUAGE plpgsql SECURITY DEFINER")]
        self.assertIn("v_authenticated IS NOT NULL", body)
        self.assertIn("autre adresse e-mail que celle de votre compte", body)

    def test_downgrade_is_refused_because_it_would_restore_the_uncapped_rank(self) -> None:
        with self.assertRaises(RuntimeError) as raised:
            self.module.downgrade()
        message = str(raised.exception)
        self.assertIn("forward-only", message)
        self.assertIn("unsigned RLS context", message)
        self.assertNotIn("_DOWNGRADE_SQL", self.source)


class MigrationConcurrencyTests(unittest.TestCase):
    """[§17 P1-4] Les migrations sont sérialisées par un verrou consultatif."""

    def test_env_takes_an_advisory_lock_around_migrations(self) -> None:
        env = (BACKEND_DIR / "alembic" / "env.py").read_text(encoding="utf-8")
        self.assertIn("pg_advisory_lock", env)
        self.assertIn("pg_advisory_unlock", env)
        self.assertIn("_MIGRATION_LOCK_KEY", env)

    def test_env_accepts_standard_postgresql_dsn_with_psycopg3(self) -> None:
        env = (BACKEND_DIR / "alembic" / "env.py").read_text(encoding="utf-8")
        self.assertIn('database_url.startswith("postgresql://")', env)
        self.assertIn('"postgresql://", "postgresql+psycopg://"', env)


class UsersRlsMigrationTests(unittest.TestCase):
    """0033 : la table globale users ne doit plus être ouverte au rôle runtime."""

    def setUp(self) -> None:
        self.sql = (VERSIONS_DIR / "0033_users_rls_hardening.sql").read_text(encoding="utf-8")
        self.module = _load_module(VERSIONS_DIR / "0033_users_rls_hardening.py")

    def test_revision_chains_after_0032(self) -> None:
        self.assertEqual(self.module.revision, "0033_users_rls_hardening")
        self.assertEqual(self.module.down_revision, "0032_client_doc_notify_rpc")

    def test_users_are_forced_under_rls(self) -> None:
        self.assertIn("ALTER TABLE public.users ENABLE ROW LEVEL SECURITY", self.sql)
        self.assertIn("ALTER TABLE public.users FORCE ROW LEVEL SECURITY", self.sql)
        self.assertIn("CREATE POLICY users_select_tenant", self.sql)

    def test_runtime_role_loses_direct_writes(self) -> None:
        self.assertIn("REVOKE INSERT, UPDATE, DELETE ON TABLE public.users FROM monty_app", self.sql)
        self.assertIn("GRANT SELECT ON TABLE public.users TO monty_app", self.sql)

    def test_email_check_and_login_timestamp_use_security_definer_rpcs(self) -> None:
        self.assertIn("FUNCTION public.monty_auth_email_exists(citext)", self.sql)
        self.assertIn("FUNCTION public.monty_auth_mark_login(uuid)", self.sql)
        self.assertIn("OWNER TO monty_auth", self.sql)

    def test_downgrade_refuses_to_reopen_users(self) -> None:
        with self.assertRaises(RuntimeError) as raised:
            self.module.downgrade()
        self.assertIn("forward-only", str(raised.exception))


class FirebaseRpcTrustMigrationTests(unittest.TestCase):
    """0034 : aucun rattachement Firebase fondé sur un booléen appelant."""

    def setUp(self) -> None:
        self.sql = (VERSIONS_DIR / "0034_firebase_rpc_trust.sql").read_text(encoding="utf-8")
        self.module = _load_module(VERSIONS_DIR / "0034_firebase_rpc_trust.py")

    def test_revision_chains_after_0033(self) -> None:
        self.assertEqual(self.module.revision, "0034_firebase_rpc_trust")
        self.assertEqual(self.module.down_revision, "0033_users_rls_hardening")

    def test_exchange_never_updates_users(self) -> None:
        body = self.sql[self.sql.index("FUNCTION public.monty_auth_firebase_exchange(") :]
        body = body[: body.index("ALTER FUNCTION public.monty_auth_firebase_exchange")]
        self.assertNotIn("UPDATE public.users", body)
        self.assertIn("u.firebase_uid = p_firebase_uid", body)
        self.assertIn("p_email_verified boolean", body)

    def test_linking_is_service_only(self) -> None:
        body = self.sql[self.sql.index("FUNCTION public.monty_service_link_firebase_identity(") :]
        self.assertIn("GRANT EXECUTE ON FUNCTION public.monty_service_link_firebase_identity", self.sql)
        self.assertIn("TO monty_service;", self.sql)
        self.assertNotIn("TO monty_app, monty_service;", body)

    def test_downgrade_refuses_to_restore_caller_trust(self) -> None:
        with self.assertRaises(RuntimeError) as raised:
            self.module.downgrade()
        self.assertIn("forward-only", str(raised.exception))


class FirebaseClientIdentityMigrationTests(unittest.TestCase):
    """0035 : les clients Firebase reçoivent des UUID réels et ne rattachent aucun e-mail."""

    def setUp(self) -> None:
        self.sql = (VERSIONS_DIR / "0035_firebase_client_identity.sql").read_text(encoding="utf-8")
        self.module = _load_module(VERSIONS_DIR / "0035_firebase_client_identity.py")

    def test_revision_chains_after_0034(self) -> None:
        self.assertEqual(self.module.revision, "0035_firebase_client_identity")
        self.assertEqual(self.module.down_revision, "0034_firebase_rpc_trust")

    def test_existing_email_is_refused_not_linked(self) -> None:
        body = self.sql[self.sql.index("FUNCTION public.monty_auth_firebase_resolve_client(") :]
        body = body[: body.index("ALTER FUNCTION public.monty_auth_firebase_resolve_client")]
        self.assertIn("IF EXISTS (SELECT 1 FROM public.users WHERE email = p_email) THEN", body)
        self.assertIn("RETURN;", body)
        self.assertIn("m.role IN ('BUYER', 'SELLER')", body)

    def test_only_buyer_and_seller_can_be_created(self) -> None:
        self.assertIn("IF v_role NOT IN ('BUYER', 'SELLER') THEN", self.sql)
        self.assertIn("INSERT INTO public.agency_memberships", self.sql)

    def test_downgrade_refuses_to_restore_non_uuid_identity(self) -> None:
        with self.assertRaises(RuntimeError) as raised:
            self.module.downgrade()
        self.assertIn("forward-only", str(raised.exception))


class GlobalTableDeleteMigrationTests(unittest.TestCase):
    """0036 : le rôle runtime ne supprime pas les tables globales."""

    def setUp(self) -> None:
        self.sql = (VERSIONS_DIR / "0036_global_tables_no_runtime_delete.sql").read_text(encoding="utf-8")
        self.module = _load_module(VERSIONS_DIR / "0036_global_tables_no_runtime_delete.py")

    def test_revision_chains_after_0035(self) -> None:
        self.assertEqual(self.module.revision, "0036_global_no_runtime_delete")
        self.assertEqual(self.module.down_revision, "0035_firebase_client_identity")

    def test_each_global_table_loses_runtime_delete(self) -> None:
        for table in (
            "agent_governance_state",
            "country_jurisdiction_packs",
            "dvf_mutations_cache",
            "mobile_app_releases",
            "monty_ai_engine_configs",
            "whatsapp_consent_events",
        ):
            self.assertIn(f"REVOKE DELETE ON TABLE public.{table} FROM monty_app;", self.sql)

    def test_downgrade_refuses_to_restore_delete(self) -> None:
        with self.assertRaises(RuntimeError) as raised:
            self.module.downgrade()
        self.assertIn("forward-only", str(raised.exception))


class PublicClientTenantMigrationTests(unittest.TestCase):
    """0037 : les particuliers ne rejoignent jamais la première agence métier."""

    def setUp(self) -> None:
        self.sql = (VERSIONS_DIR / "0037_public_client_tenant.sql").read_text(encoding="utf-8")
        self.module = _load_module(VERSIONS_DIR / "0037_public_client_tenant.py")

    def test_revision_chains_after_0036(self) -> None:
        self.assertEqual(self.module.revision, "0037_public_client_tenant")
        self.assertEqual(self.module.down_revision, "0036_global_no_runtime_delete")

    def test_public_tenants_are_explicit_and_flag_guarded(self) -> None:
        self.assertIn("is_public_client_tenant", self.sql)
        self.assertIn("00000000-0000-0000-0000-0000000000c1", self.sql)
        self.assertIn("00000000-0000-0000-0000-0000000000c2", self.sql)

    def test_client_registration_does_not_select_the_first_agency(self) -> None:
        body = self.sql[self.sql.index("FUNCTION public.monty_auth_register_client(") :]
        body = body[: body.index("ALTER FUNCTION public.monty_auth_register_client")]
        self.assertIn("is_public_client_tenant", body)
        self.assertNotIn("ORDER BY a.created_at ASC", body)
        self.assertNotIn("FROM agencies a", body)

    def test_firebase_client_creation_does_not_select_the_first_agency(self) -> None:
        body = self.sql[self.sql.index("FUNCTION public.monty_auth_firebase_resolve_client(") :]
        body = body[: body.index("ALTER FUNCTION public.monty_auth_firebase_resolve_client")]
        self.assertIn("is_public_client_tenant", body)
        self.assertNotIn("ORDER BY a.created_at ASC", body)
        self.assertNotIn("FROM public.agencies AS a\n  WHERE a.country_code", body)

    def test_document_notification_is_bound_to_signed_context(self) -> None:
        body = self.sql[self.sql.index("FUNCTION public.monty_client_document_notify(") :]
        body = body[: body.index("ALTER FUNCTION public.monty_client_document_notify")]
        self.assertIn("monty_current_agency_id()", body)
        self.assertIn("monty_current_user_id()", body)
        self.assertIn("d.owner_user_id = p_user_id", body)

    def test_downgrade_refuses_to_restore_implicit_attachment(self) -> None:
        with self.assertRaises(RuntimeError) as raised:
            self.module.downgrade()
        self.assertIn("forward-only", str(raised.exception))
