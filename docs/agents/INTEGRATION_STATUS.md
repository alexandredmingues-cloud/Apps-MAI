# Statut d'intégration MON-AGENT — carte, dépendances et ordre de fusion

- Agent : **INTEGRATION**
- Branche : `agent/integration-orchestration`
- Base de référence : `main` = `341a4816e8fde1bc9e481758b6adf59f0b288ddd`
- Dernière analyse : 2026-11-29 (tous les refs `origin/*` récupérés)
- Orchestrateur : **Manus**

> Ce document est un livrable de coordination. INTEGRATION ne fusionne aucune PR, ne déploie rien et ne modifie ni `main` ni PR #4.

## 1. Carte d'ownership

| Agent | Branche dédiée | Fichiers / domaines propriétaires | Rapport attendu |
|---|---|---|---|
| SECURITY | `agent/security-rls-auth` | `firestore.rules`, `firestore.test.js`, `app/src/main/java/**/auth/**`, `app/core/security.py`, `app/core/rbac.py`, `app/core/rgpd.py`, `app/domain/auth_and_billing.py`, tests `*security*` | `docs/agent-reports/SECURITY.md` |
| BACKEND | `agent/backend-api-storage` | `monty-saas/backend/app/api/**`, `app/domain/**`, `app/db/**`, `app/core/storage.py`, `app/workers/**`, `alembic/**`, `tests/**`, `requirements.txt` | `docs/agent-reports/BACKEND.md` |
| FLUTTER | `agent/flutter-multiplatform` | `monty-saas/mobile/**`, `.github/workflows/flutter-multiplatform.yml` (branche uniquement) | `docs/agent-reports/FLUTTER.md` |
| CRM-REAL-ESTATE | `agent/crm-real-estate` | `app/domain/crm_service.py`, `real_estate_engines.py`, `marketplace_service.py`, `portfolio_and_leads_service.py`, `pre_etat_date.py`, `app/db/postgres_*repository.py`, écrans CRM `frontend/src/**`, tests CRM | `docs/agent-reports/CRM-REAL-ESTATE.md` |
| QA-PERFORMANCE | `agent/qa-performance` | `monty-saas/backend/tests/**`, `firestore.test.js`, `.github/workflows/monty-ci.yml`, tests/typecheck frontend, `app/src/test/**` | `docs/agent-reports/QA-PERFORMANCE.md` |
| INTEGRATION | `agent/integration-orchestration` | `docs/agent-reports/**`, `docs/agents/**`, `.github/pull_request_template.md` | `docs/agent-reports/INTEGRATION.md` |

Règles de propriété qui découlent de cette carte :

- Les migrations Alembic restent réservées à **BACKEND** ; SECURITY propose les policies/indexes via BACKEND.
- Les règles et scripts Firestore restent réservés à **SECURITY**.
- `monty-saas/mobile/**` reste réservé à **FLUTTER**.
- PR #4 contient déjà des modifications hors périmètre FLUTTER (`app/api/v1/router.py`, `app/domain/mobile_releases_service.py`, `requirements.txt`, `app/src/main/java/**/auth/**`). Ces modifications ne sont pas l'œuvre de l'agent FLUTTER, mais elles créent un chevauchement d'ownership à arbitrer par Manus.

## 2. Matrice des branches agent

| Agent | Tip | Parent direct | Commits devant `main` | Fichiers modifiés | Diffstat vs `main` | Nature |
|---|---|---|---|---|---|---|
| SECURITY | `04acb1f` | `341a481` | 1 | 4 | +132 / -0 | Docs uniquement (charte + coordination) |
| BACKEND | `59af6a8` | `341a481` | 1 | 4 | +130 / -0 | Docs uniquement |
| FLUTTER | `ce04563` | `b808623` (= head PR #4) | 42 | 35 | +2325 / -164 | 41 commits PR #4 + 1 commit docs FLUTTER |
| CRM-REAL-ESTATE | `7648468` | `341a481` | 1 | 4 | +131 / -0 | Docs uniquement |
| QA-PERFORMANCE | `6b3b5b8` | `341a481` | 1 | 4 | +130 / -0 | Docs uniquement |
| INTEGRATION | `67c91c2` (avant ce rapport) | `341a481` | 1 | 4 | +125 / -0 | Docs uniquement |

Faits marquants :

- **Aucune branche agent ne contient encore de correction métier** en dehors de l'héritage PR #4 côté FLUTTER.
- **`agent/flutter-multiplatform` est un sur-ensemble strict de PR #4** : `b808623` est l'ancêtre direct de `ce04563`. Ouvrir une PR de cette branche vers `main` dupliquerait les 41 commits de PR #4.
- Les cinq autres branches ne diffèrent de `main` que par des documents de gouvernance.

## 3. Cartographie des PR ouvertes

Au moment de l'analyse, 14 PR étaient ouvertes. La PR **#22** a ensuite été ouverte en brouillon par INTEGRATION.

| PR | État | Head | Base | Commits head/base | Dépendance constatée |
|---|---|---|---|---|---|
| #1 | ouverte | `audit/production-readiness-2026-11` | `main` | 12 | Autonome |
| #2 | ouverte | `brand/mon-agent-identity-2026` | `audit/production-readiness-2026-11` | 199 | Base en retard : `origin/audit/...` n'est plus ancêtre du head → rebase requis |
| #4 | **brouillon** | `migration/flutter-multiplatform-2026-11` | `main` | 41 | **Ne pas modifier ni fusionner par INTEGRATION** |
| #5 | brouillon | `fix/step2-production-hardening-2026-11-27` | `brand/mon-agent-identity-2026` | 84 | Empilée sur #2 |
| #6 | brouillon | `automation/grok-code-audit` | `main` | 1 | Autonome |
| #11 | brouillon | `fix/p0-signed-rls-context-2026-11-28` | `fix/stripe-webhooks-integration-2026-11-28` | 47 | Base non-`main`, pas de PR ouverte pour cette base → retarget/rebase requis |
| #12 | brouillon | `fix/signed-rls-context-regressions-2026-11-29` | `fix/p0-signed-rls-context-2026-11-28` | 1 | = #11 + 1 commit |
| #13 | brouillon | `chore/audit-governance-2026-11-29` | `fix/signed-rls-context-regressions-2026-11-29` | 3 | = #12 + 3 commits |
| #15 | brouillon | `fix/rnic-live-membership-revalidation-2026-11-29` | `chore/audit-governance-2026-11-29` | 2 | = #13 + 2 commits |
| #16 | brouillon | `fix/audit-runtime-role-proof-2026-11-29` | `chore/audit-governance-2026-11-29` | 6 | = #13 + 6 commits |
| #17 | brouillon | `fix/migration-0021-explicit-rollback-guard-2026-11-29` | `chore/audit-governance-2026-11-29` | 1 | = #13 + 1 commit |
| #19 | brouillon | `infra/free-tier-migration-assessment-2026-11` | `main` | 7 | Autonome |
| #20 | brouillon | `feat/apk-storage-chain` | `main` | 10 | Autonome, ajoute migrations 0013/0014 |
| #21 | brouillon | `security/firebase-role-resolution` | `main` | 11 | = #20 + 1 commit |
| #22 | brouillon | `agent/integration-orchestration` | `main` | 3 | Documentaire, créée par INTEGRATION ; aucune fusion |

PR fermées référencées dans les descriptions : **#18** (`hardening/rls-p0-fixes`, fermée non fusionnée le 2026-11-29T01:48Z) et **#3** (`fix/supabase-session-pooler`, fermée non fusionnée). Les branches correspondantes existent toujours et ne doivent pas être supprimées.

## 4. Commits communs et corrections redondantes

### Commits communs

- Toutes les branches agent partagent le merge-base `341a481` (`origin/main`).
- Les cinq branches docs-only ont chacune **un seul commit** intitulé `docs(agents): charte et coordination pour l'agent <AGENT>`, avec un contenu presque identique.
- La branche FLUTTER contient les **41 commits de PR #4** puis un commit docs unique `ce04563`.

### Doublons de fichiers

| Fichier | Branches | Blob identique ? | Conclusion |
|---|---|---|---|
| `docs/agent-reports/.gitkeep` | 6/6 | Oui (`e69de29`) | Doublon inoffensif, auto-résolu |
| `docs/agents/COORDINATION.md` | 6/6 | Oui (`0e25831`) | Doublon inoffensif, auto-résolu |
| `docs/agents/RAPPORT_PREUVES_TEMPLATE.md` | 6/6 | **Non : 6 variantes** | **Conflit add/add garanti** |
| `docs/agents/CHARTE_<AGENT>.md` | 1 par agent | Sans objet | Fichiers distincts, pas de doublon |

Les six variantes du template ne diffèrent que par le titre et le champ « Agent ». La version canonique doit être générique et appartenir à INTEGRATION ; les agents ne doivent pas la dupliquer dans leurs PR.

### Corrections redondantes

- Aucune correction de code n'est dupliquée entre les six branches : les cinq branches docs-only n'ajoutent que de la documentation, et FLUTTER n'ajoute qu'un commit docs au-dessus de PR #4.
- Les corrections réellement redondantes sont dans les **piles de PR historiques** :
  - #12, #13, #15, #16, #17 réembarquent chacune les migrations et correctifs de #11/#12/#13. Elles ne doivent pas être fusionnées en parallèle.
  - #21 réembarque #20 et n'ajoute qu'un commit ; #20 doit passer avant #21.
  - #5 réembarque #2 et une partie de #1 ; ne pas fusionner #5 avant #2.

## 5. Conflits potentiels

### Entre branches agent

`git merge-tree` a été exécuté sur les paires représentatives. **Toutes les paires échouent uniquement sur `docs/agents/RAPPORT_PREUVES_TEMPLATE.md`** (add/add), à l'exception des paires impliquant FLUTTER qui n'ajoutent aucun conflit de code supplémentaire entre agents.

| Paire testée | Résultat |
|---|---|
| SECURITY + BACKEND | Conflit add/add sur `RAPPORT_PREUVES_TEMPLATE.md` |
| SECURITY + CRM-REAL-ESTATE | Idem |
| SECURITY + QA-PERFORMANCE | Idem |
| SECURITY + FLUTTER | Idem |
| INTEGRATION + SECURITY | Idem |
| INTEGRATION + FLUTTER | Idem |

### Entre PR #4 et les piles de code

| Paire testée | Conflits de contenu |
|---|---|
| PR #4 + #20 (`feat/apk-storage-chain`) | `app/src/main/java/com/example/ui/auth/AuthScreen.kt`, `app/api/v1/router.py`, `requirements.txt`, `tests/test_mobile_releases_and_apk.py` |
| PR #4 + #21 (`security/firebase-role-resolution`) | Mêmes fichiers + `tests/test_v3_orchestrator_ademe_storage_redis.py` |
| PR #4 + #13 (`chore/audit-governance`) | `AuthScreen.kt`, `router.py`, `test_mobile_releases_and_apk.py` |

Conséquence : **PR #4 et les piles #20/#21 ne peuvent pas être fusionnées sans rebase de l'une des deux**. PR #4 étant intouchable pour INTEGRATION, l'arbitrage revient à Manus.

### Conflits sémantiques d'ownership

- PR #4 modifie des fichiers propriétés de BACKEND (`router.py`, `mobile_releases_service.py`, `requirements.txt`) et de SECURITY (`AuthScreen.kt`, logique d'échange Firebase).
- Si BACKEND ou SECURITY partent de `main` et modifient les mêmes fichiers avant PR #4, les conflits seront à la fois textuels et fonctionnels.
- Recommandation : geler ces fichiers pour BACKEND/SECURITY jusqu'à décision sur PR #4, ou faire rebaser PR #4 avant leurs PR.

## 6. Dépendances entre migrations Alembic

### Constat

Deux familles de migrations post-`0012` coexistent sur des branches différentes, toutes deux rattachées à `0012_v3_orchestrator_and_seller_orders` :

**Famille A — durcissement RLS / sécurité**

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

Portée par : `audit/p0-guc-capability-spoofing-2026-11-28`, `brand/mon-agent-identity-2026`, `chore/audit-governance-2026-11-29`, `docs/secrets-management-2026-11-28`, `docs/status-parity-2026-11-28`, `docs/stripe-recette-config-2026-11-28`, `fix/*rls*`, PR #11, #12, #13, #15, #16, #17.

**Famille B — stockage APK / sessions de service**

```
0012_v3_orchestrator_and_seller_orders
└── 0013_rls_hardening_service_sessions
    └── 0014_mobile_release_object_key
```

Portée par : `hardening/rls-p0-fixes` (PR #18 fermée), `feat/apk-storage-chain` (PR #20), `security/firebase-role-resolution` (PR #21).

### Risque

- Les deux familles créent **deux têtes Alembic** (`multiple heads`) puisque deux révisions distinctes ont le même `down_revision = 0012_v3_orchestrator_and_seller_orders`.
- Les noms de fichiers sont différents, donc Git ne signale pas de conflit textuel ; le problème n'apparaît qu'à l'exécution d'`alembic upgrade head` ou d'`alembic heads`.
- Les fichiers SQL utilisent aussi les préfixes `0013`/`0014` en double, ce qui brouille la lecture de l'historique.
- **Une seule famille peut conserver la numérotation 0013+** ; l'autre doit être renumérotée ou rejointe par une révision de merge explicite, sous propriété BACKEND.

### Recommandation

1. BACKEND confirme la famille qui conserve `0013`–`0021`.
2. Si la famille A est retenue (recommandé : 9 migrations, la plus complète), renuméroter la famille B en `0022_rls_hardening_service_sessions` et `0023_mobile_release_object_key`, puis mettre à jour les `down_revision`.
3. Si la famille B est retenue, renuméroter les 9 migrations de la famille A.
4. Ajouter un test de graphe Alembic (`alembic heads` doit retourner une seule tête) dans la CI avant toute fusion.

## 7. Vérification sécurité des changements

Balayage des diffs `origin/main...<head>` de toutes les PR ouvertes et des six branches agent, sur les motifs : `USING (true)`, `WITH CHECK (true)`, `SECURITY DEFINER`, `verify=False`, `skipTest`, `allow_origins=["*"]`, secrets en dur, `check_revoked=False`, `curl|bash`.

| Périmètre | Résultat |
|---|---|
| Six branches agent | Aucune modification de code hors PR #4 héritée. Cinq branches strictement documentaires. |
| PR #4 / branche FLUTTER | Renforce l'authentification Firebase (SDK Admin, vérification `aud`/`iss`/`exp`, e-mail vérifié, rôle lu en base) et retire la publication d'un APK debug comme release. Seul point résiduel : `check_revoked=False` (jeton révoqué accepté jusqu'à expiration). |
| PR #11 à #17 | Les occurrences `SECURITY DEFINER`, `USING (true)` et secrets sont des durcissements, des tests ou de la documentation ; `USING (true)` n'apparaît que dans un tableau de contrôle affirmant zéro policy. |
| PR #20 / #21 | Secret en dur uniquement dans un test (`password="motdepasse-test"`). Aucun contournement d'authentification ajouté. |
| PR #1, #2, #5, #6, #19 | Aucun motif de régression détecté par le balayage. |

Limites : ce balayage est statique et ne remplace pas une revue de code complète ni les tests RLS PostgreSQL. Les statuts Vercel en échec sur les branches agent sont dus à un **quota de déploiement Vercel** (« rate limited — retry in 24 hours »), pas à un échec de code.

## 8. Stratégie d'intégration minimale proposée

### Phase 0 — Gouvernance (cette PR)

1. Fusionner la PR de cette branche en premier : elle pose la carte, le statut, le template de PR et le template de rapport canoniques.
2. Les cinq autres agents rebasent ensuite leur branche sur `main` et **suppriment de leur diff** `COORDINATION.md`, `RAPPORT_PREUVES_TEMPLATE.md` et `.gitkeep` déjà apportés par la Phase 0. Leur PR ne contient plus que `CHARTE_<AGENT>.md` et, plus tard, `docs/agent-reports/<AGENT>.md`.
3. Résultat : zéro conflit add/add entre agents.

### Phase 1 — Docs agents

4. Ouvrir une PR docs par agent, dans n'importe quel ordre après la Phase 0. Aucun risque code.

### Phase 2 — PR #4 / FLUTTER

5. **Ne pas ouvrir de PR depuis `agent/flutter-multiplatform` tant que PR #4 est ouverte** : elle duplique 41 commits.
6. PR #4 reste en brouillon et n'est pas modifiée par INTEGRATION. Manus décide de sa remise en état (rebase par son propriétaire) et de sa fusion.
7. Après fusion de PR #4, rebaser `agent/flutter-multiplatform` sur `main` : il ne reste que le commit `ce04563`, qui peut alors être proposé en PR docs.

### Phase 3 — Piles de code existantes

8. Traiter d'abord les piles courtes et critiques : **#20 → #21** (PR #21 contient déjà #20, une seule PR à rebaser après l'autre).
9. Arbitrer le conflit PR #4 ↔ #20/#21 **avant** de fusionner l'un des deux :
   - si PR #4 est prête : la fusionner d'abord, puis rebaser #20/#21 (11 commits à rebaser) ;
   - si PR #4 reste en brouillon : fusionner #20 puis #21, et faire rebaser PR #4 par son propriétaire (41 commits, hors périmètre INTEGRATION).
10. Traiter la famille de migrations A (#11 → #12 → #13 → #15/#16/#17) après stabilisation de sa base :
    - #11 doit être retargetée sur `main` ou sa base `fix/stripe-webhooks-integration-2026-11-28` doit être intégrée ;
    - #12, #13, #15, #16, #17 se suivent ; ne jamais les fusionner en parallèle ;
    - renuméroter la famille B (ou A) selon la décision BACKEND pour supprimer les têtes Alembic multiples.
11. Les piles larges #1/#2/#5 et les PR infra #6/#19 sont indépendantes ou doivent être rebasées ; elles ne bloquent pas les six agents et ne doivent pas passer avant les correctifs de sécurité.
12. QA-PERFORMANCE rejoue la baseline complète après chaque fusion de code.

### Ordre recommandé, résumé

```
Phase 0 : INTEGRATION (docs)
Phase 1 : SECURITY, BACKEND, CRM-REAL-ESTATE, QA-PERFORMANCE (docs uniquement)
Phase 2 : décision Manus sur PR #4 → rebase FLUTTER → docs FLUTTER
Phase 3 : #20 → #21 → arbitrage PR #4 ↔ #20/#21 → #11 → #12 → #13 → #15/#16/#17
Phase 4 : #1 / #2 / #5 / #6 / #19 après rebase et validation
```

## 9. PR candidates

| Branche | PR candidate | Décision |
|---|---|---|
| `agent/integration-orchestration` | « docs(integration): cartographie des branches, ordre d'intégration et modèle de PR » | **PR #22 ouverte en brouillon** (aucune fusion) |
| `agent/security-rls-auth` | « docs(security): charte de mission et coordination » | Ouvrir après Phase 0, après rebase et retrait des doublons |
| `agent/backend-api-storage` | « docs(backend): charte de mission et coordination » | Idem |
| `agent/crm-real-estate` | « docs(crm): charte de mission et coordination » | Idem |
| `agent/qa-performance` | « docs(qa): charte de mission et coordination » | Idem |
| `agent/flutter-multiplatform` | Aucune PR maintenant | Attendre la fusion de PR #4, puis rebaser ; ne pas dupliquer PR #4 |

## 10. Blocages et points de décision pour Manus

Voir la section `## BLOCAGES POUR MANUS` de `docs/agent-reports/INTEGRATION.md`. Les trois décisions structurantes sont :

1. **PR #4** : qui la rebase, et dans quel ordre par rapport à #20/#21 ?
2. **Migrations** : quelle famille conserve `0013`–`0021` ? Décision BACKEND.
3. **Template de rapport** : valider la version canonique générique et demander aux agents de ne plus la dupliquer.
