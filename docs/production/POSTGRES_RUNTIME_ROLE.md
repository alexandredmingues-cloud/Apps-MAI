# PostgreSQL production runtime role — MON-AGENT

## Objective

Use a dedicated PostgreSQL login for the API. Keep the Supabase project owner / migration login out of the API runtime.

The API currently rejects a production connection whose `current_user` is SUPERUSER or BYPASSRLS. Do not weaken that check to make a privileged connection work.

## Separation of duties

- **Migration/admin connection**: used only by the deployment/migration job. It may own schema objects and apply Alembic migrations.
- **Runtime connection**: used by FastAPI. It must not be a superuser, must not have BYPASSRLS, must not be a member of a privileged role, and must not own tenant tables.
- Never commit a database password or paste it into an issue, pull request, chat, or source file.

## Provision a runtime login (Supabase SQL Editor)

Run once as the project database administrator. Replace the password placeholder locally with a strong generated secret; do not commit or share it.

```sql
CREATE ROLE mon_agent_app
  LOGIN
  PASSWORD 'REPLACE_LOCALLY_WITH_A_LONG_RANDOM_SECRET'
  NOSUPERUSER
  NOCREATEDB
  NOCREATEROLE
  NOINHERIT
  NOREPLICATION
  NOBYPASSRLS;

GRANT CONNECT ON DATABASE postgres TO mon_agent_app;
GRANT USAGE ON SCHEMA public TO mon_agent_app;

-- Runtime DML only; no CREATE/ALTER/DROP privileges are granted.
GRANT SELECT, INSERT, UPDATE, DELETE
  ON ALL TABLES IN SCHEMA public
  TO mon_agent_app;

GRANT USAGE, SELECT, UPDATE
  ON ALL SEQUENCES IN SCHEMA public
  TO mon_agent_app;

-- Do not grant EXECUTE on every public function. Grant only the reviewed
-- authentication and signed-RLS entry points after migrations 0020–0022.
GRANT EXECUTE ON FUNCTION
  public.monty_auth_validate_session(uuid, uuid, varchar),
  public.monty_auth_firebase_exchange(varchar, citext, boolean, uuid),
  public.monty_auth_register_agency(varchar, varchar, varchar, varchar, citext, text, varchar),
  public.monty_auth_lookup_login(citext),
  public.monty_auth_claim_invite(varchar, text, varchar),
  public.monty_auth_register_client(citext, text, varchar, varchar, varchar),
  public.monty_submit_public_lead(uuid, varchar, varchar, varchar, citext, varchar, varchar, bigint, integer, varchar, integer, varchar, varchar, text, boolean),
  public.monty_current_agency_id(),
  public.monty_current_user_id(),
  public.monty_current_role(),
  public.monty_is_super_admin(),
  public.monty_has_scope(text),
  public.monty_is_current_rnic_pass(text)
TO mon_agent_app;

-- Explicitly do NOT grant:
--   monty_verified_rls_payload()
--   monty_set_rls_context_secret(text)
--   access to schema monty_private or its secret table.
```

**Important:** this is a compatibility baseline, not a final per-table least-privilege grant set. It grants DML on all current public-schema tables; RLS remains responsible for row isolation. A subsequent privilege inventory should narrow grants to the tables and functions actually used by the API. Do not grant table ownership, schema CREATE, role membership, SUPERUSER, or BYPASSRLS.

## Future objects

Default privileges are creator-specific in PostgreSQL. Apply the following as the role that owns/creates future application objects (often the migration owner in Supabase), after confirming the actual owner:

```sql
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO mon_agent_app;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
  GRANT USAGE, SELECT, UPDATE ON SEQUENCES TO mon_agent_app;
```

If migrations create objects under a different owner, repeat the table/sequence default-privilege statements for that exact owner. Do not configure broad default EXECUTE grants on functions: new SECURITY DEFINER functions must be reviewed and granted individually.

## Verify before switching the API

Run while connected as `mon_agent_app`:

```sql
SELECT current_user,
       r.rolsuper,
       r.rolbypassrls,
       r.rolcreatedb,
       r.rolcreaterole
FROM pg_roles AS r
WHERE r.rolname = current_user;

SELECT
  count(*) FILTER (WHERE c.relrowsecurity) AS rls_enabled_tables,
  count(*) FILTER (WHERE c.relforcerowsecurity) AS rls_forced_tables,
  count(*) AS public_tables
FROM pg_class AS c
JOIN pg_namespace AS n ON n.oid = c.relnamespace
WHERE n.nspname = 'public'
  AND c.relkind IN ('r', 'p');
```

Expected:
- `current_user = mon_agent_app`
- `rolsuper = false`
- `rolbypassrls = false`
- the tenant/payment tables introduced by migrations 0016 and 0017 have both RLS enabled and FORCE RLS enabled.

Also verify that the role is not a member of a privileged role and does not own application tables:

```sql
SELECT parent.rolname AS granted_role
FROM pg_auth_members AS m
JOIN pg_roles AS parent ON parent.oid = m.roleid
JOIN pg_roles AS member ON member.oid = m.member
WHERE member.rolname = current_user;

SELECT c.relname
FROM pg_class AS c
JOIN pg_namespace AS n ON n.oid = c.relnamespace
WHERE n.nspname = 'public'
  AND c.relowner = (SELECT oid FROM pg_roles WHERE rolname = current_user)
  AND c.relkind IN ('r', 'p');
```

The membership query should return no unexpected privileged roles. The ownership query should return no tenant/application tables.

## Controlled cutover

1. Keep the existing admin/migration secret unchanged.
2. Store the new runtime URL/password in the API host's secret manager as the runtime database setting (for this project, `DATABASE_URL`).
3. Use the Supabase pooler connection mode compatible with the deployment; do not put credentials in the repository.
4. Restart only a staging/preview API first.
5. Check the API health response: database connected, `database_role_rls_safe = true`, and `storage_mode` is not `unsafe_postgresql_role`.
6. Run authenticated tenant-isolation, billing, RNIC and seller-pack tests with two distinct test agencies.
7. Only then schedule the production secret change with a rollback URL stored securely.
8. Keep Alembic migrations on the admin/migration connection; the runtime role must not receive DDL rights.

## Signed RLS context secret (migration 0021)

The API no longer authorizes rows from caller-settable `app.current_agency_id`,
`app.current_user_id`, `app.current_role`, `app.payment_processor`,
`app.messaging_processor`, or `app.rnic_pass_token` flags. RLS reads a short-lived
HMAC-SHA256 context token (`app.rls_context_token`) and fails closed if its
signature, claims, or expiry are invalid. The maximum accepted token lifetime is
10 minutes; the API currently issues 5-minute tokens.

1. Generate a separate random secret of at least 32 characters. Store it as
   `RLS_CONTEXT_SECRET` in the API secret manager. Do not reuse the user JWT secret.
2. After migration `0021_signed_rls_context` is applied, connect to PostgreSQL as
   a true superuser (normally `postgres`) and provision the exact same secret:

   ```sql
   SELECT public.monty_set_rls_context_secret('<RLS_CONTEXT_SECRET>');
   ```

   Run this statement locally in the SQL editor; never commit the real value or
   include it in a pull request, log, issue, or chat. The function rejects callers
   that are not PostgreSQL superusers.
3. Restart the API only after both sides are configured. If the secret is absent
   or mismatched, all tenant RLS context resolves to anonymous and protected
   queries fail closed. Do not restore legacy GUC authorization as a workaround.
4. Verify while connected as the runtime role that it cannot read
   `monty_private.rls_context_secrets`, and that it cannot execute
   `monty_set_rls_context_secret(text)`. It should be able to execute only the
   authentication and signed-RLS entry points listed in the provisioning block.

The signed token also carries narrow scopes for payment processing, messaging,
DVF synchronization and governance operations. A raw `app.payment_processor`,
`app.messaging_processor`, or `app.rnic_pass_token` setting grants no access.
RNIC bearer-token access is represented only by a SHA-256 hash inside the signed
context, not by a caller-controlled GUC.

## Remaining SECURITY DEFINER hardening (migration 0022)

Migration `0022_security_definer_search_path` secures the older agency signup,
login lookup, invitation claim, client registration and public-lead routines.
They are called through FastAPI's PostgreSQL repositories; they are not browser
RPC endpoints. The migration:

- sets a fixed `pg_catalog, public, pg_temp` search path on each routine;
- removes EXECUTE from `PUBLIC`, `anon`, `authenticated` and `service_role`;
- grants EXECUTE only to the server runtime roles `monty_app` and/or
  `mon_agent_app` when those roles exist;
- revokes schema CREATE from PUBLIC and the known API/Supabase roles.

If the runtime role is created after migration 0022, run the GRANT block above
locally as the database administrator. Do not expose `monty_auth_lookup_login`
through PostgREST or a browser client: it returns password hashes for backend
verification. Keep all public registration and lead flows behind the API.

## Rollback

If staging checks fail, restore the previous runtime secret in the hosting secret manager and restart the API. Do not drop the new role until logs and connection pools show it is unused. Never disable FORCE RLS or the production role guard as a rollback shortcut.

## Scope and limitations

This runbook does not change Supabase, create secrets, or rotate production credentials. Those actions require access to the user's Supabase and hosting control planes and must be performed deliberately. The CI PostgreSQL instance passing migrations is not proof that the live Supabase role and grants are correct.
