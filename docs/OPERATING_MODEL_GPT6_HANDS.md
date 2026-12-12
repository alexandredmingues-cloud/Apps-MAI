# MON-AGENT — Operating model GPT-6 + Hands

Status: proposed operating procedure. This document does not authorize merges, production deployment, production database changes, secret rotation, destructive cleanup, or changes to `main`.

## 1. Objective

Deliver MON-AGENT as a secure, reliable, usable real-estate platform. Optimize for verified working functionality, not branch count, code volume, or green checks detached from the exact commit being evaluated.

## 2. Responsibilities

### GPT-6 — technical lead and independent reviewer
- Maintain the product and architecture objectives; prioritize work by risk and dependency.
- Inspect current GitHub state before each work cycle: default branch HEAD, open PRs and their base/head SHAs, recent commits, and workflow runs attached to each exact HEAD.
- Audit security and architecture independently: PostgreSQL RLS, SECURITY DEFINER ownership/EXECUTE grants/search_path, Firebase token verification and account linking, JWT claims, tenant/agency boundaries, Alembic graph and rollback safety, permissions, secrets, storage, SSRF, billing and authorization.
- Review Hands' diffs and tests; distinguish verified facts from hypotheses and unverified claims.
- Recommend integration only when dependency order, security review, migration graph, tests and exact-HEAD CI evidence support it.
- Do not claim code changes, test execution, CI success, or communication with Hands unless a tool result or GitHub artifact proves it.

### Hands — implementation owner
- Implement assigned, bounded work items on dedicated feature/fix branches; do not work directly on `main`.
- Before coding, inspect current HEAD and related PRs; avoid duplicate migrations, duplicate implementations, and parallel competing fixes.
- Add regression tests for every security or bug fix; run focused tests and the relevant full CI checks.
- Open or update a PR with scope, root cause, files changed, migration impact, test commands/results, risks, and exact tested HEAD SHA.
- Never merge, deploy, alter production data/schema, rotate production secrets, or delete branches/files without explicit owner approval.
- Do not mark work complete when tests are skipped, mocked without disclosure, or run against a different SHA.

### Manus — paused
- Manus is temporarily excluded from MON-AGENT execution and receives no new tasks until the repository owner explicitly reactivates it.
- Existing branches, PRs and commits authored by Manus are preserved; do not delete, close, merge or revert them solely because Manus is paused.

### Repository owner
- Approves product trade-offs, permissions, secrets, production changes and any merge/deployment decision.
- Human approval remains mandatory for irreversible or production-impacting actions.

## 3. Non-negotiable safeguards
1. No direct pushes to `main`; no PR merge by either agent.
2. PR #4 (Flutter migration) must remain open, draft, and unmerged until explicitly approved by the owner.
3. No production deployment or production database/schema/data change without explicit approval.
4. No secrets in source, logs, screenshots, issues, or PR comments. Use GitHub/hosting secret stores; report secret names, never values.
5. No broad refactors mixed with security fixes. Prefer small, reviewable, independently testable changes.
6. No `|| true`, skipped checks, weakened assertions, blanket test exclusions, or CI greenwashing.
7. No destructive migration downgrade if it restores weaker authorization/RLS guarantees. Prefer forward-only corrective migrations or a reviewed safe rollback plan.
8. Treat CI as valid only when the workflow run's `head_sha` exactly equals the PR head SHA being reviewed. Record cancelled, stale, missing and failed runs distinctly.
9. Do not treat GitHub's `mergeable` flag as a recommendation to merge; it only indicates conflict status.
10. Preserve user data and existing routes, API contracts, UI behavior and application identity unless a change is explicitly scoped and tested.

## 4. Work sequence and priority

### P0 — Identity, tenant isolation and database security
- Verify Firebase ID tokens server-side: signature, issuer, audience/project, expiry, subject and required claims. Never trust client-supplied `email_verified`, UID, agency ID, or role.
- Resolve Firebase UID to a canonical internal UUID only after verified authentication and safe account-linking rules. Prevent email-based takeover and cross-account linking.
- Derive agency membership and effective role from persisted, active membership; reject client-selected privilege escalation.
- For every `SECURITY DEFINER` function, explicitly set a safe `search_path`, constrain owner, revoke default EXECUTE grants from PUBLIC/anon/authenticated as appropriate, and grant only to the minimum trusted role. Add negative tests for unauthorized roles.
- Verify RLS policies under actual runtime roles, including cross-agency read/write denial and service-role boundaries.
- Ensure signed RLS context claims are validated consistently (UUID subject/agency, role cap, signature, expiry, nonce/replay strategy where applicable).
- Review all Alembic revisions for a single deterministic head, unique revision IDs, correct parent links, safe upgrade ordering, and rollback behavior that never silently restores weaker security.
- Verify service and migration DB roles separately; ensure least privilege and expected BYPASSRLS/SUPERUSER properties only where explicitly required.

### P1 — CI and platform stability
- Repair lint/typecheck/build/test commands; make them deterministic and non-interactive.
- Run backend, frontend, Android/Flutter, migration, emulator and security tests relevant to the changed files.
- Keep CI checks required and meaningful; document environment-dependent checks instead of silently skipping them.
- Confirm artifacts, APK checksums, storage failure handling, background workers and deployment configuration.

### P2 — Product acceptance
Validate end-to-end flows with evidence: CRM contacts and pipeline, property records, buyer/property matching, precise address-level valuation with source transparency, AI chatbot and provider configuration, copropriété document storage/reporting, client portal, visits/offers/documents, simulators and mobile/web parity.
A feature is not complete because a screen, endpoint, mock, placeholder or roadmap item exists. Record each as verified / partial / simulated / absent / defective.

## 5. Required PR handoff template

Every implementation PR must include:
- Objective and user-visible behavior.
- Root cause and threat/bug model.
- Exact base SHA and head SHA.
- Files and migrations changed; Alembic heads before/after.
- Tests added and exact commands executed.
- CI workflow run URLs and their exact `head_sha`.
- Security impact, tenant-boundary analysis and rollback plan.
- Known limitations and explicit items not tested.
- Merge recommendation: yes/no, with evidence. A green check alone is insufficient.

## 6. Per-cycle audit report

For every cycle, publish a concise report in the relevant PR or tracking issue:
1. Current default-branch SHA and timestamp.
2. Open PR list with base/head refs and SHAs, draft status and mergeability.
3. Latest workflow runs per exact PR head SHA (success/failure/cancelled/missing/stale).
4. New commits and material diffs since the previous report.
5. Security findings by severity, with file/line or migration identifiers and reproducible evidence.
6. Fixes made, tests run, CI evidence, and any access/permission blockers.
7. For each PR: technically mergeable? recommend merging? why/why not?
8. Next owner, bounded task, acceptance criteria and dependencies.

## 7. Initial Hands work order

Start with read-only verification of the current repository state; do not assume earlier reports still match HEAD. Then implement in this order, each item in a separate PR or clearly isolated commit series:

1. **Firebase/RLS security review and fix**: inspect the current versions of the Firebase exchange route and every related SQL function/migration. Remove trust in caller-provided verification/role/agency claims; enforce verified Firebase identity, canonical internal UUID, active membership and effective-role cap. Harden SECURITY DEFINER privileges and add unauthorized-role, forged-claim, account-linking and cross-agency regression tests.
2. **Alembic consolidation**: map all open-PR migration revisions; produce one deterministic graph with one head. Resolve duplicate revision IDs and competing RLS chains without deleting history or editing already-applied migrations. Ensure downgrade cannot restore forgeable RLS context or role escalation; document a safe forward-only recovery path if needed.
3. **CI repair**: diagnose actual failing job logs at current HEADs. Fix lint/typecheck/build/test configuration without bypasses. Run checks and attach exact-SHA evidence.
4. **Integration map**: identify duplicate/obsolete branches and PRs; propose a consolidation order. Do not close, merge, rebase destructively, or delete anything without approval.
5. **Product acceptance baseline**: create a verified/partial/simulated/absent/defective matrix for the core product flows, with tests or reproducible evidence.

Do not start broad product feature development until P0 security and migration integrity are proven.

## 8. Completion definition

A work item is complete only when:
- The implementation is present in a reviewable PR.
- Regression tests fail before the fix (where practical) and pass after it.
- Relevant CI is green on the exact current PR head SHA.
- Security and migration implications are reviewed.
- No production or `main` changes occurred without approval.
- GPT-6's independent review records a clear accept/reject recommendation with evidence.


## 9. Token-efficient execution protocol (mandatory)

**Goal:** minimize prompt, context and report tokens without reducing verification.

- Treat this document and existing PR history as persistent context. Do not restate them in every task; reference section numbers/PRs.
- One compact task per dependency group. Batch compatible file changes and tests; keep security fixes isolated from unrelated refactors.
- Before acting, inspect only changed files, their direct dependencies, current base/head SHAs and relevant exact-HEAD CI. Do not re-audit unchanged areas without a trigger.
- Do not send progress narration. Report only completed changes, evidence, blockers and next action.
- Required handoff format (target <= 12 lines): `TASK / PR+HEAD SHA / CHANGED / TESTS+RESULTS / EXACT-HEAD CI / SECURITY+MIGRATION IMPACT / BLOCKER / NEXT`. Link logs; do not paste logs unless a short excerpt is essential.
- Avoid duplicate prompts, repeated summaries, speculative analysis, and copying source code into comments. Cite file paths, line ranges, commit SHAs and workflow URLs.
- Run the smallest relevant regression tests first; run the full required CI before marking the PR ready. Never skip, weaken, mock away, or bypass a failing check to save tokens.
- If blocked, state the single missing permission/decision and stop that workstream. Do not repeatedly retry the same denied action.
- GPT-6 reviews diffs and exact-SHA evidence; Hands does not need to reproduce the full audit in its response.
- Token-saving never overrides security, tests, auditability, data preservation, or owner approval.

### Compact task command

```text
TASK: <single objective>
SCOPE: <PR/paths>
DO: inspect current SHA; implement minimal safe fix; add regression tests; run targeted tests + required exact-HEAD CI.
DO NOT: merge, push main, deploy, touch production DB/secrets, alter PR #4 draft status, weaken/skip checks.
REPORT: PR + HEAD SHA | changed files | tests/results | exact-HEAD CI links | security/migration impact | blocker | next action. No progress narration.
STOP: missing access, ambiguous security decision, production impact, or unsafe migration.
```


## 10. Overnight execution order for Hands and its available subagents

**Mission:** maximize verified MON-AGENT development before the owner's next-morning review. This is an execution target, not a promise that the whole product can be completed overnight. Never report "100%" unless every acceptance criterion below is demonstrably met. The morning deliverable is an evidence-backed status, working increments, open risks and a prioritized continuation plan.

### 10.1 Team and coordination
- Hands is the sole implementation coordinator. It may delegate bounded, non-overlapping tasks to its actually available agents; first report which agents/tools are genuinely available. Do not invent agents or claim delegation without evidence.
- **Manus is paused**. Do not assign work, request review, or depend on Manus until the owner explicitly reactivates it.
- GPT-6 is independent technical reviewer, not a source of fabricated execution evidence.
- Create one task board/checklist in the existing governance PR or a single tracking issue. Assign one owner per task, record branch + PR + exact HEAD SHA, dependencies and acceptance tests.
- Before creating branches/PRs, inspect all open PRs and branches. Reuse/update existing work where safe; no duplicate implementation, duplicate migration IDs or competing PRs.
- Parallelize only independent work. Security/migration changes remain isolated; integration only after dependency checks. Keep a single integration map.

### 10.2 First 30 minutes — establish truth
1. Record UTC timestamp, default branch SHA, all open PR numbers/base/head SHAs/draft states, recent commits, and workflow status for each exact HEAD.
2. Identify current release/build entry points, app targets (Flutter Android/iOS/Web and any still-supported legacy app), backend/API, database migration tool, Supabase/storage, Cloudflare/Render configuration. Do not assume docs equal implementation.
3. Reproduce current CI failures from logs; classify each as code defect, test defect, missing dependency/secret, environment limitation or stale run.
4. Produce a short verified/partial/simulated/absent/defective baseline. No broad rewrite.

### 10.3 Workstreams — execute in dependency order

**P0-A — Authentication, authorization and tenant isolation**
- Trace login/token flow end-to-end: client -> API -> Firebase verification -> canonical internal user UUID -> persisted active agency membership -> effective role -> DB/RLS.
- Reject forged or client-controlled UID, email_verified, role, agency ID, tenant context and preferred_role. Verify Firebase issuer, audience/project, signature, expiry and subject; safe account linking; no email-only account takeover.
- Audit every SECURITY DEFINER function: owner, fixed safe search_path, EXECUTE grants (revoke PUBLIC/anon/authenticated unless strictly needed; grant least privilege), input validation and RLS interaction.
- Test anonymous, authenticated wrong-role, inactive membership, forged claims, cross-agency read/write, UUID mismatch and service-role boundaries. Tests must exercise real authorization paths, not only mocks.
- Do not weaken existing protections to make tests pass.

**P0-B — Migration integrity**
- Enumerate every migration in base + open PRs. Verify unique revision identifiers, valid parent links, one deterministic head, upgrade ordering and compatibility with existing deployed schemas.
- Resolve conflicts in new corrective migrations; do not rewrite already-applied history. Downgrade must never restore weaker RLS, trust in caller-controlled GUCs or role escalation. Prefer documented forward-only recovery where rollback is unsafe.
- Run migration graph checks and upgrade tests against a disposable test DB. No production DB access or schema/data mutation.

**P1 — CI, build and release reproducibility**
- Repair actual failing lint, typecheck, unit, integration, migration and build jobs. No skipped tests, disabled assertions, blanket exclusions, fake APKs, `|| true`, or greenwashing.
- Confirm workflow run head_sha equals the PR head SHA. Report missing secrets/dependencies as blockers, not as passing checks.
- Build Android debug/release candidate where credentials permit; record artifact name, checksum, version, package ID and install/smoke-test result. Do not publish to stores or deploy.
- Check Flutter Web build and iOS build feasibility; if macOS/signing is unavailable, state that explicitly and do not claim iOS validated.
- Verify environment variable names and configuration only; never print secret values.

**P2 — Product audit and functional increments**
Audit current implementation before changing it. For each capability label: VERIFIED, PARTIAL, SIMULATED, ABSENT or DEFECTIVE; cite path/API/test/evidence.
- Identity, onboarding, profile, agency and role administration.
- CRM: contacts, sellers/buyers, pipeline/kanban, tasks, notes, follow-ups.
- Properties: create/edit/search/filter, photos, documents, status and ownership.
- Buyer criteria and property matching; explain match reasons and missing data.
- Valuation: address-level comparable search, DVF source/date/distance, property attributes, adjustments, confidence interval and explicit insufficient-data state. Never fabricate comparables or precision.
- AI assistant/chat: visible entry point, real backend call, provider configuration, server-side key handling, errors/loading/empty states, conversation persistence and permissions. If absent, implement only a minimal secure vertical slice after P0; no fake chatbot.
- Copropriété: secure per-property/per-agency document storage, upload/download/list, access control, metadata, report generation status. Do not claim legal-grade reports unless verified.
- Visits, offers, documents, client portal, simulators, route estimates, cadastre/PLU and external data integrations.
- Multi-agency isolation, admin functions, audit logs, CAPTCHA/anti-abuse, rate limits and accessibility.
- Mobile/web parity, responsive behavior, empty/error/loading states and French UX.
Prioritize a small number of end-to-end vertical slices that genuinely work over adding many disconnected screens.

**P3 — Deployment and operations readiness (no deployment)**
- Review Cloudflare, Supabase and Render architecture against current repository config. Recommend lowest-cost viable setup, but do not migrate services or change DNS/secrets/production settings.
- Verify storage access policies, backups/restore documentation, health checks, logging without PII/secrets, error handling, rate limits, CORS/CSRF/SSRF boundaries and rollback/runbook.
- Provide a deployment checklist and explicit manual approval gates.

### 10.4 Parallel agent task cards
Delegate only if the corresponding agent exists and has access:
A. Security agent: P0-A audit + regression tests; no unrelated refactor.
B. Database agent: P0-B migration graph + upgrade/rollback safety tests.
C. CI/build agent: P1 failing workflows + Android/Web artifacts where feasible.
D. Product/backend agent: audit API/data model and complete one highest-value secure vertical slice.
E. Flutter/UI agent: audit app routes/screens, fix broken flows and connect to real APIs; no fake data in production paths.
F. QA agent: independent test matrix, exact-SHA evidence, reproducible smoke tests.
No two agents edit the same files/migrations simultaneously. Coordinator resolves conflicts and reviews every diff.

### 10.5 Mandatory safeguards
- No merge, no push to main, no production deployment, no production DB/schema/data changes, no DNS/secret rotation, no branch deletion, no destructive cleanup.
- PR #4 stays open, draft and unmerged.
- No changes that remove user data, routes, existing working functionality or backward compatibility without explicit approval.
- Keep secrets out of code/comments/logs. Use test credentials only.
- If any action requires owner permission or risks production, stop and request approval.
- Do not use Manus while paused.

### 10.6 Morning handoff — required evidence package
By the next-morning review, provide one concise report (max 25 lines) and link all evidence:
1. Start/end UTC; base SHA; current open PR list with base/head SHAs.
2. Each task: owner/agent, PR/branch, exact HEAD SHA, files changed.
3. Tests actually executed: exact commands + pass/fail/blocked; no unrun test described as passed.
4. CI workflow URLs + exact head_sha match or explicit STALE/MISSING.
5. Security results: findings fixed/open, regression tests and cross-tenant outcomes.
6. Migration graph before/after, single-head result and disposable DB upgrade result.
7. Build artifacts/checksums/install smoke test; platform limitations.
8. Product acceptance matrix with evidence and honest status labels.
9. Remaining P0/P1 blockers, risks, dependencies and next 3 actions.
10. Explicit statement: nothing merged/deployed/changed in production; PR #4 remains draft.
**Definition of success:** meaningful, reviewable progress with reproducible proof and zero unauthorized production impact. Do not optimize the score or claim full completion; optimize verified working software.
