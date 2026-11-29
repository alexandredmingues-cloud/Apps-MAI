# Convergence Firebase / RLS — PR #5, #21, #23, #24

**Date** : 2026-11-29
**Auteur** : agent SECURITY (OpenHands) pour Manus
**Périmètre** : définir et sécuriser la convergence des PR #5, #21, #23, #24 autour
d'une architecture Firebase/RLS unique.
**Interdits respectés** : aucune modification de `main`, aucune action sur la PR #4
Flutter, aucune fusion de PR, aucun déploiement.

## 1. Inventaire réel des PR

Les SHAs renvoyés par l'API GitHub pour #23/#24 étaient obsolètes ; les têtes réelles
après `git fetch` sont ci-dessous.

| PR | Branche | Tête réelle | Base | Rôle dans la convergence |
|---|---|---|---|---|
| #24 | `agent/backend-api-storage` | `5300a64` | `main` (`341a481`) | **Socle backend RLS/Firebase** : `0015_harden_functions`, `0020`→`0024`, contexte RLS signé, cap du rang, claim authentifié, scripts rôles/secret. |
| #21 | `security/firebase-role-resolution` | `7eb1fad` | `main` | **Source Firebase/role resolution + hardening** : test réel de la garde d'élévation, throttling, login timing, HTTP hardening, storage fail-fast, APK, `0013`/`0014`. |
| #5 | `fix/step2-production-hardening-2026-11-27` | `5e2b2b3` | `brand/mon-agent-identity-2026` (`06a5580`) | **Source legacy** : session revalidation (`0015`), RLS force/payment (`0016`/`0017`), mobile version uniqueness (`0018`), RNIC/billing. Base **brand**, pas `main`. |
| #23 | `agent/security-rls-auth` | `bc74dcf` (plan) / `ac58b56` (Firestore/CI) | `main` | **Couche SECURITY** : Firestore rules/tests (entitlements server-owned), auth Java, RBAC/JWT/SSRF, tests sécurité, rapports §14→§19, propositions RLS, CI émulateur. Aucune migration. |

> La PR #23 a été réécrite par un acteur concurrent : `ac58b56` = `42c7694` (§18 PASS)
> + 4 commits Firestore/CI (entitlements server-owned, tests émulateur, CI Android/lint).
> Le plan de convergence est rebasé en `bc74dcf` et poussé en fast-forward ; il préserve
> ces 4 commits. Le corps de PR doit être rafraîchi par Manus.

## 2. Architecture cible

```
Firebase Auth (client Android/Web)
  └─ ID token (custom claims staff/advisor)
       └─ POST /auth/firebase-exchange
            ├─ vérifie le token Firebase
            ├─ résout le rôle : staff + membership ; advisor plafonné AGENT ;
            │  agence demandée = membership ; client confiné à l'agence publique
            └─ émet un JWT backend court (sub, aid, role, scopes)
                 └─ TenantContext
                      └─ set_rls_context() : jeton HMAC (RLS_CONTEXT_SECRET)
                           └─ PostgreSQL monty_verified_rls_payload()
                                ├─ helpers monty_current_user_id/agency/role
                                ├─ monty_current_role_rank = LEAST(membership, rôle signé)
                                │  (SUPER_ADMIN = 100)
                                └─ RLS 0020–0024 + FORCE RLS des autres tables tenant
```

Règles d'architecture :

1. **Firebase est l'IdP, pas l'autorité d'agence.** Les claims `staff`/`advisor` sont
   vérifiés par le backend ; `advisor` est plafonné à `AGENT` ; l'agence est toujours
   confrontée à `agency_memberships`.
2. **Le JWT backend est la seule autorisation API.** Le contexte RLS est un jeton HMAC
   court, vérifié en base ; aucun GUC `app.current_*` n'est une source d'autorisation.
3. **Le rang est plafonné par le rôle signé** (`0024`) : un advisor AGENT avec une
   membership DIRECTOR vaut 20, pas 40.
4. **Firestore reflète la même isolation** : `firestore.rules` + `firestore.test.js`
   (émulateur) ; pas de rôle client auto-attribué ; **plan/entitlements server-owned**
   (un client ne peut pas activer un plan payant ni modifier son entitlement).
5. **Séparation des rôles PostgreSQL** : `monty_app` (NOSUPERUSER NOBYPASSRLS),
   `monty_service`/`monty_auth` (BYPASSRLS, service/migration), secret HMAC dans
   `monty_private`, advisory lock des migrations.
6. **PR #4 Flutter** : hors périmètre ; son client devra consommer le JWT backend, sans
   modification dans cette convergence.

## 3. Matrice de chevauchement

Fichiers modifiés par chaque PR (base `main`, sauf #5 base `brand`) :

| Paire | Fichiers communs | Conflits de fusion réels |
|---|---:|---:|
| #24 + #21 | 16 | **12** |
| #24 + #5 | 7 | **9** |
| #24 + #23 | 6 | **1** (`auth_and_billing.py`) |
| #21 + #5 | 11 | **13** |
| #21 + #23 | 4 | **3** (`monty-ci.yml`, `rbac.py`, `auth_and_billing.py`) |
| #5 + #23 | 1 | **1** (`monty-ci.yml`) |

Fichiers uniques à porter (hors doublons) :

- **#24 (37)** : migrations `0015`/`0020`–`0024`, `db/session.py`, `runtime_guard.py`,
  scripts rôles/secret, workers, tests RLS, `render.yaml`, Docker.
- **#21 (29)** : `0013`/`0014`, `test_firebase_role_resolution.py`, throttling, login
  timing, HTTP hardening, storage fail-fast, APK, `marketplace_router.py`,
  `price_index_router.py`, `AGENTS.md`, docs audit.
- **#5 (17)** : `0015_auth_session_revalidation`, `0016_force_rls`, `0017_payment_rls`,
  `0018_mobile_version_uniqueness`, `notaries_rnic_router.py`, tests session/billing/
  RLS, doc runtime role, `STEP_14` (mobile, pas Flutter).
- **#23 (6)** : `firestore.rules`, `firestore.test.js`, `test_security_hardening.py`,
  `SECURITY.md`, `CHARTE_SECURITY.md`, `RLS_PROPOSALS.sql`.

## 4. Divergence Alembic

Chaînes actuelles :

```
main 0012
├─ #21 : 0013_rls_hardening_service_sessions → 0014_mobile_release_object_key
├─ #5  : 0013_brand_advertising → 0014_rls_hardening → 0015_auth_session_revalidation
│        → 0016_force_rls → 0017_payment_entitlement_rls → 0018_mobile_version
└─ #24 : 0015_harden_functions (resolve 0012/0013_brand/0014_rls) → 0020 → 0021
         → 0022 → 0023 → 0024
```

Problèmes :

- `resolve_down_revision()` de #24 ne connaît que `0013_brand_advertising` et
  `0014_rls_hardening` ; il ne chaîne ni les `0015`–`0018` de #5 ni les `0013`/`0014`
  de #21. Une fusion directe crée **plusieurs têtes**.
- #5 et #21 créent chacun un `0013`/`0014` différent ; #5 et #24 créent chacun un
  `0015` différent.
- #21 `0013` contient des policies `rnic`/`seller` anciennes ; #5 `0017` aussi. #24
  `0020` est l'autorité sur ces tables. Laisser les anciennes policies créerait des
  policies permissives **en OR** et élargirait l'accès.
- #5 est basé sur `brand/mon-agent-identity-2026` : une fusion directe importerait la
  publicité de marque dans `main`, hors sujet Firebase/RLS.

### Chaîne cible recommandée (la moins invasive)

Conserver la chaîne auditée #24 et **porter les migrations uniques après `0024`** :

```
0012
 → 0015_harden_functions            (déjà #24, resolve 0012)
 → 0020_rls_service_policies
 → 0021_rls_role_hardening
 → 0022_rls_residual_fixes
 → 0023_signed_rls_context_port
 → 0024_role_rank_cap
 → 0025_rls_foundation_other_tables (nouveau : FORCE RLS news/AI/module/price
                                     + policy publique marketplace ; source #21 0013,
                                     SANS les policies rnic/seller supersédées)
 → 0026_auth_session_revalidation   (nouveau : source #5 0015)
 → 0027_mobile_release_object_key   (nouveau : source #21 0014)
 → 0028_mobile_release_version_uniqueness (nouveau : source #5 0018)
```

- **Ne pas fusionner** les fichiers de migration #5/#21 tels quels : porter leur SQL
  dans les nouvelles révisions, avec de nouveaux IDs, et adapter les tests statiques.
- **Ne pas porter** #5 `0016_force_rls` (doublon de #21 `0013`), #5 `0017_payment_rls`
  (supersédé par #24 `0020`), #5 `0014_rls_hardening` (brand + doublons).
- **Porter** #21 `0013` uniquement pour FORCE RLS news/AI/module/price + policy publique
  marketplace ; exclure ses policies `rnic`/`seller`.
- **Porter** #21 `0014` (object key) et #5 `0018` (unicité version) : les deux sont
  uniques et nécessaires au flux APK.
- **Porter** #5 `0015` (session revalidation) : unique, nécessaire au code `deps.py`.
- **Brand** : si la PR marque est fusionnée, elle apporte `0013_brand`/`0014_rls` avant
  #24 ; `resolve_down_revision()` chaîne alors après `0014_rls`. Sinon, laisser #5
  `0013_brand`/`0014_rls` hors de la chaîne sécurité.
- Vérifier `alembic heads` = **une seule tête** (`0028`) et `alembic upgrade head` sur
  une base 0020 réelle.

## 5. Ordre de convergence et propriété

Branche d'intégration dédiée (INTEGRATION), **jamais `main`** :

1. **Base `main` → merge #24** (`5300a64`). #24 est l'autorité RLS/Firebase ; ses tests
   288/2 doivent rester verts.
2. **Porter #21** : `test_firebase_role_resolution.py`, throttling, login timing, HTTP,
   storage fail-fast, APK, `0014` → `0027`, et le socle RLS `0013` → `0025` (sans les
   policies rnic/seller). Rebaser les tests sur le `router.py`/`security.py`/`rbac.py`
   de #24 ; ne pas réintroduire d'anciens GUC.
3. **Porter #5** : `0015` → `0026`, `0018` → `0028`, `notaries_rnic_router.py`, tests
   session/billing/RLS. Ne pas merger la base brand ni `0016`/`0017`.
4. **Merge #23 en dernier** : Firestore rules/tests, auth Java, RBAC/JWT/SSRF, docs.
   Résoudre `auth_and_billing.py` (1 conflit avec #24), `rbac.py` et `monty-ci.yml`
   (avec #21), `monty-ci.yml` (avec #5).
5. **Gates** puis PR d'intégration en brouillon. #5/#21/#24 deviennent superseded ;
   #23 est mise à jour ; **#4 Flutter n'est pas touchée**.

Propriétaires :

- **#24 BACKEND** : 0020–0024, scripts rôles/secret, Firebase P1 ; reviewer des ports
  0025–0028.
- **#21 SECURITY/BACKEND** : tests Firebase role resolution, hardening, `0025`/`0027`.
- **#5 BACKEND/STORAGE** : session revalidation, mobile, RNIC/billing, `0026`/`0028`.
- **#23 SECURITY** : Firestore/Java/docs, verdict §18, revue sécurité finale.
- **INTEGRATION** : branche, merges, résolution des conflits backend.
- **Manus** : décisions de scope (brand, PR #5), mise à jour des PR, merge final.

## 6. Résolution des conflits (fichiers chauds)

| Fichier | Décision |
|---|---|
| `alembic/env.py` | #24 gagne (advisory lock + résolution) ; pas de retour aux versions #21/#5. |
| `app/api/v1/router.py` | #24 gagne (Firebase P1, RLS, claim authentifié) ; porter les ajouts APK/mobile de #21. |
| `app/api/v1/deps.py` | Fusion #21 + #5 (RLS guard, session revalidation, login timing) ; **aucun GUC brut**, utiliser `tenant_db_session`/`set_rls_context` de #24. |
| `app/core/security.py` | #24 (JWT signé, Firebase) + #21 (login timing) ; revue sécurité. |
| `app/core/rbac.py` | #24 (rang/advisor cap) + #21 (rôle Firebase) + #23 (RBAC) ; revue 3-way. |
| `app/core/config.py` | #24 (`RLS_CONTEXT_SECRET`) + réglages #21. |
| `app/core/storage.py` | #24 (storage/workers) + fail-fast/APK #21/#5 ; tests APK. |
| `app/db/session.py` | #24 (contexte signé) + logique session revalidation #5 ; pas de `set_config` brut. |
| `app/db/postgres_*.py` | #24 (requêtes tenant/RLS) + correctifs #21/#5 ; revue RLS. |
| `app/domain/auth_and_billing.py` | #24 (claim actor/email) + #23 (in-memory email/actor) ; #21 mineur. |
| `app/api/v1/billing_router.py` | #21/#5 ; vérifier RLS payment #24. |
| `app/api/v1/mobile_releases_router.py` / `mobile_releases_service.py` | #21 object key + #5 unicité version ; ordre 0027→0028. |
| `render.yaml` | #24 service/RLS secret + #5 ; garder les 3 pools. |
| `firestore.rules` / `firestore.test.js` / Java auth | #23 ; pas de conflit backend ; conserver les tests entitlements server-owned. |
| `.github/workflows/monty-ci.yml` | #23 (émulateur Firestore + Android/lint) + #21/#5 CI ; merge manuel, garder les jobs des trois. |
| `AGENTS.md`, CI, docs | #21/#23/#24 ; merge documentaire. |

## 7. Gates de vérification

1. `alembic heads` → une seule tête ; upgrade réel `0020→head` ; downgrade
   `head→0024→0023→0022` ; 5 RPC sans `set_config`.
2. Tests backend : **≥288** (#24) + tests #21 (Firebase role, throttling, login timing,
   HTTP, APK, storage, RLS coverage) + tests #5 (session, billing, RLS tenant) +
   `test_security_hardening.py` #23.
3. RLS : jeton AGENT + membership DIRECTOR → rang 20, invitation ADMIN refusée ;
   DIRECTOR → 40 ; SUPER_ADMIN → 100 ; forgé/expiré → 0 ; secret illisible ;
   **aucune policy dupliquée** (`test_each_table_has_one_policy_per_command`) ;
   FORCE RLS sur toutes les tables tenant.
4. Firebase : advisor plafonné AGENT ; agence spoofée refusée ; client confiné ;
   aucun JWT pour un compte non authentifié.
5. Firestore : `npm test` (émulateur) ; agence A ne lit/écrit pas B ; rôles staff/
   advisor ; pas d'auto-élévation ; **plan/entitlements server-owned** (rejet d'une
   activation payante côté client).
6. PR #4 Flutter : **0 fichier modifié** ; `main` : **0 commit direct**.

## 8. Blocages / actions Manus

- [ ] **Têtes de PR obsolètes** : l'API GitHub renvoie `ac58b56` (#23) et `88f7eb2`
  (#24) alors que les branches réelles sont `9218485` et `5300a64`. Rafraîchir les PR.
- [ ] **#23** : `bc74dcf` est poussé (fast-forward) ; il contient §18 + ce plan et
  préserve `ac58b56` (Firestore/CI). Rafraîchir le corps de PR côté Manus.
- [ ] **#5** : ne pas merger la base `brand` ; extraire uniquement `0015`, `0018`,
  `notaries_rnic_router.py` et les tests. Décider du sort de `0013_brand`/`0014` (PR
  marque séparée).
- [ ] **#21** : ne pas merger `0013`/`0014` tels quels ; porter `0025`/`0027` et
  rebaser les tests Firebase sur #24.
- [ ] **#24** : conserver 0020–0024 comme autorité ; reviewer les ports 0025–0028.
- [ ] **INTEGRATION** : créer la branche de convergence, exécuter les merges, résoudre
  les 12+9+13 conflits backend, produire une PR brouillon.
- [ ] **Aucun merge/deploy** sans revue SECURITY finale et gates verts ; **PR #4
  Flutter intacte**.
