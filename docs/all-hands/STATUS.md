# Tableau de bord All Hands — MON-AGENT

Dernière mise à jour : 2026-12-20T00:32Z — cycle 00-48 : **la détection des policies RLS permissives est désormais sémantique, plus textuelle (PR #123, brouillon, empilée sur #120)**. Ordre de travail humain du 2026-12-19T18:57Z (issue #93). La comparaison `!= 'true'` de #120 laissait passer `USING (1=1)`, `WITH CHECK (1=1)` et `USING (x > 0 OR true)`. Nouvelle classe `RlsPermissivePolicyDetectorTests` : l'expression restituée par `pg_policies` est **évaluée par PostgreSQL** sur trois lignes synthétiques (agence B, agence A, tout NULL) sous deux contextes (directeur signé de l'agence A, anonyme) ; une policy qui n'a refusé **aucune** ligne non NULL sondée est déclarée permissive. Périmètre : **51 policies** des tables d'agence + racine `agencies` ; `news_sources`/`news_articles` hors périmètre (tables éditoriales globales, couvertes par l'allowlist de #119). Mutations réelles créées puis supprimées dans un `finally` : `true`, `1=1` (USING et WITH CHECK), `seat_limit > 0 OR true`, `agency_id = agency_id` → **toutes détectées** ; policy légitime `agency_id = monty_current_agency_id()` → **non signalée**. Preuves : local **PostgreSQL 17.12**, 8 tests OK, module d'intégration **162 tests OK**, suite **`Ran 574 tests`, OK (skipped=19)** ; mutation locale non commitée dans `0036` → **6 constats** dans l'inventaire, puis révertée. CI du SHA `34229a9` : `Backend tests with PostgreSQL 16` **vert** (job `156003636341`, les 8 tests `ok`, `Ran 574 tests`, `OK`), frontend vert, Playwright en cours à 00:27Z. **Non fusionnée, non déployée, revue 08 déléguée.**
Cycle précédent : 00-45 (2026-12-19T01:40Z) — **l'assertion « policy RLS permissive » ne pouvait pas échouer, corrigée par `20172a2` (PR #120, brouillon)**. `pg_policies` restitue `USING (true)` sous la forme `true` : `assertNotIn("USING (true)", …)` était toujours vraie, dans `RlsReadIsolationTests` (préexistant) comme dans `RlsExhaustiveInventoryTests` (ajouté par `898c79a`). Les deux tests comparent désormais `qual` et `with_check` séparément à `true`. Vérification indépendante sur **PostgreSQL 17.12 local** : mutation `USING (true)` sur `agencies` + `WITH CHECK (true)` sur `seller_pack_orders` → **2 échecs** avec le correctif, **2 succès** sans ; suite `Ran 566 tests`, OK (skipped=19). CI du SHA : `Backend tests with PostgreSQL 16` **vert** (job `155581312807`). **Conséquence documentaire** : la ligne « Policies permissives = 0 » du cycle 00-42 reste exacte mais sa preuve d'origine était vide ; elle est corrigée dans `WORK_LOG.md`. **Non fusionnée, non déployée, 0 revue.**
Cycle précédent : 00-42 (2026-12-19T01:30Z) — **inventaire exhaustif de l'isolation RLS et défaut de provisioning corrigé (PR #119, brouillon)**. Ordre de travail humain du 2026-12-18T18:06Z (issue #93). Nouvelle classe `RlsExhaustiveInventoryTests` (`tests/test_postgres_migrations_integration.py`, +178 lignes, additif) qui raisonne sur **tout** le schéma `public` au lieu de cinq tables nommées : toute table portant `agency_id` doit avoir `relrowsecurity` **et** `relforcerowsecurity` et au moins une policy ; aucune table ne peut avoir RLS sans FORCE ; les tables sans RLS doivent être **exactement** l'allowlist de 6 tables globales ; aucune vue ni vue matérialisée ; aucune policy ne lit un GUC `app.current_*` ; `monty_app` est LOGIN/NOSUPERUSER/NOBYPASSRLS et n'hérite ni de `monty_service` ni de `monty_auth` ; les fonctions `SECURITY DEFINER` appartiennent à `monty_auth`, ont un `search_path` figé et ne sont pas exécutables par `PUBLIC`. **Défaut réel corrigé** : `scripts/init_db_roles.sql` est documenté comme rejouable après `alembic upgrade head` et contenait `GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES … TO monty_app`, ce qui rouvrait les révocations des migrations **0033** (`users` en lecture seule) et **0036** (pas de `DELETE` sur les 6 tables globales, **sans RLS** pour rattraper). Un bloc `DO` idempotent (`to_regclass`) réapplique ces deux restrictions ; un test statique verrouille le script. Preuves : CI `Backend tests with PostgreSQL 16` (run `50423104757`, job `155577972914`) — **9 nouveaux tests `ok` sur PostgreSQL 16 réel**, `Ran 566 tests`, **OK** ; local `compileall` OK, `test_deployment_runtime_roles` **8 OK**. **Non fusionnée, non déployée, aucune revue indépendante rendue.**
Cycle précédent : 00-41 (2026-12-19T01:14Z) — échec CI reçu sur la PR #119 (`Android Instrumented Tests — Emulator`, run `50423122374`, job `155578032717`) = **B-003**, préexistant et sans lien avec le diff. L'étape « Inject google-services.json from secret » sort en code 4 (`[FAIL] project_id='gen-lang-client-0330245181' != attendu '***'`) : le fichier injecté est valide, c'est le secret `FIREBASE_EXPECTED_PROJECT_ID` qui diffère. Workflow sans succès depuis le 2026-12-01T07:29:37Z, **25/25** derniers runs en échec, y compris sur `main` (`03c59332`, run `49939970449`). Les deux jobs backend PostgreSQL du commit `898c79a3` sont **verts** (jobs `155577972914`, `155578033145`) : les 9 nouveaux tests RLS de la PR #119 passent sur une base 16 réelle. Aucun correctif de code ; correction = valeur de secret, décision humaine (B-003, options 1/2).
Cycle précédent : 00-37 — **le downgrade d'authentification P0 est corrigé sur une branche dédiée (PR #114, brouillon)**. `get_optional_tenant()` (`monty-saas/backend/app/api/v1/deps.py`) renvoyait `None` pour tout en-tête `Authorization` inexploitable : schéma non Bearer, jeton vide, JWT invalide ou expiré, revalidation base en exception, session ou adhésion révoquée. Sur les 6 routes publiques qui l'utilisent (`/api/v1/rnic/access-status`, `/api/v1/rnic/search`, `/api/v1/billing/rnic-pass`, `/api/v1/billing/rnic-pass/verify`, `/api/v1/billing/seller-pack/checkout`, `/api/v1/module-flags/active`, `/api/v1/price-index/evaluate`), une tentative authentifiée invalide devenait donc anonyme. Contrat désormais : absence d'en-tête = anonyme ; schéma/jeton invalide = **401** ; JWT décodable mais revalidation impossible = **503** ; session ou rôle révoqué = **401**. Preuves : 10 tests HTTP réels via `TestClient` (`tests/test_optional_tenant_fail_closed.py`), **14 échecs** sur le code d'avant correctif (test inverse), suite complète `Ran 566 tests`, OK (skipped=164). Tête `7673179`, **non fusionnée, non déployée** ; revue indépendante 08 déléguée (conversation `8e9d28ca363d4cbebcf636e4193b74c7`).
Cycle précédent : 00-34 — **preuve matérielle que l'API de production n'exécute pas le code de `main`**. `GET https://monty-saas-api.onrender.com/api/v1/health` (2026-12-17T01:03Z) renvoie `environment=production` avec **`database_configured=false`** et **`storage_mode=in_memory_fallback`** : aucune base, aucune RLS, aucun stockage persistant en production. `GET /api/v1/health/ready` → **404** et `GET /openapi.json` → **125 routes** contre **133** sur `main` : **8 routes absentes** en production (`/api/v1/health/ready`, `/api/v1/portal/documents/{document_id}[/content]`, `/api/v1/crm/contacts/{contact_id}/search-criteria`, `/api/v1/crm/deal-score`, `/api/v1/crm/public-leads/neutral`, `/api/v1/crm/public-leads/{lead_id}/assign`, `/api/v1/team/invites/claim-authenticated`). La production est donc **antérieure au 2026-12-12** (la sonde de disponibilité date du commit `43d0598f`), cohérent avec le dernier déploiement réussi (`341a4816e8`, 2026-11-27). Tâche bornée du cycle : **PR #113** (brouillon, tête `3e285cb`, 2 fichiers +87/−3) — `/api/v1/health/ready` renvoie désormais **503** en production non prête (migrations, RLS, écriture réelle, stockage persistant), y compris sur le payload en cache 60 s ; `render.yaml` et `/api/v1/health` sont **inchangés**. Deux revues indépendantes ont corrigé le diagnostic : la liveness échoue **déjà** en 503 sans base (garde-fou `deps.get_db_session_factory`), et un `healthCheckPath` en échec sur Render retire l'instance du trafic puis la redémarre. 8 tests OK dont 4 HTTP via `TestClient`, 562 tests backend OK, **non fusionnée**.
Cycle précédent : 00-17 — `main` à `898090c497`, 4 PR fusionnées par le propriétaire le 2026-12-15, régression E2E de la PR #90 corrigée par `5a683c3`.
Cycle précédent : 00-13 — A-11 (PR #105, résolveur de rôle Firebase mort), non fusionnée à l'époque, **depuis fusionnée**.
Dernier audit : 2026-12-20T00:06Z — `main` `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (2026-12-17T00:17:58Z, squash de la PR #108), **59 PR ouvertes** (57 brouillons), **351 branches**, **83 issues ouvertes** ; deux nouvelles PR documentaires vers `main` depuis le cycle précédent (#121 `b9628826` 20:17Z, #122 `56e32045` 21:07Z, toutes deux sur `docs/MON_AGENT_MASTER_PROGRESS.md`, brouillons, `MERGEABLE`), contraires à D-2026-12-17-02 (une seule PR documentaire) ; CI `main` inchangée (2 checks Android rouges = B-003). Ordre de travail humain reçu le 2026-12-19T18:57Z (issue #93) pour le cycle 00-48.
Exécution autonome : **activée et vérifiée** le 2026-12-13. Cadence réelle : cron horaire (`0 * * * *`, Europe/Paris) + déclencheurs GitHub push / pull request / échec CI. Limite : OpenHands n'offre pas de runtime persistant 24/7 ; il exécute des sessions planifiées ou déclenchées, pas une boucle continue. Ne pas parler de « 24/7 continu ».
Boucle à corriger : le déclencheur `mon-agent-push` n'a **aucun filtre** ; chaque commit documentaire relance l'automatisation (B-007). Atténuation D-2026-12-14-05 : plus de commit documentaire en réponse à un push documentaire — rapport en issue #87 uniquement. Correction de fond = configuration d'automatisation, décision humaine.

## État réel du produit (vérifié par API GitHub)

| Élément | État | Preuve |
|---|---|---|
| Branche par défaut | `main` | API `/repos` |
| HEAD `main` | `898090c497` (2026-12-15T15:04:47Z, 6 commits du propriétaire) | API `/commits?sha=main` |
| PR #100 / #101 / #103 / #105 | **fusionnées** par le propriétaire le 2026-12-15 (15:02:31Z, 15:03:13Z, 15:03:22Z, 15:03:32Z) | API `/pulls/{n}` → `merged: true` |
| CI `main` (`898090c4`) — Backend, Frontend, Firestore, Release guard | verts | Runs `49571066018` (jobs `152636436788`, `152636437320`, `152636437543`, `152636437208`) |
| CI `main` (`898090c4`) — Android Kotlin / Emulator | **rouges = B-003** (étape 8 et étape 9, `project_id='gen-lang-client-0330245181'`, exit 4) | Jobs `152636437340`, `152636435294` |
| Déploiements `main` `898090c4` | `monty-site` et `monty-saas-web` **verts** (2026-12-15T15:04:22Z / 15:04:26Z) ; `monty-saas-api` **en échec** | Déploiements `8571244669`, `8571244684`, `8571296795` (`failure` à 15:05:58Z) |
| PR #90 `feat/cadastre-urbanisme-2026-12-12` | `open`, **brouillon**, base `main`, 11 fichiers (+1376/−2), tête `5a683c3` (correctif E2E du cycle 00-17) — **Playwright E2E vérifié vert** | API `/pulls/90` ; run `49680827189`, job `153031445281`, `26 passed (1.2m)` |
| Régression E2E de la PR #90 | **corrigée et vérifiée en CI** : `f4a28bce` renommait « Données indisponibles » en « Services IGN indisponibles » sans mettre à jour le spec ; `e2e/urbanisme.spec.ts` aligné + nouveau test `has_data=false` | Échec d'origine : run `49570946663`, job `152643908635` ; après correctif : run `49680827189`, job `153031445281`, **26 passed** ; preuve par mutation en local (ancien spec → 1 échec) |
| Revue QA de la PR #90 | **déléguée** à l'agent 09 (conversation `165f6870b6c64f04b903415f1cc5751b`) — verdict non rendu | API OpenHands, 2026-12-16T00:12Z |
| CI `main` — Android Kotlin / google-services | **rouge** (préexistant, toutes branches) | `verify_firebase_config.py` exit 4 : `project_id='gen-lang-client-0330245181' != attendu '***'` — voir B-003 |
| CI branche `docs/all-hands-mon-agent-team-2026-12-13` (commit `6276006`) | 4 jobs verts, Android rouge préexistant (B-003) | Runs `49043979673` (Backend, Frontend, Firestore, Release verts) et `49043979693` |
| CI branche `docs/all-hands-mon-agent-team-2026-12-13` (commit `109a18c`, cycle 00-6, vérifié 00-7) | Backend **533 tests OK (11 ignorés)**, Frontend, Firestore, Android Release guard, Vercel **verts** ; 2 checks Android **rouges** = B-003 (`project_id='gen-lang-client-0330245181'`, exit 4) | Runs `49183294396` et `49183294377` ; jobs `151301014159` (Backend), `151301014165` et `151301013877` (Android) |
| CI branche `docs/all-hands-mon-agent-team-2026-12-13` (commit `26db311b`, cycle 00-9) | Backend **533 tests OK (11 ignorés)** + 4 tests OK, Frontend, Firestore, Android Release guard, Vercel **verts** ; Supabase Preview sauté ; 2 checks Android **rouges** = B-003 (`project_id='gen-lang-client-0330245181'`, exit 4) | Runs `49183826586` et `49183826624` ; jobs `151302702873` (Backend), `151302702897` et `151302702901` (Android) |
| CI branche `docs/all-hands-mon-agent-team-2026-12-13` (commit `3dbf6594`, cycle 00-10) | Backend **533 tests OK (11 ignorés)** + 4 tests, Frontend, Firestore, Android Release guard, Vercel **verts** ; 2 checks Android **rouges** = B-003 | Runs `49183750332` et `49183750327` ; jobs `151302475217` (Backend, `Ran 533 tests`), `151302475373` (Android) |
| Boucle de rétro-déclenchement `mon-agent-push` | **active** — 4 commits documentaires et 5 runs d'automatisation simultanés en 5 min (00:14–00:20Z) | **B-007** ; runs `e2cd6f06`, `81cf0e31`, `881039b3`, `13cae949`, `0f283e0a` |
| PR #96 `fix/sentry-sdk-starlette-compat-2026-12-13` | `open`, **brouillon**, 2 fichiers (+52/−1), non fusionnée, `mergeable_state=unstable` | API `/pulls/96` |
| CI PR #96 (head `c0aa955990`) | Backend FastAPI/PostgreSQL, Backend PG16, Frontend Next.js, Firestore, Android Release guard **verts** ; 2 checks Android **rouges** = B-003 préexistant, sans lien avec le diff | Check-runs `c0aa955990` ; runs `49044006164`, `49044006218` |
| Revue PR #96 | Faite par 00 (CTO), **indépendante de l'auteur** : correctif reproduit puis vérifié ; verdict **réserves** ; aucune revue 08/09 | `WORK_LOG.md` cycle 00-4 |
| CI branche `fix/ci-firebase-expected-project-2026-12-13` (commit `fab2b923fa`, PR #97) | Frontend, Firestore, Android Release et Backend verts ; Android rouge préexistant (B-003) ; Backend PG16 du workflow CRM en cours | Runs `49044337141`, `49044337077`, `49044323693` |
| Reproduction locale du contrôle Firebase | exit 4 sur mismatch de `project_id`, exit 0 sur valeur correcte | `scripts/verify_firebase_config.py` + `google-services.json` synthétique, 2026-12-13T00:18Z |
| Déploiement `monty-site` / `monty-saas-web` | verts sur HEAD | Déploiements `8504073356`, `8504073393` |
| Déploiement `monty-saas-api` | **rouge depuis 2026-11-30 — confirmé sur le nouveau `main`** | 12 échecs consécutifs ; nouveaux échecs `8571228773` (`5971bfc1`, 15:03:33Z), `8571259731` (`54c4acaf`, 15:04:42Z), `8571296795` (`898090c4`, 15:05:58Z) ; dernier succès `341a4816e8` (2026-11-27). B-001 |
| Protection de `main` | **non vérifiable** (HTTP 403), aucun ruleset | API protection/rulesets, re-vérifié 2026-12-14T00:04Z |
| PR ouvertes | **44** (42 brouillons) — baisse de 6 grâce aux fusions du 2026-12-15 | API `/pulls`, 2026-12-16T00:10Z |
| PR #97 (branche `fix/ci-firebase-expected-project-2026-12-13`) | `open`, brouillon, non fusionnée — documentation B-003 seule | API `/pulls/97` |
| PR #98 (branche `fix/ci-android-firebase-secret-diagnostics`) | `open`, brouillon, 6 fichiers (+472/−7), non fusionnée — diagnostics CI Firebase | API `/pulls/98` |
| PR #99 (branche `docs/master-progress-continuous-grok-2026-12-13`) | `open`, brouillon, 1 fichier (+48/−50) — registre `docs/MON_AGENT_MASTER_PROGRESS.md` | API `/pulls/99` ; runs `49163870118`, `49163870159` (Android rouge B-003) |
| PR #100 (branche `fix/security-firebase-membership-role-cap-2026-12-13`) | `open`, brouillon, 3 fichiers (+57/−1) — plafonnement du rôle Firebase au rôle `agency_memberships` | API `/pulls/100` ; head `fc65db4a` |
| PR #101 (branche `fix/security-session-revalidation-fail-closed-2026-12-13`) | `open`, brouillon, 2 fichiers (+41/−1) — revalidation de session fail-closed en production | API `/pulls/101` ; head `806bdb1d` |
| CI PR #100 (head `fc65db4a`) | Backend FastAPI/PostgreSQL **538 tests OK (11 ignorés)**, Backend PG16, Frontend, Firestore, Playwright, Vercel **verts** ; 2 checks Android **rouges** = B-003 | Job `151024929145`, log `Ran 538 tests … OK (skipped=11)` |
| CI PR #101 (head `806bdb1d`) | Backend FastAPI/PostgreSQL **535 tests OK (11 ignorés)**, Backend PG16, Frontend, Firestore, Playwright, Vercel **verts** ; 2 checks Android **rouges** = B-003 | Job `151026827885`, log `Ran 535 tests … OK (skipped=11)` |
| Revues PR #100 / #101 | **Indépendantes** : 08 (sécurité) sur #100 et 09 (QA) sur #101, verdicts **ACCEPTABLE avec réserves non bloquantes** | Commentaires PR du 2026-12-14T00:07:48Z et 00:06:06Z ; conversations `7bb9d716…`, `5e435a6d…` |
| Branches | **296** (182 `docs/master-progress-*`) — la dette continue de croître (B-004, B-007) | API `/branches`, 2026-12-16T00:10Z |
| PR #4 (Flutter) | `open`, `draft`, non fusionnée, inchangée (tête `aed6a5501b`, `updated_at` 2026-11-29) | API `/pulls/4`, re-vérifié 2026-12-14T01:04Z |
| PR #102 | `open`, **brouillon**, base `docs/all-hands-mon-agent-team-2026-12-13`, 2 commits (+113/−5) — la boucle documentaire B-007 a continué après le cycle 00-10 | API `/pulls/102` |
| PR #103 `fix/security-rnic-tenant-revalidation-2026-12-14` | `open`, **brouillon**, base `main` `f623fbc`, 2 fichiers applicatifs (+20/−31) + 1 fichier de tests (7 tests) — correctif A-12 | API `/pulls/103` ; commit `a091ae5` |
| Tests PR #103 (local) | 7 tests ciblés OK ; **4 des 7 échouent sur le code d'avant correctif** ; suite complète `Ran 540 tests`, **378 OK, 162 ignorés** sans PostgreSQL (cycle 00-12) | `pytest tests -q`, 2026-12-14T01:13Z |
| CI PR #103 (head `a091ae5a`) | Backend FastAPI/PostgreSQL **`Ran 540 tests`, OK (skipped=11)**, Backend PG16 `540 tests`, Frontend (2 jobs), Firestore, Playwright, Android Release guard, Vercel **verts** ; Supabase Preview sauté ; **2 checks Android rouges = B-003** (`project_id='gen-lang-client-0330245181'`, exit 4) | Runs `49189520799` / `49189520826` ; jobs `151321111744`, `151321134270`, `151321111792`, `151321111235` ; check-run Playwright `151322587086` |
| Revue PR #103 | déléguée à l'agent 08 (sécurité) ; **verdict non encore rendu** ; vérification CTO indépendante publiée (CI + reproduction) | conversation `e846ef4b91f54f4ca421c9258b7315ef` ; commentaire PR #103 du 2026-12-14 |
| PR #105 `chore/security-remove-dead-role-resolver-2026-12-15` | `open`, **brouillon**, base `main` `f623fbc`, 3 fichiers (+17/−69) — suppression du résolveur de rôle Firebase mort (A-11) | API `/pulls/105` ; head `cfad5ad7` |
| Tests PR #105 (local) | suite complète **370 passed, 162 skipped** contre **371 passed, 162 skipped** sur `origin/main` (371 − 4 tests morts + 3 nouveaux) ; test de non-régression inversé : échec sur le code d'avant correctif | `pytest tests -q`, 2026-12-15T00:30Z |
| CI PR #105 (head `cfad5ad7`) | **vérifiée** : Backend FastAPI/PostgreSQL et Backend PG16, Frontend (2 jobs), Firestore, Firebase config scripts, Android Release guard **verts** ; **2 checks Android rouges = B-003** (`project_id='gen-lang-client-0330245181'`, exit 4) | Runs `49425786593` (Android #141, job `152137670001`, étape 9) et `49425786639` (Monty CI #883, job `152137670424`, étape 8), 2026-12-15T00:05:47Z |
| PR #98 `fix/ci-android-firebase-secret-diagnostics` | `open`, **brouillon**, base `main`, 6 fichiers (+538/−7), head `f843f3e4` — diagnostics Firebase, script d'injection validé et 2 tests d'invariant | API `/pulls/98` ; aucune revue rendue |
| CI PR #98 (head `f843f3e4`, push `f843f3e`) | Backend FastAPI/PostgreSQL, Backend PG16, Frontend (2 jobs), Firestore, **Firebase config scripts (unit tests) — `Ran 18 tests … OK`**, Android Release guard, Vercel **verts** ; Supabase Preview sauté ; **2 checks Android rouges = B-003**, sans lien avec le diff | Runs `49426619527` (Monty CI #885) et `49426619674` (Android #143) ; jobs `152140535662` (étape 8) et `152140535545` (étape 9) ; job `152140535498` (18 tests) |
| Tests du push `f843f3e` (local) | `scripts/tests/test_firebase_config_scripts.py` : **18 tests OK** ; mutation (rétablir `printf … \| base64 -d` dans `monty-ci.yml` **et** `android-instrumented.yml`) → **2 échecs**, dans `monty-ci.yml` seul → 1 échec | `python3 -m unittest`, 2026-12-15T00:15Z |
| Revue PR #105 | déléguée à l'agent 08 (sécurité) ; **verdict non rendu** | conversation `dcab826ccc054ee1ba0eb45c98393a8a` |
| PR #119 / #120 (RLS) | `open`, **brouillons**, base `main` `03c5933` / base #119, `MERGEABLE`, **0 revue** | API `/pulls/119`, `/pulls/120` |
| PR #123 (détecteur de policies permissives) | `open`, **brouillon**, base = branche de #120 (`20172a2`), 1 fichier (+241/−0), tête `34229a9`, `MERGEABLE`, **0 revue** | API `/pulls/123` |
| CI PR #123 (tête `34229a9`) | `Backend tests with PostgreSQL 16` **success** (job `156003636341`, 8 nouveaux tests `ok`, `Ran 574 tests`, `OK`), `Frontend lint, typecheck and production build` **success**, `Vercel Preview Comments` success, `Supabase Preview` skipped ; `Playwright E2E` en cours au 00:27Z ; aucun run Android déclenché | run `50558581624` ; log job téléchargé |
| PR #121 / #122 (registres documentaires) | `open`, **brouillons**, base `main`, `docs/MON_AGENT_MASTER_PROGRESS.md` (+50/−65 et +44/−89), `MERGEABLE` — deux PR concurrentes pour le même registre | API `/pulls/121`, `/pulls/122` |

## Installation effective (2026-12-13)

### Profils d'agents OpenHands (13/13)
| Rôle | Profil | ID |
|---|---|---|
| 00 CTO / orchestrateur | `mon-agent-00-cto` | `1f2b4345-de0e-40ad-bbc1-e050930bc5b5` |
| 01 Architecture | `mon-agent-01-architecte` | `779efab6-057e-48df-8975-63b2120c2822` |
| 02 Supabase / PostgreSQL | `mon-agent-02-supabase-postgresql` | `084e1190-5db0-4613-bcc8-c74d5b237b43` |
| 03 Données immobilières | `mon-agent-03-donnees-immobilieres` | `5a2edfe5-dadd-434a-bf01-b1c61fa75e51` |
| 04 Data Engineer | `mon-agent-04-data-engineer` | `2fdb468b-ca13-4f85-9bed-c1666166d976` |
| 05 Estimation | `mon-agent-05-estimation` | `face3fc2-9dd3-4422-a97f-4ea9e900e673` |
| 06 Backend / API / CRM | `mon-agent-06-backend-api-crm` | `f5f3b72c-d5b7-4a6e-b992-cd16a93c461e` |
| 07 Frontend / UX | `mon-agent-07-frontend-ux` | `af9e695a-00c7-4cc4-9f4a-7d5edc3730ea` |
| 08 Cybersécurité | `mon-agent-08-cybersecurite` | `71b1d3e2-35f9-49a1-940d-45cac9868cc4` |
| 09 QA | `mon-agent-09-qa` | `c7e6ba53-d593-4284-a70a-c17b51c3f806` |
| 10 DevOps | `mon-agent-10-devops` | `df74efd5-9c44-4b57-aae3-1deb1f28de81` |
| 11 IA immobilière | `mon-agent-11-ia-immobiliere` | `644381d0-ee82-4123-912f-7cbceb7a70cb` |
| 12 Product Owner | `mon-agent-12-product-owner` | `126a1a24-d11d-434d-8249-9a1777a50193` |

### Automatisations actives (5)
| Automatisation | ID | Déclencheur | État |
|---|---|---|---|
| CTO orchestrateur (reprise backlog) | `08ea8c31-070f-4562-bed2-7c8fca9a6313` | cron `0 * * * *` Europe/Paris | ACTIVE |
| Surveillance quotidienne de secours (13 rôles) | `d17d1faf-e968-43d0-8c6c-6814af6b4933` | cron `0 8 * * *` Europe/Paris | ACTIVE |
| CTO sur push | `ffa98ff6-1077-4a67-983a-8fece5e4dfa6` | event `push` (source `mon-agent-push`) | ACTIVE |
| CTO sur pull request | `a430fbef-4c17-45d7-81a4-877fdf303a61` | event `pull_request` (source `mon-agent-pr`) | ACTIVE |
| CTO sur échec CI | `e3a840a5-8cbc-410f-b7e9-5424abd0bdcd` | event `ci` (source `mon-agent-ci`) | ACTIVE |

### Déclencheurs GitHub (vérifiés)
Le connecteur GitHub intégré n'a pas livré les événements lors des tests. Solution vérifiée : 3 sources webhook personnalisées + 3 hooks de dépôt GitHub signés HMAC SHA-256.

| Source automation | ID source | Hook GitHub | Événements |
|---|---|---|---|
| `mon-agent-push` | `84f8820c-377c-419f-b314-1e7463aeb188` | `724344676` | `push` |
| `mon-agent-pr` | `ada026df-c6d8-4607-8b55-270632e4f0e8` | `724344678` | `pull_request` |
| `mon-agent-ci` | `75280552-7883-4210-b0a3-31be2ded5236` | `724344708` | `check_run`, `check_suite`, `workflow_run`, `status` |

### Preuves de test
- Cron CTO : run `c64fb5a5-aeba-4b06-9ec6-5cb422ba8bd8` — `COMPLETED` le 2026-12-13T23:58:32Z, conversation `b32ef97c-4ee9-4446-8442-c1b18d683f93`.
- Push : run `7e3c1f67-ea69-42c4-9053-2b479f102e91` — `CANCELLED` après preuve de déclenchement (`trigger_source=event`).
- PR : run `54511fbd-a11c-49c8-b87b-58474b0ee257` — `CANCELLED` après preuve, PR smoke #95 fermée.
- CI : run `7355a562-675c-49fe-822d-8c32edd3ac81` — `CANCELLED` après preuve, statut `failure` remis en `success`.
- Artefacts de test supprimés : branche `smoke/mon-agent-trigger-2026-12-12`, PR #95, statut `mon-agent-smoke-test`.

## Agents

| Agent | Mission | Statut |
|---|---|---|
| 00 | CTO / orchestration | Actif — cron horaire + déclencheurs ; cycles 00-1 à 00-7 réalisés |
| 01 | Architecture | Profil créé — à lancer sur tâche |
| 02 | Supabase / PostgreSQL | Profil créé — à lancer sur tâche |
| 03 | Sources officielles | Profil créé — à lancer sur tâche |
| 04 | Pipelines data | Profil créé — à lancer sur tâche |
| 05 | Estimation | Profil créé — à lancer sur tâche |
| 06 | Backend / CRM | Profil créé — à lancer sur tâche |
| 07 | Frontend / UX | Profil créé — à lancer sur tâche |
| 08 | Cybersécurité | Profil créé ; revue #89 rendue (réserves) ; **revue indépendante #100 rendue le 2026-12-14 : ACCEPTABLE, réserves** |
| 09 | QA | Profil créé ; **revue indépendante #101 rendue le 2026-12-14 : ACCEPTABLE, réserves R1–R4** |
| 10 | DevOps | Profil créé — à lancer sur tâche |
| 11 | IA | Profil créé — à lancer sur tâche |
| 12 | Product Owner | Profil créé — à lancer sur tâche |

Note : les PR #89, #90 et #91 ont été ouvertes le 2026-12-12 entre 23:48Z et 23:50Z par des sessions parallèles. Leur auteur ne peut pas être rattaché avec certitude à un profil de cette table.

## Priorités du prochain cycle

| ID | Priorité | Tâche | Responsable proposé | État |
|---|---|---|---|---|
| A-01 | P0 | Diagnostiquer l'échec de déploiement Render `monty-saas-api` | Humain (logs) puis 10 DevOps | Bloqué : accès dashboard |
| A-02 | P0 | Vérifier/activer la protection de `main` | Humain | Bloqué : droits |
| A-03 | P0 | Séparer fusion `main` et déploiement production | 10 DevOps | À lancer |
| A-04 | P1 | Rétablir le job CI Android (aligner `FIREBASE_EXPECTED_PROJECT_ID` ou `GOOGLE_SERVICES_JSON_BASE64`) | Humain | Bloqué : secret (B-003) |
| A-05 | P2 | Réduire la dette : 46 PR, 271 branches | 00 + 12 | À lancer |
| A-06 | P1 | Revue indépendante #89 / #90 / #91 | 08, 09 | #89 revue rendue : **réserves, ne pas fusionner** (régression Sentry) ; #90/#91 à faire |
| A-07 | P1 | Corriger la régression Sentry de #89 (sentry-sdk 2.78.0 ou jinja2 ou try/except) + test de non-régression | Auteur de #89 | **Correctif proposé par PR #96** (`c0aa955990`), revue CTO rendue : réserves. Non fusionné |
| A-08 | P1 | Garde-fou fail-open autour de `sentry_sdk.init` : un `SENTRY_DSN` malformé lève `BadDsn` et empêche le démarrage de l'API | Auteur de #96 | À lancer (recommandation de revue) |
| A-09 | P0 | PR #100 — plafonnement du rôle Firebase au rôle d'appartenance | Auteur de #100 + 08 (revue faite) | **Revue 08 rendue : ACCEPTABLE, réserves non bloquantes.** Reste : brouillon, protection `main` non vérifiable, autorisation humaine requise |
| A-10 | P1 | PR #101 — revalidation de session fail-closed en production | Auteur de #101 + 09 (revue faite) | **Revue 09 rendue : ACCEPTABLE, réserves R1–R4.** Reste : brouillon, protection `main` non vérifiable |
| A-11 | P1 | Supprimer ou unifier `app/core/security.py:151 resolve_firebase_role()` (doublon non plafonné, non utilisé, docstring trompeuse) | 00 (fait) + 08 (revue) | **Supprimé sur branche dédiée — PR #105 (brouillon)**, 3 tests de non-régression, suite locale verte ; revue 08 attendue ; non fusionné |
| A-12 | P1 | `notaries_rnic_router._resolve_optional_tenant()` fait confiance au rôle du JWT **sans revalidation base** → accès RNIC gratuit résiduel jusqu'à expiration du jeton (TTL 60 min par défaut) | 06 Backend + 08 + 09 | **Corrigé sur branche dédiée — PR #103 (brouillon)**, 7 tests de non-régression, CI verte hors B-003 ; revue 08 attendue ; non fusionné |
| A-13 | P2 | Étendre la détection des policies RLS permissives au-delà de la forme littérale `true` (`1=1`, `x OR true`, auto-comparaison) | 00 (fait) + 08 (revue) | **Livré — PR #123 (brouillon, empilée sur #120)** : détection par évaluation PostgreSQL sur sondes, 8 tests OK localement et en CI PostgreSQL 16 ; revue 08 déléguée ; non fusionné |
| A-14 | P3 | Deux PR documentaires concurrentes vers `main` (#121, #122) sur `docs/MON_AGENT_MASTER_PROGRESS.md`, contraires à D-2026-12-17-02 | Humain | À trancher : fermer l'une des deux, ou autoriser plusieurs registres |
