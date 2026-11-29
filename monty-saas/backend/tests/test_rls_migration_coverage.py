"""Garde générique : toute table portant `agency_id` doit être sous RLS forcée.

La migration 0013 durcit 39 tables nommées à la main. Une migration future qui
ajoute une table multi-tenant sans politique repasserait inaperçue jusqu'à la
production — c'est exactement le type d'oubli qu'un audit ponctuel ne détecte
pas. Ce test lit les migrations, sans base de données.
"""
from __future__ import annotations

import pathlib
import re
import sys
import unittest

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

VERSIONS_DIR = BACKEND_DIR / "alembic" / "versions"

# Tables multi-tenant assumées hors RLS, avec la raison et la suite prévue.
# Toute nouvelle entrée doit être justifiée : la liste par défaut est vide.
RLS_EXEMPT: dict[str, str] = {
    "stripe_webhook_events": (
        "Journal d'idempotence des webhooks Stripe : aucune lecture applicative "
        "(seul un INSERT ... ON CONFLICT DO NOTHING), et l'INSERT précède le "
        "positionnement du contexte tenant dans la transaction. L'activer exige "
        "de poser `app.current_role = 'SERVICE'` en tête de "
        "`record_webhook_and_update_agency` (postgres_repositories.py) puis de "
        "vérifier sur une base PostgreSQL réelle — non réalisable hors conteneur PG."
    ),
}

_CREATE_TABLE = re.compile(
    r"CREATE TABLE(?: IF NOT EXISTS)?\s+(?:public\.)?(\w+)\s*\((.*?)\n\s*\);",
    re.IGNORECASE | re.DOTALL,
)
_ENABLE = re.compile(
    r"ALTER TABLE\s+(?:IF EXISTS\s+)?(?:public\.)?(\w+)\s+ENABLE ROW LEVEL SECURITY",
    re.IGNORECASE,
)
_FORCE = re.compile(
    r"ALTER TABLE\s+(?:IF EXISTS\s+)?(?:public\.)?(\w+)\s+FORCE ROW LEVEL SECURITY",
    re.IGNORECASE,
)


def _scan() -> tuple[set[str], set[str], set[str]]:
    tenant: set[str] = set()
    enabled: set[str] = set()
    forced: set[str] = set()
    for path in sorted(VERSIONS_DIR.glob("*.sql")):
        sql = path.read_text(encoding="utf-8")
        for match in _CREATE_TABLE.finditer(sql):
            if re.search(r"\bagency_id\b", match.group(2), re.IGNORECASE):
                tenant.add(match.group(1).lower())
        enabled |= {m.group(1).lower() for m in _ENABLE.finditer(sql)}
        forced |= {m.group(1).lower() for m in _FORCE.finditer(sql)}
    return tenant, enabled, forced


class RlsMigrationCoverageTests(unittest.TestCase):
    def test_migrations_are_discoverable(self) -> None:
        tenant, _, _ = _scan()
        # Garde-fou : si le format des migrations change, le scan devient muet.
        self.assertGreater(len(tenant), 20, "scan des migrations vide ou cassé")

    def test_every_tenant_table_has_force_row_level_security(self) -> None:
        tenant, enabled, forced = _scan()
        missing = sorted(tenant - forced - set(RLS_EXEMPT))
        self.assertEqual(
            missing,
            [],
            "Table(s) portant agency_id sans FORCE ROW LEVEL SECURITY : "
            f"{missing}. Ajouter ENABLE + FORCE + politique, ou justifier dans RLS_EXEMPT.",
        )

    def test_every_tenant_table_has_rls_enabled(self) -> None:
        tenant, enabled, _ = _scan()
        missing = sorted(tenant - enabled - set(RLS_EXEMPT))
        self.assertEqual(missing, [], f"Table(s) portant agency_id sans RLS : {missing}")

    def test_exemptions_are_still_relevant(self) -> None:
        """Une exemption qui ne correspond plus à aucune table doit disparaître."""
        tenant, _, forced = _scan()
        stale = sorted(set(RLS_EXEMPT) - tenant)
        self.assertEqual(stale, [], f"Exemptions obsolètes à retirer : {stale}")
        covered = sorted(set(RLS_EXEMPT) & forced)
        self.assertEqual(covered, [], f"Tables exemptées désormais protégées à retirer : {covered}")

    def test_tenant_isolation_policies_are_not_dropped_without_replacement(self) -> None:
        """Un `DROP POLICY` doit être suivi d'un `CREATE POLICY` du même nom."""
        for path in sorted(VERSIONS_DIR.glob("*.sql")):
            sql = path.read_text(encoding="utf-8")
            dropped = set(re.findall(r"DROP POLICY(?: IF EXISTS)?\s+(\w+)\s+ON", sql, re.IGNORECASE))
            created = set(re.findall(r"CREATE POLICY\s+(\w+)\s+ON", sql, re.IGNORECASE))
            dangling = {name for name in dropped - created if "monty_" not in name}
            self.assertEqual(
                dangling,
                set(),
                f"{path.name} supprime des politiques sans les redéfinir : {sorted(dangling)}",
            )


if __name__ == "__main__":
    unittest.main()
