# Rapport de preuves — INTEGRATION

- Agent : **INTEGRATION**
- Branche : `agent/integration-orchestration`
- Date : 2026-11-30
- Commit(s) : HEAD de `agent/integration-orchestration` (audit 0025–0028) ; historique via `git log --oneline origin/main..HEAD`

## 1. État initial constaté

- Branche courante vérifiée : `agent/integration-orchestration`.
- `origin/main` = `341a4816e8fde1bc9e481758b6adf59f0b288ddd` (14 commits, clone initialement superficiel puis désapprofondi).
- Arbre de travail propre, aucun commit local sur `main`.
- 49 branches distantes, dont 6 branches agent et 14 PR ouvertes au moment de l'analyse (la PR #22 a ensuite été créée par INTEGRATION).
- Cinq branches agent (`SECURITY`, `BACKEND`, `CRM-REAL-ESTATE`, `QA-PERFORMANCE`, `INTEGRATION`) ne contenaient qu'un commit documentaire.
- `agent/flutter-multiplatform` contenait les 41 commits de PR #4 plus un commit documentaire ; son parent direct était `b808623`, head de PR #4.
- Aucun rapport `docs/agent-reports/<AGENT>.md` n'était encore livré par les autres agents.
- PR #4 (`migration/flutter-multiplatform-2026-11`) ouverte en brouillon, non modifiée.
- Statuts Vercel des branches agent en échec pour quota (« Deployment rate limited — retry in 24 hours »), sans rapport avec le code.

## 2. Baseline des tests

| Commande | Résultat | Détail |
|---|---|---|
| `python -m compileall -q app tests` (backend) | OK | Aucune erreur de syntaxe |
| `ENVIRONMENT=development ENABLE_DEV_AUTH=true python -m unittest discover -s tests` (main) | KO partiel | **94 tests, 2 échecs, 1 skip**. Les 2 échecs sont `test_mobile_releases_and_apk` : APK de release signé absent de l'arbre (`storage/apk/monty-immo-v1.0.apk`) |
| `npm test` (Firestore) | Non exécuté | Dépendances npm absentes, Java/émulateur Firestore indisponibles ; délégué à QA-PERFORMANCE |
| `npm ci && npm run typecheck && npm run build` (frontend) | Non exécuté | `node_modules` absent ; install lourde, délégué à QA-PERFORMANCE |
| `gradle :app:testDebugUnitTest` | Non exécuté | Java absent ; délégué à QA-PERFORMANCE |
| `flutter analyze / flutter test` | Non exécuté | SDK Flutter absent localement ; la CI de PR #4 est verte sur ces jobs |
| `docs/agents/verify_integration_state.sh` | OK | Vérifications documentaires : 0 échec bloquant, avertissements attendus (template divergent, têtes Alembic multiples) |

Baseline de référence pour la non-régression backend : **94 tests, 2 échecs environnementaux connus, 1 skip**.

## 3. Modifications

`git diff --stat origin/main...HEAD` (état avant ajout de ce rapport) :

```
 .github/pull_request_template.md        |  39 ++++++++++++++++++++++++++++++++++
 docs/agent-reports/.gitkeep             |   0
 docs/agents/CHARTE_INTEGRATION.md       |  46 ++++++++++++++++++++++++++++++++++++++++
 docs/agents/COORDINATION.md             |  41 +++++++++++++++++++++++++++++++++
 docs/agents/INTEGRATION_STATUS.md       | 244 ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++
 docs/agents/RAPPORT_PREUVES_TEMPLATE.md |  41 +++++++++++++++++++++++++++++++++++
 docs/agents/verify_integration_state.sh | 130 +++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++
 7 files changed, 541 insertions(+)
```

> Ce diffstat est celui du commit de documentation qui précède l'ajout de ce rapport.
> Le rapport lui-même ajoute un fichier ; le stat complet final est fourni dans le message de livraison et vérifiable par `git diff --stat origin/main...HEAD`.


Fichiers ajoutés ou modifiés :

- `docs/agents/INTEGRATION_STATUS.md` — carte d'ownership, matrice des branches, cartographie des PR, conflits, dépendances de migrations, ordre d'intégration.
- `docs/agents/RAPPORT_PREUVES_TEMPLATE.md` — version canonique générique (titre et champ agent neutralisés).
- `docs/agents/verify_integration_state.sh` — vérifications documentaires reproductibles.
- `.github/pull_request_template.md` — modèle de description de PR avec preuves, sécurité et ordre de fusion.
- `docs/agent-reports/INTEGRATION.md` — le présent rapport.

Aucun fichier de code, aucune migration, aucun fichier d'un autre agent n'a été modifié.

## 4. Commandes exécutées et preuves

### 4.1 Inspection de la branche et des refs

```
$ git branch --show-current
agent/integration-orchestration

$ git rev-parse origin/main
341a4816e8fde1bc9e481758b6adf59f0b288ddd

$ git ls-remote --heads origin | wc -l
49
```

### 4.2 Matrice des six branches agent

```
$ for b in agent/security-rls-auth agent/backend-api-storage agent/flutter-multiplatform \
           agent/crm-real-estate agent/qa-performance agent/integration-orchestration; do
    echo "$b tip=$(git rev-parse --short origin/$b) parent=$(git rev-parse --short origin/$b^) \
          ahead=$(git rev-list --count origin/main..origin/$b)"
  done
agent/security-rls-auth       tip=04acb1f parent=341a481 ahead=1
agent/backend-api-storage     tip=59af6a8 parent=341a481 ahead=1
agent/flutter-multiplatform   tip=ce04563 parent=b808623 ahead=42
agent/crm-real-estate         tip=7648468 parent=341a481 ahead=1
agent/qa-performance          tip=6b3b5b8 parent=341a481 ahead=1
agent/integration-orchestration tip=67c91c2 parent=341a481 ahead=1 (avant ce rapport)
```

### 4.3 Détection des doublons

```
$ for f in docs/agent-reports/.gitkeep docs/agents/COORDINATION.md \
           docs/agents/RAPPORT_PREUVES_TEMPLATE.md; do
    echo "=== $f ==="
    for b in <les 6 branches>; do printf '%s %s\n' "$b" "$(git rev-parse origin/$b:$f)"; done
  done
docs/agent-reports/.gitkeep  -> e69de29bb2d1d6434b8b29ae775ad8c2e48c5391 (6/6 identiques)
docs/agents/COORDINATION.md  -> 0e25831bc50f46ae4c408b810b81d3eca7dc77f3 (6/6 identiques)
docs/agents/RAPPORT_PREUVES_TEMPLATE.md -> 6 blobs différents
```

### 4.4 Conflits entre branches agent (`git merge-tree`)

```
$ git merge-tree --write-tree --messages origin/agent/security-rls-auth \
    origin/agent/backend-api-storage
Auto-merging docs/agents/RAPPORT_PREUVES_TEMPLATE.md
CONFLICT (add/add): Merge conflict in docs/agents/RAPPORT_PREUVES_TEMPLATE.md
rc=1
```

Toutes les paires testées échouent sur ce même fichier. `COORDINATION.md` et `.gitkeep`, identiques, sont auto-résolus.

### 4.5 Conflits PR #4 vs piles de code

```
$ git merge-tree --write-tree --messages \
    origin/migration/flutter-multiplatform-2026-11 \
    origin/security/firebase-role-resolution
CONFLICT (content): app/src/main/java/com/example/ui/auth/AuthScreen.kt
CONFLICT (content): monty-saas/backend/app/api/v1/router.py
CONFLICT (content): monty-saas/backend/requirements.txt
CONFLICT (content): monty-saas/backend/tests/test_mobile_releases_and_apk.py
CONFLICT (content): monty-saas/backend/tests/test_v3_orchestrator_ademe_storage_redis.py
rc=1
```

### 4.6 Dépendances de migrations Alembic

Deux révisions filles distinctes partagent `down_revision = 0012_v3_orchestrator_and_seller_orders` :

```
0013_brand_advertising                 (famille A, 9 migrations jusqu'à 0021_signed_rls_context)
0013_rls_hardening_service_sessions    (famille B, puis 0014_mobile_release_object_key)
```

Conséquence : `alembic heads` renverra plusieurs têtes si les deux familles sont fusionnées sans renumérotation.

### 4.7 Vérification sécurité

Balayage statique des diffs de toutes les PR ouvertes sur `USING (true)`, `WITH CHECK (true)`, `SECURITY DEFINER`, `verify=False`, `skipTest`, `allow_origins=["*"]`, secrets en dur, `check_revoked=False`, `curl|bash`.

- Six branches agent : aucune régression de sécurité introduite ; cinq branches strictement documentaires.
- PR #4 : renforce l'échange Firebase (SDK Admin, `aud`/`iss`/`exp`, e-mail vérifié, rôle lu en base) ; point résiduel documenté `check_revoked=False`.
- PR #11 à #17 : occurrences liées au durcissement RLS, aux tests ou à la documentation ; aucun affaiblissement ajouté.
- PR #20/#21 : secret uniquement dans un test ; aucun contournement d'authentification.
- Aucun secret de production, aucune clé privée, aucune donnée personnelle ajoutés.

### 4.8 Tests de la branche FLUTTER (candidate PR #4)

Un worktree temporaire détaché sur `origin/agent/flutter-multiplatform` a été créé, puis :

```
$ ENVIRONMENT=development ENABLE_DEV_AUTH=true python -m unittest discover -s tests
Ran 102 tests in 4.158s
OK
```

Cette branche supprime les 2 échecs APK de la baseline et ajoute 8 tests. Aucun fichier du worktree temporaire n'a été commité.

### 4.9 Vérifications documentaires finales

```
$ ./docs/agents/verify_integration_state.sh
PASS  branche courante = agent/integration-orchestration
PASS  référence origin/main = 341a481
PASS  main local aligné sur origin/main (aucun commit local sur main)
PASS  branche présente : origin/agent/security-rls-auth (04acb1f)
PASS  branche présente : origin/agent/backend-api-storage (59af6a8)
PASS  branche présente : origin/agent/flutter-multiplatform (ce04563)
PASS  branche présente : origin/agent/crm-real-estate (7648468)
PASS  branche présente : origin/agent/qa-performance (6b3b5b8)
PASS  branche présente : origin/agent/integration-orchestration
PASS  tous les fichiers modifiés sont dans le périmètre autorisé
PASS  PR #4 est un ancêtre de agent/flutter-multiplatform (branche = PR4 + commit docs)
PASS  doublon identique : docs/agent-reports/.gitkeep (6 branches)
PASS  doublon identique : docs/agents/COORDINATION.md (6 branches)
WARN  doublon divergent : docs/agents/RAPPORT_PREUVES_TEMPLATE.md (6 branches, 6 variantes) → conflit probable
WARN  plusieurs révisions filles pour 0012_v3_orchestrator_and_seller_orders:
      0013_brand_advertising 0013_rls_hardening_service_sessions → têtes Alembic multiples
RÉSULTAT : OK (2 avertissements, 0 échec bloquant)
```

### 4.10 Ouverture de la PR en brouillon

```
$ POST /repos/alexandredmingues-cloud/Apps-MAI/pulls
HTTP=201
number=22 draft=True
html_url=https://github.com/alexandredmingues-cloud/Apps-MAI/pull/22
```

Aucune fusion n'a été demandée ni effectuée.

## 5. Tests finaux

| Commande | Résultat | Nombre OK/KO |
|---|---|---|
| `bash -n docs/agents/verify_integration_state.sh` | OK | Syntaxe valide |
| `./docs/agents/verify_integration_state.sh` | OK | 0 échec bloquant, 2 avertissements attendus |
| `python -m compileall -q app tests` (backend, inchangé) | OK | 0 erreur |
| `python -m unittest discover -s tests` (backend, inchangé) | KO partiel préexistant | 91 OK, 2 KO, 1 skip — identique à la baseline |
| `python -m unittest discover -s tests` (FLUTTER / PR #4) | OK | 102 OK |

Aucune régression n'est introduite par cette branche : elle ne touche aucun fichier de code. Les 2 KO backend sont environnementaux (artefact APK signé absent) et antérieurs à la mission.

## 6. Risques et limites

- **Conflit documentaire garanti** : les six branches ont chacune une variante de `RAPPORT_PREUVES_TEMPLATE.md`. La Phase 0 doit être fusionnée en premier, puis les agents doivent retirer ce fichier de leur diff.
- **PR #4 intouchable mais conflictuelle** : elle chevauche `router.py`, `AuthScreen.kt`, `requirements.txt` et des tests avec les piles #20/#21. Un arbitrage de Manus est indispensable.
- **Migrations Alembic** : deux familles `0013` distinctes créent des têtes multiples. Une renumérotation est obligatoire avant toute fusion conjointe.
- **PR #2 obsolète** : sa base `audit/production-readiness-2026-11` n'est plus un ancêtre de son head ; rebase requis.
- **PR #11** : base non-`main` (`fix/stripe-webhooks-integration-2026-11-28`) sans PR ouverte ; retarget/rebase requis.
- **Vercel** : quota de déploiement épuisé sur le compte ; les statuts rouges ne reflètent pas le code. Ne pas interpréter comme un échec de tests.
- **Tests non exécutés localement** : Firestore, Next.js, Android, Flutter (outils absents). La CI de PR #4 est verte sur Flutter/Android/backend/frontend ; la CI générale ne se déclenche que sur `main`/`develop` ou PR vers ces branches.
- **Périmètre** : INTEGRATION ne peut ni corriger ni fusionner les branches des autres agents ; toute correction de code doit être déléguée.

## 7. PR candidate — PR #22 ouverte en brouillon

La PR **#22** a été ouverte en brouillon : https://github.com/alexandredmingues-cloud/Apps-MAI/pull/22

**Titre** : `docs(integration): cartographie des branches, ordre d'intégration et modèle de PR`

**Corps** :

> Corps initial de la PR #22, conservé pour l'historique. **État courant : section 10.**

```markdown
Cette PR a été créée par un agent IA (OpenHands) pour le compte de l'agent INTEGRATION, sous la coordination de Manus.

## Résumé

Cartographie les six branches agent et les 14 PR ouvertes existantes, détecte les doublons et conflits, documente les dépendances de migrations Alembic, vérifie l'absence de régression de sécurité et propose un ordre d'intégration minimal. Prépare aussi le modèle de description de PR.

## Périmètre

- Agent propriétaire : INTEGRATION
- Branche : `agent/integration-orchestration`
- Base : `main` (`341a481`)
- Fichiers : `docs/agents/**`, `docs/agent-reports/**`, `.github/pull_request_template.md`
- Aucun code, aucune migration, aucun fichier d'un autre agent
- Aucune fusion, aucun déploiement, PR #4 non modifiée

## Constats principaux

- Les cinq branches agent hors FLUTTER ne contiennent qu'un commit documentaire.
- `agent/flutter-multiplatform` = PR #4 (`b808623`) + 1 commit documentaire : ne pas ouvrir de PR séparée.
- Les six branches ajoutent chacune une variante de `RAPPORT_PREUVES_TEMPLATE.md` → conflit add/add garanti.
- Deux familles de migrations (`0013_brand_advertising` et `0013_rls_hardening_service_sessions`) partagent `down_revision = 0012` → têtes Alembic multiples.
- PR #4 entre en conflit avec #20/#21 sur `router.py`, `AuthScreen.kt`, `requirements.txt` et des tests.
- Aucune régression de sécurité détectée ; les statuts Vercel rouges sont dus à un quota.

## Preuves

| Commande | Résultat |
|---|---|
| `./docs/agents/verify_integration_state.sh` | OK, 0 échec bloquant, 2 avertissements attendus |
| `git merge-tree` paires agent | Conflit unique sur `RAPPORT_PREUVES_TEMPLATE.md` |
| Backend `unittest` sur FLUTTER | 102 tests OK |
| Backend `unittest` sur `main` | 91 OK, 2 KO préexistants (APK absent), 1 skip |

## Ordre d'intégration recommandé

1. Cette PR (Phase 0), puis rebase des cinq autres branches docs.
2. Décision Manus sur PR #4 ; pas de PR FLUTTER séparée avant sa fusion.
3. #20 → #21, puis arbitrage PR #4 ↔ #20/#21.
4. #11 → #12 → #13 → #15/#16/#17, après renumérotation d'une des familles de migrations.
5. #1/#2/#5/#6/#19 après rebase et validation.

## Hors périmètre

Aucune fusion, aucun déploiement, aucune modification de `main` ni de PR #4.
```

## 8. Historique des blocages (première analyse)

- [ ] **Décision 1 — PR #4** : qui rebase `migration/flutter-multiplatform-2026-11` et dans quel ordre par rapport à #20/#21 ? INTEGRATION ne peut pas modifier PR #4. Sans décision, les deux piles restent conflictuelles sur `router.py`, `AuthScreen.kt`, `requirements.txt` et les tests.
- [ ] **Décision 2 — Migrations** : BACKEND doit choisir la famille qui conserve `0013`–`0021` et faire renuméroter l'autre. Sinon `alembic heads` retournera plusieurs têtes.
- [ ] **Décision 3 — Template de rapport** : valider la version canonique générique et demander aux cinq agents de retirer `RAPPORT_PREUVES_TEMPLATE.md` de leur diff après la Phase 0.
- [ ] **Blocage — PR #11** : sa base `fix/stripe-webhooks-integration-2026-11-28` n'a pas de PR ouverte vers `main`; il faut la retargeter ou fusionner sa base.
- [ ] **Blocage — PR #2** : base devenue obsolète (non-ancêtre du head) ; rebase requis avant toute fusion.
- [ ] **Blocage — Quota Vercel** : les statuts de commit sont rouges par rate limit, pas par échec de code. Prévoir un re-run après 24 h ou désactiver le déploiement automatique des branches agent.
- [ ] **Blocage — Tests locaux incomplets** : Flutter, Firestore, Next.js et Android ne peuvent pas être exécutés ici (SDK/Java/dépendances absents). QA-PERFORMANCE ou la CI doivent fournir la validation finale.
- [x] **PR de cette branche** : PR **#22** ouverte en brouillon, sans fusion. Aucune action requise, sinon la revue et la décision de Manus.


## 9. Rafraîchissement n°5 — 2026-11-29

> **Section historique.** Elle décrit l'état avant les commits `7a9a981`, `bfdf996` et les alignements de template. L'état courant et la répétition de fusion sont en **section 10**.

### 9.1 Contexte vérifié

- `main` toujours à `341a4816e8fde1bc9e481758b6adf59f0b288ddd`.
- PR #4 toujours en brouillon, head `b808623`, non modifiée.
- 45 branches distantes, 20 PR ouvertes, toutes en brouillon sauf #1 et #2.
- Les cinq agents ont livré du code et une PR ; FLUTTER a ouvert #27 empilée sur PR #4.
- Deux nouveaux commits sont arrivés pendant l'analyse : BACKEND `e736179` et CRM `6505ce9`.
- Puis SECURITY `5e26ad2` (tests d'isolation + revue P1) et FLUTTER `88773b6` (réseau/session/accessibilité) ont été intégrés.
- Enfin QA `e977478` (tests frontend, validation P1 sur `e736179`, relance complète) a été intégré.

### 9.2 Matrice des branches agent

| Agent | Tip | Commits devant `main` | Fichiers | Diffstat | PR | Tests locaux |
|---|---|---|---|---|---|---|
| SECURITY | `5e26ad2` | 3 | 12 | +1908 / -19 | #23 | 120 tests : 118 OK, 2 KO APK, 1 skip |
| BACKEND | `e736179` | 4 | 26 | +1607 / -90 | #24 | 139 OK, 3 skip |
| FLUTTER | `88773b6` | 46 (41 PR #4 + 5) | 140 | +11633 / -164 | #27 (base PR #4) | Backend 102 OK ; CI Flutter en cours |
| CRM-REAL-ESTATE | `6505ce9` | 7 | 16 | +1408 / -74 | #25 | 118 tests : 115 OK, 2 KO APK, 1 skip |
| QA-PERFORMANCE | `e977478` | 10 | 16 | +4095 / -464 | #26 | 102 backend : 1 KO P1, 1 skip, 1 xfail ; frontend 38 OK ; Firestore 10/10 ; Android 15/15 |
| INTEGRATION | `0cb4b20` + ce rapport | 7 | 8 | +1058 / -0 (à `0cb4b20`) | #22 | Vérifications documentaires OK |

### 9.3 Nouvelles PR #23 à #27

| PR | Head | Base | Commits | Fichiers / diff | Observation |
|---|---|---|---|---|---|
| #23 | `agent/security-rls-auth` | `main` | 3 | 12 / +1908/-19 | Durcissement Firestore, RBAC, JWT, SSRF, RLS proposées |
| #24 | `agent/backend-api-storage` | `main` | 4 | 26 / +1607/-90 | Migrations, RLS, stockage, workers, P1 |
| #25 | `agent/crm-real-estate` | `main` | 7 | 16 / +1408/-74 | Matching, CRM, marketplace, E2E |
| #26 | `agent/qa-performance` | `main` | 10 | 16 / +4095/-464 | Baseline, tests perf, CI, frontend vitest |
| #27 | `agent/flutter-multiplatform` | `migration/flutter-multiplatform-2026-11` | 5 | 122 / +9929/-493 | **Empilée sur PR #4** |

### 9.4 Conflits constatés (`git merge-tree`)

- **Toutes les paires agent** : `docs/agents/RAPPORT_PREUVES_TEMPLATE.md` (6 variantes).
- **BACKEND + FLUTTER** : `app/api/v1/router.py` et `tests/test_mobile_releases_and_apk.py`.
- **BACKEND + QA** : `tests/test_mobile_releases_and_apk.py`.
- **FLUTTER + QA** : `test_mobile_releases_and_apk.py` et `test_v3_orchestrator_ademe_storage_redis.py`.
- **BACKEND #24 + PR #21** : `app/api/v1/router.py`, `app/core/storage.py`, `app/db/postgres_interconnections_repository.py`, `app/domain/interconnections_service.py`, `tests/test_mobile_releases_and_apk.py`.
- **QA #26 + PR #21** : `.github/workflows/monty-ci.yml`, `test_mobile_releases_and_apk.py`, `test_v3_orchestrator_ademe_storage_redis.py`.
- **SECURITY #23 + PR #21** : `app/core/rbac.py`, `app/domain/auth_and_billing.py`.
- **CRM #25 + PR #21** : aucun conflit.
- **PR #4 + #20/#21** : `AuthScreen.kt`, `router.py`, `requirements.txt` et tests.

### 9.5 Migrations : trois familles et un renommage structurant

```
A : 0012_v3_orchestrator_and_seller_orders → 0013_brand_advertising → … → 0021_signed_rls_context
B : 0012_v3_orchestrator_and_seller_orders → 0013_rls_hardening_service_sessions → 0014_mobile_release_object_key
C : 0012_v3_seller_orders (renommé) → 0015_harden_functions
```

- Trois familles post-`0012` ⇒ têtes Alembic multiples si elles sont fusionnées sans renumérotation.
- BACKEND #24 renomme `0012` en `0012_v3_seller_orders` ; les familles A et B référencent l'ancien identifiant et deviendront introuvables si #24 passe avant elles sans rebase.
- `0015_harden_functions` a un `down_revision` dynamique : `0014_rls_hardening` si présent, sinon `0013_brand_advertising`, sinon `0012_v3_seller_orders`. Il ne gère pas la famille B.
- Le renommage corrige la limite `alembic_version.version_num VARCHAR(32)` pour `0008`, `0009`, `0010`, `0012`.
- Recommandation : #24 en premier, puis B renumérotée `0016`/`0017`, puis A renumérotée `0018`–`0026`, avec un test `alembic heads` sur l'union des familles.

### 9.6 Sécurité

- Aucun secret de production ajouté ; les occurrences sont des secrets de test.
- SECURITY #23 durcit Firestore/RBAC/JWT/SSRF.
- BACKEND #24 introduit une élévation contrôlée `app.current_role='SUPER_ADMIN'` dans des fonctions `SECURITY DEFINER` : revue SECURITY obligatoire.
- FLUTTER #27 conserve `check_revoked=False` et un fallback mémoire du stockage sécurisé, sans écriture en clair ; pas de `usesCleartextTraffic`.
- **Auth Firebase — FAIL partiel dans #24** : le 500 `MontyRole.ADMIN_STAFF` est corrigé, mais SECURITY `5e26ad2` démontre que l'escalade `advisor`→`DIRECTOR`/`ADMIN`, le spoofing d'`agency_id` et le fail-open quand `firebase_project_id` est vide subsistent. #21 ne ferme que le fail-open et l'agence issue des claims, pas le plafonnement `advisor`. #23 fournit `resolve_firebase_role` et `docs/security/RLS_PROPOSALS.sql` ; #21/PR #4 doivent intégrer ce helper et vérifier l'appartenance `ACTIVE`. QA #26 ne couvre que le 500.
- Les statuts Vercel rouges restent un quota de déploiement, pas un échec de code.

### 9.7 Tests exécutés par INTEGRATION

```
$ python -m compileall -q app tests   # sur chaque branche
OK

$ python -m unittest discover -s tests
SECURITY        : Ran 120 tests — failures=2, skipped=1   (2 KO APK préexistants)
BACKEND         : Ran 139 tests — OK (skipped=3)
CRM             : Ran 118 tests — failures=2, skipped=1   (2 KO APK préexistants)
QA              : 102 backend — errors=1, skipped=1, expected failures=1
                  AttributeError: MontyRole.ADMIN_STAFF (500 corrigé dans #24)
                  frontend vitest 38/38 OK ; Firestore 10/10 ; Android 15/15
FLUTTER         : Ran 102 tests — OK
INTEGRATION     : Ran 94 tests  — failures=2, skipped=1   (2 KO APK préexistants)
```

`./docs/agents/verify_integration_state.sh` : OK, 0 échec bloquant, 15 avertissements attendus (template divergent, `router.py` et tests APK partagés, préfixes Alembic 0008–0015 réutilisés, familles A/B/C).

### 9.8 Template canonique et ordre actualisé

Le template `docs/agents/RAPPORT_PREUVES_TEMPLATE.md` est passé en **version canonique 2026-11-29** : identité, baseline, diffstat, commandes, tests finaux, sécurité, risques, blocages, PR candidate. Les agents doivent copier son contenu dans `docs/agent-reports/<AGENT>.md` et retirer leur copie du template après la Phase 0.

Ordre recommandé :

```
#22 (docs)
→ #24 (migrations/backend, P1)
→ #21 (auth Firebase, B renumérotée 0016/0017)
→ #26 (QA, rebasée)
→ #23 (SECURITY, rebasée, arbitrage auth)
→ #25 (CRM)
→ #11 → #12 → #13 → #15/#16/#17 (famille A renumérotée 0018–0026)
→ PR #4 (décision Manus) → #27 (FLUTTER)
→ #1 / #2 / #5 / #6 / #19
```

## 10. Rafraîchissement n°6 — répétition de fusion et CI réelle

### 10.1 État vérifié

- `main` = `341a4816e8fde1bc9e481758b6adf59f0b288ddd`, inchangé.
- PR #4 = `aed6a55`, toujours brouillon, **non modifiée par INTEGRATION**. Elle a reçu 6 commits `chore(claude)` depuis `b808623`.
- Template `docs/agents/RAPPORT_PREUVES_TEMPLATE.md` : **même blob sur les 6 branches**, `fdbe36325b0635986a5ec3b292ffca0b09587356`. Le conflit add/add est neutralisé.
- Tips agent :

| Agent | Tip | Commits devant `main` | Fichiers | Diffstat | PR |
|---|---|---|---|---|---|
| SECURITY | `cc79d4f` | 5 | 12 | +2037 / -19 | #23 |
| BACKEND | `bfdf996` | 6 | 28 | +2074 / -105 | #24 |
| FLUTTER | `070ad2a` | 47 | 140 | +11667 / -164 | #27 |
| CRM | `ef489da` | 8 | 16 | +1442 / -74 | #25 |
| QA | `94ce02c` | 11 | 16 | +4129 / -464 | #26 |
| INTEGRATION | `HEAD` | — | 10 | +1756 / -0 | #22 |

- `7a9a981` (BACKEND) ferme la faille P1 : `advisor`→`AGENT` max, agence issue des `ACTIVE` memberships, spoof → 403, projet vide → 503, `aud`/`iss` stricts.
- SECURITY `4a24914` re-audite `7a9a981` : **PASS 5/5**. `cc79d4f` aligne ensuite le template.
- BACKEND `bfdf996` aligne le template après `7a9a981`.

### 10.2 Répétition de fusion

Branche locale créée depuis `main`, **jamais poussée** :

```bash
git worktree add -b rehearsal/integration-2026-11-29 /tmp/rehearsal-integration origin/main
# HEAD = 341a481

git merge --no-ff origin/agent/integration-orchestration   # 849325d
git merge --no-ff origin/agent/backend-api-storage          # 80b977f
git merge --no-ff origin/agent/security-rls-auth            # 992acc0
git merge --no-ff origin/agent/crm-real-estate              # fa2b5d0
git merge --no-ff --no-commit origin/agent/qa-performance   # CONFLITS
```

Résultat des quatre premières fusions : **propres**, aucun conflit. Les commits de répétition sont locaux et ne seront pas poussés.

### 10.3 Conflits #26 et résolution proposée

```text
CONFLICT (content): Merge conflict in monty-saas/backend/tests/test_mobile_releases_and_apk.py
CONFLICT (content): Merge conflict in monty-saas/backend/tests/test_v3_orchestrator_ademe_storage_redis.py
```

Résolution temporaire appliquée dans le worktree de répétition :

- `test_mobile_releases_and_apk.py` : prendre la version **QA #26** (APK synthétique signé, `MONTY_APK_PATH`, skip propre si l'artefact réel manque). Elle remplace le `skipUnless` de #24 et supprime la dépendance au binaire non versionné.
- `test_v3_orchestrator_ademe_storage_redis.py` : prendre la version **BACKEND #24** (helper `_resolve_firebase_role`, `iss`, fail-closed). Le test QA `test_firebase_exchange_role_escalation_fail_closed` est **retiré** :
  - il attend `advisor`→`DIRECTOR`, alors que #24/SECURITY imposent `AGENT` ;
  - il appelle `exchange_firebase_session` sans dépendance base, alors que #24 vérifie les memberships `ACTIVE`.
- #24 fournit déjà `tests/test_firebase_exchange_role_escalation.py` (22 cas) : la couverture est conservée.

Après résolution, commit de répétition `82d3fdb`, puis :

```text
Ran 219 tests in 23.038s
OK (skipped=1, expected failures=1)
```

### 10.4 Conflits #27

#27 n'a **pas** été fusionnée : sa base est PR #4, que INTEGRATION ne doit pas toucher. `git merge-tree` contre l'état de répétition donne :

```text
monty-saas/backend/app/api/v1/router.py
monty-saas/backend/tests/test_mobile_releases_and_apk.py
monty-saas/backend/tests/test_v3_orchestrator_ademe_storage_redis.py
```

Divergence avec PR #4 mise à jour :

```text
$ git rev-list --left-right --count origin/migration/flutter-multiplatform-2026-11...origin/agent/flutter-multiplatform
6       6
```

#27 doit être rebasée sur `aed6a55` avant toute fusion. Ses checks CI actuels sont verts (`iOS source and dependency check`, `Flutter analyze, test, Android and Web`), mais cela ne prouve pas l'intégration à `main`.

### 10.5 Matrice de conflits actualisée

| Paire | Fichiers en conflit |
|---|---|
| BACKEND + FLUTTER | `app/api/v1/router.py`, `tests/test_mobile_releases_and_apk.py`, `tests/test_v3_orchestrator_ademe_storage_redis.py` |
| BACKEND + QA | `tests/test_mobile_releases_and_apk.py`, `tests/test_v3_orchestrator_ademe_storage_redis.py` |
| FLUTTER + QA | `tests/test_mobile_releases_and_apk.py`, `tests/test_v3_orchestrator_ademe_storage_redis.py` |
| SECURITY + BACKEND / CRM / QA / FLUTTER | Aucun |
| CRM + BACKEND / QA / FLUTTER | Aucun |
| INTEGRATION + toutes | Aucun (template identique) |
| #24 + #21 | `router.py`, `app/core/storage.py`, `postgres_interconnections_repository.py`, `interconnections_service.py`, `test_mobile_releases_and_apk.py`, `test_v3_orchestrator_ademe_storage_redis.py` |
| #23 + #21 | `app/core/rbac.py`, `app/domain/auth_and_billing.py` |
| #27 + état de répétition | `router.py`, `test_mobile_releases_and_apk.py`, `test_v3_orchestrator_ademe_storage_redis.py` |

### 10.6 Tests locaux après les nouveaux commits

```text
SECURITY        : Ran 120 tests — failures=2, skipped=1   (2 KO APK préexistants)
BACKEND         : Ran 160 tests — OK (skipped=2)
CRM             : Ran 118 tests — failures=2, skipped=1   (2 KO APK préexistants)
QA              : Ran 104 tests — errors=1, skipped=1, expected failures=1
                  AttributeError: MontyRole.ADMIN_STAFF (P1 absent de la branche QA)
FLUTTER         : backend 102 OK ; CI Flutter verte
INTEGRATION     : Ran 94 tests — failures=2, skipped=1   (2 KO APK préexistants)
RÉPÉTITION      : Ran 219 tests — OK (skipped=1, expected failures=1)
```

Commandes :

```bash
cd monty-saas/backend
ENVIRONMENT=development ENABLE_DEV_AUTH=true python -m unittest discover -s tests
```

Les dépendances backend (`fastapi`, `httpx`, `sqlalchemy`) ont été installées depuis `requirements.txt` pour rejouer les suites ; sans elles, les tests #24/#23 échouent à l'import, ce qui n'est pas un échec du code.

### 10.7 Échecs CI expliqués

| Branche | Backend | Android | Cause d'isolation |
|---|---|---|---|
| #22 | KO | KO | 2 tests APK (artefact absent) + `default_web_client_id` |
| #23 | KO | KO | 2 tests APK + `default_web_client_id` |
| #24 | OK | KO | `default_web_client_id` seulement |
| #25 | KO | KO | 2 tests APK + `default_web_client_id` |
| #26 | KO | OK | P1 `ADMIN_STAFF` ; #26 apporte le stub Android |
| #27 | — | — | Flutter/iOS verts |

Détails :

- `test_admin_upload_publish_recommend_and_download_counter` et `test_staged_production_apk_is_present_signed_and_verifiable` échouent car `monty-saas/backend/storage/apk/monty-immo-v1.0.apk` n'est pas versionné. #24 ajoute un skip ; #26 synthétise un APK signé.
- #26 échoue sur `test_firebase_exchange_role_escalation_fail_closed` : `AttributeError: MontyRole.ADMIN_STAFF` dans `router.py` de `main`. Le correctif est dans #24, pas dans #26.
- Android échoue sur `Unresolved reference 'default_web_client_id'` : `AuthScreen.kt` lit une ressource générée par le plugin Google Services depuis `app/google-services.json`, non versionné. #26 ajoute un stub CI sans clé réelle, Java 21 et le SDK 36 ; #22/#23/#24/#25 ne l'ont pas.
- #27 est verte sur ses deux workflows Flutter, mais elle est empilée sur une base PR #4 obsolète.

### 10.8 Ordre corrigé

```text
#22 (docs)
→ #24 (BACKEND : auth 7a9a981 + migrations 0015)
→ #23 (SECURITY : RLS/JWT/SSRF)
→ #26 (QA rebasée, APK synthétique, test auth obsolète retiré)
→ #25 (CRM)
→ PR #4 (décision Manus) → rebase #27 sur aed6a55 → #27
→ #20/#21 famille B renumérotée 0016/0017 (apports uniques seulement)
→ #11 → #12 → #13 → #15/#16/#17 famille A renumérotée 0018–0026
→ #1 / #2 / #5 / #6 / #19
```

## 11. Audit indépendant du 2026-11-30 — 0025–0028, CI exact-HEAD et fonctionnalités

Rapports complets :

- [`MIGRATIONS_0025_0028_AUDIT.md`](MIGRATIONS_0025_0028_AUDIT.md)
- [`FEATURE_INVENTORY.md`](FEATURE_INVENTORY.md)

### 11.1 CI exact-HEAD

- HEAD : `integration/firebase-rls-2026-11-29` @ `4138435` (PR #40, brouillon).
- Run `46333079829` : Backend, Firestore, Frontend, Android et Vercel **`success`**.
- Rejeu local : **338 tests backend OK** sur PostgreSQL 17.12 ; **13/13 Firestore émulateur** ; frontend `typecheck` + `lint` + `build` OK.
- Android non rejoué localement (Gradle/SDK absents) ; le job CI fait foi.

### 11.2 Distinction CI / recette Firebase réelle

- Firestore CI = **émulateur** `demo-no-project`, pas un projet Firebase réel.
- Android CI = `testDebugUnitTest` avec `google-services.json` **stub** ; pas de device, pas d'Auth Firebase réelle.
- Backend CI = tests automatisés, pas de jeton Firebase réel ni de Stripe/data.gouv/ADEME/DVF réel.
- **La CI verte ne constitue donc pas une recette Firebase.** Elle prouve la compilation et les tests automatisés, pas le fonctionnement en conditions réelles.

### 11.3 Audit 0025–0028

| Élément | Résultat |
|---|---|
| Chaîne Alembic | Une seule tête `0028_mobile_version_unique` ; upgrade/downgrade rc=0. |
| 0025 | 12 tables `FORCE RLS` ; policy marketplace anonyme testée : publiée visible, brouillon masqué. |
| 0026 SQL | Fonctions `SECURITY DEFINER` owner `monty_auth`, ACL minimales ; échange/validation testés en isolation. |
| 0026 runtime | **Aucun appel** dans `app/` ; `get_current_tenant` accepte un JWT pour un utilisateur/agence inexistants. |
| 0027 | Colonne/backfill présents, mais **non lus/écrits** par le runtime ; nouvelles lignes `object_key=''`. |
| 0028 | Index unique OK ; `upsert_mobile_release` ne gère que `ON CONFLICT (id)` ; doublon package/version non traduit en 409. |
| Downgrade | `downgrade 0024` rc=0 mais laisse policy/FORCE RLS 0025 et colonne 0027 ; ce n'est pas une restauration. |

Preuves clés :

```text
# 0025
anonymous_published_visible = 1
anonymous_draft_hidden      = 0

# 0026 : jeton pour un utilisateur inexistant
get_current_tenant(...) → 00000000-... / 00000000-... / AGENT

# 0027 : insert sans object_key
object_key = ''

# 0028 : doublon
ERROR: duplicate key value violates unique constraint
       "uq_mobile_app_releases_package_version"
```

### 11.4 Inventaire fonctionnel

- **CRM** : opérationnel connecté ; fallback local seedé ; repository PostgreSQL CRM sans test d'intégration dédié.
- **Estimation** : moteur + référentiels opérationnels ; **le moteur ne lit pas le cache DVF PostgreSQL** ; estimation DVF live non prouvée.
- **Chatbot** : mode outils hors ligne opérationnel ; LLM réel non recetté ; mobile Firebase AI Logic non recetté.
- **Copropriété** : RNIC/data.gouv + Pass Stripe codés ; tests mockés ; non recetté en réel.
- **Portail particulier** : favoris/inscriptions/annonces partiels ; documents = métadonnées + URL signée, l'UI n'envoie pas le binaire ; mobile Firestore non recetté.

### 11.5 Constat annexe

`app/core/rbac.py` contient deux définitions de `ROLE_RANK` (lignes 45 et 190) et de `can_assign_role` (lignes 64 et 209). La seconde écrase la première ; les rangs et la règle co-DIRECTOR diffèrent. À nettoyer par SECURITY/BACKEND.

### 11.6 CI de la branche de coordination

La branche `agent/integration-orchestration` est **documentaire** et part de `main` ; sa CI n'est donc pas la CI de convergence :

- Backend : **94 tests, 2 échecs APK connus** (`storage/apk/monty-immo-v1.0.apk` absent) + 1 skip.
- Android : échec `default_web_client_id` (stub `google-services.json` absent de `main`).
- Frontend : OK.
- Vercel : OK.

Ces deux échecs sont la baseline de `main`, pas une régression des rapports. Les corriger exigerait de modifier du code applicatif hors périmètre INTEGRATION. La CI **verte de référence** reste celle de `4138435` (PR #40), pas celle de cette branche de coordination.

## 12. Traçabilité de la mission GitHub #42

Source consultée : [issue #42 — MISSION PRIORITAIRE](https://github.com/alexandredmingues-cloud/Apps-MAI/issues/42) (2026-11-30).

| Livrable attendu | État | Preuve / limite |
|---|---|---|
| A. État daté, SHA de base et HEAD par PR | Partiel | Matrice §10 ; SHA de base de chaque PR non figés. |
| B. Matrice PR / dépendances / doublons / conflits / ordre | Couvert | `INTEGRATION_STATUS.md` §3–§8. |
| C. Rapport sécurité avec scénarios et verdicts | Partiel | RLS 0025, 0026, 0027/0028, échange Firebase ; Stripe/RNIC/stockage/secrets non recettés. |
| D. Matrice CI exacte avec liens | Partiel | Run #40 `46333079829` ; pas toutes les URL des PR #22–#27. |
| E. Audit produit fonctionnalité par fonctionnalité | Couvert | `FEATURE_INVENTORY.md`. |
| F. Blocages P0/P1/P2, responsable, prochaine action | Partiel | Blocages listés ; responsables à arbitrer. |
| G. Note objective sur 10 | À produire | Arbitrage Manus/GPT-6. |

Conclusion : le périmètre INTEGRATION est conforme à la mission, mais les livrables C, D, F et G ne sont pas encore complets. Le prochain lot doit produire la matrice CI exhaustive et affecter un responsable à chaque action.

## BLOCAGES POUR MANUS (état actualisé)

- [ ] **P1 — Session 0026 non câblée** : `get_current_tenant` accepte un JWT sans vérifier l'utilisateur, l'agence ni la membership `ACTIVE`. Une membership suspendue reste valide jusqu'à expiration du JWT. Décider du câblage de `monty_auth_validate_session` ou d'un service équivalent.
- [ ] **P1 — Confiance Firebase 0026** : `monty_auth_firebase_exchange` reçoit `p_email_verified` du caller et est exécutable par `monty_app`/`monty_service`. Ne pas câbler tel quel ; vérifier le jeton dans un service de confiance ou restreindre l'ACL.
- [ ] **P2 — 0027** : `object_key` n'est ni lu ni écrit par le runtime ; nouvelles lignes à `''`. Câbler repository + download ou retirer la migration.
- [ ] **P2 — 0028** : traduire la violation `(package_id, version_code)` en 409 métier et ajouter un test de doublon.
- [ ] **P2 — Downgrade** : `downgrade 0024` rc=0 ne restaure pas 0025/0027. Assumer forward-only ou rendre réversible ; ne pas présenter le downgrade comme une restauration.
- [ ] **P2 — Tests** : ajouter des tests fonctionnels permanents 0025/0026 et un test d'intégration `PostgresCrmRepository`.
- [ ] **Recette Firebase réelle** : la CI ne fait que l'émulateur Firestore et un stub Android. Planifier Auth + Firestore + mobile sur un projet staging réel, séparément de la CI.
- [ ] **Décision 1 — Migrations** : valider #24 comme fondation (`0012_v3_seller_orders` + `0015_harden_functions`), puis B en `0016`/`0017` et A en `0018`–`0026`. Sans cela, `alembic heads` renverra plusieurs têtes ou `Can't locate revision`.
- [ ] **Décision 2 — Auth Firebase** : `7a9a981` est **PASS** (advisor→AGENT, agence ACTIVE, spoof 403, projet vide 503, aud/iss stricts). Ne pas fusionner #21/#26 en l'état. Décider du sort de #21 : fermeture ou extraction du rate limiting.
- [ ] **Décision 3 — PR #4** : elle a avancé à `aed6a55` ; #27 est 6 commits derrière / 6 devant. Désigner le propriétaire du rebase de #27 et l'ordre de fusion. INTEGRATION ne peut pas modifier PR #4.
- [ ] **Décision 4 — QA #26** : corriger `test_firebase_exchange_role_escalation_fail_closed` (attente `advisor`→`DIRECTOR` obsolète) et rebaser sur #24/#23. Le test QA appelle aussi l'endpoint sans dépendance base.
- [ ] **Décision 5 — Template** : les 6 copies sont identiques (blob `fdbe363…`) ; valider la version canonique et planifier le retrait des doublons. Ce n'est plus un conflit bloquant.
- [ ] **CI Android** : généraliser le stub `google-services.json` de #26 (ou fournir le vrai via secret), Java 21 et SDK 36. #22/#23/#24/#25 échouent sur `default_web_client_id`.
- [ ] **APK** : publier l'artefact de production ou conserver l'APK synthétique de #26 ; définir `MONTY_APK_PATH` pour la vérification réelle.
- [ ] **PR #11 / #2** : bases non-`main` ou obsolètes ; rebase/retarget requis.
- [ ] **Vercel** : quota de déploiement, pas un échec de code ; re-run après 24 h ou désactivation des previews agent.
- [x] **Répétition de fusion** : #22 → #24 → #23 → #25 propres ; #26 conflits de tests résolus dans le worktree temporaire ; suite 219 OK. Aucun push de la branche de répétition.
- [x] **PR #22** : ouverte en brouillon, sans fusion ; `main` et PR #4 inchangées par INTEGRATION.
