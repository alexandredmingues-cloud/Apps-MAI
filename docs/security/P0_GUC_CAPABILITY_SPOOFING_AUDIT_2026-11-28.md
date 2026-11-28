# P0 Security Finding — PostgreSQL GUC capability spoofing

**Date:** 2026-11-28  
**Repository:** `alexandredmingues-cloud/Apps-MAI`  
**Inspected ref:** `fix/stripe-webhooks-integration-2026-11-28`  
**Inspected commit:** `fb29893366df8c5207c03abd3b09e1c38a634d21`  
**Status:** Confirmed design weakness; remediation not implemented in this audit branch.

## Executive summary

The current PostgreSQL Row Level Security (RLS) policies trust custom session-level PostgreSQL settings as authorization capabilities. A database session can set arbitrary custom GUC values with `set_config(...)`. Therefore, a role that can execute SQL can forge tenant identity, role claims, and processor flags used by RLS policies.

This is not evidence that an ordinary browser user can directly exploit the issue without SQL execution or access to the application database session. It is, however, a critical weakness in the database authorization boundary and materially reduces the protection RLS provides against SQL injection, compromised application credentials, or unintended SQL execution.

**Do not describe the current GUC-based checks as a hard security boundary between tenants or privileged processors.**

## Evidence inspected

### 1. Tenant identity and role are plain session GUCs

File: `monty-saas/backend/alembic/versions/0001_initial_multi_tenant_rls.sql`

The helpers read values directly from caller-controlled session settings:

- `monty_current_agency_id()` reads `app.current_agency_id`.
- `monty_current_user_id()` reads `app.current_user_id`.
- `monty_current_role()` reads `app.current_role`.
- `monty_is_super_admin()` trusts the role helper.

File: `monty-saas/backend/app/db/session.py`

`tenant_db_session()` populates those settings using `set_config(..., true)`. Transaction-local configuration is useful for avoiding connection-pool leakage, but it does not make the values unforgeable by SQL executed in that transaction.

### 2. Processor flags bypass protected table policies

File: `monty-saas/backend/alembic/versions/0019_rls_remaining_tables.sql`

Policies grant broad access when these values equal `on`:

- `app.payment_processor` on `stripe_webhook_events`.
- `app.messaging_processor` on `whatsapp_consent_events`.

Related payment and entitlement policies also use session GUC capabilities, including `app.rnic_pass_token`.

Any database session able to execute SQL can set a custom GUC. A plain boolean GUC is not proof that the caller is the trusted payment or messaging worker.

### 3. Authentication validation marker is caller-forgeable

File: `monty-saas/backend/alembic/versions/0015_auth_session_revalidation.sql`

The membership policy accepts `app.auth_validation = 'on'`. The SECURITY DEFINER functions set this flag, but PostgreSQL custom GUCs are not intrinsically write-protected from the invoking session. The policy must not treat the flag alone as proof that a trusted function established the context.

### 4. Existing test name and assertion do not prove spoof resistance

File: `monty-saas/backend/tests/test_rls_cross_agency_bypass.py`

The test named `test_guc_spoofing_cannot_read_other_agency_without_force_bypass` creates a non-superuser role, sets `app.current_agency_id` to agency B, and then asserts that the role can see agency B's contact. This demonstrates that the tenant identity GUC is accepted when forged; it does not demonstrate that spoofing is blocked.

The same test later changes the agency setting and checks a write against a row outside the currently selected agency. That check does not undo the demonstrated read-context spoof.

The payment/RNIC test in `test_rls_tenant_isolation.py` similarly sets `app.payment_processor = 'on'` and then expects access. This tests the capability flag's effect, not whether only a trusted processor can obtain it.

## Required remediation — do not paper over this

Implement a database-verifiable, unforgeable authorization context before claiming P0 closure.

Recommended design to evaluate:

1. Replace raw tenant identity GUC trust with a signed context containing at minimum user ID, agency ID, role, expiry, and request/transaction scope.
2. Keep the signing secret unavailable to the runtime SQL role. Store it in a tightly permissioned database-owned secret mechanism or use an asymmetric verification design where the database only receives a verification key.
3. Have RLS helper functions validate the signature and expiry on every authorization decision (or validate into an equally unforgeable transaction context). Never trust a caller-set boolean such as `app.auth_validation`.
4. Remove generic `app.payment_processor = 'on'` and `app.messaging_processor = 'on'` bypasses. Prefer narrow SECURITY DEFINER procedures for specific operations, with fixed search paths, strict input validation, explicit grants, and row/operation scoping.
5. Ensure RNIC bearer-token access is constrained to the exact token, permitted operation, expiry, and relevant row; do not allow it to become a general processor capability.
6. Re-check all SECURITY DEFINER owners, EXECUTE grants, search paths, schema CREATE privileges, and whether any function can be used to escalate privileges.
7. Do not solve this by granting broader table privileges, disabling FORCE RLS, using a superuser/BYPASSRLS application connection, or trusting role names supplied by the client.

The exact implementation must be reviewed against the current auth, Firebase exchange, Stripe webhook, messaging, and RNIC flows before changing production behavior.

## Required regression tests

Add tests that run as a real `NOSUPERUSER NOBYPASSRLS` runtime role and prove:

- Changing `app.current_agency_id` to another tenant does not reveal or mutate that tenant's rows.
- Changing `app.current_user_id`, `app.current_role`, or claiming `SUPER_ADMIN` does not elevate access.
- Setting `app.auth_validation = 'on'` directly does not bypass membership restrictions.
- Setting `app.payment_processor = 'on'` directly does not permit payment-event/order reads or writes.
- Setting `app.messaging_processor = 'on'` directly does not permit access to messaging PII.
- Forged, expired, malformed, or cross-tenant signed contexts are rejected.
- Valid signed contexts preserve normal application behavior.
- Connection-pool reuse and transaction rollback cannot leak a prior tenant or capability context.

Tests must fail against the current implementation for the relevant spoofing attempts and pass only after the actual authorization design is corrected. Do not weaken assertions to make CI green.

## Acceptance criteria

- Security review documents the trust model and threat model.
- No RLS policy treats a freely settable boolean or identity GUC as authorization proof.
- Least-privilege grants are explicit.
- Cross-tenant read/write, processor, auth-validation, and pool-reuse tests pass.
- Existing authentication, CRM, billing, messaging, and RNIC workflows retain their expected behavior.
- All migrations apply from an empty PostgreSQL database and upgrade a representative prior schema.
- The full CI workflow is green, including Android.

## Safety constraints

This report branch changes documentation only. No production Supabase database was accessed or modified. No branch was deleted. No pull request was merged. PR #4 must remain open, draft, and unmerged; Kotlin must not be deleted during Flutter migration.
