# Ordres de mission §10 — exécution Hands

> **Manus est en pause** (protocole §10.1). Ne lui attribuer aucune tâche, revue ou
> dépendance. Hands coordonne l'implémentation ; les sous-agents ne sont utilisés que
> s'ils sont réellement disponibles et déclarés.


**Date** : 2026-11-30 — protocole `9628ad8`, §10
**Branche de convergence** : `integration/firebase-rls-2026-11-29`
**Tête de départ** : `988904d` (phase 1 : #24 + #23, 314 tests OK / 2 skips)
**Interdits** : `main` en lecture seule, PR #4 Flutter non touchée, aucun merge de PR,
aucun déploiement, aucun secret de production dans le repo.

## État de départ

- #24 `5300a64` : socle RLS/Firebase (`0015_harden_functions`, `0020`–`0024`).
- #23 `258ed95` : Firestore/Java/RBAC/docs, mergée dans la branche de convergence.
- PostgreSQL 17 est installé dans le conteneur ; `monty_test` et le rôle `monty`
  (superuser de test) existent.
- Tests phase 1 : `314 OK / 2 skips` avec
  `MONTY_TEST_DATABASE_URL_SYNC=postgresql+psycopg://monty:monty@127.0.0.1:5432/monty_test`,
  `RLS_CONTEXT_SECRET=monty-test-rls-context-secret-0123456789abcdef`,
  `JWT_SECRET=0123456789abcdef0123456789abcdef`.

## BACKEND — porter #21 et #5 dans la branche de convergence

**But** : ajouter le hardening #21 et les migrations uniques #5 sans casser #24.

1. Travailler dans un worktree dédié à `integration/firebase-rls-2026-11-29`
   (`/workspace/worktrees/convergence` ou `/tmp/manus-int`), jamais `main`.
2. **#21** : porter les fichiers uniques (Firebase role resolution, throttling, login
   timing, HTTP hardening, storage fail-fast, APK, `marketplace_router.py`,
   `price_index_router.py`) et les tests. Rebaser sur `router.py`/`security.py`/
   `rbac.py` de #24. Ne pas réintroduire d'anciens GUC.
3. **Migrations #21** :
   - `0013_rls_hardening_service_sessions` → nouvelle `0025_rls_foundation_other_tables`
     avec **uniquement** FORCE RLS news/AI/module/price + policy publique marketplace.
     **Exclure** les policies `rnic`/`seller` (supersédées par #24 `0020`).
   - `0014_mobile_release_object_key` → nouvelle `0027_mobile_release_object_key`.
4. **#5** : porter uniquement `0015_auth_session_revalidation` → `0026`, `0018` →
   `0028`, `notaries_rnic_router.py`, tests session/billing/RLS. **Ne pas** merger la
   base `brand`, ni `0016`/`0017`.
5. Chaîne cible : `0012 → 0015_harden_functions → 0020 → 0021 → 0022 → 0023 → 0024 →
   0025 → 0026 → 0027 → 0028`. Vérifier `alembic heads` = une seule tête.
6. Adapter les tests statiques aux nouveaux IDs ; exécuter la suite complète avec la
   base de test.
7. Committer et pousser sur `integration/firebase-rls-2026-11-29` uniquement.

**Acceptation BACKEND** :
- `python -m compileall -q app tests` OK.
- `python -m unittest discover -s tests -v` ≥ 314 tests, 0 échec, skips justifiés.
- `alembic heads` unique ; upgrade `0020→head` ; downgrade head→0024→0023→0022.
- Aucune policy dupliquée rnic/seller ; aucun `app.current_*` dans les policies.
- `git diff --stat` et preuves dans `docs/agent-reports/BACKEND.md`.

## SECURITY — revue finale RLS/Firebase/Firestore

1. Relire les ports #21/#5 : pas de régression du cap `LEAST(membership, rôle signé)`,
   du claim authentifié, du secret HMAC, du verrou de migration.
2. Rejouer les probes §18 : AGENT + membership DIRECTOR → 20 ; invitation ADMIN refusée ;
   DIRECTOR → 40 ; SUPER_ADMIN → 100 ; forgé/expiré → 0 ; secret illisible.
3. Vérifier Firestore : isolation A/B, rôles staff/advisor, plan/entitlements
   server-owned, `npm test` émulateur.
4. Vérifier Java/auth : pas d'élévation locale, pas de secret embarqué.
5. Mettre à jour `docs/agent-reports/SECURITY.md` (phase 2) et la PR #23.
6. **Ne pas** modifier `main` ni PR #4.

**Acceptation SECURITY** : verdict PASS/FAIL explicite, preuves de commandes, zéro
P0/P1 ouvert, résidus non bloquants listés.

## INTEGRATION — rendre la branche livrable

1. Vérifier la branche `integration/firebase-rls-2026-11-29`, résoudre les conflits
   restants avec BACKEND, garder un historique lisible.
2. Exécuter la CI réelle : backend, Firestore emulator, Java/Gradle, frontend lint.
3. Ouvrir une **PR brouillon** d'intégration (token GitHub requis) ; ne pas merger.
4. Mettre à jour les corps de PR #5/#21/#23/#24 : superseded/porté, SHAs réels.
5. Vérifier que PR #4 Flutter n'a **aucun** fichier modifié.

**Acceptation INTEGRATION** : CI verte, PR brouillon ouverte, diffstat, aucun merge
dans `main`, PR #4 intacte.

## QA — validation opérationnelle

1. Backend : suite complète avec PostgreSQL, migrations, RLS, workers.
2. Firestore : `npm test` (émulateur) ; scénarios A/B, staff/advisor, entitlements.
3. Java/Android : tests auth si Gradle disponible.
4. Frontend : lint/tests si Node disponible.
5. Rapport `docs/agent-reports/QA-PERFORMANCE.md` : PASS/FAIL, commandes, skips
   justifiés, anomalies P0/P1.

**Acceptation QA** : aucun P0/P1, tests verts, PR #4 inchangée.

## Ordre et dépendances

1. BACKEND (ports + migrations) → 2. SECURITY (revue) → 3. QA (validation) →
4. INTEGRATION (CI + PR brouillon). #5/#21/#24 fermées comme superseded après
validation ; #23 mise à jour.

## Blocages connus

- **Délégation automatique** : l'API locale du serveur d'agents renvoie 401 sans clé
  de session ; les agents doivent reprendre depuis ce document ou le propriétaire ou Hands doit fournir
  l'accès.
- **Token GitHub** absent : impossible d'ouvrir/modifier les PR depuis ce conteneur.
- **#5 base brand** : ne pas merger ; extraction uniquement.
- **Migrations concurrentes** : ne jamais fusionner les `0013`/`0014`/`0015` telles
  quelles ; port obligatoire.
