"""Régression du port #21/#5 : chaîne unique, pas de GUC brut, ACL SECURITY DEFINER."""
from __future__ import annotations

import pathlib
import unittest

VERSIONS = pathlib.Path(__file__).resolve().parents[1] / "alembic" / "versions"


def _read(name: str) -> str:
    return (VERSIONS / name).read_text(encoding="utf-8")


class ConvergenceMigrationGuardsTests(unittest.TestCase):
    def test_single_chain_0025_to_0029(self) -> None:
        expected = {
            "0025_rls_force_marketplace.py": ("0025_rls_force_marketplace", "0024_role_rank_cap"),
            "0026_auth_session_revalidation.py": ("0026_auth_session_revalidation", "0025_rls_force_marketplace"),
            "0027_mobile_object_key.py": ("0027_mobile_object_key", "0026_auth_session_revalidation"),
            "0028_mobile_version_unique.py": ("0028_mobile_version_unique", "0027_mobile_object_key"),
            "0029_dvf_geospatial_cache.py": ("0029_dvf_geospatial_cache", "0028_mobile_version_unique"),
        }
        for filename, (revision, parent) in expected.items():
            text = _read(filename)
            self.assertIn(f'revision = "{revision}"', text)
            self.assertIn(f'down_revision = "{parent}"', text)

    def test_0025_does_not_restore_raw_guc_or_legacy_policies(self) -> None:
        sql = _read("0025_rls_force_marketplace.sql")
        self.assertNotIn("app.current_", sql)
        self.assertNotIn("tenant_isolation_rnic_passes", sql)
        self.assertNotIn("tenant_isolation_seller_pack_orders", sql)
        self.assertIn("FORCE ROW LEVEL SECURITY", sql)
        self.assertIn("public_marketplace_read_published", sql)
        self.assertIn("monty_current_agency_id() IS NULL", sql)

    def test_0026_functions_are_least_privilege(self) -> None:
        sql = _read("0026_auth_session_revalidation.sql")
        self.assertNotIn("current_setting('app.auth_validation'", sql)
        self.assertNotIn("set_config('app.auth_validation'", sql)
        self.assertIn("OWNER TO monty_auth", sql)
        self.assertIn("REVOKE ALL ON FUNCTION", sql)
        self.assertIn("TO monty_app, monty_service", sql)
        self.assertIn("SET search_path = pg_catalog, public, pg_temp", sql)
        self.assertNotIn("GRANT EXECUTE ON FUNCTION monty_auth_firebase_exchange(varchar, citext, boolean, uuid) TO PUBLIC", sql)

    def test_0027_and_0028_are_additive(self) -> None:
        self.assertIn("ADD COLUMN IF NOT EXISTS object_key", _read("0027_mobile_object_key.sql"))
        self.assertIn("CREATE UNIQUE INDEX IF NOT EXISTS uq_mobile_app_releases_package_version", _read("0028_mobile_version_unique.sql"))
        self.assertNotIn("DELETE FROM", _read("0028_mobile_version_unique.sql"))


if __name__ == "__main__":
    unittest.main()
