"""CI : les DSN de déploiement ne doivent pas utiliser un rôle privilégié (audit SECURITY §14)."""

from __future__ import annotations

import asyncio
import os
import pathlib
import unittest
from unittest.mock import patch

from app.core.config import load_settings
from app.db.runtime_guard import UnsafeRuntimeRoleError, verify_runtime_role

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
COMPOSE = REPO_ROOT / "monty-saas" / "docker-compose.yml"
RENDER = REPO_ROOT / "render.yaml"
INIT_SCRIPT = REPO_ROOT / "monty-saas" / "backend" / "scripts" / "init_db_roles.sql"
PREFLIGHT_SCRIPT = REPO_ROOT / "monty-saas" / "backend" / "scripts" / "preflight_db_roles.sql"


class RuntimeRoleConfigurationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.compose = COMPOSE.read_text(encoding="utf-8")
        self.render = RENDER.read_text(encoding="utf-8")

    def test_compose_runtime_uses_the_unprivileged_app_role(self) -> None:
        self.assertIn("DATABASE_URL: postgresql+asyncpg://monty_app:", self.compose)
        self.assertNotIn("DATABASE_URL: postgresql+asyncpg://monty:", self.compose)

    def test_compose_worker_uses_the_unprivileged_app_role(self) -> None:
        worker_block = self.compose[self.compose.index("  worker:") : self.compose.index("  frontend:")]
        self.assertIn("DATABASE_URL: postgresql+asyncpg://monty_app:", worker_block)
        self.assertIn("SERVICE_DATABASE_URL: postgresql+asyncpg://monty_service:", worker_block)

    def test_compose_separates_migration_and_service_roles(self) -> None:
        self.assertIn("DATABASE_URL_SYNC: postgresql+psycopg://monty:", self.compose)
        self.assertIn("SERVICE_DATABASE_URL: postgresql+asyncpg://monty_service:", self.compose)
        self.assertIn("init_db_roles.sql", self.compose)

    def test_render_declares_the_three_connection_secrets(self) -> None:
        for key in ("DATABASE_URL", "SERVICE_DATABASE_URL", "DATABASE_URL_SYNC"):
            self.assertIn(f"- key: {key}", self.render)
        self.assertIn('if [ -n "$DATABASE_URL_SYNC" ]', self.render)

    def test_init_script_hardens_the_roles(self) -> None:
        script = INIT_SCRIPT.read_text(encoding="utf-8")
        self.assertIn("CREATE ROLE monty_app LOGIN NOSUPERUSER NOBYPASSRLS", script)
        self.assertIn("CREATE ROLE monty_service LOGIN NOSUPERUSER BYPASSRLS", script)
        self.assertIn("CREATE ROLE monty_auth NOLOGIN NOSUPERUSER BYPASSRLS", script)
        self.assertIn("REVOKE monty_service FROM monty_app", script)
        self.assertIn("REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC", script)
        self.assertIn("MONTY_APP_PASSWORD", script)
        self.assertIn("MONTY_SERVICE_PASSWORD", script)
        self.assertNotIn("monty_app_dev_password", script)
        self.assertNotIn("monty_service_dev_password", script)
        self.assertIn("length(:'app_password') >= 32", script)
        self.assertIn("length(:'service_password') >= 32", script)
        self.assertIn("\\quit 1", script)

    def test_init_script_keeps_the_hardening_of_migrations_0033_and_0036(self) -> None:
        script = INIT_SCRIPT.read_text(encoding="utf-8")
        # Rejouer ce script après `alembic upgrade head` ne doit pas rouvrir les écritures
        # que les migrations ont fermées.
        self.assertIn("REVOKE INSERT, UPDATE, DELETE ON TABLE public.users FROM monty_app", script)
        self.assertIn("REVOKE DELETE ON TABLE public.%I FROM monty_app", script)
        self.assertIn("to_regclass", script)
        for table in (
            "agent_governance_state",
            "country_jurisdiction_packs",
            "dvf_mutations_cache",
            "mobile_app_releases",
            "monty_ai_engine_configs",
            "whatsapp_consent_events",
        ):
            self.assertIn(f"'{table}'", script, table)

    def test_preflight_rejects_privileged_or_unconfigured_service_roles(self) -> None:
        preflight = PREFLIGHT_SCRIPT.read_text(encoding="utf-8")
        self.assertIn("rolname = 'monty_service' AND rolcanlogin AND NOT rolsuper AND rolbypassrls AND rolpassword IS NOT NULL", preflight)
        self.assertIn("rolname = 'monty_auth' AND NOT rolcanlogin AND NOT rolsuper AND rolbypassrls", preflight)

    def test_production_without_database_url_fails_closed(self) -> None:
        with patch.dict(os.environ, {"ENVIRONMENT": "production", "DATABASE_URL": ""}, clear=False):
            settings = load_settings()
            with self.assertRaises(UnsafeRuntimeRoleError):
                asyncio.run(verify_runtime_role(settings))


if __name__ == "__main__":
    unittest.main()
