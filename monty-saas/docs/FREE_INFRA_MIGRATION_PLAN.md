# MON-AGENT — Free infrastructure migration assessment

Date: 2026-11-29
Status: assessment only; no production migration authorized.

## Governance and safety constraints

- Do not modify `main`.
- Do not merge any pull request.
- Keep PR #4 open, draft, and unmerged.
- Do not delete, recreate, or migrate production databases before a verified backup and restore test.
- Do not move production traffic until functional, security, performance, and rollback checks pass.
- Cost target: €0 additional spend. This is a development/beta target, not a production availability guarantee.

## Evidence observed in repository

### Render blueprint (`/render.yaml`)

- Declares `monty-saas-api` as a Python web service with `plan: starter`.
- Declares `monty-site` as a Node web service with `plan: starter`.
- API declares a 2 GB disk mounted at `/opt/render/project/src/monty-saas/backend/storage`.
- `DATABASE_URL` and `REDIS_URL` are external secrets (`sync: false`); the blueprint does not declare Render PostgreSQL or Redis resources.
- Supabase URL and service-role key are also external secrets.
- Frontend runs `npm run start`, which maps to `next start`, not a static export.

### Deployment documentation (`monty-saas/docs/DEPLOYMENT.md`)

The documentation says the blueprint provisions Render PostgreSQL and Redis and describes a 5 GB disk at `/var/data/monty`. These statements conflict with the current root `render.yaml` (2 GB disk at a different mount path; no database or Redis resources declared).

### Runtime configuration

- FastAPI reads `DATABASE_URL` and `REDIS_URL`.
- Supabase is configured separately for storage using `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_STORAGE_BUCKET`.
- Requirements include SQLAlchemy/asyncpg, Redis, and ARQ. Redis therefore cannot be removed without checking rate limiting and background job usage.
- The current frontend package uses Next.js 15 and `next start`; Cloudflare Pages static hosting is not a drop-in replacement.

## Preliminary target architecture (no changes applied)

1. Cloudflare Free: DNS/proxy/WAF features where available; use `workers.dev` only for a temporary technical hostname if appropriate. No purchased domain.
2. Supabase Free: candidate PostgreSQL and object storage only after schema, RLS, extensions, connection pooling, storage paths, and backup/restore compatibility are verified.
3. Render Free: temporary development API only if cold starts and ephemeral filesystem are acceptable. Never rely on local disk for durable uploads.
4. Frontend: assess Cloudflare Pages/Workers compatibility with the actual Next.js routes, middleware, server actions, image optimization, and runtime dependencies before moving it.
5. Redis/ARQ: inventory every producer, consumer, scheduled job, rate limiter, and lock. Do not silently replace distributed queues with in-process tasks.

## Required discovery before migration

- Render dashboard: actual plan, service IDs, deployed commit, environment variable presence (never expose secret values), disk attachment, database and Redis service identifiers, usage and billing.
- Supabase dashboard: project region/plan/status, database size, extensions, RLS coverage, storage bucket size/policies, backup options.
- Runtime: sanitized database hostname/provider, Redis hostname/provider, active storage adapter, job worker deployment and scheduler.
- Application: identify persistent local filesystem writes and all background job entry points.
- Frontend: enumerate dynamic Next.js features and test Cloudflare adapter compatibility.

## Migration gates

### Gate 0 — inventory
Produce a redacted inventory of deployed services and providers. No code or traffic changes.

### Gate 1 — data safety
Create a database export and storage inventory; restore into an isolated target; compare row counts, constraints, indexes, RLS policies, object counts, and checksums. Confirm rollback procedure.

### Gate 2 — compatibility
Run backend tests against the target PostgreSQL version; exercise RLS with the real restricted runtime role; test Redis/ARQ jobs or an explicitly approved replacement. Build and smoke-test the frontend on the target runtime.

### Gate 3 — staging
Deploy only to isolated staging services/projects. Verify authentication, tenant isolation, uploads/downloads, billing webhooks, email, scheduled jobs, and observability.

### Gate 4 — controlled cutover
Requires explicit owner authorization. Freeze writes or use a proven replication/cutover strategy, verify data parity, switch traffic, monitor, and retain a tested rollback path.

## Acceptance criteria

- No lost records or files; tested restore.
- Tenant isolation and RLS verified with non-privileged runtime credentials.
- No secrets in client bundles, logs, or repository.
- No dependence on ephemeral local filesystem for durable data.
- Background jobs survive restarts and are not duplicated or silently dropped.
- All existing user-critical flows pass end-to-end tests.
- Cold starts, quotas, database sleep/pausing, and provider limits are documented.
- Total additional spend remains €0.
- Production readiness is not claimed for free-tier services without evidence of backups, availability, and operational recovery.

## Current verdict

**Migration status: NOT STARTED.** The repository evidence supports an assessment and staging plan only. The live Render and Supabase account state is not accessible from this repository inspection, so actual billing, active resource providers, data volumes, and deployed configuration remain unverified.

**Immediate blocker:** reconcile the Render blueprint with deployment documentation and identify the actual providers behind `DATABASE_URL` and `REDIS_URL` before proposing a concrete cutover.
