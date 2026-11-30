# Statut d'intégration MON-AGENT — carte, dépendances et ordre de fusion

- Agent : **INTEGRATION**
- Branche : `agent/integration-orchestration`
- Base de référence : `main` = `341a4816e8fde1bc9e481758b6adf59f0b288ddd` (inchangé)
- Dernière analyse : 2026-11-30, **rafraîchissement n°7** — audit 0025–0028, CI exact-HEAD, inventaire fonctionnel et traçabilité mission #42
- Orchestrateur : **Manus**

> Ce document est un livrable de coordination. INTEGRATION ne fusionne aucune PR, ne déploie rien et ne modifie ni `main` ni PR #4.

## 1. Carte d'ownership

| Agent | Branche dédiée | Fichiers / domaines propriétaires | Rapport |
|---|---|---|---|
| SECURITY | `agent/security-rls-auth` | `firestore.rules`, `firestore.test.js`, `app/src/main/java/**/auth/**`, `app/core/security.py`, `app/core/rbac.py`, `app/core/rgpd.py`, `app/domain/auth_and_billing.py`, `docs/security/RLS_PROPOSALS.sql`, tests `*security*` | `docs/agent-reports/SECURITY.md` |
| BACKEND | `agent/backend-api-storage` | `monty-saas/backend/app/api/**`, `app/domain/**`, `app/db/**`, `app/core/storage.py`, `app/workers/**`, `alembic/**`, `tests/**`, `requirements.txt` | `docs/agent-reports/BACKEND.md` |
| FLUTTER | `agent/flutter-multiplatform` | `monty-saas/mobile/**`, `.github/workflows/flutter-multiplatform.yml` (branche uniquement) | `docs/agent-reports/FLUTTER.md` |
| CRM-REAL-ESTATE | `agent/crm-real-estate` | `app/domain/crm_service.py`, `real_estate_engines.py`, `marketplace_service.py`, `portfolio_and_leads_service.py`, `pre_etat_date.py`, `app/db/postgres_*repository.py`, écrans CRM `frontend/src/**`, tests CRM | `docs/agent-reports/CRM-REAL-ESTATE.md` |
| QA-PERFORMANCE | `agent/qa-performance` | `monty-saas/backend/tests/**`, `firestore.test.js`, `.github/workflows/monty-ci.yml`, tests/typecheck frontend, `app/src/test/**` | `docs/agent-reports/QA-PERFORMANCE.md` |
| INTEGRATION | `agent/integration-orchestration` | `docs/agent-reports/**`, `docs/agents/**`, `.github/pull_request_template.md` | `docs/agent-reports/INTEGRATION.md` |

Chevauchements d'ownership à arbitrer :

- PR #4 modifie déjà des fichiers BACKEND (`app/api/v1/router.py`, `app/domain/mobile_releases_service.py`, `requirements.txt`) et SECURITY (`AuthScreen.kt`, échange Firebase).
- PR #27 (FLUTTER) est empilée sur une **ancienne** base de PR #4 (`b808623`) ; PR #4 a avancé à `aed6a55`. Les deux branches divergent de 6 commits chacune : #27 doit être rebasée avant toute fusion.
- BACKEND #24 est désormais la version canonique de l'échange Firebase (`7a9a981`) : plafond `advisor`→`AGENT`, agence issue des appartenances `ACTIVE`, `aud`/`iss` stricts, fail-closed. PR #21 est redondante sur ces points.
- SECURITY #23 fournit `docs/security/RLS_PROPOSALS.sql` ; BACKEND doit l'appliquer dans ses migrations, sans que SECURITY édite `alembic/**`.

## 2. Matrice des branches agent

| Agent | Tip | Commits devant `main` | Fichiers | Diffstat vs `main` | PR | Tests locaux (INTEGRATION) |
|---|---|---|---|---|---|---|
| SECURITY | `cc79d4f` | 5 | 12 | +2037 / -19 | #23 (brouillon) | 120 tests : 118 OK, 2 KO APK, 1 skip |
| BACKEND | `bfdf996` | 6 | 28 | +2074 / -105 | #24 (brouillon) | **160 OK, 2 skip** |
| FLUTTER | `070ad2a` | 47 (= 41 PR #4 + 6) | 140 | +11667 / -164 | #27 (brouillon, base PR #4) | Backend 102 OK ; CI Flutter **verte** |
| CRM-REAL-ESTATE | `ef489da` | 8 | 16 | +1442 / -74 | #25 (brouillon) | 118 tests : 115 OK, 2 KO APK, 1 skip |
| QA-PERFORMANCE | `94ce02c` | 11 | 16 | +4129 / -464 | #26 (brouillon) | 104 backend : 1 erreur P1, 1 skip, 1 xfail ; frontend 38 OK ; Firestore 10/10 ; Android 15/15 |
| CONVERGENCE | `4138435` | 46 | 82 | +16623 / -916 | #40 (brouillon) | **338 backend OK**, 13 Firestore émulateur, frontend OK, Android CI OK |
| INTEGRATION | `HEAD` | — | 10 | +1756 / -0 | #22 (brouillon) | Vérifications documentaires OK |

Faits marquants :

- **Template identique sur les 6 branches** : blob `fdbe36325b0635986a5ec3b292ffca0b09587356` pour `docs/agents/RAPPORT_PREUVES_TEMPLATE.md`. Le conflit add/add est neutralisé.
- **BACKEND #24 ferme la faille P1** : `7a9a981` plafonne `advisor` à `AGENT`, dérive l'agence des appartenances `ACTIVE`, refuse un `agency_id` non détenu (403), refuse un projet Firebase vide (503) et compare strictement `aud`/`iss`. SECURITY a re-audité et rend **PASS**.
- **QA #26 n'est plus alignée sur #24** : son test `test_firebase_exchange_role_escalation_fail_closed` attend encore `advisor`→`DIRECTOR` et appelle l'endpoint sans dépendance base. Il doit être retiré ou réécrit ; #24 fournit déjà `test_firebase_exchange_role_escalation.py`.
- **PR #4 a avancé** à `aed6a55` (47 commits, 37 fichiers, +2313/-164) ; #27 est 6 commits derrière et 6 devant. Elle n'est plus un simple sur-ensemble.
- **La branche INTEGRATION reste strictement documentaire**.

## 3. Cartographie des PR ouvertes

24 PR sont ouvertes, **toutes en brouillon sauf #1 et #2**. Les PR #22 à #27 sont les PR des agents ; #40 est la convergence.

| PR | État | Head | Base | Commits | Fichiers / diff | Rôle |
|---|---|---|---|---|---|---|
| #1 | ouverte | `audit/production-readiness-2026-11` | `main` | 12 | ancienne pile | Legacy, autonome |
| #2 | ouverte | `brand/mon-agent-identity-2026` | `audit/production-readiness-2026-11` | 199 | ancienne pile | Base non-ancêtre → rebase |
| #4 | **brouillon** | `migration/flutter-multiplatform-2026-11` @ `aed6a55` | `main` | 47 | 37 fichiers, +2313/-164 | **Intouchable par INTEGRATION** |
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
| #21 | brouillon | `security/firebase-role-resolution` | `main` | 11 | = #20 + 1 | **Superseded par #24** ; ne pas fusionner seule |
| #22 | brouillon | `agent/integration-orchestration` | `main` | — | 10 fichiers, +1756 | **PR INTEGRATION** |
| #23 | brouillon | `agent/security-rls-auth` | `main` | 5 | 12 fichiers, +2037/-19 | **PR SECURITY** |
| #24 | brouillon | `agent/backend-api-storage` | `main` | 6 | 28 fichiers, +2074/-105 | **PR BACKEND** |
| #25 | brouillon | `agent/crm-real-estate` | `main` | 8 | 16 fichiers, +1442/-74 | **PR CRM** |
| #26 | brouillon | `agent/qa-performance` | `main` | 11 | 16 fichiers, +4129/-464 | **PR QA** |
| #27 | brouillon | `agent/flutter-multiplatform` | `migration/flutter-multiplatform-2026-11` | 6 (+41 hérités) | 122 fichiers, +9963/-493 | **PR FLUTTER, rebase PR #4 requis** |
| #40 | brouillon | `integration/firebase-rls-2026-11-29` @ `4138435` | `main` | 46 | 82 fichiers, +16623/-916 | **Convergence testée, CI verte ; ne pas fusionner sans validation Manus** |

PR fermées référencées : **#18** (`hardening/rls-p0-fixes`, fermée non fusionnée) et **#3** (`fix/supabase-session-pooler`, fermée non fusionnée). Leurs branches existent toujours.

## 4. Template canonique et doublons

| Fichier | Branches | Blob | Conclusion |
|---|---|---|---|
| `docs/agent-reports/.gitkeep` | 6/6 | identique | Doublon inoffensif |
| `docs/agents/COORDINATION.md` | 6/6 | identique | Doublon inoffensif |
| `docs/agents/RAPPORT_PREUVES_TEMPLATE.md` | 6/6 | **`fdbe36325b0635986a5ec3b292ffca0b09587356`** | **Aligné, plus de conflit add/add** |
| `monty-saas/backend/tests/test_mobile_releases_and_apk.py` | BACKEND, FLUTTER, QA | non | **Conflit triple** |
| `monty-saas/backend/tests/test_v3_orchestrator_ademe_storage_redis.py` | BACKEND, FLUTTER, QA | non | **Conflit triple** |
| `docs/MON_AGENT_MASTER_PROGRESS.md` | branches docs hors agents | non | Conflit add/add, à consolider par Manus |

Les copies du template sont désormais identiques : elles ne bloquent plus les fusions. Leur suppression reste une tâche d'hygiène, pas un prérequis.

## 5. Conflits constatés (`git merge-tree`, 2026-11-29)

### Entre branches agent

| Paire | Conflits |
|---|---|
| BACKEND + FLUTTER | `app/api/v1/router.py`, `tests/test_mobile_releases_and_apk.py`, `tests/test_v3_orchestrator_ademe_storage_redis.py` |
| BACKEND + QA | `tests/test_mobile_releases_and_apk.py`, `tests/test_v3_orchestrator_ademe_storage_redis.py` |
| FLUTTER + QA | `tests/test_mobile_releases_and_apk.py`, `tests/test_v3_orchestrator_ademe_storage_redis.py` |
| SECURITY + BACKEND | **Aucun** |
| SECURITY + CRM | **Aucun** |
| SECURITY + QA | **Aucun** |
| SECURITY + FLUTTER | **Aucun** |
| CRM + BACKEND / QA / FLUTTER | **Aucun** |
| INTEGRATION + toutes | **Aucun** (template identique) |

### Répétition séquentielle réelle

Branche locale `rehearsal/integration-2026-11-29` créée depuis `main` (`341a481`), **non poussée** :

| Étape | Branche | Résultat | Commit de répétition |
|---|---|---|---|
| 1 | #22 INTEGRATION | Fusion `--no-ff` propre | `849325d` |
| 2 | #24 BACKEND | Fusion `--no-ff` propre | `80b977f` |
| 3 | #23 SECURITY | Fusion `--no-ff` propre | `992acc0` |
| 4 | #25 CRM | Fusion `--no-ff` propre | `fa2b5d0` |
| 5 | #26 QA | **2 conflits de tests** | `82d3fdb` après résolution |
| 6 | #27 FLUTTER | **Non fusionnée** : dépend de PR #4 | — |

Résolution temporaire de #26 (uniquement dans le worktree de répétition) :

- `test_mobile_releases_and_apk.py` → version QA (APK synthétique signé, plus de dépendance à un binaire non versionné).
- `test_v3_orchestrator_ademe_storage_redis.py` → version BACKEND #24 (tests du helper, `iss`, fail-closed). Le test QA `test_firebase_exchange_role_escalation_fail_closed` est **retiré** : il attend `advisor`→`DIRECTOR`, comportement que #24 interdit désormais, et il appelle l'endpoint sans dépendance base.
- Suite intégrée après résolution : **219 tests OK, 1 skip, 1 xfail**.

### PR #4 et #27

| Paire | Conflits |
|---|---|
| PR #4 + #20 | `AuthScreen.kt`, `router.py`, `requirements.txt`, `tests/test_mobile_releases_and_apk.py` |
| PR #4 + #21 | Mêmes fichiers + `tests/test_v3_orchestrator_ademe_storage_redis.py` |
| PR #4 + #13 | `AuthScreen.kt`, `router.py`, `tests/test_mobile_releases_and_apk.py` |
| #27 + état de répétition | `router.py`, `tests/test_mobile_releases_and_apk.py`, `tests/test_v3_orchestrator_ademe_storage_redis.py` |

#27 est basée sur `b808623` ; PR #4 est à `aed6a55`. Divergence : **6 commits de chaque côté**. Un rebase de #27 sur `aed6a55` est obligatoire, puis une nouvelle répétition.

## 6. Dépendances entre migrations Alembic

### Trois familles post-`0012`

```
A (historique) : 0012_v3_orchestrator_and_seller_orders
                 └── 0013_brand_advertising → ... → 0021 (famille #11-#17)

B (PR #20/#21) : 0012_v3_orchestrator_and_seller_orders
                 └── 0013_rls_hardening_service_sessions
                     └── 0014_mobile_release_object_key

C (BACKEND #24): 0012_v3_seller_orders
                 └── 0015_harden_functions
```

- #24 renomme `0008`, `0009`, `0010` et `0012` avec des identifiants ≤ 32 caractères et ajoute `0015_harden_functions`.
- Le `down_revision` de `0015` est dynamique : `0014_rls_hardening` s'il existe, sinon `0013_brand_advertising`, sinon `0012_v3_seller_orders`. Il ne chaîne pas après la famille B.
- `alembic heads` renverra plusieurs têtes si B et A sont fusionnées sans renumérotation.

### Recommandation

1. Fusionner #24 en premier : c'est la fondation de la chaîne (`0012_v3_seller_orders` + `0015_harden_functions`).
2. Rebaser #20/#21 et renuméroter B en `0016_rls_hardening_service_sessions`, `0017_mobile_release_object_key`.
3. Rebaser la famille A et renuméroter `0018`–`0026`.
4. Vérifier `alembic heads` et `alembic upgrade head` sur une base PostgreSQL réelle avant production.

## 7. Vérification sécurité

- SECURITY #23 : 120 tests, 118 OK, 2 KO APK préexistants, 1 skip ; Firestore 13/13.
- BACKEND #24 : **160 tests OK, 2 skip** ; `test_firebase_exchange_role_escalation.py` couvre 22 cas de rôle/agence/jeton/HTTP.
- Re-audit SECURITY de `7a9a981` : **PASS 5/5**.
  - `advisor` plafonné à `AGENT` ; `staff` borné au rôle pro demandé, jamais `SUPER_ADMIN`.
  - Agence issue des appartenances `ACTIVE` ; agence non détenue → 403 ; client sans appartenance confiné à `agency-france-reseau`.
  - `firebase_project_id` vide → 503 ; `aud` et `iss` comparés strictement.
  - E-mail vérifié obligatoire.
- Résidus non bloquants signalés par SECURITY : `staff` non plafonné par l'appartenance, liaison e-mail vs UID, `exp` non obligatoire, helper dupliqué.
- **QA #26 doit être corrigée** : son test attend `advisor`→`DIRECTOR`, contredit #24 et SECURITY. Ne pas fusionner #26 sans retirer/réécrire ce test.
- PR #21 est superseded par #24 sur l'échange Firebase. Elle peut encore porter des apports uniques (rate limiting) ; à arbitrer, ne pas fusionner en l'état.

## 8. Échecs CI et artefacts d'isolation de branche

| Branche | Backend | Android | Frontend | Firestore | Flutter |
|---|---|---|---|---|---|
| #22 INTEGRATION | KO — 2 tests APK | KO — `default_web_client_id` | OK | — | — |
| #23 SECURITY | KO — 2 tests APK | KO — `default_web_client_id` | OK | — | — |
| #24 BACKEND | **OK** | KO — `default_web_client_id` | OK | — | — |
| #25 CRM | KO — 2 tests APK | KO — `default_web_client_id` | OK | — | — |
| #26 QA | KO — P1 `ADMIN_STAFF` | **OK** | OK | **OK** | — |
| #27 FLUTTER | — | — | — | — | **OK** |

Explications :

- **APK (#22/#23/#25)** : `test_mobile_releases_and_apk` échoue sur `test_admin_upload_publish_recommend_and_download_counter` et `test_staged_production_apk_is_present_signed_and_verifiable` parce que `storage/apk/monty-immo-v1.0.apk` n'est pas versionné. #24 ajoute un `skipUnless`, #26 remplace l'artefact par un APK synthétique. Ce n'est pas une régression fonctionnelle.
- **P1 (#26)** : `test_firebase_exchange_role_escalation_fail_closed` provoque `AttributeError: MontyRole.ADMIN_STAFF` sur `router.py` de `main`. #24 corrige le 500 et ferme l'escalade ; #26 doit être rebasée et son test obsolète corrigé.
- **Android (#22/#23/#24/#25)** : `Unresolved reference 'default_web_client_id'`. `AuthScreen.kt` lit `R.string.default_web_client_id`, généré par le plugin Google Services depuis `app/google-services.json`, volontairement non versionné. Le correctif CI (stub sans clé réelle, Java 21, SDK 36) n'existe que dans #26.
- **#27** : `iOS source and dependency check` et `Flutter analyze, test, Android and Web` sont **verts**. Cela ne valide pas l'intégration à `main` : #27 dépend de PR #4.
- Les statuts Vercel rouges sont un quota de déploiement, pas un échec de code.

## 9. Ordre d'intégration corrigé

```
Phase 0  #22 (docs, template identique)
Phase 1  #24 (BACKEND : 7a9a981 auth + migrations 0015)
Phase 2  #23 (SECURITY : RLS, JWT, SSRF, re-audit PASS)
Phase 3  #26 (QA rebasée sur #24/#23 ; APK synthétique ; test auth obsolète retiré)
Phase 4  #25 (CRM)
Phase 5  PR #4 (décision Manus) → rebase #27 sur aed6a55 → #27
Phase 6  famille B #20/#21 renumérotée 0016/0017 (si apports uniques)
Phase 7  famille A #11 → #12 → #13 → #15/#16/#17 renumérotée 0018–0026
Phase 8  #1 / #2 / #5 / #6 / #19
```

Ordre court : **#22 → #24 → #23 → #26 → #25 → PR #4 → #27**.

## 10. PR candidates

| PR | Décision proposée |
|---|---|
| #24 | Fusionner en premier parmi les PR de code : fondation migrations + auth P1. Revue SECURITY déjà PASS. |
| #23 | Fusionner après #24 : aucun conflit, durcissement RLS/JWT/SSRF. |
| #26 | Rebaser sur #24 + #23 ; garder l'APK synthétique et la CI Android ; retirer/réécrire le test auth obsolète. |
| #25 | Fusionner après #24/#23 : aucun conflit. |
| #21 | Ne pas fusionner en l'état : superseded par #24 sur l'auth ; extraire uniquement les apports uniques. |
| #27 | Rebaser sur PR #4 `aed6a55` ; ne pas fusionner avant PR #4. |
| #20 | Rebaser après #24, renuméroter la famille B. |
| #11-#17 | Rebaser après #24, renuméroter la famille A. |
| #2/#5 | Rebase/retarget, hors périmètre agents. |

## 11. Blocages et décisions pour Manus

1. **Migrations** : valider #24 comme fondation, puis B `0016`/`0017`, A `0018`–`0026`. Confirmer l'état réel de la base de production.
2. **Auth Firebase** : #24 `7a9a981` est PASS ; ne pas réintroduire #21/#26 en l'état. Décider du sort de #21 (fermeture ou extraction du rate limiting).
3. **PR #4** : elle a avancé à `aed6a55` ; désigner le propriétaire du rebase de #27 et l'ordre de fusion. INTEGRATION ne peut pas la modifier.
4. **QA #26** : faire corriger le test `test_firebase_exchange_role_escalation_fail_closed` (attente `advisor`→`DIRECTOR` obsolète) et rebaser sur #24/#23.
5. **Template** : aligné sur les 6 branches ; valider la version canonique et planifier le retrait des copies dupliquées.
6. **CI Android** : généraliser le stub `google-services.json` de #26 (ou fournir un vrai fichier via secret) et Java 21/SDK 36.
7. **APK** : publier l'artefact de production ou conserver l'APK synthétique de #26 ; définir `MONTY_APK_PATH` pour la vérification réelle.
8. **PR #11 / #2** : bases non-`main` ou obsolètes ; rebase/retarget requis.
9. **Vercel** : quota de déploiement, pas un échec de code ; re-run après 24 h ou désactiver les previews des branches agent.

## 12. Audit indépendant du 2026-11-30 — 0025–0028, CI et fonctionnalités

Rapports détaillés :

- [`docs/agent-reports/MIGRATIONS_0025_0028_AUDIT.md`](../agent-reports/MIGRATIONS_0025_0028_AUDIT.md)
- [`docs/agent-reports/FEATURE_INVENTORY.md`](../agent-reports/FEATURE_INVENTORY.md)

### CI exact-HEAD

- HEAD : `integration/firebase-rls-2026-11-29` @ `4138435` (PR #40, brouillon).
- Run `46333079829` : **Backend, Firestore, Frontend, Android et Vercel `success`**.
- Vérifications locales : **338 tests backend OK** (PostgreSQL 17.12), **13/13 Firestore émulateur**, frontend `typecheck` + `lint` + `build` OK.
- Android non rejoué localement (Gradle/SDK absents) ; seul le job CI fait foi.
- La CI de la branche documentaire `agent/integration-orchestration` reste **KO** sur les 2 tests APK et `default_web_client_id` : c'est la baseline de `main`, pas la CI de convergence.

### Ce que la CI ne prouve pas

- Firestore = émulateur `demo-no-project`, pas un projet Firebase réel.
- Android = compilation/JVM avec `google-services.json` **stub**, pas de device ni d'Auth Firebase réelle.
- Aucun test réel Stripe, data.gouv/RNIC, ADEME, DVF, OpenAI.
- **Conclusion : CI verte ≠ recette Firebase réelle.**

### Constats migrations

- 0025 : 12 tables en `FORCE RLS` ; policy marketplace anonyme testée (publiée visible, brouillon masqué).
- 0026 : fonctions SQL correctes en isolation, mais **aucun appel runtime** ; `get_current_tenant` accepte un JWT pour un utilisateur inexistant, sans revalidation d'appartenance.
- 0027 : `object_key` créée/backfillée mais **non lue ni écrite** par le runtime ; nouvelles lignes à `''`.
- 0028 : index unique OK, mais `upsert_mobile_release` ne gère que `ON CONFLICT (id)` ; doublon package/version → erreur non traduite en 409.
- `alembic downgrade 0024` retourne 0 mais **ne restaure pas** l'état 0024 (policy et FORCE RLS 0025 restent, colonne 0027 reste).

### Constat fonctionnel

- **CRM** : opérationnel connecté ; cockpit avec fallback local seedé ; repository PostgreSQL CRM non couvert par un test d'intégration dédié.
- **Estimation** : moteur + référentiels opérationnels ; **pas de consommation du cache DVF PostgreSQL** par le moteur ; estimation DVF live non prouvée.
- **Chatbot** : outillé hors ligne opérationnel ; LLM réel non recetté ; mobile Firebase AI Logic non recetté.
- **Copropriété** : code RNIC + Pass opérationnel sous réserve réseau/paiement ; tests mockés, non recetté.
- **Portail particulier** : favoris/inscriptions/annonces partiels ; documents = métadonnées + URL signée, l'UI n'envoie pas le binaire ; mobile Firestore non recetté.

### Nouvelles décisions pour Manus

1. **P1 session** : décider du câblage de `monty_auth_validate_session` dans `get_current_tenant` (ou service équivalent) avant de considérer 0026 livrée.
2. **P1 confiance Firebase** : ne pas exposer `monty_auth_firebase_exchange` avec un booléen `p_email_verified` fourni par l'appelant.
3. **P2 APK** : câbler `object_key` et traduire la violation 0028 en 409.
4. **P2 downgrade** : assumer forward-only ou rendre 0025/0027 réversibles ; ne pas présenter le downgrade comme une restauration.
5. **P2 tests** : ajouter des tests fonctionnels permanents 0025/0026 et un test de doublon 0028.
6. **Recette** : planifier une vraie recette Firebase staging (Auth + Firestore + mobile) et des essais Stripe/data.gouv/ADEME/DVF, séparés de la CI.

## 13. Traçabilité de la mission GitHub #42

Source : [issue #42 — MISSION PRIORITAIRE](https://github.com/alexandredmingues-cloud/Apps-MAI/issues/42), consultée le 2026-11-30.

| Livrable mission | État INTEGRATION | Emplacement / limite |
|---|---|---|
| A. Rapport d'état daté avec SHA de base et HEAD de chaque PR | **Partiel** | Tips, branches et diffstats dans §2–§3 ; les SHA de base de chaque PR ne sont pas tous figés. |
| B. Matrice PR / dépendances / doublons / conflits / ordre | **Couvert** | §3–§8, avec ordre de convergence et répétition de fusion. |
| C. Rapport sécurité avec scénarios et verdicts | **Partiel** | RLS 0025, fonctions 0026, 0027/0028 et échange Firebase audités ; Stripe, RNIC, stockage et secrets non recettés en réel. |
| D. Matrice CI exacte avec liens vers les runs | **Partiel** | Run #40 `46333079829` et rejeux locaux documentés ; tous les runs des PR #22–#27 ne sont pas listés avec URL. |
| E. Audit produit fonctionnalité par fonctionnalité | **Couvert** | `docs/agent-reports/FEATURE_INVENTORY.md` ; plusieurs verdicts restent « partiel » faute de recette réelle. |
| F. Blocages P0/P1/P2, responsable, prochaine action | **Partiel** | §12 et rapport INTEGRATION ; l'ownership de chaque prochaine action reste à arbitrer par Manus. |
| G. Note objective sur 10 | **À produire** | Nécessite l'arbitrage Manus/GPT-6 ; INTEGRATION ne note pas seule la livrabilité produit. |

Conséquence : la mission est correctement cadrée, mais les livrables C, D, F et G ne sont pas encore « complets » au sens de la mission. Le prochain lot INTEGRATION doit produire la matrice CI exhaustive et la liste des actions avec responsable.
