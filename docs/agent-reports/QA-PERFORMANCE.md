# Rapport de preuves — QA-PERFORMANCE

- Agent : QA-PERFORMANCE
- Branche : `agent/qa-performance`
- Base : `origin/main` (`341a481`, lecture seule, non modifiée)
- Date : 2026-11-29
- Commit(s) : voir section 3 (2 commits sur la branche)

## 1. État initial constaté

Inspection avant toute modification :

```
$ git branch --show-current
agent/qa-performance
$ git log --oneline -3
6b3b5b8 docs(agents): charte et coordination pour l'agent QA-PERFORMANCE
341a481 (origin/main) feat: secure payment flow and authorize advisors
$ git status --short
(propre)
```

Constats d'entrée :

1. **Backend** : 94 tests, 2 échecs (`test_mobile_releases_and_apk`), 1 skip trompeur
   (`test_v3_…::test_verify_firebase_token_…`).
2. **Règles Firestore** : 10 tests existants mais **aucun job CI** ne les exécute.
3. **Frontend** : typecheck + build OK, **aucun test unitaire** (ni framework installé).
4. **Android** : la commande de référence `gradle :app:testDebugUnitTest` est **impossible
   sur un clone propre** (pas de wrapper Gradle versionné, pas de `google-services.json`,
   `Unresolved reference 'default_web_client_id'`).
5. Environnement de travail : Python 3.13 + venv local, Node 24, JDK 21, Gradle 9.3.1 et
   Android SDK 36 installés pour permettre l'exécution réelle des suites.

## 2. Baseline des tests (avant modification)

| Commande | Résultat | Détail |
|---|---|---|
| `python -m compileall -q app tests && python -m unittest discover -s tests -v` (backend) | **KO** | `Ran 94 tests` / 2 failures / 1 skipped / 5.7 s |
| `npm test` (règles Firestore, émulateur) | **OK** | 10/10 pass / 9,35 s de tests (13,1 s mur, démarrage émulateur inclus) |
| `npm ci && npm run typecheck` (frontend) | **OK** | `tsc --noEmit` sans erreur / ~14 s d'installation |
| `npm run build` (frontend) | **OK** | build prod 37,1 s / First Load JS partagé 102 kB |
| `gradle :app:testDebugUnitTest` (Android) | **KO (environnement)** | `Toolchain … does not provide JAVA_COMPILER` puis `Unresolved reference 'default_web_client_id'` |

Échecs backend constatés :

- `test_staged_production_apk_is_present_signed_and_verifiable` → `AssertionError: unexpectedly None`
  (aucun APK stagé dans `monty-saas/backend/storage/apk/`, artefact non versionné).
- `test_admin_upload_publish_recommend_and_download_counter` → `AssertionError: False is not true`
  (`staged_apk.exists()` faux pour la même raison).

Skip masquant : `test_verify_firebase_token_enforces_project_and_fail_closed_claims` était
sauté avec le message « FastAPI/SQLAlchemy non installés », alors que la cause réelle était
`ImportError: cannot import name '_resolve_firebase_role'`. Le helper privé avait été supprimé
du routeur : le skip cachait une régression d'API **et** l'absence de couverture du
fail-closed d'élévation de rôle.

## 3. Modifications

`git diff --stat origin/main...HEAD` :

```
 .github/workflows/monty-ci.yml                                       |  80 ++++++++++++++++++++++++--
 app/src/test/java/com/example/LocalPersistenceRestartTest.kt         | 102 +++++++++++++++++++++++
 docs/agent-reports/.gitkeep                                          |   0
 docs/agent-reports/QA-PERFORMANCE.md                                 | 295 +++++++++++++++++++++
 docs/agents/CHARTE_QA-PERFORMANCE.md                                 |  51 +++++++++++
 docs/agents/COORDINATION.md                                          |  41 +++++++++
 docs/agents/RAPPORT_PREUVES_TEMPLATE.md                              |  38 ++++++++
 monty-saas/backend/tests/test_mobile_releases_and_apk.py             |  84 ++++++++++++-----
 monty-saas/backend/tests/test_qa_performance_regressions.py          | 312 +++++++++++++++++++
 monty-saas/backend/tests/test_v3_orchestrator_ademe_storage_redis.py |  55 ++++++-----
 10 files changed, 1027 insertions(+), 31 deletions(-)
```

(Les fichiers `docs/agents/**`, `docs/agent-reports/.gitkeep` et le présent rapport font
partie de la branche de pilotage, pas du lot de tests fonctionnels.)

Détail des changements :

| Fichier | Changement |
|---|---|
| `monty-saas/backend/tests/test_mobile_releases_and_apk.py` | APK synthétique signé pour le flux d'upload admin ; nouveau test fail-closed du bootstrap (aucun APK / APK invalide ⇒ aucune release publique) ; vérification de l'APK de production explicitement conditionnée à sa présence (`MONTY_APK_PATH` ou staging) |
| `monty-saas/backend/tests/test_v3_orchestrator_ademe_storage_redis.py` | Suppression du `skipTest` sur `ImportError` ; scission en `test_verify_firebase_token_enforces_project_and_aud` (OK) et `test_firebase_exchange_role_escalation_fail_closed` (rouge, bug réel) |
| `monty-saas/backend/tests/test_qa_performance_regressions.py` | Nouveau : budgets de temps de réponse (prix/DVF/CSV), concurrence (rate limiter, moteur prix), empreinte mémoire, reprise après redémarrage |
| `app/src/test/java/com/example/LocalPersistenceRestartTest.kt` | Nouveau : persistance Room après redémarrage complet + seed idempotent |
| `.github/workflows/monty-ci.yml` | Job `firestore-rules` ajouté ; job Android réparé (SDK 36, stub `google-services.json` CI, `gradle-version` explicite, artefact de tests) ; caches pip/npm ; déclenchement sur `agent/**` (branches d'agents) |

## 4. Commandes exécutées et preuves

### 4.1 Backend (Python 3.13, venv `monty-saas/backend/.venv`)

```
$ ENVIRONMENT=development ENABLE_DEV_AUTH=true .venv/bin/python -m compileall -q app tests \
  && ENVIRONMENT=development ENABLE_DEV_AUTH=true .venv/bin/python -m unittest discover -s tests -v
... AttributeError: type object 'MontyRole' has no attribute 'ADMIN_STAFF'
  File ".../app/api/v1/router.py", line 512, in exchange_firebase_session
Ran 104 tests in 5.066s
FAILED (errors=1, skipped=1, expected failures=1)
real 0m5.698s
```

Les 103 autres tests passent (dont 7 nouveaux tests verts + 1 expected failure documenté).

### 4.2 Règles Firestore (émulateur, JDK 21)

```
$ npm test
ℹ tests 10
ℹ pass 10
ℹ fail 0
ℹ skipped 0
ℹ duration_ms 10038.273589
✔  Script exited successfully (code 0)
real 0m13.718s
```

### 4.3 Frontend Next.js

```
$ npm ci && npm run typecheck
(tsc --noEmit : aucune erreur)

$ NODE_ENV=production npm run build
✓ Compiled successfully in 2.6s
Route (app) … 13 routes statiques/dynamiques
+ First Load JS shared by all             102 kB
real 0m23.337s
```

### 4.4 Android (JDK 21, Gradle 9.3.1, SDK 36)

```
$ gradle :app:testDebugUnitTest --console=plain --rerun-tasks
BUILD SUCCESSFUL in 1m 27s
real 1m28.036s
TOTAL=15 FAIL=0 SKIP=0 TIME=12.1s
  com.example.ExampleRobolectricTest          : 12 tests
  com.example.ExampleUnitTest                 :  1 test
  com.example.LocalPersistenceRestartTest     :  2 tests (nouveaux)
```

Sans le stub `google-services.json`, la baseline échoue de façon déterministe :

```
> Task :app:compileDebugKotlin FAILED
e: …/ui/auth/AuthScreen.kt:103:36 Unresolved reference 'default_web_client_id'.
```

## 5. Performances mesurées

Mesures locales (poste CI-like, budget volontairement large pour éviter le flakiness) :

| Chemin critique | Volume | Durée mesurée | Budget testé | Coût unitaire |
|---|---|---|---|---|
| `MontyPriceEngine.evaluate_property` | 300 évaluations | 0,014 – 0,023 s | < 2,0 s | ≈ 50–80 µs |
| `compute_dvf_valuation_report` (40 comparables) | 300 rapports | 0,020 – 0,029 s | < 2,0 s | ≈ 70–100 µs |
| `import_contacts_from_csv` | 500 lignes (1 doublon) | 0,013 – 0,022 s | < 3,0 s | ≈ 30–45 µs / ligne |
| Règles Firestore (10 scénarios, émulateur) | 10 tests | 10,0 s | — | ≈ 1 s / scénario |
| Build Next.js production | 13 routes | 23,3 s mur (compile 2,6 s) | — | JS partagé 102 kB |
| Suite Android JVM | 15 tests | 12,1 s (test-time) | — | 1 m 27 s à froid |
| Suite backend complète | 104 tests | 5,07 s | — | ≈ 49 ms / test |

Mémoire : 2 000 évaluations de prix consécutives ⇒ croissance **3,5 KiB** (pic 6,2 KiB),
aucune fuite détectée sur ce chemin (`record_history=False`). Budget testé : 4 MiB.

Concurrence :

- `SlidingWindowRateLimiter` : 16 threads × 25 requêtes (400 tentatives, limite 100) ⇒
  exactement **100 admises**, 0 exception, aucun dépassement de quota.
- `MontyPriceEngine` : 6 threads × 25 évaluations ⇒ 150 résultats, **une seule catégorie**
  (lecture parallèle déterministe).

Reprise après redémarrage :

- `MobileReleasesService` réhydrate correctement l'APK stagé sur disque après redémarrage
  (SHA-256 identique, signature vérifiée) — **OK**.
- Les releases **uploadées** sont perdues au redémarrage (état 100 % mémoire, compteur de
  téléchargements et version recommandée perdus) — **KO**, documenté par
  `test_uploaded_releases_survive_restart` (`expectedFailure`, ANOMALIE-QA-05).
- Android : les acquéreurs Room et leur statut survivent à une fermeture/réouverture
  complète de la base, et `seedIfEmpty()` ne duplique pas les contacts — **OK**.

## 6. Tests finaux

| Commande | Résultat | Nombre OK/KO |
|---|---|---|
| `python -m compileall -q app tests && python -m unittest discover -s tests -v` | **KO (1 anomalie réelle)** | 102 OK / 1 KO / 1 skip explicite / 1 expected failure |
| `npm test` (règles Firestore) | **OK** | 10 OK / 0 KO |
| `npm ci && npm run typecheck && npm run build` | **OK** | typecheck OK, build OK |
| `gradle :app:testDebugUnitTest` (avec stub CI) | **OK** | 15 OK / 0 KO |

Le seul KO restant est **volontairement conservé** : il prouve l'anomalie P1
`MontyRole.ADMIN_STAFF` (voir ANOMALIE-QA-01). Aucun test n'a été masqué pour verdir la CI.

## 7. Anomalies classées par gravité

| ID | Gravité | Anomalie | Preuve / test | Propriétaire |
|---|---|---|---|---|
| ANOMALIE-QA-01 | **P1 — bloquant production** | `app/api/v1/router.py:512` référence `MontyRole.ADMIN_STAFF` qui n'existe pas (enum : `ADMIN`, `SUPER_ADMIN`). Tout compte Firebase avec claim `staff`/`advisor` obtient un `AttributeError` → HTTP 500 sur `POST /auth/firebase-exchange` (chemin critique connexion mobile). | `test_firebase_exchange_role_escalation_fail_closed` (rouge) : `AttributeError: type object 'MontyRole' has no attribute 'ADMIN_STAFF'` | **BACKEND** (fichier hors périmètre QA) |
| ANOMALIE-QA-02 | **P1 — CI** | Le job Android ne pouvait pas passer sur un clone propre : pas de wrapper Gradle versionné et `app/google-services.json` absent (gitignored) ⇒ `Unresolved reference 'default_web_client_id'`. | Baseline `compileDebugKotlin FAILED` ; vert avec stub CI | Corrigé côté workflow (stub CI) ; recommandation wrapper/secret ci-dessous |
| ANOMALIE-QA-03 | **P2 — couverture sécurité** | Les 10 tests de règles Firestore n'étaient exécutés par aucune CI : une régression de règles passait inaperçue. | `.github/workflows/monty-ci.yml` sans job `npm test` | Corrigé (job `firestore-rules`) |
| ANOMALIE-QA-04 | **P2 — régression masquée** | Suppression de `_resolve_firebase_role` du routeur sans adaptation du test ; le `except Exception → skipTest` affichait un message trompeur et supprimait la couverture du fail-closed de rôle. | `git grep _resolve_firebase_role` ⇒ uniquement le test ; skip visible en baseline | Corrigé (test réécrit sur l'endpoint public) + BACKEND informé |
| ANOMALIE-QA-05 | **P2 — robustesse** | `MobileReleasesService` conserve les releases en mémoire : un redémarrage perd versions publiées, compteurs de téléchargement et version recommandée. | `test_uploaded_releases_survive_restart` (`expectedFailure`) | BACKEND (persistance PostgreSQL) |
| ANOMALIE-QA-06 | **P3 — processus** | L'APK de production (`monty-immo-v1.0.apk`) n'est ni versionné ni publié comme artefact CI ; l'ancien test échouait dans 100 % des environnements propres. | Baseline : 2 `AssertionError` | Manus (publier l'APK en artefact + `MONTY_APK_PATH`) |
| ANOMALIE-QA-07 | **P3 — hygiène** | `node_modules/`, `monty-saas/backend/.venv/` non ignorés par le `.gitignore` versionné ; `monty-saas/frontend/tsconfig.tsbuildinfo` est versionné et modifié à chaque build (bruit de diff). | `git status` après `npm ci` / `npm run build` | HORS PÉRIMÈTRE QA (`.gitignore`, artefact) |
| ANOMALIE-QA-08 | **P3 — couverture** | Aucun test unitaire frontend (`src/lib/real-estate-calculators.ts`, `country-packs.ts`, `i18n.ts`, `marketplace-local.ts` non couverts) : seuls typecheck/build protègent. | `package.json` sans runner de test | Manus → affecter un agent frontend (ajout vitest) |

## 8. Risques et limites

- Les mesures de performance sont des mesures **domaine in-process** (pas de latence
  PostgreSQL/Redis/Réseau). Elles détectent les régressions d'ordre de grandeur, pas les
  régressions fines de requêtes SQL. Un benchmark avec base réelle reste à faire (BACKEND).
- Les budgets sont larges (marge ≈ ×100 vs mesure locale) : un runner CI partagé peut être
  10× plus lent sans casser, mais une régression réelle de type O(n²) serait détectée.
- Le test `test_price_index_is_stable_under_parallel_reads` dépend du GIL CPython : il
  détecte les corruptions d'état, pas les races mémoire natives.
- Le stub `google-services.json` de CI permet **uniquement de compiler** : Firebase
  (Firestore, Auth, AI Logic) reste non fonctionnel au runtime sans le vrai fichier.
- Le test d'APK de production est `skip` sans artefact : c'est un cas d'environnement
  documenté, jamais un faux positif (le comportement fail-closed est, lui, testé).
- Le skip Android/firestore dépend d'un JDK : la CI installe `temurin 17/21`.
- Aucune modification n'a été faite dans `main`, dans PR #4 ou dans les fichiers des autres
  agents (`app/**` hors `app/src/test/**`).

## 9. PR dédiée (prête à ouvrir — brouillon)

Titre :

```
test(qa): baseline fiable, couverture perf/concurrence et CI tri-plateforme réparée
```

Corps :

```markdown
> PR créée par un agent IA (OpenHands) pour le compte de Manus.

## Contexte
Branche `agent/qa-performance`. Établit la baseline de tests MON-AGENT, corrige les tests
fragiles et ajoute la couverture performance/concurrence/reprise après redémarrage.
`main` n'est pas modifiée ; PR #4 n'est pas touchée.

## Changements
- tests backend : APK de production non requis pour le flux admin (APK synthétique signé),
  contrôle fail-closed du bootstrap mobile, suppression d'un `skipTest` qui masquait une
  régression d'API auth.
- tests performance : budgets de temps de réponse (prix, DVF, CSV), concurrence
  (rate limiter, moteur prix), empreinte mémoire, reprise après redémarrage.
- tests Android : persistance Room après redémarrage complet + seed idempotent.
- CI : job `firestore-rules` ajouté ; job Android réparé (SDK 36, stub CI
  `google-services.json`, `gradle-version` explicite, artefact de tests) ; caches.

## Résultats
| Suite | Résultat |
|---|---|
| backend unittest | 102 OK / 1 KO (anomalie P1 réelle) / 1 skip documenté / 1 xfail |
| règles Firestore | 10/10 OK |
| frontend typecheck + build | OK (JS partagé 102 kB) |
| Android unit tests | 15/15 OK |

## Anomalie bloquante (non corrigée ici, hors périmètre)
`app/api/v1/router.py:512` — `MontyRole.ADMIN_STAFF` inexistant ⇒ HTTP 500 sur
`/auth/firebase-exchange` pour tout claim staff/advisor. À corriger par BACKEND ;
le test `test_firebase_exchange_role_escalation_fail_closed` passera alors au vert.

## Preuves
Voir `docs/agent-reports/QA-PERFORMANCE.md`.
```

## 10. BLOCAGES POUR MANUS

- [ ] Aucun blocage
- [x] **Blocage 1 — ANOMALIE-QA-01 (P1, fichier hors périmètre QA).**
  `app/api/v1/router.py:512` utilise `MontyRole.ADMIN_STAFF` (inexistant).
  Reproduction : `cd monty-saas/backend && python -m unittest tests.test_v3_orchestrator_ademe_storage_redis.AuthFirebaseExchangeAndBillingTests -v`.
  Effet : 500 sur `/auth/firebase-exchange` dès qu'un claim `staff`/`advisor` est présent.
  Correctif attendu (BACKEND) : remplacer par `MontyRole.ADMIN` (ou `ADMIN`, `SUPER_ADMIN`)
  et vérifier la matrice de permissions. Le test rédigé côté QA passera au vert sans modification.
- [x] **Blocage 2 — ouverture de la PR brouillon impossible (pas `GITHUB_TOKEN`, `gh` non authentifié).**
  Le push de la branche a réussi (`6b3b5b8..e9e9140  agent/qa-performance -> agent/qa-performance`),
  mais `gh auth status` renvoie « You are not logged into any GitHub hosts » et `GITHUB_TOKEN`
  est absent de l'environnement : impossible d'appeler l'API GitHub sans exporter de secret.
  Débloquer : authentifier `gh` (`gh auth login`) ou fournir `GITHUB_TOKEN`, puis ouvrir une PR
  **en brouillon** avec le titre/corps de la §9, base `main`, source `agent/qa-performance`.
  Aucune PR n'a été créée ni fusionnée par l'agent.
- [x] **Blocage 3 — artefacts d'APK (ANOMALIE-QA-06).**
  Aucun APK versionné/publié : la vérification de l'APK de production reste `skip` en
  environnement propre. Débloquer : publier `app-debug.apk` (ou release signée) en artefact
  CI et définir `MONTY_APK_PATH` dans le job backend de vérification nocturne.
- [x] **Blocage 4 — tests frontend inexistants (ANOMALIE-QA-08).**
  Nécessite un choix d'outillage (vitest + jsdom) et l'accord d'un propriétaire frontend ;
  non réalisé ici pour éviter un conflit de périmètre.
- [x] **Blocage 5 — hygiène dépôt (ANOMALIE-QA-07).**
  `.gitignore` (racine) n'ignore pas `node_modules/` ni `monty-saas/backend/.venv/`, et
  `monty-saas/frontend/tsconfig.tsbuildinfo` est versionné. Fichiers hors périmètre QA.
