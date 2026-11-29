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


## Additional source-code findings (repository inspection)

### PostgreSQL is the primary application database when configured

- `app/db/session.py` normalizes PostgreSQL URLs and creates an async SQLAlchemy engine.
- The engine defaults to `pool_size=10` and `max_overflow=20`. This is a potential connection-budget issue on small/free database tiers, especially with multiple API/worker processes. Measure actual concurrency and tune only after load tests.
- The app can return `None` when `DATABASE_URL` is absent; some worker tasks then use in-memory service fallbacks. This must not be mistaken for durable persistence.

### Redis is an active dependency, not an optional cosmetic cache

- `app/workers/redis_tasks.py` defines an ARQ `WorkerSettings`, Redis settings from `REDIS_URL`, and scheduled jobs including DVF and authorized-feed sync.
- `monty-saas/docker-compose.yml` launches a separate ARQ worker.
- A migration that removes Redis or the worker must inventory every scheduled job and producer and prove durable replacement, retries, idempotency, and restart recovery.

### Storage has a dangerous production fallback

- `app/core/storage.py` selects Supabase, S3, or local storage based on configuration.
- On Supabase/S3 upload network errors, `put_bytes()` falls through to writing the object to local disk and returns `backend="local"`.
- This can silently create split storage: one instance writes locally while another instance cannot see that file; Render ephemeral filesystem/redeploys can lose it. It is not safe to treat successful local fallback as durable production storage.
- The code's local storage root is inside the backend project tree unless overridden, so the Render disk mount path must exactly match the runtime path. The current blueprint mount path and documentation path disagree.
- This is a pre-migration blocker: production should fail closed on remote storage failure or use a clearly surfaced, explicitly configured durable fallback. Any code fix requires tests and a separate reviewed PR; no such fix is included in this assessment commit.

### Current assessment status

The repository-only inventory is now partially complete. The actual live provider behind `DATABASE_URL` and `REDIS_URL`, Render service plans/IDs, Supabase plan/region/usage, storage object counts, and production data volume remain unknown because dashboard credentials/state are not available in GitHub source.

**New high-risk finding:** storage fallback to local disk on remote upload failure. Do not start a production migration or claim data durability until this behavior and the real mounted volume are verified and corrected.


## Storage fail-closed patch (branch only)

A targeted patch was added to `app/core/storage.py`:

- Configured Supabase/S3 upload failures now raise `StorageBackendError` instead of silently writing to local disk.
- Object keys reject empty, dot, dot-dot, and backslash path segments before local or remote use.
- Local disk remains available only when no remote storage backend is configured (development/test mode).
- A regression test simulates a Supabase network failure and asserts that no local file is created; it also checks traversal rejection.

**Validation status:** source and test changes were re-fetched from GitHub and inspected. No GitHub Actions workflow run is associated with the latest commit yet; tests are therefore **not verified as executed**. A draft PR is opened solely to trigger CI and enable review. No merge or deployment is authorized.

**Known scope limitation:** this patch covers the adapter's byte-upload path. It does not yet prove that every document/APK route handles storage errors consistently, nor does it repair the separate mobile-release persistence/download flow. Those require route-level tests and a distinct review.


## Further blocker: Android APK distribution is not proven durable

Repository inspection of `app/api/v1/mobile_releases_router.py` and `app/domain/mobile_releases_service.py` found:

- APK upload first writes the binary to the service's local `storage/apk` directory, then uploads a copy to remote object storage when configured.
- The public download endpoint calls `mobile_releases_service.resolve_download_file()`, which only searches the current process's in-memory `_releases` dictionary and local filesystem path.
- The API's PostgreSQL-backed listing can return release metadata from the database, but the download endpoint does not resolve the corresponding remote object and redirect to its signed URL.
- Consequently, a release known to PostgreSQL/object storage can still fail download after a process restart, on another instance, or when local disk is ephemeral. This is a functional defect to fix before treating APK distribution as production-ready.

This requires a separate route/repository patch and end-to-end tests for upload -> process restart -> database lookup -> signed remote download -> checksum verification. It is not included in the storage adapter patch.

## CI signal after draft PR creation

- Draft PR #19 was opened to make the changes reviewable and trigger repository checks; it remains open and unmerged.
- GitHub Actions workflow-runs query returned no run for the PR head commit at the time checked.
- The combined commit status currently reports a Vercel failure whose target URL indicates a build-rate-limit/plan restriction. This is not a backend test result.
- Therefore backend tests, frontend build, and the new regression test remain **not verified as executed**.
