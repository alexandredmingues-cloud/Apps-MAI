# Journal de travail All Hands — MON-AGENT

## 2026-12-13 — Configuration initiale
- Dossier de configuration All Hands préparé.
- Directeur technique et 12 spécialistes définis.
- Responsabilités, outils, limites, livrables et critères de validation documentés.
- Protocole de travail autonome continu ajouté, sous réserve du runtime/scheduler réel d'All Hands.
- Tableau de bord, registre de décisions et de blocages initialisés.

## 2026-12-12T23:48–23:56Z — Cycle 00-1 : audit initial en lecture seule

Agent : MON-AGENT 00. Branche : `docs/all-hands-mon-agent-team-2026-12-13` (PR #86, brouillon). Aucune fusion, aucune fermeture.

### Actions réalisées
- Lecture de `docs/all-hands/README.md`, `AGENTS.md`, `24-7-autonomous-operations.md`, `STATUS.md`, `DECISIONS.md`, `BLOCKERS.md`, `WORK_LOG.md`.
- `gh` non authentifié → audit via API REST GitHub avec `$GITHUB_TOKEN` (GET uniquement).
- Audit de `main` : HEAD `09770f588a` (2026-12-12T23:47:56Z), 8 fusions le 2026-12-12 entre 23:25Z et 23:48Z. En fin de cycle, `main` a avancé à `f623fbc492` (2026-12-12T23:55:37Z, commit documentaire d'un agent), sans nouveau déploiement observé.
- Audit CI : run `49042122113` — Frontend, Firestore, Release guard et Backend verts ; job « Android Kotlin Unit Tests & Firebase Config Check » en échec.
- Audit déploiements : `monty-site` et `monty-saas-web` verts ; `monty-saas-api` en échec sur 9 déploiements consécutifs depuis 2026-11-30, dernier succès `341a4816e8` (2026-11-27).
- Audit PR : 38 ouvertes (36 brouillons), 24 vers `main`, 34 inactives depuis plus de 2 jours. PR #4 conforme (open, draft, non fusionnée, tête inchangée).
- Audit branches : 257 branches, 155 `docs/master-progress-*`.
- Audit protection : `GET /branches/main/protection` → HTTP 403 ; `/rulesets` → liste vide.
- Rédaction de `AUDIT_INITIAL_2026-12-12.md`, mise à jour de `STATUS.md`, `DECISIONS.md`, `BLOCKERS.md`.

### Preuves
- Run CI : https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/49042122113
- Job Android en échec : https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/49041554059/job/150848920744
- Déploiement API en échec : https://dashboard.render.com/web/srv-dc2rbo6k1f9s738stfj0/deploys/dep-dcetqbnlk1mc73a3d3j0
- Commits `main` : `09770f588a`, `73faa406e6`, `653cebca84`, `1ac6f52b9c`, `2b982ecc70`.

### Tests exécutés
- Aucun test de code exécuté : le cycle est un audit d'état distant, sans changement de code produit.
- Vérification documentaire : cohérence des SHA, runs, statuts de déploiement et comptages via API.

### Délégation
- Agent 08 (cybersécurité) : revue indépendante en lecture seule de la PR #89 (montée de version FastAPI/Starlette/python-multipart). Aucun code modifié, aucune fusion autorisée.
- Résultat rendu le 2026-12-12T23:57:41Z (conversation `356228613f9442c4ad8be9d81605cf4f`) : verdict **RÉSERVES**. Le correctif de vulnérabilités est réel (`pip-audit` : 0 vulnérabilité connue, 533 tests OK), mais la PR casse le démarrage quand `SENTRY_DSN` est défini (`ImportError: jinja2 must be installed`, Starlette 1.10.0 + sentry-sdk 2.19.2). Décision D-2026-12-12-06 : ne pas fusionner en l'état.
- Preuve : https://github.com/alexandredmingues-cloud/Apps-MAI/pull/89#issuecomment-7662395357 (commentaire de revue de l'agent 08).

### Statuts
- Réalisé : audit, registres, rapport d'issue.
- Testé : non applicable (aucun changement de code).
- Fusionné : non.
- Déployé : non.
- Non vérifié : logs Render, existence réelle d'une protection de branche, qualité des PR #89/#90/#91.

## 2026-12-13T00:00–00:10Z — Installation effective (options 2+3)

Agent : OpenHands, sur autorisation explicite de l'utilisateur (issue #87, 2026-12-12T23:43:53Z). Aucune fusion, aucun déploiement, aucune production.

### Réalisé
- 13 profils d'agents OpenHands créés (`mon-agent-00-cto` à `mon-agent-12-product-owner`), avec instructions de rôle issues de `AGENTS.md` et règles communes. Tous valident via `materialize` (`valid=true`).
- 4 nouvelles automatisations : CTO horaire (`08ea8c31…`), CTO sur push (`ffa98ff6…`), CTO sur pull request (`a430fbef…`), CTO sur échec CI (`e3a840a5…`).
- Ancienne surveillance quotidienne conservée et mise à jour : `d17d1faf-e968-43d0-8c6c-6814af6b4933`, prompt 13 rôles, profil CTO, `0 8 * * *` Europe/Paris.
- 3 sources webhook personnalisées et 3 hooks GitHub signés HMAC SHA-256, après constat que la source GitHub intégrée ne livrait pas les événements.

### Testé
- Cron CTO : run `c64fb5a5-aeba-4b06-9ec6-5cb422ba8bd8` — `COMPLETED` le 2026-12-13T23:58:32Z, conversation `b32ef97c-4ee9-4446-8442-c1b18d683f93`.
- Push : run `7e3c1f67-ea69-42c4-9053-2b479f102e91` — `CANCELLED` après preuve de déclenchement (`trigger_source=event`).
- PR : run `54511fbd-a11c-49c8-b87b-58474b0ee257` — `CANCELLED` après preuve, PR smoke #95 fermée.
- CI : run `7355a562-675c-49fe-822d-8c32edd3ac81` — `CANCELLED` après preuve, statut `failure` remis en `success`.
- Délégation réelle : agent 08 (cybersécurité) sur la PR #89, conversation `a15aa5ba4b5f44bb9553d34b89483960`, profil `71b1d3e2-35f9-49a1-940d-45cac9868cc4`, revue rendue.

### Non vérifié
- Cause racine de la non-livraison du connecteur GitHub intégré (B-005).
- Qualité des PR #89–#92 : revue indépendante partielle, aucune fusion.
- Comportement en production : aucun appel de production effectué.

### Artefacts de test
- Branche `smoke/mon-agent-trigger-2026-12-12` supprimée.
- PR #95 fermée.
- Statut `mon-agent-smoke-test` remis en `success`.

## 2026-12-13T00:09–00:20Z — Cycle 00-2 : diagnostic de l'échec CI Android (B-003)

Agent : MON-AGENT 00. Branche : `docs/all-hands-mon-agent-team-2026-12-13` (PR #86, brouillon). Aucune fusion, aucun déploiement, aucun changement de code, aucun test désactivé.

### Déclencheur
- Événement `mon-agent-ci` : run `49044006218` (« Android Instrumented Tests — Emulator », `failure`), PR #96, branche `fix/sentry-sdk-starlette-compat-2026-12-13`, commit `c0aa955990`.

### Diagnostic
- Le `base64 -d` de l'étape « Inject google-services.json from secret » **réussit**. L'échec vient de `python3 scripts/verify_firebase_config.py` : `[FAIL] project_id='gen-lang-client-0330245181' != attendu '***'`, puis exit 4.
- Même message sur le job `150856873437` (Monty CI, « Inject real google-services.json when available ») et sur le run `49042818764` (push sur `main`, `f623fbc492`) → échec **préexistant sur `main`**, sans lien avec la PR #96.
- Reproduction locale avec un `google-services.json` synthétique : exit 0 si `project_id` == valeur attendue, exit 4 sinon. Script et workflow corrects ; l'ancien diagnostic « `base64 -d` exit 4 » de l'audit du 2026-12-12 était erroné.
- `GET /actions/secrets` et `/actions/variables` → HTTP 403 : la valeur configurée n'est pas lisible par l'agent.

### Conclusion
- Cause racine : incohérence entre `GOOGLE_SERVICES_JSON_BASE64` (projet `gen-lang-client-0330245181`) et `FIREBASE_EXPECTED_PROJECT_ID`. Correction = modification de secret, hors autonomie agent. Aucun correctif de code inventé.
- Effet secondaire : l'étape « Build, install, launch and run instrumented tests » est sautée, donc les tests instrumentés ne s'exécutent jamais.

### Statuts
- Réalisé : diagnostic, reproduction locale, mise à jour de `BLOCKERS.md` (B-003) et `STATUS.md`, rapport d'issue #87.
- Testé : reproduction locale du code de sortie 4 (fichier synthétique, hors dépôt).
- Fusionné : non. Déployé : non.
- Non vérifié : valeur réelle des secrets, accès en lecture aux secrets/variables (403), comportement des tests instrumentés (jamais exécutés).

## 2026-12-13T00:09–00:14Z — Cycle 00-3 : vérification du push `6276006`

Agent : MON-AGENT 00. Branche : `docs/all-hands-mon-agent-team-2026-12-13` (PR #86, brouillon). Aucune fusion, aucun déploiement, aucun changement de code produit.

### Déclencheur
- Événement `mon-agent-push` : push de `627600644dab` sur `refs/heads/docs/all-hands-mon-agent-team-2026-12-13` (auteur `openhands`, 2026-12-13T00:08:15Z). Branche dédiée, pas `main`.

### Contenu du commit
- 4 fichiers, documentation seule : `docs/all-hands/BLOCKERS.md` (+22), `DECISIONS.md` (+17), `STATUS.md` (+59/−14), `WORK_LOG.md` (+27). Aucun fichier applicatif, aucune migration, aucun workflow.

### CI du commit
- Run `49043979673` (Monty CI — Tri-Platform) : Backend FastAPI/PostgreSQL vert, Frontend vert, Firestore vert, Android Release vert, Android Kotlin **rouge**.
- Run `49043979693` (Android Instrumented Tests) : **rouge** à l'étape « Inject google-services.json from secret ».
- Cause unique des deux échecs : `verify_firebase_config.py` exit 4, incohérence de secrets Firebase — **préexistant sur `main`** (run `49042818764`, `f623fbc492`) et décrit en B-003. Aucun lien avec le contenu du push.
- Aucun correctif de code justifié : la correction exige la modification d'un secret, hors autonomie agent (B-003).

### Statuts
- Réalisé : identification commit/auteur/branche/fichiers, vérification CI, mise à jour de `STATUS.md` et `WORK_LOG.md`, rapport d'issue #87.
- Testé : CI du commit consultée ; aucun test local exécuté (commit documentaire).
- Fusionné : non. Déployé : non.
- Non vérifié : valeur réelle des secrets Firebase (HTTP 403).

## 2026-12-13T00:09–00:35Z — Cycle 00-4 : revue indépendante de la PR #96 (Sentry / Starlette)

Agent : MON-AGENT 00. Branche de travail : `docs/all-hands-mon-agent-team-2026-12-13` (PR #86, brouillon). Aucune fusion, aucun déploiement, aucun changement de code produit, aucun secret touché. La branche de la PR #96 n'a pas été modifiée.

### Déclencheur
- Événement `pull_request.opened` (source `mon-agent-pr`) : PR #96, branche `fix/sentry-sdk-starlette-compat-2026-12-13`, commit `c0aa955990`, **brouillon**, 2 fichiers (+52/−1).

### Ce que la PR propose
- `monty-saas/backend/requirements.txt` : `sentry-sdk[fastapi]` 2.19.2 → 2.78.0.
- `monty-saas/backend/tests/test_sentry_startup.py` : 2 tests `unittest` (démarrage de `create_app()` en sous-processus avec `SENTRY_DSN`, et non-initialisation sans DSN).

### Vérifications refaites par le CTO (environnement reconstruit, indépendant de l'auteur)
| Vérification | Résultat |
|---|---|
| Reproduction sur la pile de #89 (`fastapi 0.168.0`, `starlette 1.10.0`, `sentry-sdk 2.19.2`) | **Échec confirmé** : `ImportError: jinja2 must be installed to use Jinja2Templates` |
| Nouveau test sur cette pile cassée | **FAIL** (1 échec) — le test attrape bien la régression |
| Même pile avec `sentry-sdk 2.78.0` | **OK** (2 tests) |
| Pile de `main` + `sentry-sdk 2.78.0` (`/tmp/venv96`) | **535 tests OK** (162 ignorés) |
| Pile #89 + #96 combinée (arborescence complète) | **535 tests OK** (162 ignorés) |
| `pip check` (pile #96) | `No broken requirements found.` |
| `pip-audit -r requirements.txt --no-deps` (pile #96) | 28 vulnérabilités, toutes hors Sentry : `starlette` 14, `python-multipart` 12, `pytest` 2 ; `sentry-sdk 2.78.0` = 0 |
| `pip-audit` pile #89 + #96 | **0 vulnérabilité** |
| Activation réelle de Sentry dans le sous-processus de test | `sentry_sdk.get_client().is_active() == True` |
| DSN malformé (`sentry_sdk.init(dsn='not-a-dsn')`) | **lève `BadDsn`** → non protégé par `init_sentry`, l'API ne démarrerait pas |

Conclusion technique : le correctif est réel, reproductible, sans régression détectée, et il lève effectivement la réserve bloquante de #89. Compatibilité #89 + #96 confirmée (aucune ligne de `requirements.txt` en conflit).

### CI de la PR #96 (head `c0aa955990`)
- Verts : Backend FastAPI & PostgreSQL, Backend tests PostgreSQL 16, Frontend Next.js Typecheck & Build, Frontend lint/typecheck/build, Firestore Security Rules, Android Release guard, Vercel.
- Rouges : « Android Kotlin Unit Tests & Firebase Config Check » et « Emulator install, launch, auth & backend calls » → **B-003 préexistant sur `main`** (incohérence de secrets Firebase), sans lien avec le diff.
- Playwright E2E (CRM) : relancé par le webhook, statut non conclusif à l'heure du rapport.

### Réserves de revue (publiées sur la PR)
1. **Bloquant d'exploitation** : `init_sentry` ne protège que `import sentry_sdk`. `sentry_sdk.init()` peut lever (`BadDsn` sur DSN malformé, ou toute intégration future) et empêche alors le démarrage de l'API. Un garde-fou fail-open (try/except + log) est recommandé (A-08).
2. `SENTRY_AGENT_HINTS` dans le test est **inerte** : la variable n'est lue par aucun fichier du dépôt.
3. Le test force `DATABASE_URL=""` alors que `create_app()` n'ouvre pas de connexion : cela réduit la fidélité au runtime sans bénéfice.
4. Le test ne prouve que le code de sortie ; une assertion `sentry_sdk.get_client().is_active()` dans le sous-processus rendrait la preuve plus forte.

### Critères de fusion
| Critère | État |
|---|---|
| Protections GitHub | **Non satisfait / non vérifiable** — `GET /branches/main/protection` → 403, `/rulesets` → `[]` (B-002) |
| Dépendances | **Satisfait** — `pip check` OK, aucune vuln Sentry, combinaison #89+#96 sans conflit |
| CI verte | **Partiellement** — tous les jobs applicatifs verts ; 2 checks Android rouges préexistants (B-003) |
| Revue indépendante sécurité/QA | **Non satisfait** — 0 revue sur la PR ; revue CTO 00 seulement, 08/09 non sollicités |
| Autorisation humaine (fusion `main` = production) | **Absente** |

### Statuts
- Réalisé : revue de code et de dépendances, reproduction de la régression, vérification du correctif, revue de la CI, recommandations, mise à jour de `STATUS.md`, `DECISIONS.md` (D-2026-12-13-06) et `WORK_LOG.md`, rapport d'issue #87.
- Testé : oui — 535 tests backend (pile #96), 535 tests (pile #89+#96), 2 tests de non-régression sur pile cassée puis corrigée, `pip check`, `pip-audit`, `BadDsn`.
- Fusionné : **non**. Déployé : **non**.
- Non vérifié : comportement de `sentry-sdk 2.78.0` sous charge et en production ; envoi réel d'événements vers Sentry (DSN de test `example.invalid`, aucun événement émis) ; valeur des secrets Firebase (403) ; protection réelle de `main`.

## 2026-12-13T00:12–00:42Z — Cycle 00-5 : vérification du push `fab2b92`

Agent : MON-AGENT 00. Branche de travail : `docs/all-hands-mon-agent-team-2026-12-13` (PR #86, brouillon). Aucune fusion, aucun déploiement, aucun changement de code produit, aucun secret lu ni modifié.

### Déclencheur
- Événement `mon-agent-push` : création de `refs/heads/fix/ci-firebase-expected-project-2026-12-13` (commit `fab2b923fa`, auteur `openhands`, 2026-12-13T00:12:00Z). Branche dédiée issue de `main` (`f623fbc492`) — pas un push sur `main`.

### Contenu du commit
- 1 fichier, documentation seule : `docs/FIREBASE_SETUP.md` (+52). Aucun fichier applicatif, migration, workflow ou secret.
- Le texte ajouté documente l'échec B-003 : cause = incohérence entre `GOOGLE_SERVICES_JSON_BASE64` et `FIREBASE_EXPECTED_PROJECT_ID`, pas un échec de `base64 -d`.

### CI du commit (PR #97, brouillon)
- Run `49044337141` (Monty CI — Tri-Platform) : Frontend, Firestore, Android Release et Backend FastAPI/PostgreSQL verts ; Android Kotlin **rouge**. Le run est en `failure` du seul fait du job Android.
- Run `49044337077` (Android Instrumented Tests) : **rouge** à l'étape « Inject google-services.json from secret ».
- Run `49044323693` (MON-AGENT Web CRM Validation, push) : Frontend lint/typecheck/build vert ; job Backend PostgreSQL 16 encore en cours à la clôture du cycle.
- Cause unique des échecs : `verify_firebase_config.py` exit 4, `project_id='gen-lang-client-0330245181' != attendu '***'` — B-003, **préexistant sur `main`** (runs `49042818734`, `49042818764`). Aucun lien avec le contenu du push.

### Vérification locale (nouvelle preuve)
- `google-services.json` synthétique créé hors dépôt (`/tmp`, supprimé ensuite), avec `FIREBASE_EXPECTED_SHA1` renseigné :
  - `FIREBASE_EXPECTED_PROJECT_ID=projet-different` → une seule ligne `[FAIL] project_id='gen-lang-client-0330245181' != attendu 'projet-different'.`, exit 4 ;
  - `FIREBASE_EXPECTED_PROJECT_ID=gen-lang-client-0330245181` → `[OK] google-services.json valide`, exit 0.
- Confirme le document : exit 4 vient du contrôle de cohérence, pas du décodage base64, et un seul champ diverge.
- Limite : le `google-services.json` réel et la valeur du secret restent illisibles (HTTP 403) ; l'identité du projet Firebase de référence est une décision humaine (B-003).

### Conclusion
- Aucun correctif de code justifié : le garde-fou est correct, la cause est un secret et Android est hors périmètre produit (D-2026-12-12-05).
- Le document ajouté par le push est exact et n'affaiblit pas le contrôle ; il reste sur `fix/ci-firebase-expected-project-2026-12-13` via PR #97 (brouillon), à revoir indépendamment.

### Statuts
- Réalisé : identification commit/auteur/branche/fichiers, vérification CI, reproduction locale, mise à jour de `STATUS.md` et `WORK_LOG.md`, rapport d'issue #87.
- Testé : `scripts/verify_firebase_config.py` exécuté localement (exit 4 puis exit 0).
- Fusionné : non. Déployé : non.
- Non vérifié : valeur réelle des secrets Firebase (HTTP 403), projet de référence, job Backend PostgreSQL 16 du workflow CRM encore en cours.

## 2026-12-14T00:01–00:15Z — Cycle 00-6 : audit de reprise et revues indépendantes #100 / #101

Agent : MON-AGENT 00. Branche de travail : `docs/all-hands-mon-agent-team-2026-12-13` (PR #86, brouillon). Aucune fusion, aucun déploiement, aucun secret lu, aucune modification des branches des PR #100/#101. Deux délégations maximum utilisées, sur des périmètres indépendants.

### 1. Audit de reprise (lecture seule, API GitHub)
- `main` : `f623fbc492695126d31f04723c5c4bef33f515d2` (2026-12-12T23:55:37Z) — **inchangé** depuis le cycle 00-5. `pushed_at` du dépôt : 2026-12-13T22:07:51Z (pushs de branches uniquement).
- PR ouvertes : **46** (44 brouillons, 32 vers `main`) — contre 43 au cycle précédent. Nouvelles : #98 (diagnostics CI Firebase), #99 (registre de pilotage), #100 et #101 (sécurité).
- Branches : **271**. Workflows : 1 168 runs cumulés. Derniers runs : #99 (`49163870118`, `49163870159`, 2026-12-13T21:06Z) en échec par les seuls jobs Android.
- Protection de `main` : toujours **HTTP 403** + `/rulesets` = `[]` (B-002 non résolue).
- PR #4 (Flutter) : `open`, `draft`, tête `aed6a5501b`, `updated_at` 2026-11-29 — **intacte**.
- Déploiements : `monty-site` et `monty-saas-web` verts sur `09770f58` ; `monty-saas-api` `failure` (`8504073404`, 2026-12-12T23:49:14Z) — B-001 toujours ouverte, aucun nouveau déploiement car `main` n'a pas bougé.
- Consigne propriétaire relevée sur les PR #99/#100/#101 (2026-12-13T10:17Z) : reprendre le chantier sécurité, priorité site web, ne pas fusionner si un contrôle pertinent échoue.

### 2. Tâche unique du cycle : revue indépendante des deux correctifs de sécurité
| PR | Objet | Head | Fichiers |
|---|---|---|---|
| #100 | Plafonner le rôle Firebase au rôle `agency_memberships` | `fc65db4ad0015d7aee7544de13776398c5d42942` | 3 (+57/−1) |
| #101 | Revalidation de session fail-closed en production | `806bdb1dfc7f5c367c4a006ce1b9ee6355dc0cfb` | 2 (+41/−1) |

Les deux PR touchent des fichiers et des tests disjoints → conservées **isolées**, aucune réécriture d'historique.

### 3. Délégations (2/2, périmètres indépendants)
- **08 Cybersécurité** → PR #100, conversation `7bb9d71662e04376ac493dff4a01a420`, branche `fix/security-firebase-membership-role-cap-2026-12-13`. Rapport publié sur la PR #100 le 2026-12-14T00:07:48Z. Verdict : **ACCEPTABLE, réserves non bloquantes**.
- **09 QA** → PR #101, conversation `5e435a6d28e244da874083db63c5ad92`, branche `fix/security-session-revalidation-fail-closed-2026-12-13`. Rapport publié sur la PR #101 le 2026-12-14T00:06:06Z. Verdict : **ACCEPTABLE, réserves R1–R4**.

### 4. Vérification CTO indépendante (reproduite, pas seulement lue)
- Environnement neuf `/tmp/venv-cycle` construit depuis `monty-saas/backend/requirements.txt` (`fastapi 0.115.6`, `starlette 0.41.3`, `sentry-sdk 2.19.2`).
- Worktrees séparés sur les deux têtes de PR (`git fetch` des branches, aucun push).
- **PR #100** : `pytest tests/test_firebase_exchange_role_escalation.py` → **30 passed** ; suite complète `pytest tests/` → **374 passed, 164 skipped**.
- **PR #101** : `pytest tests/test_session_revalidation_fail_closed.py` → **2 passed** ; suite complète → **373 passed, 162 skipped**.
- CI de tête relue dans les logs de job :
  - #100, job `151024929145` : `Ran 538 tests … OK (skipped=11)` ; les deux tests d'intégration ajoutés s'exécutent (`… test_staff_claim_cannot_exceed_persisted_membership_role … status_code: 200`, `… test_staff_claim_without_professional_membership_is_refused … status_code: 403`).
  - #101, job `151026827885` : `Ran 535 tests … OK (skipped=11)` ; les deux tests ajoutés passent.
- Sondes complémentaires sur `_cap_firebase_role_to_membership` : `SUPER_ADMIN` n'est jamais produit par `_resolve_firebase_role` (retour `BUYER`) ; rôle d'appartenance vide/invalide → `PermissionError` (fail-closed) ; claim pro + appartenance `SELLER` → 403.
- Seuls échecs CI : 2 checks Android (`Android Kotlin Unit Tests & Firebase Config Check`, `Emulator install…`) = **B-003 préexistant**, identiques sur `main`, sans lien avec les diffs.

### 5. Réserves retenues (non bloquantes, transformées en tâches)
- **A-11** : `app/core/security.py:151 resolve_firebase_role()` est un doublon non utilisé, divergent (staff + `SUPER_ADMIN` → `AGENT` au lieu de `BUYER`) et **sans plafonnement d'appartenance** ; sa docstring le présente à tort comme la référence. À supprimer ou unifier.
- **A-12** : `notaries_rnic_router._resolve_optional_tenant()` décode le JWT et fait confiance au rôle **sans revalidation base** ; `/rnic/status` et `/rnic/search` en déduisent `has_full_access`. Un jeton pro émis avant une rétrogradation garde l'accès RNIC gratuit jusqu'à expiration (TTL par défaut 60 min). Le correctif #100 ferme l'**émission** du jeton surélevé, mais cette route reste un point de confiance résiduel. Correctif proposé : utiliser la dépendance `get_optional_tenant`.
- Réserves QA #101 : R1 code 401 au lieu de 503 si base absente (inatteignable car `get_db_session_factory` renvoie 503 d'abord) ; R2 pas de test permanent du mapping `ENVIRONMENT=production → is_production` ni du code HTTP ; R3 `is_production` sans `strip()` ; R4 `get_optional_tenant` renvoie `None` au lieu de refuser.
- Style : 3 lignes vides avant `_cap_firebase_role_to_membership` (PEP8 E303), sans impact (pas de linter Python en CI).

### 6. Statuts
- Réalisé : audit complet, 2 revues indépendantes déléguées, vérification CTO locale et CI, mise à jour de `STATUS.md`, `DECISIONS.md`, `BLOCKERS.md`, `WORK_LOG.md`, rapport d'issue #87.
- CI du commit documentaire `109a18c` (run `49183294396`) : Backend FastAPI/PostgreSQL, Frontend, Firestore et Android Release **verts** ; Android Kotlin **rouge** = B-003 préexistant. Run `49183294377` (Android instrumenté) : rouge à l'étape d'injection Firebase, même cause.
- Testé : 30 + 2 tests ciblés locaux, 374 et 373 tests locaux sur suite complète, 538 et 535 tests en CI sur les têtes de PR.
- Fusionné : **non**. Déployé : **non**.
- Non vérifié : tests PostgreSQL locaux (base absente ; la CI PG16 en tient lieu), comportement en production, E2E navigateur, protection réelle de `main`, valeur des secrets Firebase.

## 2026-12-14T00:11–00:20Z — Cycle 00-7 : vérification du push `109a18c0` (documentaire)

Agent : MON-AGENT 00, déclenché par l'événement GitHub `push` sur `docs/all-hands-mon-agent-team-2026-12-13`. Aucune fusion, aucun déploiement, aucun secret lu, PR #4 non touchée.

### 1. Identification de l'événement
| Élément | Valeur |
|---|---|
| Commit | `109a18c02852e292353d6be703159efceb31b2ef` |
| Auteur / committer | `openhands <openhands@all-hands.dev>` (2026-12-14T00:10:54Z) |
| Branche | `docs/all-hands-mon-agent-team-2026-12-13` — **pas `main`** |
| Diff | 4 fichiers, +90/−14 : `docs/all-hands/{STATUS,DECISIONS,BLOCKERS,WORK_LOG}.md` |
| PR associée | #86, `open`, **brouillon**, base `main`, 16 commits, 8 fichiers, +863/−0 |
| Nature | **Documentation seule** : aucun code, workflow, migration, secret ni configuration modifié |

Le commit correspond au rapport du cycle 00-6 publié par la session précédente. Aucune anomalie : push sur branche dédiée, pas de force-push (`forced: false`), pas de poussée directe sur `main`.

### 2. Vérification CI du commit (run `49183294377` et `49183294396`)
| Check | Résultat |
|---|---|
| Backend FastAPI & PostgreSQL Tests | **succès** — `Ran 533 tests … OK (skipped=11)` + `Ran 4 tests … OK` |
| Frontend Next.js Typecheck & Build | succès |
| Firestore Security Rules | succès |
| Android Release — Firebase stub & signing guard | succès |
| Vercel Preview Comments | succès |
| Android Kotlin Unit Tests & Firebase Config Check | **échec** — exit 4 |
| Emulator install, launch, auth & backend calls | **échec** — exit 4 |

Les deux échecs sont **B-003 préexistant**, sans lien avec le diff documentaire :
- job `151301014165` (Kotlin), log : `[FAIL] project_id='gen-lang-client-0330245181' != attendu '***'.` puis `##[error]Process completed with exit code 4` ;
- job `151301013877` (Emulator), même message, étape 9 « Inject google-services.json from secret » en échec, étape 10 « Build, install, launch and run instrumented tests » **sautée**.
- Même signature sur `main` (`f623fbc492`, run `49042818764`) : la cause est un secret, pas le code (B-003, décision humaine).

Aucun correctif n'est justifié ni possible côté agent : le diff ne touche aucun fichier exécutable, le garde-fou est correct et le désactiver affaiblirait la CI. Correction = modification de secret → hors autonomie.

### 3. Audit de reprise (lecture seule)
- `main` : `f623fbc492695126d31f04723c5c4bef33f515d2` (2026-12-12T23:55:37Z) — **inchangé**.
- PR ouvertes : **46** ; branches : **271** — chiffres du rapport 00-6 confirmés par API.
- PR #4 (Flutter) : non consultée en écriture, non modifiée.

### 4. Statuts
- Réalisé : identification commit/auteur/branche/fichiers, vérification CI et logs, audit de reprise, mise à jour de `WORK_LOG.md` et `STATUS.md`, rapport d'issue #87.
- Testé : CI du commit relue dans les logs de jobs (533 tests backend OK ; 2 échecs Android = B-003).
- Fusionné : **non**. Déployé : **non**.
- Non vérifié : valeur des secrets Firebase (HTTP 403), protection réelle de `main` (B-002), comportement en production (B-001).

## 2026-12-14T00:11–00:26Z — Cycle 00-8 : triage de l'échec CI reçu (`mon-agent-ci`)

Agent : MON-AGENT 00, déclenché par l'automatisation « CTO sur échec CI ». Branche de travail : `docs/all-hands-mon-agent-team-2026-12-13` (PR #86, brouillon). Aucune fusion, aucun push sur `main`, PR #4 non touchée. Le push `109a18c0` lui-même est vérifié au cycle 00-7 ; ce cycle traite l'**échec CI**.

### 1. Événement identifié
| Élément | Valeur |
|---|---|
| Workflow | `Monty CI — Tri-Platform Verification` (`.github/workflows/monty-ci.yml`) |
| Check en échec | `Android Kotlin Unit Tests & Firebase Config Check` — check-run `151301014165` |
| Branche / commit | `docs/all-hands-mon-agent-team-2026-12-13` / `109a18c02852e292353d6be703159efceb31b2ef` |
| Run / job | [run 49183294396](https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/49183294396) / [job 151301014165](https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/49183294396/job/151301014165), 2026-12-14T00:11:06–00:11:24Z |
| Conclusion | `failure`, 3 annotations : 1 erreur (exit 4) + 2 avertissements (Node 20, setup-java v4) |
| Second échec | `Emulator install, launch, auth & backend calls` — [run 49183294377](https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/49183294377/job/151301013877), même cause |

Les 4 autres jobs du run `49183294396` sont verts : Backend FastAPI & PostgreSQL, Frontend Next.js, Firestore Security Rules, Android Release guard.

### 2. Log d'échec
- Job `151301014165`, étape 8 « Inject real google-services.json when available » : `[FAIL] project_id='gen-lang-client-0330245181' != attendu '***'.` puis `##[error]Process completed with exit code 4.`
- Job `151301013877`, étape 9 « Inject google-services.json from secret (never committed) » : même script, même code 4.
- Le `base64 -d` réussit dans les deux cas ; seul `python3 scripts/verify_firebase_config.py` échoue.

### 3. Reproduction locale (2026-12-14T00:22Z)
`google-services.json` synthétique hors dépôt (`/tmp/repro`), script réel du dépôt :
- `FIREBASE_EXPECTED_PROJECT_ID=projet-different` → message exact ci-dessus, **exit 4** ;
- `FIREBASE_EXPECTED_PROJECT_ID=gen-lang-client-0330245181` → `[OK] google-services.json valide`, **exit 0**.

Conclusion : ni le script ni le workflow ne sont en cause ; c'est bien l'incohérence de configuration décrite en B-003.

### 4. Préexistence et périmètre
- `main` (`f623fbc492`) : runs `49042818734` et `49042818764` en échec sur exactement les mêmes étapes 8 et 9 ; runs antérieurs `49042122113`, `49041950417`, `49041554059` également rouges → **préexistant sur `main`**.
- Contenu de la branche : PR #86 = 8 fichiers, tous sous `docs/all-hands/` (`GET /pulls/86/files`) ; aucun fichier Android, workflow, script ou secret modifié → **aucun lien** avec l'échec.

### 5. Décision
- **Aucun correctif de code**, aucun test désactivé, aucun garde-fou affaibli, aucune PR de correction créée : le défaut n'est pas dans le dépôt.
- La correction exige la modification d'un secret GitHub (`FIREBASE_EXPECTED_PROJECT_ID` ou `GOOGLE_SERVICES_JSON_BASE64`) : hors autonomie agent, décision humaine. Options et recommandation inchangées dans `BLOCKERS.md` § B-003 (option 1 : aligner `FIREBASE_EXPECTED_PROJECT_ID` sur `gen-lang-client-0330245181`).
- PR #97 (documentation B-003) et #98 (diagnostics + tests) restent ouvertes en brouillon ; non modifiées par ce cycle.

### 6. Statuts
- Réalisé : identification workflow/branche/commit/log, reproduction locale, mise à jour de `WORK_LOG.md`, `BLOCKERS.md`, `STATUS.md`, rapport d'issue #87.
- Testé : reproduction locale exit 4 / exit 0 (2 exécutions).
- Fusionné : **non**. Déployé : **non**.
- Non vérifié : valeur réelle des secrets Firebase (`GET /actions/secrets` → HTTP 403), exécution des tests instrumentés (étape sautée).

## 2026-12-14T00:15–00:20Z — Cycle 00-9 : vérification du push `26db311b` (documentaire)

Agent : MON-AGENT 00, déclenché par l'événement GitHub `push` (source `mon-agent-push`). Aucune fusion, aucun push sur `main`, aucun force-push, PR #4 non touchée.

### 1. Événement identifié
| Élément | Valeur |
|---|---|
| Commit | `26db311b77b7d19719cb0656f226713e7d00495b` |
| Auteur / committer | `openhands <openhands@all-hands.dev>` (2026-12-14T00:15:40Z) |
| Branche | `docs/all-hands-mon-agent-team-2026-12-13` — **pas `main`**, `forced: false` |
| Parent | `3dbf6594a457a0c5262300c5c2d4ebe183a3ca5e` |
| Diff | 3 fichiers, +46/−1 : `docs/all-hands/{STATUS,BLOCKERS,WORK_LOG}.md` |
| PR associée | #86, `open`, **brouillon**, base `main`, 19 commits, 8 fichiers, +962/−0, `mergeable_state=unstable` |
| Nature | **Documentation seule** : rapport du cycle 00-8. Aucun code, workflow, migration, secret ni configuration modifié. |

### 2. CI du commit (runs `49183826586` et `49183826624`)
| Check | Résultat |
|---|---|
| Backend FastAPI & PostgreSQL Tests | **succès** — `Ran 533 tests … OK (skipped=11)` + `Ran 4 tests … OK` (job `151302702873`) |
| Frontend Next.js Typecheck & Build | succès |
| Firestore Security Rules | succès |
| Android Release — Firebase stub & signing guard | succès |
| Vercel Preview Comments | succès |
| Supabase Preview | sauté (attendu, sans objet sur cette branche) |
| Android Kotlin Unit Tests & Firebase Config Check | **échec** — exit 4 (job `151302702897`) |
| Emulator install, launch, auth & backend calls | **échec** — exit 4, étape 9 « Inject google-services.json from secret » (job `151302702901`) |

Logs des deux échecs : `[FAIL] project_id='gen-lang-client-0330245181' != attendu '***'.` puis `##[error]Process completed with exit code 4.` — signature **identique** aux cycles 00-7/00-8 et à `main` (`f623fbc492`) : **B-003 préexistant**, sans lien avec le diff documentaire.

### 3. Décision
- **Aucun correctif de code**, aucun garde-fou désactivé, aucune PR de correction créée : le défaut est une incohérence de secrets GitHub (`FIREBASE_EXPECTED_PROJECT_ID` vs `GOOGLE_SERVICES_JSON_BASE64`), hors autonomie agent (B-003, options et recommandation inchangées).
- `main` inchangé : `f623fbc492695126d31f04723c5c4bef33f515d2` (2026-12-12T23:55:37Z). Aucun push direct sur `main`.

### 4. Statuts
- Réalisé : identification commit/auteur/branche/fichiers, vérification CI et logs, mise à jour de `WORK_LOG.md`, `STATUS.md`, `BLOCKERS.md`, rapport d'issue #87.
- Testé : CI du commit relue dans les logs de jobs (533 + 4 tests backend OK ; 2 échecs Android = B-003).
- Fusionné : **non**. Déployé : **non**.
- Non vérifié : valeur réelle des secrets Firebase (`GET /actions/secrets` → HTTP 403), protection de `main` (B-002), comportement en production (B-001).

## 2026-12-14T00:16–00:40Z — Cycle 00-10 : vérification du push `3dbf6594` et boucle de rétro-déclenchement

Agent : MON-AGENT 00, déclenché par l'événement GitHub `push` (source `mon-agent-push`). Aucune fusion, aucun push sur `main`, aucun déploiement, aucun secret lu, PR #4 non touchée. Cycle 00-9 (session parallèle) traite le push `26db311b` ; le présent cycle traite le push `3dbf6594`, resté sans vérification.

### 1. Événement identifié
| Élément | Valeur |
|---|---|
| Commit | `3dbf6594a457a0c5262300c5c2d4ebe183a3ca5e` |
| Auteur / committer | `openhands <openhands@all-hands.dev>` (2026-12-14T00:14:36Z) |
| Branche | `docs/all-hands-mon-agent-team-2026-12-13` — **pas `main`**, `forced: false` |
| Diff | 3 fichiers, documentation seule, +56/−4 : `docs/all-hands/{STATUS,DECISIONS,WORK_LOG}.md` |
| PR associée | #86, `open`, **brouillon**, base `main` |
| Nature | Rapport du cycle 00-7 publié par la session précédente — **aucun code, workflow, migration, secret ni configuration** |

Push légitime sur branche dédiée : ni push direct sur `main`, ni force-push. Aucune alerte de sécurité nécessaire.

### 2. CI du commit (runs `49183750332` et `49183750327`)
| Check | Résultat | Preuve |
|---|---|---|
| Backend FastAPI & PostgreSQL Tests | **succès** — `Ran 533 tests in 126.521s` / `OK (skipped=11)` + `Ran 4 tests` | job `151302475217`, log 00:18:07Z |
| Frontend Next.js Typecheck & Build | succès | job `151302475458` |
| Firestore Security Rules | succès | job `151302475416` |
| Android Release — Firebase stub & signing guard | succès | job `151302475476` |
| Vercel Preview Comments | succès | check-run `151302492749` |
| Android Kotlin Unit Tests & Firebase Config Check | **échec** — `[FAIL] project_id='gen-lang-client-0330245181' != attendu '***'.` puis `exit code 4` | job `151302475373`, log 00:15:26Z |
| Emulator install, launch, auth & backend calls | **échec** — même cause | run `49183750327` |

Les deux échecs sont **B-003 préexistant** (secret `FIREBASE_EXPECTED_PROJECT_ID`), sans lien avec un diff exclusivement documentaire. Aucun correctif de code n'est justifié : désactiver le garde-fou affaiblirait la CI, et la correction est une modification de secret → hors autonomie (B-003).

### 3. Constat majeur : boucle de rétro-déclenchement (nouveau)
Chaque commit documentaire poussé sur la branche déclenche l'automatisation `mon-agent-push`, dont la session produit à son tour un commit documentaire → **boucle auto-entretenue**.

| Preuve | Valeur |
|---|---|
| Commits documentaires en 5 min | `109a18c0` (00:11:03Z), `8b5bd3b7` (00:14:16Z), `3dbf6594` (00:15:09Z), `26db311b` (00:15:46Z) |
| Runs du workflow Monty CI déclenchés | `49183294396`, `49183651664`, `49183750332`, `49183826586` + 4 runs Android instrumentés |
| Runs de l'automatisation `ffa98ff6-…` | 5 runs `RUNNING` simultanés entre 00:14:12Z et 00:19:48Z (`e2cd6f06`, `81cf0e31`, `881039b3`, `13cae949`, `0f283e0a`) |
| Effet observé | deux sessions ont écrit `STATUS.md`/`WORK_LOG.md` en parallèle (cycles 00-7, 00-8, 00-9) ; numérotation de cycles dupliquée, conflits d'écriture, tokens LLM et minutes CI consommés sans valeur produit |

Cette boucle contribue aussi à la dette de branches (B-004) : les 155 branches `docs/master-progress-*` relèvent du même mécanisme.

### 4. Décision et action
- **Aucun correctif de code**, aucune PR de correction : le déclencheur n'est pas un défaut du dépôt.
- Boucle consignée en **B-007** ; règle d'arrêt en **D-2026-12-14-05**.
- Ce cycle est le **dernier** à pousser un commit documentaire en réponse à un push documentaire. Les cycles suivants se limitent à un rapport en issue #87 (sauf fait nouveau matériel).
- Restriction du déclencheur à `main` : **configuration d'automatisation**, non appliquée sans accord humain (B-007, options 1–4).

### 5. Statuts
- Réalisé : identification commit/auteur/branche/fichiers, vérification des 7 checks, lecture des runs d'automatisation, constat de la boucle, mise à jour de `WORK_LOG.md`, `STATUS.md`, `BLOCKERS.md`, `DECISIONS.md`, rapport d'issue #87.
- Testé : CI du commit relue dans les logs (533 + 4 tests backend OK ; 2 échecs Android = B-003).
- Fusionné : **non**. Déployé : **non**.
- Non vérifié : valeur des secrets Firebase (HTTP 403), protection réelle de `main` (B-002), comportement en production (B-001).

## 2026-12-14T01:00–01:15Z — Cycle 00-11 : audit de reprise + correctif A-12 (PR #103)

Agent : MON-AGENT 00. Aucune fusion, aucun push sur `main`, aucun déploiement, aucun secret lu, PR #4 non touchée, PR #86/#102 non modifiées.

### 1. Audit réel (API GitHub, 01:02Z)
| Élément | Valeur |
|---|---|
| `main` HEAD | `f623fbc492695126d31f04723c5c4bef33f515d2` (2026-12-12T23:55:37Z) — **inchangé** |
| PR ouvertes | **47** (45 brouillons, 2 prêtes : #1 et #30) |
| Nouvelle PR | **#102**, brouillon, base `docs/all-hands-mon-agent-team-2026-12-13`, 2 commits (+113/−5) — preuve que la boucle documentaire (B-007) a continué après le cycle 00-10 |
| Branches | **272** (B-004) |
| CI `f993d5a` (tip branche docs, runs `49184450509` / `49184450500`) | Backend, Frontend, Firestore, Android Release guard **verts** ; 2 checks Android **rouges** = B-003 |
| Protection `main` | toujours non vérifiable (B-002), inchangé |
| Déploiement `monty-saas-api` | toujours en échec (B-001), `main` n'ayant pas bougé |

### 2. Tâche choisie : A-12 (P1 sécurité, bornée, réversible)
Réserve des revues de #100/#101 : `_resolve_optional_tenant()` décodait le JWT et **faisait confiance au rôle du jeton** sans revalidation base. Une appartenance supprimée ou un rôle rétrogradé conservait le palier RNIC gratuit (et l'attribution de pass) jusqu'à expiration du jeton — TTL 60 min par défaut.

Périmètre : `monty-saas/backend/app/api/v1/notaries_rnic_router.py` et `billing_router.py` uniquement. Aucune modification de `deps.py`, donc aucun conflit de fichier avec la PR #101.

Correctif : les 5 routes (`/rnic/access-status`, `/rnic/search`, `/billing/rnic-pass`, `/billing/rnic-pass/verify`, `/billing/seller-pack/checkout`) utilisent `Depends(get_optional_tenant)`, qui revalide compte + appartenance via `PostgresAuthRepository` avant de retourner un `TenantContext`. Le helper dupliqué et l'import croisé `billing_router → notaries_rnic_router` qu'il imposait sont supprimés.

### 3. Preuves d'exécution (local, 2026-12-14T01:06Z)
- `python -m unittest tests.test_rnic_tenant_revalidation -v` → **7 tests OK**.
- Preuve que les tests attrapent le défaut : code applicatif remis à `origin/main` (`git stash`), mêmes tests → **4 échecs** (`'DIRECTOR' != 'PUBLIC'`, `True is not false`, `'<uuid>' is not None`, helper encore présent), puis `git stash pop`.
- `python -m unittest discover -s tests` → **Ran 540 tests, OK (skipped=162)** (533 existants + 7 nouveaux).
- CI de la branche : déclenchée par le push, résultat non attendu au moment de la rédaction.

### 4. Livrables
- Branche `fix/security-rnic-tenant-revalidation-2026-12-14`, commit `a091ae5`, base `main` `f623fbc`.
- **PR #103** ouverte en **brouillon** vers `main` : 2 fichiers applicatifs (+20/−31) + 1 fichier de tests.
- Revue indépendante sécurité **déléguée à l'agent 08** (conversation `e846ef4b91f54f4ca421c9258b7315ef`) ; verdict attendu en commentaire de la PR.

### 5. Statuts
- Réalisé : audit, correctif, tests, branche, PR brouillon, délégation de revue.
- Testé : oui, localement (7 tests ciblés + suite complète 540).
- Fusionné : **non**. Déployé : **non**.
- Non vérifié : CI de la branche au moment de la rédaction, revue 08, protection de `main` (B-002), comportement en production (B-001).

## 2026-12-14T01:07–01:35Z — Cycle 00-12 : vérification du push `a091ae5a` (correctif A-12, PR #103)

Agent : MON-AGENT 00. Aucune fusion, aucun push sur `main`, aucun force-push, aucun déploiement, aucun secret lu, PR #4 non touchée.

### 1. Événement reçu
| Élément | Valeur |
|---|---|
| Commit | `a091ae5a6ab7da268946a23815c2382b0e17eced` (2026-12-14T01:06:57Z) |
| Auteur / committer | `openhands` <openhands@all-hands.dev> (`openhands-agent`) |
| Branche | `fix/security-rnic-tenant-revalidation-2026-12-14` — **création** (`before` = `000…0`), pas un push sur `main` |
| Fichiers | `billing_router.py` (+10/−8), `notaries_rnic_router.py` (+10/−23), nouveau `tests/test_rnic_tenant_revalidation.py` (+133/−0) — 3 fichiers, +153/−31 |
| PR associée | **#103**, `open`, **brouillon**, base `main` `f623fbc`, `mergeable_state=unstable` |

Le push est un push de branche de travail par un agent, pas un push direct sur `main` : aucune alerte de contournement.

### 2. Revue du diff (indépendante de l'auteur)
- `_resolve_optional_tenant()` (décodage JWT + confiance au rôle du jeton) est supprimé de `notaries_rnic_router.py`.
- Les 5 routes RNIC/facturation utilisent `Depends(get_optional_tenant)`, qui appelle `_revalidate_session()` → `PostgresAuthRepository.validate_session()` / `validate_firebase_session()` avant de retourner un `TenantContext` (`app/api/v1/deps.py:191`).
- `Header` reste importé dans `billing_router.py` uniquement pour la signature Stripe (ligne 415) : pas d'import mort. `MontyRole` et `decode_access_token` retirés de `notaries_rnic_router.py` : plus utilisés.
- Limite connue et déjà documentée (D-2026-12-14-06) : `get_optional_tenant` retourne `None` si la revalidation lève une exception → pendant une panne base, dégradation au palier public. Perte de service, pas élévation de privilège.

### 3. Reproduction et tests (local, 2026-12-14T01:10–01:14Z)
- `pip install -r monty-saas/backend/requirements.txt` puis `pytest tests/test_rnic_tenant_revalidation.py -q` sur `a091ae5a` → **7 passed**.
- Worktree isolé sur `a091ae5a`, routeurs remis à `origin/main` `f623fbc492` → **4 failed, 3 passed** : `test_jwt_only_tenant_resolver_no_longer_exists`, `test_revoked_membership_loses_free_rnic_tier_despite_valid_jwt`, `test_rnic_search_treats_revoked_membership_as_public`, `test_billing_pass_lookup_ignores_revoked_jwt_identity`. Les tests attrapent donc bien le défaut.
- Suite complète locale sans PostgreSQL : `pytest tests -q` → **378 passed, 162 skipped** (`Ran 540 tests`), exit 0.

### 4. CI du commit `a091ae5a` (vérifiée, terminée)
| Check | Résultat | Preuve |
|---|---|---|
| Backend FastAPI & PostgreSQL Tests | **vert** — `Ran 540 tests … OK (skipped=11)` + `Ran 4 tests … OK` | job `151321111744` |
| Backend tests with PostgreSQL 16 | **vert** — `Ran 540 tests` | job `151321134270` |
| Frontend Next.js Typecheck & Build | vert | check-run `151321111712` |
| Frontend lint, typecheck and production build | vert | check-run `151321134616` |
| Firestore Security Rules | vert | check-run `151321111627` |
| Playwright E2E (CRM acquéreur/vendeur) | vert après relance (premier run annulé) | check-run `151322587086` |
| Android Release — Firebase stub & signing guard | vert | check-run `151321111391` |
| Vercel Preview Comments / Supabase Preview | vert / sauté | check-runs `151321123407`, `151321113517` |
| Android Kotlin Unit Tests & Firebase Config Check | **rouge = B-003** — `[FAIL] project_id='gen-lang-client-0330245181' != attendu '***'`, exit 4 | job `151321111792` |
| Emulator install, launch, auth & backend calls | **rouge = B-003** — message et code identiques | job `151321111235` |

Aucun échec lié au diff : les 2 rouges sont le secret Firebase incohérent déjà connu (B-003), reproduits à l'identique sur toutes les branches et sur `main`.

### 5. Écarts de documentation constatés
- Le message du commit `a091ae5a` annonce « suite backend complète 540 tests OK (162 ignorés) ». En CI : `Ran 540 tests`, **529 exécutés, 11 ignorés** ; en local sans base : **378 OK, 162 ignorés**. Formulation inexacte (540 = tests collectés), sans impact sur le code. Corrigée dans `STATUS.md` ; l'historique n'est pas réécrit.
- Le cycle 00-11 avait consigné « CI de la branche : résultat non attendu ». Ce cycle apporte la preuve.

### 6. Statuts
- Défini : vérifier le push et sa CI. Créé : cette entrée + mise à jour `STATUS.md`. Testé : oui (local + CI).
- Fusionné : **non**. Déployé : **non**. Vérifié : CI du commit, reproduction du défaut.
- Non vérifié : revue indépendante 08 (toujours attendue), protection de `main` (B-002), comportement en production (B-001), déploiement `monty-saas-api` (B-001).

## 2026-12-15T00:05–00:45Z — Cycle 00-13 : audit de reprise + A-11 (suppression du résolveur de rôle Firebase mort, PR #105)

Agent : MON-AGENT 00. Aucune fusion, aucun push sur `main`, aucun déploiement, aucun secret lu, PR #4 non touchée, aucune PR existante modifiée.

### 1. Audit réel (API GitHub, 2026-12-15T00:05Z)
| Élément | Valeur | Preuve |
|---|---|---|
| `main` HEAD | `f623fbc492695126d31f04723c5c4bef33f515d2` (2026-12-12T23:55:37Z) — **inchangé depuis 2 jours** | `GET /commits/main` |
| PR ouvertes | **50** (dont la nouvelle #105) | `GET /pulls?state=open` |
| Branches | **286** | `GET /branches` |
| CI `main` | `Monty CI — Tri-Platform` et `Android Instrumented Tests` **en échec** sur `f623fbc4` (runs `49042818734`, `49042818764`) = B-003 préexistant | `GET /actions/runs?branch=main` |
| Protection `main` | non vérifiable (HTTP 403) = B-002 | — |
| PR #103 (A-12) | `open`, brouillon ; **une seule revue, celle du CTO (00)** ; la revue indépendante 08 reste **non rendue** | `GET /pulls/103/reviews` |
| PR #104 | `open`, brouillon, base `main`, registre de pilotage | `GET /pulls/104` |

Aucune PR ouverte ne modifie `monty-saas/backend/app/core/security.py` (fichiers vérifiés pour #89, #90, #91, #94, #96, #98, #100, #101, #103) : la tâche A-11 est donc parallélisable sans conflit.

### 2. Tâche choisie : A-11 (P1 sécurité, bornée, réversible)
Constat vérifié sur `origin/main` : `app/core/security.py:151 resolve_firebase_role()` est un **second** résolveur de rôle Firebase, sans aucun import applicatif (seul `tests/test_security_hardening.py` l'utilisait), non plafonné par l'appartenance persistée, et **plus permissif** que le résolveur branché : `{"staff": True}` + `SUPER_ADMIN` → `AGENT` (doublon) vs `BUYER` (`router._resolve_firebase_role`). Sa docstring affirmait être « la brique de référence » et prescrivait à l'endpoint de l'utiliser.

### 3. Correctif (branche `chore/security-remove-dead-role-resolver-2026-12-15`, commit `cfad5ad`)
- Suppression de `resolve_firebase_role()` (38 lignes) et de son import dans `tests/test_security_hardening.py`.
- Suppression de la classe `FirebaseExchangeRoleTests` (4 tests portant sur du code mort, donc rassurants à tort).
- Ajout de `SingleRoleResolverTests` (3 tests) : `app.core.security` n'expose plus le doublon ; `_resolve_firebase_role({"staff": True}, SUPER_ADMIN) == BUYER` ; claims non-`dict` → `BUYER`.
- Aucun comportement HTTP modifié : `/api/v1/auth/firebase-exchange` n'appelait pas ce code.

### 4. Preuves d'exécution (local, 2026-12-15T00:20–00:35Z)
| Contrôle | Résultat |
|---|---|
| `origin/main` `f623fbc` — `pytest tests -q` (sans PostgreSQL) | **371 passed, 162 skipped** |
| Branche — `pytest tests -q` | **370 passed, 162 skipped** (371 − 4 + 3) |
| Branche — `pytest tests/test_firebase_exchange_role_escalation.py tests/test_security_hardening.py -q` | **52 passed** (53 avant) |
| Test de non-régression inversé | `app/core/security.py` remis à `origin/main` → `test_core_security_no_longer_exposes_a_second_resolver` **échoue** (`True is not false`) ; fichier restauré ensuite |

Environnement : `ENVIRONMENT=development ENABLE_DEV_AUTH=true JWT_SECRET=…`, `pip install -r monty-saas/backend/requirements.txt`.

### 5. Livrables
- Branche `chore/security-remove-dead-role-resolver-2026-12-15`, commit `cfad5ad`, base `main` `f623fbc` — 3 fichiers (+17/−69).
- **PR #105** ouverte en **brouillon** vers `main`.
- Revue indépendante **déléguée à l'agent 08** (sécurité) : conversation `dcab826ccc054ee1ba0eb45c98393a8a`.

### 6. Statuts
- Défini : A-11. Réalisé : suppression, tests, branche, PR brouillon. Testé : oui (ciblé + suite complète + preuve inversée).
- Fusionné : **non**. Déployé : **non**. Vérifié : code et tests locaux.
- Non vérifié : CI GitHub de `cfad5ad` (à lire après ce push), revue 08 de #105, revue 08 de #103 (toujours attendue), protection de `main` (B-002), comportement en production (B-001), déploiement `monty-saas-api` (B-001).

### 7. Dette et boucle
- La boucle B-007 n'est **pas** corrigée : sa correction est une configuration d'automatisation (décision humaine).
- Ce cycle produit un fait matériel (code + PR) : un seul commit documentaire est poussé, conformément à D-2026-12-14-05 et D-2026-12-14-07.

## 2026-12-15T00:11–00:20Z — Cycle 00-14 : vérification du push `f843f3e` (tests d'invariant Firebase, PR #98)

Agent : MON-AGENT 00, déclenché par l'événement `push` `3de99db2 → f843f3e4` sur `fix/ci-android-firebase-secret-diagnostics`. Aucun push sur `main`, aucun force-push, aucune fusion, aucun secret lu, PR #4 non touchée, aucune PR existante modifiée.

### 1. Le push
| Élément | Valeur |
|---|---|
| Commit | `f843f3e410336b043437d18d320e436548e365f6` — « test(ci): verrouiller l'injection Firebase et tracer l'incident B-003 » |
| Auteur / committer | `openhands <openhands@all-hands.dev>`, co-signé `openhands` ; poussé par `alexandredmingues-cloud` |
| Branche | `fix/ci-android-firebase-secret-diagnostics` (**pas** `main`), `forced: false`, base `3de99db2` |
| Fichiers | `docs/FIREBASE_SETUP.md` (+34), `scripts/tests/test_firebase_config_scripts.py` (+32) — 2 fichiers, +66/−0 |
| PR | #98, `open`, **brouillon**, base `main`, head `f843f3e4`, 6 fichiers (+538/−7), **aucune revue rendue** |

Le diff n'ajoute aucune ligne exécutée en production : une section documentaire et deux tests d'invariant qui lisent les workflows.

### 2. Tests locaux (2026-12-15T00:14Z)
- `python3 -m unittest scripts.tests.test_firebase_config_scripts` → **18 tests OK** (16 existants + 2 nouveaux).
- Efficacité des nouveaux tests vérifiée par mutation : rétablir `printf '%s' "$GOOGLE_SERVICES_JSON_BASE64" | base64 -d > app/google-services.json` dans `monty-ci.yml` **et** `android-instrumented.yml` → **2 échecs** (`test_no_workflow_pipes_the_secret_into_raw_base64`, `test_each_workflow_reading_the_secret_uses_the_inject_script`) ; dans `monty-ci.yml` seul → **1 échec** seulement, car le second test trouve encore `scripts/inject_google_services.py` dans les deux autres étapes du même workflow. Le message de commit (« 2 tests ») est donc exact pour la mutation complète, et la formulation est à lire ainsi.
- Fichiers restaurés après mutation (`git status` propre).

### 3. CI du commit `f843f3e4` (vérifiée, terminée)
| Check | Résultat | Preuve |
|---|---|---|
| Backend FastAPI & PostgreSQL Tests | vert | check-run `f843f3e4` |
| Backend tests with PostgreSQL 16 | vert | check-run `f843f3e4` |
| Frontend Next.js Typecheck & Build / Frontend lint, typecheck and production build | verts | check-runs `f843f3e4` |
| Firestore Security Rules | vert | check-run `f843f3e4` |
| **Firebase config scripts (unit tests)** | **vert — `Ran 18 tests in 0.196s`, `OK`**, les 2 nouveaux tests nommés | job `152140535498` |
| Android Release — Firebase stub & signing guard | vert | check-run `f843f3e4` |
| Vercel Preview Comments / Supabase Preview | vert / sauté | check-runs `f843f3e4` |
| Android Kotlin Unit Tests & Firebase Config Check | **rouge = B-003** — étape 8 `[FAIL] project_id='gen-lang-client-0330245181' … (valeur masquée, 45 caractères)`, exit 4 | Monty CI #885, job `152140535662` |
| Emulator install, launch, auth & backend calls | **rouge = B-003** — étape 9, message et code identiques | Android #143, job `152140535545` |

Aucun échec lié au diff. Le script d'injection introduit par `3de99db2` fonctionne : le log montre `[OK] app/google-services.json écrit … (project_id=gen-lang-client-0330245181)` **puis** `[FAIL]` du contrôle d'identité, avec le `[HINT]` attendu. Le diagnostic est donc désormais lisible ; la cause reste la paire de secrets.

### 4. Fait nouveau sur B-003 : le secret attendu n'est pas un `project_id`
Le message publie la longueur du secret attendu : **45 caractères**. Un identifiant de projet GCP est limité à 30 caractères (`[a-z0-9-]`), et `_normalize_project_id()` retire guillemets, espaces et casse avant comparaison — une copie correcte entourée de guillemets produirait `[WARN]`, pas `[FAIL]`. **Le secret `FIREBASE_EXPECTED_PROJECT_ID` ne contient donc pas un identifiant de projet exploitable**, ce que ne disait aucune documentation existante. Conséquence pratique : l'option 1 de B-003 (« aligner la valeur ») suppose d'abord d'identifier ce que le secret contient réellement, action humaine (l'agent reçoit HTTP 403 sur `/actions/secrets`).

### 5. Chronologie de `docs/FIREBASE_SETUP.md` revérifiée (API Actions)
| Affirmation du document | Vérification |
|---|---|
| Run `22` vert le 2026-12-01T07:29Z, étape d'injection ignorée | Android #22 `success`, `2026-12-01T07:29:37Z`, étape 9 `skipped`, étape 10 « Build, install, launch… » `success` |
| Run `23` premier échec le 2026-12-01T11:29Z | Android #23 `failure`, `2026-12-01T11:29:21Z` |
| Runs `105`, `106`, `107`, `112` en échec sur `main` | Les 4 runs existent, `failure`, `head_branch=main` (2026-12-12T23:41–23:55Z) |
| Run `141`, job `152137670001`, étape 9, commit `cfad5ad` | Exact : Android #141, `cfad5ad7`, job = « Emulator install, launch, auth & backend calls », étape 9 en échec |
| Run `883`, job `152137670424`, étape 8, même commit | Exact : Monty CI #883, `cfad5ad7`, job = « Android Kotlin Unit Tests & Firebase Config Check », étape 8 en échec |

La documentation ajoutée par ce push est donc factuellement exacte. Elle clôt aussi la ligne `STATUS.md` « CI PR #105 non vérifiée ».

### 6. Décision
**Aucune correction de code, aucun changement de workflow, aucune fusion.** Motifs : le diff ne contient aucun code produit ; les deux nouveaux tests passent et échouent là où il faut ; les 2 checks rouges sont B-003, préexistant sur `main` et sur toutes les branches ; PR #98 est un brouillon sans revue, la protection de `main` reste non vérifiable (B-002) et une fusion vers `main` déclenche les déploiements de production (D-2026-12-12-02).

### 7. Statuts
- Défini : vérifier le push et sa CI. Réalisé : vérification, mutation, revérification de la chronologie, mise à jour documentaire unique.
- Testé : oui (18 tests locaux + job CI `152140535498`). Fusionné : **non**. Déployé : **non**. Vérifié : contenu du diff, CI du commit, exactitude des chiffres publiés.
- Non vérifié : contenu réel des secrets Firebase (HTTP 403), protection de `main` (B-002), comportement en production (B-001), revue indépendante de #98 (aucune).

## 2026-12-16T00:10–00:40Z — Cycle 00-15 : vérification du push `5a683c30` (E2E urbanisme, PR #90)

Agent : MON-AGENT 00. Branche de travail : `docs/all-hands-cycle-00-15-push-5a683c3` (PR dédiée vers `docs/all-hands-mon-agent-team-2026-12-13`). Aucune fusion, aucun push sur `main`, aucune action irréversible.

### 1. Événement reçu
| Champ | Valeur |
|---|---|
| Commit | `5a683c3017f6dce4e1e443f195027740930c7551` — `test(geo): align urbanisme E2E with IGN availability labels` |
| Auteur / committer | `openhands` (`openhands@all-hands.dev`), 2026-12-16T00:10:05Z |
| Branche | `feat/cadastre-urbanisme-2026-12-12` — **pas `main`** : aucun push direct sur `main`, pas d'alerte de sécurité requise |
| Fichiers | 1 seul : `monty-saas/frontend/e2e/urbanisme.spec.ts` (+33/−1) |
| Parent | `f4a28bceb` (`fix(web): distinguish empty IGN responses from returned data`, auteur humain, 1 fichier `UrbanismeView.tsx`) |
| PR associée | **#90** `feat(geo): real IGN cadastre & urbanisme parcel context (API + /urbanisme page)`, `open`, **brouillon**, base `main`, 6 commits, 11 fichiers (+1408/−2) |

### 2. Prémisse du commit vérifiée (avant de conclure quoi que ce soit)
- Échec du parent **confirmé** : run `49570946720`, job Playwright `152643908635`, étape 10 « Run Playwright E2E » en échec, avec `Locator: getByText('Données indisponibles')`, `> 148 | await expect(page.getByText("Données indisponibles")).toBeVisible();` et `1 failed / 24 passed`. Le message de commit décrit donc un échec réel, pas une hypothèse.
- Chaîne réellement affichée par le composant à `f4a28bceb` (`UrbanismeView.tsx`, lignes 182-190 et 207-211) : `Services IGN indisponibles` / `Aucune donnée publiée trouvée` / `Données publiées trouvées`, plus le message `Les services IGN ont répondu, mais aucune entité publiée n'a été trouvée pour ce point.` — les trois assertions du nouveau spec correspondent exactement.
- `has_data` existe bien de bout en bout : `types.ts:1347`, `cadastre_urbanisme_service.py:204`, test backend `test_cadastre_urbanisme.py:215`. Le champ ajouté à la fixture n'invente donc pas un contrat.
- Aucune occurrence résiduelle de `Données indisponibles` dans `monty-saas` sur le head : le spec n'est pas seulement corrigé, il est cohérent avec le reste du dépôt.

### 3. CI du head `5a683c30` (vérifiée, terminée)
| Check | Résultat | Preuve |
|---|---|---|
| Playwright E2E (CRM acquéreur/vendeur) | **vert — `26 passed (1.2m)`**, test ajouté `une réponse IGN vide n'est pas présentée comme des données publiées` **exécuté et passé** | Run `49680827189`, job `153031445281` |
| Frontend lint, typecheck and production build | vert | Run `49680827189`, job `153029357410` |
| Backend tests with PostgreSQL 16 | vert | Run `49680827189`, job `153029357921` |
| Backend FastAPI & PostgreSQL Tests, Frontend Next.js Typecheck & Build, Firestore Security Rules, Android Release guard, Vercel (2 statuts) | verts | Run `49680827137` ; check-runs du commit |
| Android Kotlin Unit Tests & Firebase Config Check | **rouge = B-003** — étape 8, `[FAIL] project_id='gen-lang-client-0330245181' != attendu '***'`, exit 4 | Run `49680827137`, job `153029355960` |
| Emulator install, launch, auth & backend calls | **rouge = B-003** — étape 9, même message, même code | Run `49680827187`, job `153029355445` |

Le seul diff du push est un fichier de test : il ne peut pas provoquer B-003. Les deux échecs sont donc préexistants, comme sur `main` et sur toutes les branches.

### 4. Décision sur le push
**Aucun correctif à apporter.** Le push corrige un échec réel, la correction est exacte, suffisante, et la CI le prouve (Playwright vert, 26 tests dont le nouveau). Créer une branche de correctif aurait dupliqué un travail déjà fait. Statut : **vérifié**, non fusionné (PR #90 reste un brouillon, `main` hors autonomie).

### 5. Faits nouveaux découverts pendant l'audit (hors périmètre du push, mais matériels)
1. **`main` a avancé** : `f623fbc492` → `898090c497` (2026-12-15T15:04:47Z), soit 6 commits : `5971bfc1` (#105), `3f975734`, `fe5cebb4` (#100), `675ec5e6` (#101), `54c4acaf` (#103), `898090c4` (#89).
2. **5 PR fusionnées en 2 min, sans aucune revue GitHub** (`review_comments = 0` sur les 5) : #105 15:02:31Z, #100 15:03:13Z, #101 15:03:22Z, #103 15:03:32Z, #89 15:04:48Z. Les documents indiquaient encore « revue 08 non rendue » pour #103 et #105 : la fusion a eu lieu avant tout verdict.
3. **La PR #89 a été fusionnée contre un verdict RÉSERVES** (commentaire de revue du 2026-12-12T23:57:41Z) qui documentait une régression de démarrage reproductible quand `SENTRY_DSN` est défini.
4. **Tête réelle de #103** : `b78c5dcc` (et non `a091ae5a`, valeur figée dans `STATUS.md`).
5. **B-001 persiste et s'aggrave en nombre d'échecs** : `monty-saas-api` a échoué sur `8571228773` (`5971bfc1`, 15:03:33Z), `8571259731` (`54c4acaf`, 15:04:42Z) et `8571296795` (`898090c4`, 15:05:58Z). Aucun succès depuis `341a4816e8` (2026-11-27).
6. **B-008 (nouveau)** : la régression `SENTRY_DSN` est **reproduite** sur les pins désormais dans `main`. Détail, preuves et options dans `BLOCKERS.md`. Reproduction : venv isolé, `pip install fastapi==0.168.0 starlette==1.10.0 "sentry-sdk[fastapi]==2.19.2" markupsafe`, puis `sentry_sdk.init(dsn=…)` → `ImportError: jinja2 must be installed to use Jinja2Templates`. Sans `markupsafe`, l'appel passe : la condition est la présence de `markupsafe`, apportée dans l'image par `alembic` → `Mako` → `MarkupSafe`. `app/main.py:22` appelle `init_sentry(settings)` sans garde.

### 6. Ce que ce cycle ne fait pas
- Pas de correctif sur `main` ni sur la branche de la PR #90 : hors autonomie (`main` protégé non vérifiable, B-002) et la correction de B-008 touche une dépendance runtime en production.
- Pas de fusion, pas de force-push, pas de fermeture de PR, PR #4 non touchée.
- Pas de conclusion sur l'impact réel de B-008 en production : la valeur de `SENTRY_DSN` dans Coolify/Render n'est pas accessible (aucun accès aux dashboards).

### 7. Statuts
- Défini : vérifier le push et sa CI, corriger si un échec y est lié. Réalisé : vérification complète, aucune correction nécessaire, faits nouveaux documentés.
- Testé : oui — Playwright `26 passed` (job `153031445281`), reproduction locale de B-008, cohérence des chaînes vérifiée dans le code du parent.
- Fusionné : **non**. Déployé : **non**. Vérifié : contenu du diff, prémisse du message de commit, CI du head, état réel de `main`, échecs de déploiement.
- Non vérifié : valeur des secrets Firebase et de `SENTRY_DSN` (HTTP 403 / pas d'accès Render), protection de `main` (B-002), comportement en production (B-001), revue indépendante de la PR #90 (aucune).
