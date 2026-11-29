# Statut d'intégration MON-AGENT — carte, dépendances et ordre de fusion

- Agent : **INTEGRATION**
- Branche : `agent/integration-orchestration`
- Base de référence : `main` = `341a4816e8fde1bc9e481758b6adf59f0b288ddd` (inchangé)
- Dernière analyse : 2026-11-29, **rafraîchissement n°2** après les livraisons des agents
- Orchestrateur : **Manus**

> Ce document est un livrable de coordination. INTEGRATION ne fusionne aucune PR, ne déploie rien et ne modifie ni `main` ni PR #4.

## 1. Carte d'ownership

| Agent | Branche dédiée | Fichiers / domaines propriétaires | Rapport |
|---|---|---|---|
| SECURITY | `agent/security-rls-auth` | `firestore.rules`, `firestore.test.js`, `app/src/main/java/**/auth/**`, `app/core/security.py`, `app/core/rbac.py`, `app/core/rgpd.py`, `app/domain/auth_and_billing.py`, tests `*security*` | `docs/agent-reports/SECURITY.md` |
| BACKEND | `agent/backend-api-storage` | `monty-saas/backend/app/api/**`, `app/domain/**`, `app/db/**`, `app/core/storage.py`, `app/workers/**`, `alembic/**`, `tests/**`, `requirements.txt` | `docs/agent-reports/BACKEND.md` |
| FLUTTER | `agent/flutter-multiplatform` | `monty-saas/mobile/**`, `.github/workflows/flutter-multiplatform.yml` (branche uniquement) | `docs/agent-reports/FLUTTER.md` |
| CRM-REAL-ESTATE | `agent/crm-real-estate` | `app/domain/crm_service.py`, `real_estate_engines.py`, `marketplace_service.py`, `portfolio_and_leads_service.py`, `pre_etat_date.py`, `app/db/postgres_*repository.py`, écrans CRM `frontend/src/**`, tests CRM | `docs/agent-reports/CRM-REAL-ESTATE.md` |
| QA-PERFORMANCE | `agent/qa-performance` | `monty-saas/backend/tests/**`, `firestore.test.js`, `.github/workflows/monty-ci.yml`, tests/typecheck frontend, `app/src/test/**` | `docs/agent-reports/QA-PERFORMANCE.md` |
| INTEGRATION | `agent/integration-orchestration` | `docs/agent-reports/**`, `docs/agents/**`, `.github/pull_request_template.md` | `docs/agent-reports/INTEGRATION.md` |

Chevauchements d'ownership à arbitrer :

- PR #4 modifie déjà des fichiers BACKEND (`app/api/v1/router.py`, `app/domain/mobile_releases_service.py`, `requirements.txt`) et SECURITY (`AuthScreen.kt`, échange Firebase).
- PR #27 (FLUTTER) est empilée sur PR #4 : elle hérite de ces chevauchements et ne doit pas être fusionnée avant PR #4.
- SECURITY (#23) fournit `resolve_firebase_role` dans `app/core/security.py`, tandis que PR #21 et PR #4 réécrivent aussi l'échange Firebase dans `router.py`. Trois correctifs se recouvrent.

## 2. Matrice des branches agent (rafraîchie)

| Agent | Tip | Parent direct | Commits devant `main` | Fichiers | Diffstat vs `main` | PR | Tests locaux (INTEGRATION) |
|---|---|---|---|---|---|---|---|
| SECURITY | `3f2f87f` | `04acb1f` | 2 | 11 | +1278 / -19 | #23 (brouillon) | 113 tests : 111 OK, 2 KO APK, 1 skip |
| BACKEND | `ff9599b` | `b44b0f1` | 3 | 24 | +1364 / -89 | #24 (brouillon) | 127 OK, 16 skip sans PostgreSQL |
| FLUTTER | `04fc355` | `6ff50f6` | 44 (= 41 PR #4 + 3) | 140 | +11091 / -164 | #27 (brouillon, base PR #4) | Backend 102 OK ; Flutter CI OK |
| CRM-REAL-ESTATE | `5f8a193` | `926528c` | 4 | 15 | +951 / -74 | #25 (brouillon) | 111 tests : 109 OK, 2 KO APK, 1 skip |
| QA-PERFORMANCE | `3daefc3` | `6c14fa9` | 8 | 10 | +1034 / -32 | #26 (brouillon) | 104 tests : 1 erreur P1, 1 skip, 1 xfail |
| INTEGRATION | `f4acda8` (+ ce rapport) | `aebb585` | 4 | 8 | +831 / -0 | #22 (brouillon) | Vérifications documentaires OK |

Faits marquants :

- **Les cinq agents ont maintenant livré du code** ; la branche INTEGRATION reste strictement documentaire.
- **FLUTTER est un sur-ensemble de PR #4** : `b808623` est ancêtre de `ce04563`, puis `6ff50f6` et `04fc355`. PR #27 cible correctement la branche de PR #4 et ne duplique plus PR #4 vers `main`.
- **BACKEND renomme des révisions Alembic existantes** : `0008`, `0009`, `0010` et `0012` deviennent des identifiants ≤ 32 caractères, et ajoute `0013_harden_functions`. C'est un changement structurant pour toutes les autres familles de migrations.
- Les branches docs-only de la première analyse ont toutes été remplacées par des branches de code + rapport.

## 3. Cartographie des PR ouvertes

20 PR sont ouvertes, **toutes en brouillon sauf #1 et #2**. Les PR #22 à #27 sont les PR des agents.

| PR | État | Head | Base | Commits | Fichiers / diff | Rôle |
|---|---|---|---|---|---|---|
| #1 | ouverte | `audit/production-readiness-2026-11` | `main` | 12 | ancienne pile | Legacy, autonome |
| #2 | ouverte | `brand/mon-agent-identity-2026` | `audit/production-readiness-2026-11` | 199 | ancienne pile | Base devenue non-ancêtre → rebase |
| #4 | **brouillon** | `migration/flutter-multiplatform-2026-11` | `main` | 41 | 31 fichiers, +2197/-164 | **Intouchable par INTEGRATION** |
| #5 | brouillon | `fix/step2-production-hardening-2026-11-27` | `brand/mon-agent-identity-2026` | 84 | ancienne pile | Empilée sur #2 |
| #6 | brouillon | `automation/grok-code-audit` | `main` | 1 | CI | Autonome |
| #11 | brouillon | `fix/p0-signed-rls-context-2026-11-28` | `fix/stripe-webhooks-integration-2026-11-28` | 47 | famille A | Base non-`main` |
| #12 | brouillon | `fix/signed-rls-context-regressions-2026-11-29` | `fix/p0-signed-rls-context-2026-11-28` | 1 | = #11 + 1 | Famille A |
| #13 | brouillon | `chore/audit-governance-2026-11-29` | `fix/signed-rls-context-regressions-2026-11-29` | 3 | = #12 + 3 | Famille A |
| #15 | brouillon | `fix/rnic-live-membership-revalidation-2026-11-29` | `chore/audit-governance-2026-11-29` | 2 | = #13 + 2 | Famille A |
| #16 | brouillon | `fix/audit-runtime-role-proof-2026-11-29` | `chore/audit-governance-2026-11-29` | 6 | = #13 + 6 | Famille A |
| #17 | brouillon | `fix/migration-0021-explicit-rollback-guard-2026-11-29` | `chore/audit-governance-2026-11-29` | 1 | = #13 + 1 | Famille A |
| #19 | brouillon | `infra/free-tier-migration-assessment-2026-11` | `main` | 7 | infra | Autonome |
| #20 | brouillon | `feat/apk-storage-chain` | `main` | 10 | famille B | Stockage APK |
| #21 | brouillon | `security/firebase-role-resolution` | `main` | 11 | = #20 + 1 | Corrige l'élévation de rôle Firebase |
| #22 | brouillon | `agent/integration-orchestration` | `main` | 4 | 8 fichiers, +831 | **PR INTEGRATION** |
| #23 | brouillon | `agent/security-rls-auth` | `main` | 2 | 11 fichiers, +1278/-19 | **PR SECURITY** |
| #24 | brouillon | `agent/backend-api-storage` | `main` | 3 | 24 fichiers, +1364/-89 | **PR BACKEND** |
| #25 | brouillon | `agent/crm-real-estate` | `main` | 4 | 15 fichiers, +951/-74 | **PR CRM** |
| #26 | brouillon | `agent/qa-performance` | `main` | 8 | 10 fichiers, +1034/-32 | **PR QA** |
| #27 | brouillon | `agent/flutter-multiplatform` | `migration/flutter-multiplatform-2026-11` | 3 | 122 fichiers, +9387/-493 | **PR FLUTTER empilée sur #4** |

PR fermées référencées : **#18** (`hardening/rls-p0-fixes`, fermée non fusionnée) et **#3** (`fix/supabase-session-pooler`, fermée non fusionnée). Leurs branches existent toujours.

## 4. Commits communs et corrections redondantes

### Commits communs

- Toutes les branches agent partagent le merge-base `341a481`.
- Chaque agent conserve son commit de charte initial (`docs(agents): charte et coordination...`) puis ajoute ses commits de code et de rapport.
- FLUTTER contient les 41 commits de PR #4, puis `ce04563` (charte), `6ff50f6` (code mobile) et `04fc355` (rapport).

### Doublons de fichiers

| Fichier | Branches | Blob identique ? | Conclusion |
|---|---|---|---|
| `docs/agent-reports/.gitkeep` | 6/6 | Oui | Doublon inoffensif |
| `docs/agents/COORDINATION.md` | 6/6 | Oui | Doublon inoffensif |
| `docs/agents/RAPPORT_PREUVES_TEMPLATE.md` | 6/6 | **Non : 6 variantes** | **Conflit add/add garanti** |
| `monty-saas/backend/tests/test_mobile_releases_and_apk.py` | BACKEND, FLUTTER, QA | Non | **Conflit triple** |
| `monty-saas/backend/tests/test_v3_orchestrator_ademe_storage_redis.py` | FLUTTER, QA | Non | **Conflit double** |
| `docs/MON_AGENT_MASTER_PROGRESS.md` | 2 branches docs hors agents | Non | **Conflit add/add**, à consolider par Manus |

### Corrections redondantes

- **Auth Firebase** : SECURITY #23 ajoute `resolve_firebase_role` et signale que `router.py` est hors périmètre ; PR #21 réécrit `router.py` et ajoute ses propres tests ; PR #4 réécrit aussi `router.py` avec lecture du membership en base. Trois implémentations se recouvrent. Il faut choisir la version canonique (recommandation : PR #21 pour le correctif ciblé, puis intégrer le helper SECURITY s'il apporte des garanties supplémentaires).
- **Stockage / APK** : BACKEND #24 durcit `app/core/storage.py` et les clés d'objet ; PR #20 `feat/apk-storage-chain` modifie aussi la chaîne de stockage. Conflit de contenu constaté.
- **Tests APK** : BACKEND, FLUTTER et QA modifient tous `test_mobile_releases_and_apk.py`. QA et FLUTTER modifient aussi `test_v3_orchestrator...`. Une seule version de ces tests doit survivre.
- **Migrations** : BACKEND #24, PR #20/#21 et la famille A #11-#17 introduisent chacun une révision `0013` distincte.

## 5. Conflits potentiels

### Entre les six branches agent

`git merge-tree` sur les 15 paires :

| Paire | Conflits |
|---|---|
| Toutes les paires | `docs/agents/RAPPORT_PREUVES_TEMPLATE.md` (add/add) |
| BACKEND + FLUTTER | + `tests/test_mobile_releases_and_apk.py` |
| BACKEND + QA | + `tests/test_mobile_releases_and_apk.py` |
| FLUTTER + QA | + `tests/test_mobile_releases_and_apk.py` et `tests/test_v3_orchestrator_ademe_storage_redis.py` |
| SECURITY + BACKEND / CRM / QA / FLUTTER / INTEGRATION | Template uniquement |
| CRM + toutes | Template uniquement |

### Entre branches agent et PR #20/#21

| Paire | Conflits |
|---|---|
| BACKEND #24 + #21 | `app/core/storage.py`, `app/db/postgres_interconnections_repository.py`, `app/domain/interconnections_service.py`, `tests/test_mobile_releases_and_apk.py` |
| QA #26 + #21 | `.github/workflows/monty-ci.yml`, `tests/test_mobile_releases_and_apk.py`, `tests/test_v3_orchestrator_ademe_storage_redis.py` |
| SECURITY #23 + #21 | `app/core/rbac.py`, `app/domain/auth_and_billing.py` |
| CRM #25 + #21 | **Aucun conflit** |
| BACKEND #24 + #20 | Mêmes fichiers stockage + `test_mobile_releases_and_apk.py` |

### PR #4 et #27

| Paire | Conflits |
|---|---|
| PR #4 + #20 | `AuthScreen.kt`, `router.py`, `requirements.txt`, `tests/test_mobile_releases_and_apk.py` |
| PR #4 + #21 | Mêmes fichiers + `tests/test_v3_orchestrator_ademe_storage_redis.py` |
| PR #4 + #13 | `AuthScreen.kt`, `router.py`, `tests/test_mobile_releases_and_apk.py` |

PR #27 cible la branche de PR #4 : **aucun conflit avec #4 par construction**, mais elle ne peut pas être fusionnée avant #4.

## 6. Dépendances entre migrations Alembic

### Trois familles post-`0012`

**Famille A — durcissement RLS / sécurité (PR #11 à #17)**

```
0012_v3_orchestrator_and_seller_orders
└── 0013_brand_advertising
    └── 0014_rls_hardening
        └── 0015_auth_session_revalidation
            └── 0016_force_rls_on_tenant_tables
                └── 0017_payment_entitlement_rls
                    └── 0018_mobile_release_version_uniqueness
                        └── 0019_rls_remaining_tables
                            └── 0020_security_definer_privileges
                                └── 0021_signed_rls_context
```

**Famille B — stockage APK / sessions de service (PR #20/#21)**

```
0012_v3_orchestrator_and_seller_orders
└── 0013_rls_hardening_service_sessions
    └── 0014_mobile_release_object_key
```

**Famille C — BACKEND #24 (fondation de la chaîne)**

```
0012_v3_seller_orders        (révision renommée depuis 0012_v3_orchestrator_and_seller_orders)
└── 0013_harden_functions
```

### Risques

- **Trois révisions filles distinctes** de `0012` → `alembic heads` renverra plusieurs têtes si les familles sont fusionnées sans renumérotation.
- **BACKEND renomme l'identifiant de `0012`**. Les familles A et B référencent encore l'ancien identifiant `0012_v3_orchestrator_and_seller_orders`. Si #24 est fusionnée avant elles, leurs `down_revision` deviennent introuvables (`Can't locate revision`).
- Le renommage est motivé par la limite `alembic_version.version_num VARCHAR(32)` : les identifiants historiques `0008`, `0009`, `0010` et `0012` dépassaient 32 caractères. C'est un correctif de fond, mais il doit être validé contre l'état réel de la base de production avant fusion.
- Les fichiers SQL gardent des préfixes `0013`/`0014` en double, ce qui rend la lecture humaine ambiguë même quand les identifiants diffèrent.

### Recommandation

1. **Fusionner #24 en premier** parmi les PR porteuses de migrations : c'est la fondation de la chaîne (`0012` court + `0013_harden_functions`).
2. Rebaser #20/#21 sur #24 : renuméroter la famille B après `0013_harden_functions` (par exemple `0014_rls_hardening_service_sessions`, `0015_mobile_release_object_key`) et mettre à jour les `down_revision`.
3. Rebaser ensuite la famille A sur #24 : renuméroter `0013_brand_advertising` et suivantes après la famille B, ou l'inverse, mais **une seule famille à la fois**.
4. Ajouter un test de graphe (`alembic heads` = une seule tête) dans la CI. BACKEND a déjà `test_alembic_revisions_static.py` ; il doit couvrir l'union des familles après rebase.
5. Ne jamais déployer tant que `alembic upgrade head` n'a pas été rejoué sur une base vierge **et** sur une copie de la base existante.

## 7. Vérification sécurité (rafraîchie)

Balayage statique des diffs des six branches agent et des PR #20/#21 sur `USING (true)`, `WITH CHECK (true)`, `SECURITY DEFINER`, `verify=False`, `skipTest`, `allow_origins=["*"]`, secrets en dur, `check_revoked=False`, `usesCleartextTraffic`, `curl|bash`.

| Périmètre | Résultat |
|---|---|
| SECURITY #23 | Durcissement Firestore/RBAC/JWT/SSRF ; secret uniquement dans un test (`whsec_test_secret`) ; aucun affaiblissement détecté. |
| BACKEND #24 | `SECURITY DEFINER` et élévation contrôlée `app.current_role='SUPER_ADMIN'` dans les fonctions d'inscription/lead ; **revue SECURITY requise**. Renommage Alembic à valider sur base réelle. |
| FLUTTER #27 | `check_revoked=False` résiduel (jeton révoqué accepté jusqu'à expiration) ; fallback mémoire du stockage sécurisé sans écriture en clair ; aucun `usesCleartextTraffic`, aucun secret. |
| CRM #25 | Aucun motif à risque. |
| QA #26 | Tests et CI uniquement ; secret de test factice. Le test P1 `ADMIN_STAFF` est un **test qui révèle un bug réel de `main`**. |
| PR #20/#21 | Secret uniquement dans un test ; correctifs RLS/role. |
| PR #11 à #17 | Occurrences liées au durcissement, aux tests ou à la documentation ; aucun affaiblissement. |

**Anomalie P1 confirmée** : `app/api/v1/router.py:512` référence `MontyRole.ADMIN_STAFF`, attribut inexistant. Toute requête `/auth/firebase-exchange` avec claim `staff`/`advisor` lève `AttributeError` (HTTP 500). QA #26 la reproduit ; PR #21 et PR #4 réécrivent ce chemin et devraient la corriger. À vérifier après fusion.

**Statuts CI** : les jobs backend des branches SECURITY, CRM et INTEGRATION échouent sur les 2 tests APK préexistants (artefact absent) ; QA échoue sur l'anomalie P1 ; BACKEND est vert côté backend. Le job Android échoue sur toutes les branches sauf QA (qui répare la CI) et PR #4. Les statuts Vercel rouges sont un quota de déploiement, pas un échec de code.

## 8. Template canonique de rapport

Le fichier `docs/agents/RAPPORT_PREUVES_TEMPLATE.md` est la **version canonique 2026-11-29** :

- identité de l'agent, branche, base, date, commits ;
- baseline et tests finaux avec commandes et résultats OK/KO ;
- `git diff --stat` et périmètre ;
- section sécurité (secrets, RLS/Firestore, migrations, absence de fusion/déploiement) ;
- risques, blocages pour Manus, PR candidate.

Règles d'intégration :

1. Fusionner la PR INTEGRATION #22 en premier (Phase 0).
2. Les cinq autres agents rebasent leur branche sur `main` et **retirent de leur diff** `docs/agents/COORDINATION.md`, `docs/agents/RAPPORT_PREUVES_TEMPLATE.md` et `docs/agent-reports/.gitkeep` déjà apportés par la Phase 0.
3. Chaque agent conserve uniquement `docs/agents/CHARTE_<AGENT>.md` et `docs/agent-reports/<AGENT>.md` côté documentation.
4. Aucun agent ne doit modifier le template canonique ; toute évolution passe par INTEGRATION.

## 9. Stratégie d'intégration minimale actualisée

### Phase 0 — Gouvernance

1. Fusionner **#22** (INTEGRATION) : carte, statut, template canonique, modèle de PR, script de vérification.
2. Faire rebaser les branches #23 à #27 et retirer les doublons documentaires.

### Phase 1 — Fondation backend et migrations

3. Fusionner **#24** (BACKEND) en premier parmi les PR de migrations : correction des identifiants Alembic > 32 caractères, fonctions RLS, stockage, workers.
4. Valider `alembic upgrade head` sur base vierge et copie de base existante ; faire relire l'élévation `app.current_role='SUPER_ADMIN'` par SECURITY.

### Phase 2 — Correctif auth Firebase et QA

5. Rebaser **#21** sur #24, renuméroter la famille B, puis fusionner #21 : correction de l'élévation de rôle et de l'anomalie P1 `ADMIN_STAFF`.
6. Rebaser **#26** (QA) sur #24 + #21 : le test P1 doit passer au vert, la CI Android/Firestore être réparée, et les tests APK synthétiques remplacer l'artefact absent.

### Phase 3 — Agents sécurité, CRM et Flutter

7. Rebaser **#23** (SECURITY) sur #24 + #21 : arbitrer la duplication `resolve_firebase_role` / PR #21, résoudre les conflits `rbac.py` et `auth_and_billing.py`.
8. Rebaser **#25** (CRM) : conflit documentaire uniquement, puis fusionner.
9. **PR #4** : décision Manus. Elle reste en brouillon et intouchable par INTEGRATION.
10. **#27** (FLUTTER) : ne pas fusionner avant PR #4 ; après fusion de #4, rebaser #27 sur la nouvelle base et fusionner.

### Phase 4 — Familles de migrations historiques

11. Rebaser la famille A (#11 → #12 → #13 → #15/#16/#17) sur #24 et la famille B déjà renumérotée ; renuméroter la famille A après la famille B.
12. Fusionner #11 (après retarget de sa base non-`main`), puis #12, #13, puis #15/#16/#17 séquentiellement.
13. Ne jamais fusionner deux PR de la même famille en parallèle.

### Phase 5 — Legacy

14. Rebaser #1/#2/#5, puis #6/#19, après validation des fondations. Aucune de ces PR ne doit passer avant les correctifs de sécurité.

### Ordre résumé

```
#22 (docs)
→ #24 (migrations/backend)
→ #21 (auth Firebase, rebasé + famille B renumérotée)
→ #26 (QA, rebasé)
→ #23 (SECURITY, rebasé, arbitrage auth)
→ #25 (CRM)
→ PR #4 (décision Manus) → #27 (FLUTTER)
→ #11 → #12 → #13 → #15/#16/#17 (famille A renumérotée)
→ #1 / #2 / #5 / #6 / #19
```

## 10. PR candidates

| Branche | PR | Décision |
|---|---|---|
| `agent/integration-orchestration` | #22 | **Brouillon ouverte** ; Phase 0 |
| `agent/security-rls-auth` | #23 | Brouillon ouverte ; rebase après #24/#21 |
| `agent/backend-api-storage` | #24 | Brouillon ouverte ; première PR de migration |
| `agent/crm-real-estate` | #25 | Brouillon ouverte ; rebase documentaire |
| `agent/qa-performance` | #26 | Brouillon ouverte ; après #21 |
| `agent/flutter-multiplatform` | #27 | Brouillon ouverte, **empilée sur PR #4** ; ne pas fusionner avant #4 |

Aucune PR supplémentaire ne doit être ouverte pour FLUTTER : #27 cible déjà la branche de PR #4.

## 11. Blocages et décisions pour Manus

Voir la section `## BLOCAGES POUR MANUS` de `docs/agent-reports/INTEGRATION.md`. Décisions structurantes :

1. **Migrations** : valider #24 comme fondation, puis l'ordre de renumérotation A/B. BACKEND doit confirmer l'état réel de la base de production.
2. **Auth Firebase** : choisir la version canonique entre #23, #21 et #4 ; éviter trois correctifs concurrents.
3. **PR #4** : décider du rebase et de l'ordre par rapport à #27.
4. **Template** : valider la version canonique et faire retirer les copies des branches agent.
5. **PR #2 / #11** : bases obsolètes ou non-`main`, rebase/retarget requis.
6. **Quota Vercel** : statuts rouges non représentatifs du code.
