"""A-37 — porte de rôle des 10 policies tenant restées agence-large (migration 0043).

Ces tests s'exécutent sous le rôle runtime réel `monty_app` (NOSUPERUSER, NOBYPASSRLS) avec
un contexte HMAC signé, comme la CI. Ils prouvent, table par table, ce que la policy 0043
autorise et refuse : aucun rôle portail (BUYER, SELLER) ne lit ni ne modifie les données
d'exploitation de l'agence, un jeton DIRECTOR dont l'adhésion persistée est devenue un rôle
portail ou est suspendue ne conserve rien, et les parcours réellement servis (module flags,
index de prix, actions en attente) restent fonctionnels pour leur propriétaire.
"""

from __future__ import annotations

import unittest

import psycopg

from tests.test_postgres_migrations_integration import (
    AGENCY_A,
    AGENCY_B,
    APP_ROLE,
    USER_A,
    USER_ADMIN,
    USER_AGENT,
    USER_ASSISTANT,
    USER_B,
    USER_BUYER,
    USER_BUYER2,
    USER_SELLER,
    RlsHarness,
)

STAFF_TABLES = (
    "agent_execution_logs",
    "authorized_listing_feeds",
    "authorized_feed_items",
    "lead_keyword_rules",
    "pre_etat_date_dossiers",
    "scout_proposals",
)
ASSISTANT_TABLES = (
    "authorized_listing_feeds",
    "authorized_feed_items",
    "lead_keyword_rules",
    "pre_etat_date_dossiers",
    "scout_proposals",
)
MEMBER_READ_TABLES = ("agency_module_flags", "monty_price_index_configs")
USER_SCOPED_TABLES = ("monty_ai_pending_actions", "monty_price_index_history")
ALL_TABLES = STAFF_TABLES + MEMBER_READ_TABLES + USER_SCOPED_TABLES

PROPERTY_A = "33333333-3333-3333-3333-333333333333"
FEED_A = "11111111-1111-1111-1111-111111111111"


class A37AgencyScopeHarness(RlsHarness):
    """Schéma 0043 + agences A/B + membres portail et staff + une ligne par table."""

    def setUp(self) -> None:
        super().setUp()
        self._execute(
            "INSERT INTO users (id, email, password_hash, display_name) VALUES "
            "(%(s)s, 'vendeur.a@test.fr', 'hash', 'Vendeur A'), "
            "(%(as_)s, 'assistante.a@test.fr', 'hash', 'Assistante A')",
            {"s": USER_SELLER, "as_": USER_ASSISTANT},
            as_super_admin=True,
        )
        self._execute(
            "INSERT INTO agency_memberships (agency_id, user_id, role, status) VALUES "
            "(%(a)s, %(s)s, 'SELLER', 'ACTIVE'), (%(a)s, %(as_)s, 'ASSISTANT', 'ACTIVE')",
            {"a": AGENCY_A, "s": USER_SELLER, "as_": USER_ASSISTANT},
            as_super_admin=True,
        )
        self._seed_rows()

    # --- données non vacuées ------------------------------------------------
    def _seed_rows(self) -> None:
        self._execute(
            "INSERT INTO agency_module_flags (agency_id, module_key, status, visible) VALUES "
            "(%(a)s, 'CRM', 'ACTIF', true), (%(b)s, 'CRM', 'ACTIF', true)",
            {"a": AGENCY_A, "b": AGENCY_B},
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO agent_execution_logs
                (agency_id, actor_user_id, agent_id, model_used, sanitized_input, output_summary)
            VALUES (%(a)s, %(ua)s, 'monty-scout', 'gpt', 'in', 'ok'),
                   (%(b)s, %(ub)s, 'monty-scout', 'gpt', 'in', 'ok')
            """,
            {"a": AGENCY_A, "b": AGENCY_B, "ua": USER_A, "ub": USER_B},
            as_super_admin=True,
        )
        self._execute(
            "INSERT INTO properties (id, agency_id, assigned_agent_id, title, sector, "
            "property_type, price_euro, surface_m2) VALUES "
            "('33333333-3333-3333-3333-333333333333', %(a)s, %(ua)s, 'p', 'Lyon', 'APPARTEMENT', 300000, 60), "
            "('44444444-4444-4444-4444-444444444444', %(b)s, %(ub)s, 'p', 'Lyon', 'APPARTEMENT', 300000, 60)",
            {"a": AGENCY_A, "b": AGENCY_B, "ua": USER_A, "ub": USER_B},
            as_super_admin=True,
        )
        self._execute(
            "INSERT INTO authorized_listing_feeds (id, agency_id, name, publisher_type, feed_format, feed_url) VALUES "
            "('11111111-1111-1111-1111-111111111111', %(a)s, 'f', 'AGENCE', 'XML', 'http://x'), "
            "('22222222-2222-2222-2222-222222222222', %(b)s, 'fb', 'AGENCE', 'XML', 'http://x')",
            {"a": AGENCY_A, "b": AGENCY_B},
            as_super_admin=True,
        )
        self._execute(
            "INSERT INTO authorized_feed_items (feed_id, external_id, agency_id, property_id) VALUES "
            "('11111111-1111-1111-1111-111111111111', 'ext', %(a)s, '33333333-3333-3333-3333-333333333333'), "
            "('22222222-2222-2222-2222-222222222222', 'ext', %(b)s, '44444444-4444-4444-4444-444444444444')",
            {"a": AGENCY_A, "b": AGENCY_B},
            as_super_admin=True,
        )
        self._execute(
            "INSERT INTO lead_keyword_rules (id, agency_id, category, keyword) VALUES "
            "('kw-a', %(a)s, 'ACHAT', 'loft'), ('kw-b', %(b)s, 'ACHAT', 'loft')",
            {"a": AGENCY_A, "b": AGENCY_B},
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO monty_ai_pending_actions
                (id, agency_id, requested_by_user_id, action_type, title, summary)
            VALUES ('55555555-5555-5555-5555-555555555555', %(a)s, %(b2)s,
                    'SEND_CLIENT_MESSAGE', 'action de l acheteur 2', 's'),
                   ('66666666-6666-6666-6666-666666666666', %(b)s, %(ub)s,
                    'SEND_CLIENT_MESSAGE', 'action agence B', 's')
            """,
            {"a": AGENCY_A, "b": AGENCY_B, "b2": USER_BUYER2, "ub": USER_B},
            as_super_admin=True,
        )
        self._execute(
            "INSERT INTO monty_price_index_configs (agency_id) VALUES (%(a)s), (%(b)s)",
            {"a": AGENCY_A, "b": AGENCY_B},
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO monty_price_index_history
                (id, agency_id, title, city, property_kind, asking_price_euro,
                 estimated_market_value, gap_percent, category, confidence_tier, evaluated_by)
            VALUES ('h-a', %(a)s, 't', 'Lyon', 'APPARTEMENT', 300000, 290000, 3.3,
                    'APPARTEMENT', 'MOYENNE', %(ua)s),
                   ('h-b', %(b)s, 't', 'Lyon', 'APPARTEMENT', 300000, 290000, 3.3,
                    'APPARTEMENT', 'MOYENNE', %(ub)s)
            """,
            {"a": AGENCY_A, "b": AGENCY_B, "ua": USER_A, "ub": USER_B},
            as_super_admin=True,
        )
        self._execute(
            "INSERT INTO pre_etat_date_dossiers "
            "(agency_id, dossier_ref, document_version, payload_json, result_json) VALUES "
            "(%(a)s, 'ref', 'v1', '{}'::jsonb, '{}'::jsonb), (%(b)s, 'ref', 'v1', '{}'::jsonb, '{}'::jsonb)",
            {"a": AGENCY_A, "b": AGENCY_B},
            as_super_admin=True,
        )
        self._execute(
            """
            INSERT INTO scout_proposals
                (agency_id, created_by_user_id, target_contact_name, channel, legal_basis, message_draft)
            VALUES (%(a)s, %(ua)s, 'Jean', 'EMAIL', 'INTERET_LEGITIME', 'm'),
                   (%(b)s, %(ub)s, 'Jean', 'EMAIL', 'INTERET_LEGITIME', 'm')
            """,
            {"a": AGENCY_A, "b": AGENCY_B, "ua": USER_A, "ub": USER_B},
            as_super_admin=True,
        )

    # --- helpers -----------------------------------------------------------
    def _visible(self, table: str, where: str = "", params: dict | None = None, **identity) -> int:
        sql = f"SELECT count(*) FROM {table}" + (f" WHERE {where}" if where else "")
        rows, _ = self._run_as(APP_ROLE, sql, params, **identity)
        return int(rows[0][0])

    def _attempt(self, sql: str, params: dict, **identity) -> int:
        _, rowcount = self._run_as(APP_ROLE, sql, params, **identity)
        return rowcount

    def _assert_denied(self, sql: str, params: dict, **identity) -> None:
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            self._run_as(APP_ROLE, sql, params, **identity)

    def _buyer(self, user: str = USER_BUYER) -> dict:
        return {"agency": AGENCY_A, "user": user, "role": "BUYER"}

    def _seller(self) -> dict:
        return {"agency": AGENCY_A, "user": USER_SELLER, "role": "SELLER"}

    def _staff(self, role: str, user: str) -> dict:
        return {"agency": AGENCY_A, "user": user, "role": role}


class A37PolicyInventoryTests(A37AgencyScopeHarness):
    """Verrou de schéma : la liste des policies et les portes de rôle attendues."""

    def test_agency_module_flags_splits_member_read_and_manage_write(self) -> None:
        rows = self._fetchall(
            "SELECT policyname, cmd, qual, with_check FROM pg_policies "
            "WHERE schemaname='public' AND tablename='agency_module_flags' ORDER BY policyname"
        )
        names = {row[0]: (row[1], row[2] or "", row[3] or "") for row in rows}
        self.assertEqual(set(names), {"agency_module_flags_tenant_select", "agency_module_flags_tenant_write"})
        self.assertIn("monty_persisted_role", names["agency_module_flags_tenant_select"][1])
        self.assertIn("monty_persisted_role", names["agency_module_flags_tenant_write"][1])
        self.assertIn("monty_persisted_role", names["agency_module_flags_tenant_write"][2])

    def test_price_index_configs_splits_member_read_and_manage_write(self) -> None:
        rows = self._fetchall(
            "SELECT policyname, qual, with_check FROM pg_policies "
            "WHERE schemaname='public' AND tablename='monty_price_index_configs' ORDER BY policyname"
        )
        names = {row[0]: (row[1] or "", row[2] or "") for row in rows}
        self.assertEqual(
            set(names),
            {"monty_price_index_configs_tenant_select", "monty_price_index_configs_tenant_write"},
        )
        self.assertIn("monty_persisted_role", names["monty_price_index_configs_tenant_select"][0])
        self.assertIn("monty_persisted_role", names["monty_price_index_configs_tenant_write"][0])

    def test_no_agency_wide_policy_left_without_a_role_gate(self) -> None:
        """Aucune policy « agence seule » ne doit subsister sur les 10 tables de A-37."""
        rows = self._fetchall(
            "SELECT tablename, policyname, coalesce(qual, '') || ' ' || coalesce(with_check, '') "
            "FROM pg_policies WHERE schemaname='public' AND tablename = ANY(%(t)s)",
            {"t": list(ALL_TABLES)},
        )
        self.assertEqual(
            len(rows),
            18,
            "10 tables A-37 : 7 policies uniques + 2 + 2 + 4 + 3 (l'INSERT d'identité de "
            "agent_execution_logs s'ajoute à sa policy FOR ALL)",
        )
        for tablename, policyname, expression in rows:
            self.assertTrue(
                "monty_persisted_role" in expression or "monty_current_user_id" in expression,
                f"{tablename}.{policyname} ne porte ni rôle persisté ni identité : {expression}",
            )

    def test_user_scoped_tables_anchor_on_identity_and_persisted_role(self) -> None:
        rows = self._fetchall(
            "SELECT tablename, cmd, coalesce(qual, '') || coalesce(with_check, '') FROM pg_policies "
            "WHERE schemaname='public' AND tablename = ANY(%(t)s)",
            {"t": list(USER_SCOPED_TABLES)},
        )
        by_table: dict[str, set[str]] = {}
        for tablename, cmd, expression in rows:
            by_table.setdefault(tablename, set()).add(cmd)
            identity = "monty_current_user_id" in expression
            if tablename == "monty_ai_pending_actions" and cmd in {"SELECT", "UPDATE", "DELETE"}:
                self.assertTrue(identity, f"{tablename}.{cmd} doit ancrer la portée utilisateur")
            if tablename == "monty_price_index_history" and cmd == "SELECT":
                self.assertTrue(identity, f"{tablename}.SELECT doit ancrer la portée utilisateur")
            if cmd == "INSERT":
                self.assertTrue(identity, f"{tablename}.INSERT doit ancrer l'identité de l'auteur")
        self.assertEqual(by_table["monty_ai_pending_actions"], {"SELECT", "INSERT", "UPDATE", "DELETE"})
        self.assertEqual(by_table["monty_price_index_history"], {"SELECT", "INSERT", "DELETE"})


class A37PortalRoleDenialTests(A37AgencyScopeHarness):
    """Un rôle portail ne lit ni ne modifie les données d'exploitation de l'agence."""

    def test_buyer_reads_nothing_on_staff_and_user_scoped_tables(self) -> None:
        for table in STAFF_TABLES + USER_SCOPED_TABLES:
            with self.subTest(table=table):
                self.assertEqual(self._visible(table, **self._buyer()), 0)

    def test_seller_reads_nothing_on_staff_and_user_scoped_tables(self) -> None:
        for table in STAFF_TABLES + USER_SCOPED_TABLES:
            with self.subTest(table=table):
                self.assertEqual(self._visible(table, **self._seller()), 0)

    def test_buyer_cannot_update_or_delete_agency_rows(self) -> None:
        for table in STAFF_TABLES:
            with self.subTest(table=table):
                # USING faux ⇒ 0 ligne, même si le grant DML existe.
                self.assertEqual(
                    self._attempt(
                        f"UPDATE {table} SET agency_id = agency_id WHERE agency_id = CAST(%(a)s AS uuid)",
                        {"a": AGENCY_A},
                        **self._buyer(),
                    ),
                    0,
                )
                self.assertEqual(
                    self._attempt(
                        f"DELETE FROM {table} WHERE agency_id = CAST(%(a)s AS uuid)",
                        {"a": AGENCY_A},
                        **self._buyer(),
                    ),
                    0,
                )

    def test_buyer_cannot_write_module_flags_or_price_index_config(self) -> None:
        self._assert_denied(
            "INSERT INTO agency_module_flags (agency_id, module_key) VALUES (CAST(%(a)s AS uuid), 'PIRATE')",
            {"a": AGENCY_A},
            **self._buyer(),
        )
        self.assertEqual(
            self._attempt(
                "UPDATE agency_module_flags SET module_key = 'PIRATE' WHERE agency_id = CAST(%(a)s AS uuid)",
                {"a": AGENCY_A},
                **self._buyer(),
            ),
            0,
        )
        self._assert_denied(
            "INSERT INTO monty_price_index_configs (agency_id) VALUES (CAST(%(a)s AS uuid))",
            {"a": AGENCY_A},
            **self._buyer(),
        )


class A37LegitimatePathTests(A37AgencyScopeHarness):
    """Les parcours réellement servis continuent de fonctionner, sans élargissement."""

    def test_module_flags_and_price_config_stay_readable_by_every_member(self) -> None:
        for table in MEMBER_READ_TABLES:
            for identity in (
                self._staff("DIRECTOR", USER_A),
                self._staff("AGENT", USER_AGENT),
                self._staff("ASSISTANT", USER_ASSISTANT),
                self._buyer(),
                self._seller(),
            ):
                with self.subTest(table=table, role=identity["role"]):
                    self.assertEqual(self._visible(table, **identity), 1)

    def test_module_flags_stay_writable_by_a_director(self) -> None:
        self.assertEqual(
            self._attempt(
                "UPDATE agency_module_flags SET module_key = 'CRM2' WHERE agency_id = CAST(%(a)s AS uuid)",
                {"a": AGENCY_A},
                **self._staff("DIRECTOR", USER_A),
            ),
            1,
        )

    def test_staff_reads_the_operations_tables(self) -> None:
        for table in STAFF_TABLES:
            for identity in (
                self._staff("DIRECTOR", USER_A),
                self._staff("ADMIN", USER_ADMIN),
                self._staff("AGENT", USER_AGENT),
            ):
                with self.subTest(table=table, role=identity["role"]):
                    self.assertEqual(self._visible(table, **identity), 1)

    def test_assistant_keeps_the_tables_its_routes_serve(self) -> None:
        for table in ASSISTANT_TABLES:
            with self.subTest(table=table):
                self.assertEqual(self._visible(table, **self._staff("ASSISTANT", USER_ASSISTANT)), 1)
        for table in ("agent_execution_logs", "monty_ai_pending_actions", "monty_price_index_history"):
            with self.subTest(table=table):
                self.assertEqual(self._visible(table, **self._staff("ASSISTANT", USER_ASSISTANT)), 0)

    def test_pending_actions_are_readable_by_their_owner(self) -> None:
        self.assertEqual(self._visible("monty_ai_pending_actions", **self._buyer(USER_BUYER2)), 1)

    def test_buyer_can_record_its_own_price_index_evaluation(self) -> None:
        self.assertEqual(
            self._attempt(
                "INSERT INTO monty_price_index_history "
                "(id, agency_id, title, city, property_kind, asking_price_euro, estimated_market_value, "
                " gap_percent, category, confidence_tier, evaluated_by) VALUES "
                "('h-buyer', CAST(%(a)s AS uuid), 't', 'Lyon', 'APPARTEMENT', 1, 1, 0, 'APPARTEMENT', "
                " 'MOYENNE', %(u)s)",
                {"a": AGENCY_A, "u": USER_BUYER},
                **self._buyer(),
            ),
            1,
        )


class A37UserScopeTests(A37AgencyScopeHarness):
    """Portée utilisateur : ni les actions en attente ni l'historique d'autrui."""

    def test_buyer_cannot_read_a_colleagues_pending_action(self) -> None:
        self.assertEqual(self._visible("monty_ai_pending_actions", **self._buyer()), 0)
        self.assertEqual(
            self._visible(
                "monty_ai_pending_actions",
                where="requested_by_user_id = %(u)s",
                params={"u": USER_BUYER2},
                **self._buyer(),
            ),
            0,
        )

    def test_buyer_cannot_read_a_colleagues_price_index_history(self) -> None:
        self.assertEqual(self._visible("monty_price_index_history", **self._buyer()), 0)

    def test_buyer_cannot_create_an_action_for_someone_else(self) -> None:
        self._assert_denied(
            "INSERT INTO monty_ai_pending_actions "
            "(agency_id, requested_by_user_id, action_type, title, summary) VALUES "
            "(CAST(%(a)s AS uuid), %(u)s, 'SEND_CLIENT_MESSAGE', 't', 's')",
            {"a": AGENCY_A, "u": USER_A},
            **self._buyer(),
        )

    def test_buyer_cannot_record_an_evaluation_for_someone_else(self) -> None:
        self._assert_denied(
            "INSERT INTO monty_price_index_history "
            "(id, agency_id, title, city, property_kind, asking_price_euro, estimated_market_value, "
            " gap_percent, category, confidence_tier, evaluated_by) VALUES "
            "('h-forged', CAST(%(a)s AS uuid), 't', 'Lyon', 'APPARTEMENT', 1, 1, 0, 'APPARTEMENT', "
            " 'MOYENNE', %(u)s)",
            {"a": AGENCY_A, "u": USER_A},
            **self._buyer(),
        )

    def test_history_is_append_only_for_a_portal_role(self) -> None:
        self.assertEqual(
            self._attempt(
                "UPDATE monty_price_index_history SET title = 'PIRATE' WHERE agency_id = CAST(%(a)s AS uuid)",
                {"a": AGENCY_A},
                **self._buyer(),
            ),
            0,
        )
        self.assertEqual(
            self._attempt(
                "DELETE FROM monty_price_index_history WHERE agency_id = CAST(%(a)s AS uuid)",
                {"a": AGENCY_A},
                **self._buyer(),
            ),
            0,
        )

    def test_staff_supervises_pending_actions_and_can_delete_history(self) -> None:
        self.assertEqual(self._visible("monty_ai_pending_actions", **self._staff("AGENT", USER_AGENT)), 1)
        self.assertEqual(
            self._attempt(
                "UPDATE monty_ai_pending_actions SET status = 'VALIDEE' "
                "WHERE agency_id = CAST(%(a)s AS uuid)",
                {"a": AGENCY_A},
                **self._staff("AGENT", USER_AGENT),
            ),
            1,
        )
        self.assertEqual(
            self._attempt(
                "DELETE FROM monty_price_index_history WHERE agency_id = CAST(%(a)s AS uuid)",
                {"a": AGENCY_A},
                **self._staff("DIRECTOR", USER_A),
            ),
            1,
        )


class A37StaleIdentityTests(A37AgencyScopeHarness):
    """Un jeton signé ne survit pas à une rétrogradation ou à une suspension persistée."""

    def test_signed_director_with_portal_membership_is_denied(self) -> None:
        # USER_BUYER ne possède aucune ligne : la portée utilisateur ne peut donc rien rendre.
        stale = {"agency": AGENCY_A, "user": USER_BUYER, "role": "DIRECTOR"}
        for table in STAFF_TABLES + USER_SCOPED_TABLES:
            with self.subTest(table=table):
                self.assertEqual(self._visible(table, **stale), 0)
        self.assertEqual(
            self._attempt(
                "DELETE FROM lead_keyword_rules WHERE agency_id = CAST(%(a)s AS uuid)",
                {"a": AGENCY_A},
                **stale,
            ),
            0,
        )
        self._assert_denied(
            "INSERT INTO agency_module_flags (agency_id, module_key) VALUES (CAST(%(a)s AS uuid), 'PIRATE')",
            {"a": AGENCY_A},
            **stale,
        )

    def test_suspended_membership_loses_access_even_with_a_staff_token(self) -> None:
        self._execute(
            "UPDATE agency_memberships SET status = 'SUSPENDED' WHERE agency_id = %(a)s AND user_id = %(u)s",
            {"a": AGENCY_A, "u": USER_AGENT},
            as_super_admin=True,
        )
        suspended = {"agency": AGENCY_A, "user": USER_AGENT, "role": "AGENT"}
        for table in STAFF_TABLES + MEMBER_READ_TABLES + USER_SCOPED_TABLES:
            with self.subTest(table=table):
                self.assertEqual(self._visible(table, **suspended), 0)

    def test_removed_membership_loses_access(self) -> None:
        self._execute(
            "DELETE FROM agency_memberships WHERE agency_id = %(a)s AND user_id = %(u)s",
            {"a": AGENCY_A, "u": USER_AGENT},
            as_super_admin=True,
        )
        removed = {"agency": AGENCY_A, "user": USER_AGENT, "role": "AGENT"}
        for table in STAFF_TABLES + MEMBER_READ_TABLES + USER_SCOPED_TABLES:
            with self.subTest(table=table):
                self.assertEqual(self._visible(table, **removed), 0)


class A37PersistedMembershipTests(A37AgencyScopeHarness):
    """A-42 — un claim signé ne vaut pas autorisation : l'adhésion persistée ACTIVE est exigée.

    `monty_current_agency_id()` ne rend qu'un claim signé du jeton. Sans la porte
    `monty_persisted_role() IS NOT NULL`, un jeton encore valide (TTL 3600 s) conservait la
    lecture de `agency_module_flags` / `monty_price_index_configs` et de ses propres lignes
    après passage de l'adhésion en `SUSPENDED` ou après sa suppression.
    """

    HISTORY_ID = "77777777-7777-7777-7777-777777777777"

    def setUp(self) -> None:
        super().setUp()
        # USER_BUYER2 possède déjà une action en attente (seed) ; on lui ajoute une
        # évaluation pour que le cas « membre retiré » porte sur ses PROPRES lignes.
        self._execute(
            """
            INSERT INTO monty_price_index_history
                (id, agency_id, title, city, property_kind, asking_price_euro,
                 estimated_market_value, gap_percent, category, confidence_tier, evaluated_by)
            VALUES (%(h)s, %(a)s, 't', 'Lyon', 'APPARTEMENT', 300000, 290000, 3.3,
                    'APPARTEMENT', 'MOYENNE', %(u)s)
            """,
            {"h": self.HISTORY_ID, "a": AGENCY_A, "u": USER_BUYER2},
            as_super_admin=True,
        )

    def _set_status(self, user: str, status: str) -> None:
        self._execute(
            "UPDATE agency_memberships SET status = %(s)s WHERE agency_id = %(a)s AND user_id = %(u)s",
            {"s": status, "a": AGENCY_A, "u": user},
            as_super_admin=True,
        )

    def _remove(self, user: str) -> None:
        self._execute(
            "DELETE FROM agency_memberships WHERE agency_id = %(a)s AND user_id = %(u)s",
            {"a": AGENCY_A, "u": user},
            as_super_admin=True,
        )

    def test_member_read_tables_require_an_active_membership(self) -> None:
        member = self._buyer(USER_BUYER2)
        for table in MEMBER_READ_TABLES:
            with self.subTest(table=table, state="ACTIVE"):
                self.assertEqual(self._visible(table, **member), 1, "contrôle positif : membre ACTIF")
        self._set_status(USER_BUYER2, "SUSPENDED")
        for table in MEMBER_READ_TABLES:
            with self.subTest(table=table, state="SUSPENDED"):
                self.assertEqual(self._visible(table, **member), 0, "adhésion suspendue : plus de lecture")
        self._set_status(USER_BUYER2, "ACTIVE")
        for table in MEMBER_READ_TABLES:
            with self.subTest(table=table, state="REACTIVATED"):
                self.assertEqual(self._visible(table, **member), 1, "réactivation : lecture rendue")
        self._remove(USER_BUYER2)
        for table in MEMBER_READ_TABLES:
            with self.subTest(table=table, state="REMOVED"):
                self.assertEqual(self._visible(table, **member), 0, "adhésion supprimée : plus de lecture")

    def test_own_rows_require_an_active_membership(self) -> None:
        member = self._buyer(USER_BUYER2)
        for table in USER_SCOPED_TABLES:
            with self.subTest(table=table, state="ACTIVE"):
                self.assertEqual(self._visible(table, **member), 1, "contrôle positif : ses propres lignes")
        self._set_status(USER_BUYER2, "SUSPENDED")
        for table in USER_SCOPED_TABLES:
            with self.subTest(table=table, state="SUSPENDED"):
                self.assertEqual(self._visible(table, **member), 0, "ses propres lignes ne survivent pas")
        self._set_status(USER_BUYER2, "ACTIVE")
        self._remove(USER_BUYER2)
        for table in USER_SCOPED_TABLES:
            with self.subTest(table=table, state="REMOVED"):
                self.assertEqual(self._visible(table, **member), 0)

    def test_removed_member_cannot_write_its_own_rows(self) -> None:
        self._remove(USER_BUYER2)
        member = self._buyer(USER_BUYER2)
        self._assert_denied(
            "INSERT INTO monty_ai_pending_actions "
            "(agency_id, requested_by_user_id, action_type, title, summary) VALUES "
            "(CAST(%(a)s AS uuid), %(u)s, 'SEND_CLIENT_MESSAGE', 't', 's')",
            {"a": AGENCY_A, "u": USER_BUYER2},
            **member,
        )
        self._assert_denied(
            "INSERT INTO monty_price_index_history "
            "(id, agency_id, title, city, property_kind, asking_price_euro, estimated_market_value, "
            " gap_percent, category, confidence_tier, evaluated_by) VALUES "
            "('h-removed', CAST(%(a)s AS uuid), 't', 'Lyon', 'APPARTEMENT', 1, 1, 0, 'APPARTEMENT', "
            " 'MOYENNE', %(u)s)",
            {"a": AGENCY_A, "u": USER_BUYER2},
            **member,
        )
        # Son action déjà persistée reste supervisable par le staff, mais lui ne la voit plus.
        self.assertEqual(self._visible("monty_ai_pending_actions", **member), 0)

    def test_own_pending_action_update_and_delete_require_an_active_membership(self) -> None:
        """P2 revue QA 09 : les portes UPDATE et DELETE n'étaient verrouillées par aucun test."""
        member = self._buyer(USER_BUYER2)
        update = (
            "UPDATE monty_ai_pending_actions SET status = 'APPROVED' "
            "WHERE requested_by_user_id = %(u)s"
        )
        delete = "DELETE FROM monty_ai_pending_actions WHERE requested_by_user_id = %(u)s"
        params = {"u": USER_BUYER2}
        self.assertEqual(self._attempt(update, params, **member), 1, "ACTIVE : il met à jour sa propre action")
        self._set_status(USER_BUYER2, "SUSPENDED")
        self.assertEqual(self._attempt(update, params, **member), 0, "SUSPENDED : plus de mise à jour")
        self.assertEqual(self._attempt(delete, params, **member), 0, "SUSPENDED : plus de suppression")
        self._set_status(USER_BUYER2, "ACTIVE")
        self.assertEqual(self._attempt(update, params, **member), 1, "réactivation : mise à jour rendue")
        self._remove(USER_BUYER2)
        self.assertEqual(self._attempt(update, params, **member), 0, "adhésion supprimée : plus de mise à jour")
        self.assertEqual(self._attempt(delete, params, **member), 0, "adhésion supprimée : plus de suppression")

    def test_every_tenant_policy_of_the_ten_tables_gates_on_persisted_membership(self) -> None:
        rows = self._fetchall(
            "SELECT tablename, policyname, coalesce(qual, '') || ' ' || coalesce(with_check, '') "
            "FROM pg_policies WHERE schemaname='public' AND tablename = ANY(%(t)s)",
            {"t": list(ALL_TABLES)},
        )
        for tablename, policyname, expression in rows:
            with self.subTest(table=tablename, policy=policyname):
                self.assertIn(
                    "monty_persisted_role",
                    expression,
                    f"{tablename}.{policyname} ne vérifie aucune adhésion persistée (A-42)",
                )


class A37AgentLogWriteTests(A37AgencyScopeHarness):
    """P2 revue 08 : `POST /agents/run` journalise l'exécution de l'appelant.

    `run_agent` accepte `AI_ASSISTANT_CLIENT`, que `app/core/rbac.py` accorde à BUYER et
    SELLER : sans branche d'identité sur l'INSERT de `agent_execution_logs`, ce parcours
    légitime levait 42501 et la route répondait 500 (1 ligne écrite à 0042, refus à 0043).
    """

    LOG_INSERT = (
        "INSERT INTO agent_execution_logs "
        "(agency_id, actor_user_id, agent_id, model_used, sanitized_input, output_summary) "
        "VALUES (CAST(%(a)s AS uuid), CAST(%(u)s AS uuid), 'monty-scout', 'gpt', 'in', 'ok')"
    )

    def _write(self, actor: str, **identity) -> int:
        return self._attempt(self.LOG_INSERT, {"a": AGENCY_A, "u": actor}, **identity)

    def test_every_active_member_writes_its_own_execution_log(self) -> None:
        for role, user in (
            ("BUYER", USER_BUYER),
            ("SELLER", USER_SELLER),
            ("DIRECTOR", USER_A),
            ("AGENT", USER_AGENT),
        ):
            with self.subTest(role=role):
                self.assertEqual(self._write(user, **self._staff(role, user)), 1, f"{role} écrit sa propre ligne")

    def test_a_member_cannot_write_a_log_for_another_actor_or_agency(self) -> None:
        member = self._buyer(USER_BUYER)
        self._assert_denied(self.LOG_INSERT, {"a": AGENCY_A, "u": USER_A}, **member)
        self._assert_denied(self.LOG_INSERT, {"a": AGENCY_B, "u": USER_BUYER}, **member)

    def test_a_suspended_or_removed_member_cannot_write_a_log(self) -> None:
        member = self._buyer(USER_BUYER2)
        self.assertEqual(self._write(USER_BUYER2, **member), 1, "contrôle positif : adhésion ACTIVE")
        self._execute(
            "UPDATE agency_memberships SET status = 'SUSPENDED' WHERE agency_id = %(a)s AND user_id = %(u)s",
            {"a": AGENCY_A, "u": USER_BUYER2},
            as_super_admin=True,
        )
        self._assert_denied(self.LOG_INSERT, {"a": AGENCY_A, "u": USER_BUYER2}, **member)
        self._execute(
            "DELETE FROM agency_memberships WHERE agency_id = %(a)s AND user_id = %(u)s",
            {"a": AGENCY_A, "u": USER_BUYER2},
            as_super_admin=True,
        )
        self._assert_denied(self.LOG_INSERT, {"a": AGENCY_A, "u": USER_BUYER2}, **member)

    def test_a_member_still_cannot_read_the_agency_execution_logs(self) -> None:
        member = self._buyer(USER_BUYER)
        self.assertEqual(self._write(USER_BUYER, **member), 1)
        self.assertEqual(self._visible("agent_execution_logs", **member), 0, "la lecture reste staff")
        self.assertEqual(
            self._attempt(
                "UPDATE agent_execution_logs SET output_summary = 'x' WHERE actor_user_id = %(u)s",
                {"u": USER_BUYER},
                **member,
            ),
            0,
            "son journal est append-only",
        )
        self.assertEqual(
            self._attempt("DELETE FROM agent_execution_logs WHERE actor_user_id = %(u)s", {"u": USER_BUYER}, **member),
            0,
            "son journal est append-only",
        )

    def test_agent_execution_logs_has_an_identity_insert_policy(self) -> None:
        rows = self._fetchall(
            "SELECT policyname, cmd, coalesce(with_check, '') FROM pg_policies "
            "WHERE schemaname='public' AND tablename='agent_execution_logs' ORDER BY policyname"
        )
        policies = {row[0]: (row[1], row[2]) for row in rows}
        self.assertEqual(set(policies), {"tenant_isolation_agent_logs", "agent_execution_logs_tenant_insert_own"})
        self.assertEqual(policies["agent_execution_logs_tenant_insert_own"][0], "INSERT")
        expression = policies["agent_execution_logs_tenant_insert_own"][1]
        self.assertIn("actor_user_id", expression)
        self.assertIn("monty_current_user_id", expression)
        self.assertIn("monty_persisted_role", expression)


class A37CrossTenantAndFailClosedTests(A37AgencyScopeHarness):
    """L'isolation inter-agences et le fail-closed sans contexte signé restent intacts."""

    def test_agency_b_sees_only_its_own_row(self) -> None:
        for table in ALL_TABLES:
            with self.subTest(table=table):
                rows, _ = self._run_as(
                    APP_ROLE, f"SELECT count(*) FROM {table}", agency=AGENCY_B, user=USER_B, role="AGENT"
                )
                self.assertEqual(int(rows[0][0]), 1, "l'agence B ne doit voir que sa propre ligne")

    def test_no_signed_context_reads_nothing(self) -> None:
        for table in ALL_TABLES:
            with self.subTest(table=table):
                rows, _ = self._run_as(APP_ROLE, f"SELECT count(*) FROM {table}", token="")
                self.assertEqual(int(rows[0][0]), 0)


if __name__ == "__main__":
    unittest.main()
