# Audit QA-PERFORMANCE — 2026-11-30

- Agent : QA-PERFORMANCE (session indépendante MON-AGENT)
- Branche : `agent/qa-performance-audit-2026-11-30`
- Base : `main` = `341a4816e8fde1bc9e481758b6adf59f0b288ddd`
- Périmètre : CI, tests backend/Firestore/frontend/Android, régressions, performance, logs.
- Aucune fusion, aucun déploiement, aucune modification de `main`, de PR #4 ni d'une branche d'agent.
- Cette branche ne contient **que ce rapport** : aucun correctif de code, pour ne pas dupliquer les travaux déjà présents dans PR #26 et PR #40.

## 1. Méthode et SHAs exacts

Toutes les conclusions ci-dessous sont rattachées à un SHA. Les runs CI ont été lus via l'API GitHub, job par job, et non déduits d'une pastille verte.

| Objet | SHA | Constat |
|---|---|---|
| `main` | `341a4816e8fde1bc9e481758b6adf59f0b288ddd` | **0 run CI** pour ce SHA (`actions/runs?head_sha=341a4816…` → `total_count = 0`). Le workflow `monty-ci.yml` a pourtant été ajouté par ce même commit. |
| PR #47 (documents agents, brouillon) | `5d02fa1d04448ac2545d361cc9ac16e142a70bf4` | Docs uniquement (`docs/agents/OPENHANDS_AGENT_PROMPTS.md`, +382 lignes). Run `46411425958` : **échec**. |
| PR #47, head précédent | `3e91c6ce5d1c490a9f779aa9a50f0f24d959f64a` | Run `46411400225` : échec. |
| PR #47, head antérieur | `21ea61c8e337c6b170cb9bd5f754d0f8a0aeeb04` | Run `46410398166` : échec. |
| PR #40 (convergence Firebase/RLS, brouillon) | `166cee33424322e8ddee10a12f6248a37f1865f7` | Run `46401029965` : **succès des 4 jobs**. |
| PR #26 (QA-PERFORMANCE antérieure, brouillon) | `94ce02cd400ab0840c8019f1252c32d6386d8fce` | Run `46253932371` : **échec backend** (1 erreur, 1 skip, 1 expected failure). |
| PR #4 (migration Flutter, brouillon — à conserver) | `aed6a5501b63ec0b8c42a9331809d22091ec086d` | Runs `46248489815` (Monty CI) et `46248489892` (Flutter) : succès. |

Le head de PR #47 a changé pendant la session (`21ea61c` → `3e91c6c` → `5d02fa1`). Les trois heads sont en échec pour les mêmes causes : les fichiers de code sont identiques à `main`.

## 2. Workflows et jobs réellement présents sur `main`

`main` ne contient qu'un workflow : `.github/workflows/monty-ci.yml`.

| Job | Ce qui est réellement exécuté | Angle mort |
|---|---|---|
| `backend-python` | `python -m compileall -q app tests` puis `python -m unittest discover -s tests -v` (94 tests). | Aucun service PostgreSQL. Aucun `apksigner`/`openssl`. Aucun test des règles Firestore. |
| `frontend-nextjs` | `npm ci`, `npm run typecheck`, `npm run lint \|\| true`, `npm run build`. | `\|\| true` masque l'échec lint. Aucun test unitaire frontend. |
| `android-kotlin` | JDK 17, `gradle :app:testDebugUnitTest`. | Pas de SDK Android explicite, pas de `google-services.json`, JDK 17 alors que Robolectric/SDK 36 demandent 21. Échoue sur un clone propre. |

Les workflows `android-beta-apk`, `flutter-multiplatform`, `grok-code-audit` et `monty-audit` sont enregistrés dans GitHub mais **n'existent pas sur `main`** ; ils viennent d'autres branches. Ils ne protègent donc pas `main`.

## 3. Tests réellement exécutés

### 3.1 Backend sur `main` (reproduction locale, 3 passes)

```
cd monty-saas/backend
ENVIRONMENT=development ENABLE_DEV_AUTH=true python -m unittest discover -s tests -v
```

| Passe | Résultat | Durée |
|---|---|---|
| 1 | 94 tests, **2 échecs**, 1 skip | 6,064 s |
| 2 | 94 tests, **2 échecs**, 1 skip | 6,315 s |
| 3 | 94 tests, **2 échecs**, 1 skip | 5,362 s |

Les 3 passes donnent exactement les mêmes échecs : pas de flakiness observée sur cette suite.

Échecs (reproductibles) :

- `test_staged_production_apk_is_present_signed_and_verifiable` : `AssertionError: unexpectedly None`. Le test exige `monty-saas/backend/storage/apk/monty-immo-v1.0.apk`, binaire **non versionné** (`tests/test_mobile_releases_and_apk.py:36`).
- `test_admin_upload_publish_recommend_and_download_counter` : `AssertionError: False is not true` sur `staged_apk.exists()` (`tests/test_mobile_releases_and_apk.py:75-76`).

Ces deux tests ne sont pas hermétiques : ils échouent dans 100 % des clones propres, y compris la CI.

Skip (trompeur) :

- `test_verify_firebase_token_enforces_project_and_fail_closed_claims` est sauté avec le message « FastAPI/SQLAlchemy non installés », alors que ces paquets **sont installés**. La vraie cause est `ImportError: cannot import name '_resolve_firebase_role' from 'app.api.v1.router'` (`tests/test_v3_orchestrator_ademe_storage_redis.py:295`). Le `except Exception: self.skipTest(...)` masque une régression d'API et une faille de sécurité (voir §4.1).

### 3.2 Frontend sur `main` (local)

| Commande | Résultat |
|---|---|
| `npm ci` | OK, 107 paquets, 7 s |
| `npm run typecheck` (`tsc --noEmit`) | **OK** |
| `npm run build` (`NODE_ENV=production`) | **OK**, 13 routes, 6,9 s de compilation, 103 kB de JS partagé |
| `npm run lint` (`next lint`) | **bloqué** sur le prompt interactif « How would you like to configure ESLint? » : aucun `.eslintrc*` ni `eslint.config.*` sur `main`. En CI, `\|\| true` empêche toute détection. |

### 3.3 Android (local : non exécuté)

Non exécuté localement : `java` est absent du conteneur, aucun SDK Android, et `app/google-services.json` est volontairement non versionné. La preuve vient de la CI :

- `main` et PR #47 : `AuthScreen.kt:103` et `:142` → `Unresolved reference 'default_web_client_id'`, `BUILD FAILED`.
- Cause : `app/build.gradle.kts:82` met `missingGoogleServicesStrategy = WARN`, mais le plugin ne génère pas `R.string.default_web_client_id` sans `google-services.json`. `AuthScreen.kt` fait un accès compile-time `R.string.default_web_client_id`.
- Les tests Robolectric existants sont substantiels (Room, sanitizer, rate limiter, HCSF, XLSX/CSV, DVF), mais `ExampleUnitTest.kt` reste un test trivial `2 + 2 = 4`.

### 3.4 Règles Firestore (local : non exécuté)

Non exécuté localement : Java absent, l'émulateur Firestore ne peut pas démarrer. Le fichier `firestore.test.js` contient **10 tests réels** contre l'émulateur, dont des scénarios cross-tenant (agences A/B, escalade de rôle, audit logs immuables). Ces tests ne sont **pas lancés par la CI de `main`**. Ils passent dans la CI de PR #40 (job `Firestore Security Rules`, run `46401029965`).

### 3.5 Vérification indépendante de PR #26 (`94ce02c`)

```
cd monty-saas/backend
ENVIRONMENT=development ENABLE_DEV_AUTH=true python -m unittest discover -s tests
```

- 104 tests, **1 erreur**, 1 skip, 1 expected failure — identique au run CI `46253932371`.
- Erreur : `test_firebase_exchange_role_escalation_fail_closed` → `AttributeError: ADMIN_STAFF`.
- Frontend PR #26 : `npm run test` → **38/38 tests vitest passent** (22 calculateurs, 8 client HTTP, 8 i18n).
- Le job backend de PR #26 reste rouge : la branche ne peut pas être fusionnée en l'état.

### 3.6 Vérification indépendante de PR #40 (`166cee3`)

- `tests.test_firebase_exchange_role_escalation` : **22/22 passent**.
- `npm run lint` sur la branche : **exit 0** (avertissements seulement), grâce à `.eslintrc.json` + `eslint`/`eslint-config-next`.
- L'endpoint `POST /api/v1/auth/firebase-exchange` renvoie `503` fail-closed quand `FIREBASE_PROJECT_ID` n'est pas configuré, au lieu du `500` de `main`.

## 4. Défauts reproductibles

### 4.1 P0 — L'échange de session Firebase renvoie 500 pour tous les rôles

`app/api/v1/router.py:512` référence `MontyRole.ADMIN_STAFF`, membre **inexistant** de l'enum (`app/core/rbac.py` définit `SUPER_ADMIN, DIRECTOR, ADMIN, AGENT, ASSISTANT, BUYER, SELLER`). Le tuple est évalué avant le `if`, donc l'endpoint lève `AttributeError` après vérification du jeton.

Reproduction (mock du transport réseau uniquement, justifié pour éviter un appel Google réel) :

```python
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app

claims = {"sub": "fb-uid-1", "email": "advisor@monty.fr", "exp": "9999999999", "advisor": True}
with patch("app.api.v1.router._verify_firebase_token_via_google", return_value=claims):
    client = TestClient(app, raise_server_exceptions=False)
    for role in ("BUYER", "AGENT", "DIRECTOR"):
        r = client.post("/api/v1/auth/firebase-exchange",
                        json={"id_token": "x"*30, "preferred_role": role,
                              "agency_id": "agency-france-reseau"})
        print(role, r.status_code)
```

Résultat observé sur `main` :

```
BUYER -> 500
AGENT -> 500
DIRECTOR -> 500
AttributeError: type object 'MontyRole' has no attribute 'ADMIN_STAFF'
```

Conséquence : la convergence Mobile ↔ SaaS est **défectueuse** sur `main`. Le seul test qui devait la couvrir est celui qui est sauté (§3.1).

Correctif existant : PR #40 et `agent/backend-api-storage` remplacent la logique inline par `_resolve_firebase_role` et suppriment `ADMIN_STAFF`. Vérifié indépendamment : 22/22 tests passent à `166cee3`.

### 4.2 P0/P1 — Contrat d'autorisation contradictoire entre agents

Sur `main`, la logique inline (`router.py:509-517`) accorde le rôle pro demandé dès qu'un claim `staff` **ou** `advisor` est vrai :

```python
if has_staff_claim and body.preferred_role in (MontyRole.AGENT, MontyRole.DIRECTOR, MontyRole.ADMIN_STAFF):
    eff_role = body.preferred_role
```

Un porteur du claim `advisor: True` peut donc demander `DIRECTOR` et l'obtenir.

- Le test historique de `main` (`test_v3_orchestrator…:318`) attend `advisor → AGENT`.
- PR #40 applique `advisor → AGENT` (plafonné) et documente ce contrat.
- **PR #26 fait l'inverse** : `test_firebase_exchange_role_escalation_fail_closed` affirme `advisor → DIRECTOR` et verrouillerait l'escalade une fois `ADMIN_STAFF` corrigé.

C'est le point le plus critique de l'audit : deux agents proposent des contrats de sécurité opposés. Une décision explicite de Manus ou de l'auditeur indépendant est requise avant toute fusion. Recommandation QA : adopter le contrat fail-closed de PR #40 (`advisor` plafonné à `AGENT`, `staff` seul autorisé à demander un rôle pro, jamais `SUPER_ADMIN`) et corriger l'assertion de PR #26.

### 4.3 P1 — La CI de `main` n'a jamais tourné

`main` à `341a481` a **0 run** alors que le workflow y a été ajouté par ce commit. Aucune preuve CI n'existe donc pour l'état de référence. Les échecs observés sur PR #47 sont ceux de `main`, pas ceux de la documentation.

### 4.4 P1 — Deux tests backend non hermétiques bloquent toute CI propre

Voir §3.1. PR #4 les remplace par un APK synthétique, mais **supprime la vérification de l'APK de production signé** (le test devient « aucune release publiée sans artefact »). PR #40 fait mieux : `apksigner` + `openssl` installés, APK synthétique réellement signé, vérification d'empreinte. PR #26 conditionne la vérification à `MONTY_APK_PATH`, variable qu'aucun workflow ne définit → le test est toujours sauté en CI.

### 4.5 P1 — Le job Android est structurellement rouge

Voir §3.3. PR #4 corrige par `getIdentifier("default_web_client_id", …)` (pas de référence `R` compile-time). PR #26 et PR #40 corrigent par un `google-services.json` stub généré en CI. Les deux approches sont valides ; le stub PR #40 est déjà vert en CI.

### 4.6 P1 — Le lint frontend est masqué et non fonctionnel

`main` n'a pas de configuration ESLint, `next lint` attend une saisie interactive, et la CI écrit `npm run lint || true` (`monty-ci.yml:48`). Le lint ne peut donc jamais échouer. PR #40 ajoute `.eslintrc.json` et retire `|| true` ; vérifié localement (`exit 0`). PR #26 conserve `|| true`.

### 4.7 P2 — Les tests de règles Firestore ne protègent pas `main`

10 tests cross-tenant existent mais ne sont exécutés par aucun job de `main`. PR #26 et PR #40 ajoutent le job ; PR #40 le fait passer à `166cee3`.

### 4.8 P2 — PostgreSQL, migrations et RLS ne sont pas réellement testés sur `main`

- Aucun service PostgreSQL dans la CI de `main`.
- `test_postgres_v2_ops_and_geocoding.py::test_full_v2_postgres_persistence_and_rls_isolation` utilise `_FakeSession`/`_FakeSessionFactory` : il teste des branches SQL contre un faux magasin en mémoire, **pas** PostgreSQL ni les politiques RLS.
- `test_phase1_foundation.py` vérifie la présence de chaînes `CREATE POLICY tenant_isolation_` dans le SQL, pas leur exécution.
- La chaîne Alembic est linéaire et cohérente (`0001 → 0012`), et chaque `.py` lit son `.sql` ; mais aucune migration n'est appliquée depuis une base vierge en CI `main`.
- PR #40 ajoute un service `postgres:16` et `test_postgres_migrations_integration.py` (≈2 210 lignes), verts à `166cee3`.

### 4.9 P2 — Les releases uploadées sont perdues au redémarrage (ANOMALIE-QA-01)

`MobileReleasesService._releases` est un `dict` en mémoire (`mobile_releases_service.py:76`). Seul l'APK 1.0 stagé sur disque est réhydraté. PR #26 documente le défaut par un `@unittest.expectedFailure` (`test_uploaded_releases_survive_restart`) : versions publiées, compteurs de téléchargement et version recommandée sont perdus au redémarrage. Correctif attendu côté backend/PostgreSQL.

## 5. Tests non exécutés et raison

| Suite | Statut | Raison |
|---|---|---|
| Gradle / Robolectric local | Non exécuté | `java` absent, pas de SDK Android, `google-services.json` non versionné. Preuve CI utilisée. |
| Émulateur Firestore local | Non exécuté | Java absent. Preuve CI PR #40 utilisée. |
| PostgreSQL / migrations / RLS réels | Non exécuté | Aucun PostgreSQL local ni dans la CI `main`. Preuve CI PR #40 utilisée. |
| Flutter (`flutter test`, analyse) | Non exécuté | Périmètre PR #4/#27 ; preuves CI existantes, non reproduites ici. |
| Suite backend complète de PR #40 | Non exécuté localement | Seuls les 22 tests de sécurité ciblés ont été rejoués ; le reste est couvert par le run `46401029965`. |
| `npm test` racine (règles Firestore) | Non exécuté | Java absent. |

## 6. Mesures de performance reproductibles

Environnement local : Python 3.13.15, Node 24.22.2, conteneur ; la CI utilise Python 3.11 et Node 20. Les chiffres sont donc une **base indicative**, pas une comparaison CI stricte.

| Mesure | Protocole | Résultat |
|---|---|---|
| Démarrage backend | `import app.main`, 3 fois | 1 160 / 1 160 / 1 168 ms |
| `GET /api/v1/health` | `TestClient`, 300 requêtes après 20 warm-up | moyenne 2,263 ms ; p50 1,97 ; p95 2,556 ; p99 3,662 ; max 63,52 ms |
| `MontyPriceEngine.evaluate_property` | 1 000 évaluations, 4 comparables explicites | moyenne 0,045 ms ; p95 0,064 ; p99 0,078 ; ≈ 21 984 op/s |
| Suite backend `main` | 94 tests | 5,36–6,32 s local ; 3,83–7,27 s en CI |
| Build frontend | `NODE_ENV=production npm run build` | 6,9 s de compilation, 13 routes, 103 kB partagés |

Le health check répond `database_reachable: null` / `redis_reachable: null` quand ces services ne sont pas configurés : il ne peut pas prouver la disponibilité en production sans `DATABASE_URL`/`REDIS_URL`. PR #26 ajoute des budgets de temps, de concurrence, de mémoire et de reprise après redémarrage (`test_qa_performance_regressions.py`), tous verts sauf l'expected failure de persistance.

## 7. Observabilité et logs

Points vérifiés statiquement et par exécution :

- `StructuredObservabilityMiddleware` émet du JSON avec `request_id`, `method`, `path`, `status_code`, `duration_ms` (`app/core/observability.py`).
- `path` n'inclut pas la query string : aucun jeton passé en URL n'est journalisé.
- Aucun log applicatif ne journalise `Authorization`, `token`, `password` ou clé API (grep ciblé sur `app/`).
- Sentry : `send_default_pii=False`, `traces_sample_rate=0.1` en production.
- Le traceback d'erreur est journalisé côté serveur ; il ne contient pas de secret dans la reproduction §4.1.

Résultat : pas de fuite de secret observée. Le point perfectible est que le health check ne teste ni PostgreSQL ni Redis quand ils ne sont pas configurés, et que la CI ne vérifie pas la forme des logs.

## 8. Dépendances et chevauchements avec les autres agents

| Branche/PR | Contenu utile pour ce périmètre | Relation |
|---|---|---|
| PR #26 `agent/qa-performance` | 38 tests frontend, tests perf/concurrence/restart, job Firestore, stub Android, rapport QA. Backend rouge (1 erreur, 1 skip, 1 expected failure). | Travail QA antérieur. **Non modifié.** Contrat `advisor → DIRECTOR` à corriger. |
| PR #40 `integration/firebase-rls-2026-11-29` | `_resolve_firebase_role`, correctif `ADMIN_STAFF`, job Firestore, PostgreSQL réel, `apksigner`, lint non masqué, stub Android. CI verte à `166cee3`. | Meilleur candidat pour la CI et la sécurité. **Non modifié.** |
| PR #4 `migration/flutter-multiplatform-2026-11` | `getIdentifier` pour `default_web_client_id`, tests APK synthétiques. | À conserver ouverte, en brouillon, non fusionnée. Sa correction APK est plus faible que celle de PR #40. **Non modifiée.** |
| PR #23 `agent/security-rls-auth` | Durcissement Firestore/RBAC/JWT/SSRF. CI rouge à `258ed95`. | Chevauche le contrat Firebase. Décision de contrat nécessaire. |
| PR #24 `agent/backend-api-storage` | Contient déjà `_resolve_firebase_role` (ligne 565). CI rouge (frontend) à `88f7eb2`. | Même correctif que PR #40 ; éviter un troisième duplicate. |
| Branches `fix/ci-eslint-*` | Retire `npm run lint \|\| true`. | Chevauche PR #40. Pas de PR ouverte détectée. |

Cette branche n'ajoute volontairement aucun code : les correctifs CI/tests sont déjà portés par PR #26 et PR #40. Un correctif supplémentaire créerait un conflit de fusion et un doublon de contrat de sécurité.

## 9. Statut par fonctionnalité

| Fonctionnalité | Statut | Preuve |
|---|---|---|
| CI de `main` | **absente** | 0 run pour `341a481`. |
| Tests backend unitaires/domaine | **partiellement fonctionnelle** | 94 tests, 2 échecs, 1 skip trompeur. |
| Échange de session Firebase ↔ SaaS | **défectueuse** | `500` sur BUYER/AGENT/DIRECTOR (`ADMIN_STAFF`). |
| Résolution de rôle fail-closed | **défectueuse / non vérifiée** | `advisor → DIRECTOR` possible ; test sauté. Contrat contradictoire PR #26/PR #40. |
| Règles Firestore et cross-tenant | **partiellement fonctionnelle** | 10 tests réels, non exécutés par la CI `main` ; verts dans PR #40. |
| Frontend typecheck + build | **fonctionnelle et vérifiée** | `tsc` OK, build 13 routes OK. |
| Lint frontend | **défectueuse** | `next lint` bloque ; `\|\| true` masque. |
| Tests unitaires frontend | **absente sur `main`** | PR #26 en ajoute 38 (vérifiés). |
| Android compile + tests | **défectueuse sur clone propre** | `Unresolved reference 'default_web_client_id'`. |
| Vérification APK de production | **partiellement fonctionnelle** | Test `main` échoue ; PR #26 le saute ; PR #40 vérifie une vraie signature synthétique. |
| Persistance des releases au redémarrage | **défectueuse** | `_releases` en mémoire (ANOMALIE-QA-01). |
| PostgreSQL / migrations / RLS | **non vérifiée sur `main`** | Faux `_FakeSession` ; PR #40 apporte le test réel. |
| Logs / observabilité | **fonctionnelle et vérifiée** | JSON, `request_id`, pas de secret observé. |
| Sauvegarde / restauration | **partiellement fonctionnelle** | Script + procédure présents, non exercés par la CI. |
| Performance | **mesurée, sans seuil de non-régression sur `main`** | Mesures §6 ; budgets ajoutés par PR #26. |

## 10. Décisions demandées à Manus / à l'auditeur indépendant

1. **Contrat d'autorisation Firebase** : valider `advisor → AGENT` (PR #40) et faire corriger l'assertion inverse de PR #26, ou assumer explicitement `advisor → DIRECTOR`. Sans décision, deux branches fusionnables se contrediraient.
2. **Stratégie CI** : adopter PR #40 comme base (PostgreSQL réel, Firestore, lint non masqué, stub Android, `apksigner`), ou consolider PR #26 + PR #40. Éviter un troisième correctif concurrent.
3. **PR #26** : conserver le backend rouge (documenté) ou scinder les tests en attente du correctif de sécurité, afin de rendre la CI de la branche exploitable.
4. **`main` non vérifiée** : décider comment garantir qu'un push sur `main` déclenche la CI (le commit `341a481` n'a produit aucun run). Vérifier les permissions Actions et le mode de push.
5. **Vérification APK de production** : choisir entre la vérification réelle `apksigner` (PR #40) et le skip conditionnel (PR #26). Ne pas conserver la version PR #4 qui supprime la vérification de signature.
6. **Persistance des releases** : confirmer que la correction PostgreSQL est attendue avant toute mise en production du téléchargement APK.

## 11. Commandes exactes exécutées

```bash
# État et SHAs
git rev-parse --is-shallow-repository
git fetch origin refs/heads/<branche>:refs/remotes/origin/<branche>
git ls-remote --heads origin
gh api "repos/alexandredmingues-cloud/Apps-MAI/actions/runs?head_sha=341a4816e8fde1bc9e481758b6adf59f0b288ddd&per_page=20"
gh run list --repo alexandredmingues-cloud/Apps-MAI --limit 40 --json databaseId,name,headBranch,headSha,status,conclusion,createdAt,event
gh run view <run_id> --repo alexandredmingues-cloud/Apps-MAI --log-failed

# Backend (main, 3 passes)
cd monty-saas/backend
ENVIRONMENT=development ENABLE_DEV_AUTH=true python -m unittest discover -s tests -v

# Frontend (main)
cd monty-saas/frontend
npm ci --no-audit --no-fund
npm run typecheck
npm run lint            # bloque sur le prompt ESLint
NODE_ENV=production npm run build

# Reproduction P0
PYTHONPATH=. python /tmp/qa_repro.py

# Vérification PR #26
git worktree add --detach /tmp/pr26 origin/agent/qa-performance
cd /tmp/pr26/monty-saas/backend
ENVIRONMENT=development ENABLE_DEV_AUTH=true python -m unittest discover -s tests
cd /tmp/pr26/monty-saas/frontend && npm ci && npm run test

# Vérification PR #40
git worktree add --detach /tmp/pr40 origin/integration/firebase-rls-2026-11-29
cd /tmp/pr40/monty-saas/backend
ENVIRONMENT=test python -m unittest tests.test_firebase_exchange_role_escalation -v
cd /tmp/pr40/monty-saas/frontend && npm ci && npm run lint
```

Les seuls mocks utilisés sont ceux nécessaires à éviter un appel réseau réel vers Google dans la reproduction §4.1 ; tous les autres tests ont été exécutés sur le code réel.
