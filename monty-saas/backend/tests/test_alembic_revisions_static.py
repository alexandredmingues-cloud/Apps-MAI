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

    def test_security_definer_functions_elevate_context_for_force_rls(self) -> None:
        for sql_file, function_name in (
            ("0004_v2_crm_marketplace_sync.sql", "monty_auth_register_agency"),
            ("0004_v2_crm_marketplace_sync.sql", "monty_auth_lookup_login"),
            ("0004_v2_crm_marketplace_sync.sql", "monty_auth_claim_invite"),
            ("0009_notaries_rnic_interconnections.sql", "monty_auth_register_client"),
            ("0009_notaries_rnic_interconnections.sql", "monty_submit_public_lead"),
        ):
            body = _function_sql(sql_file, function_name)
            self.assertIn("set_config('app.current_role', 'SUPER_ADMIN', true)", body, function_name)
            self.assertIn("COALESCE(v_previous_role, '')", body, function_name)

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
        self.assertIn("set_config('app.current_role', 'SUPER_ADMIN', true)", extracted)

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

    def test_module_parent_matches_this_tree(self) -> None:
        self.assertEqual(self.module.down_revision, self.module.resolve_down_revision(VERSIONS_DIR))
        self.assertEqual(self.module.down_revision, "0012_v3_seller_orders", "cette branche ne contient pas 0013/0014")


if __name__ == "__main__":
    unittest.main()
