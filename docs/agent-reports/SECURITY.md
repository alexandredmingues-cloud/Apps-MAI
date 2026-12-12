# Rapport de preuves — SECURITY

- Agent : **SECURITY**
- Branche : `agent/security-rls-auth`
- Base : `main` (lecture seule)
- Date : 2026-11-29
- Commit(s) : voir §4 et le message de clôture (plusieurs commits sur la branche dédiée)

> Ce rapport suit le modèle `docs/agents/RAPPORT_PREUVES_TEMPLATE.md` et la charte
> `docs/agents/CHARTE_SECURITY.md`. **Aucune** modification de `main`, de PR #4,
> aucune fusion, aucun déploiement.

---

## 1. État initial constaté (avant toute modification)

- Branche de travail confirmée : `agent/security-rls-auth` (déjà créée sur `origin`).
- Dépôt en clone superficiel (`git rev-parse --is-shallow-repository` = `true`).
- `main` = `341a481 feat: secure payment flow and authorize advisors` (grafté).
- Arborescence examinée : `firestore.rules` (963 lignes), `firestore.test.js` (1137 lignes),
  backend FastAPI `monty-saas/backend`, app Kotlin `app/src/main/java/**`.
- Fichiers du périmètre lus en intégralité : `firestore.rules`, `firestore.test.js`,
  `app/core/security.py`, `app/core/rbac.py`, `app/core/rgpd.py`,
  `app/domain/auth_and_billing.py`, `app/src/main/java/com/example/ui/auth/AuthScreen.kt`.
- Lectures d'audit complémentaires (hors périmètre d'édition) : `app/api/v1/deps.py`,
  `app/api/v1/router.py` (échange Firebase), `app/db/session.py` (contexte RLS),
  `app/db/postgres_repositories.py` (invitations), migrations Alembic RLS.

### Cartographie Firestore (collections et modèle d'accès)

| Chemin | Lecture | Écriture | Isolation |
|---|---|---|---|
| `users/{uid}` | owner | refusée (Admin SDK) | par utilisateur |
| `users/{uid}/clients/{id}` | owner | owner, champs allowlist | par utilisateur |
| `users/{uid}/properties/{id}` | owner **ou `staff`** | owner (+ `staff` modération) | par utilisateur / modération |
| `users/{uid}/visits|offers|buyer_chats|seller_dossiers` | owner | owner (+ staff sur dossier) | par utilisateur |
| `agencies/{id}` | membre (`memberUids`) | directeur | par agence |
| `agencies/{id}/members/{uid}` | membre/directeur | directeur | par agence |
| `agencies/{id}/contacts|tasks|audit_logs` | `viewerUids` + membre | assigné / directeur | par agence |
| `agency_invites/{code}` | **tout utilisateur connecté** (avant correctif) | directeur / claim | fuite de métadonnées |

### Cartographie RLS PostgreSQL

Politiques `tenant_isolation_*` présentes sur la majorité des tables, filtrant sur
`monty_current_agency_id()` / `monty_current_role()` / `monty_current_user_id()`.
**Anomalies structurelles relevées** (voir section 7) : tables sans RLS, tables avec
RLS sans `FORCE` (contournement possible par le propriétaire de table).

---

## 2. Baseline des tests (AVANT correctif)

| Commande | Résultat | Détail |
|---|---|---|
| `cd monty-saas/backend && python -m compileall -q app tests` | OK | compilation bytecode |
| `python -m unittest discover -s tests -v` | **94 tests — 90 OK / 2 KO / 1 skip** | 2 KO préexistants (`test_mobile_releases_and_apk`, APK de production absent du dépôt) ; 1 skip (`_resolve_firebase_role` absent de `router.py`) |
| `npm test` (émulateur Firestore) | **10/10 OK** | `firestore.test.js`, émulateur `demo-no-project` |

Détail des 2 échecs préexistants (non liés à la sécurité, identiques après nos changements) :

```
FAIL: test_admin_upload_publish_recommend_and_download_counter
  AssertionError: False is not true  (APK staged absent)
FAIL: test_staged_production_apk_is_present_signed_and_verifiable
  AssertionError: unexpectedly None (APK staged absent)
```

Environnement : Python 3.13.15, Node 24.22.2, npm 12.2.2. JRE `default-jre-headless`
(OpenJDK 21) et `npm ci` installés pour faire tourner l'émulateur Firestore.

---

## 3. Failles identifiées, reproduites AVANT correction

Méthode : chaque faille a d'abord été reproduite par un test qui **échoue** sur le code
d'origine (« Expected request to fail, but it succeeded » / « PermissionError not
raised »), puis corrigée, puis rejouée.

| ID | Sévérité | Emplacement | Faille | Preuve de reproduction |
|---|---|---|---|---|
| F1 | **Élevée** | `firestore.rules` (`isAgencyMember`, update `agencies` self-join) | Un membre révoqué uniquement via `memberUids` conserve l'accès tant que son doc membre reste ACTIF ; il peut **se ré-ajouter** dans `memberUids`. Contournement de révocation / ré-entrée multi-tenant. | Test « Cross-agency isolation… » → `Error: Expected request to fail, but it succeeded.` |
| F2 | Moyenne | `firestore.rules` (`agency_invites` get) | Tout utilisateur connecté peut lire une invitation par code (agencyId, directorUid, targetEmail) → énumération / fuite de métadonnées inter-agences. | Test « Invite metadata… » → `Error: Expected request to fail, but it succeeded.` |
| F3 | **Élevée** | `app/domain/auth_and_billing.py` (`create_invite`) | Un `ADMIN` (permission `TEAM_MANAGE`) pouvait inviter un `DIRECTOR` → élévation vers `BILLING_MANAGE`/`AGENCY_MANAGE`. | Test « admin_cannot_invite_equal_or_higher… » → `AssertionError: PermissionError not raised` |
| F4 | **Élevée** | `app/domain/auth_and_billing.py` (`claim_invite`) | Un code d'invitation visant un **compte existant** délivrait un JWT sans vérifier le mot de passe du compte → prise de contrôle de compte. | Test « claim_for_existing_account… » → `AssertionError: ValueError not raised` |
| F5 | Moyenne | `app/domain/auth_and_billing.py` (`BillingService.get_agency_billing`) | Aucun contrôle RBAC : un `BUYER`/`SELLER`/`AGENT`/`ADMIN` pouvait lire l'état de facturation (dont `stripe_customer_id`, `stripe_subscription_id`). Défense en profondeur (route déjà protégée). | Test « billing_state_requires… » → `AssertionError: PermissionError not raised` |
| F6 | Moyenne | `app/core/security.py` (`InputSanitizer.sanitize_public_http_url`) | Anti-SSRF contournable par formes IP ambiguës (`2130706433`, `0x7f.0.0.1`, `017700000001`, `127.1`), suffixe point, domaines internes. | Test « ambiguous_and_internal_hosts… » → `AssertionError: 'http://2130706433/' != ''` |
| F7 | Faible/Moyenne | `app/core/security.py` (`decode_access_token`) | Absence de validation `sub`/`aid`, exp manquante acceptée (`int(0)`), pas de borne de taille. | Test « missing_identity_claims… » → `AssertionError: ValueError not raised` |
| F8 | **Élevée** (hors périmètre, voir §11/§13) | `app/api/v1/router.py` (échange Firebase) | (a) `MontyRole.ADMIN_STAFF` **n'existe pas** → `AttributeError` (endpoint cassé pour staff/advisor). (b) logique inline : un claim `advisor` pouvait demander `DIRECTOR` (aurait accordé `BILLING_MANAGE`). (c) `agency_id` client non vérifié (spoofing d'agence). | **P1 `e736179` = FAIL (§11), puis `7a9a981` = PASS (§13)** : advisor plafonné AGENT, agence vérifiée, aud/iss stricts, fail-closed. Résidus non bloquants listés §13. |

Commande de reproduction Firestore (avant correctif) et extrait de sortie :

```
npx firebase emulators:exec --only firestore --project demo-no-project \
  "node --test --test-name-pattern='Cross-agency isolation|Invite metadata' firestore.test.js"
✖ Cross-agency isolation: … (8859ms)
  Error: Expected request to fail, but it succeeded.
✖ Invite metadata is not disclosed … (264ms)
  Error: Expected request to fail, but it succeeded.
ℹ tests 2   ℹ pass 0   ℹ fail 2
```

Commande de reproduction Python (avant correctif) :

```
python -m unittest tests.test_security_hardening -v
FAIL: test_billing_state_requires_billing_manage_permission ... PermissionError not raised
FAIL: test_claim_for_existing_account_requires_that_account_password ... ValueError not raised
FAIL: test_admin_cannot_invite_equal_or_higher_privilege_roles ... PermissionError not raised
FAIL: test_missing_identity_claims_are_rejected ... ValueError not raised
FAIL: test_ambiguous_and_internal_hosts_are_rejected ... 'http://2130706433/' != ''
FAIL: test_tenant_context_rejects_cross_agency_access ... (attente de test erronée, corrigée)
ERROR: test_dns_resolution_rejects_hostname_pointing_to_private_ip ... (option resolver absente)
Ran 13 tests — FAILED (failures=6, errors=1)
```

---

## 4. Modifications

`git diff --stat origin/main...HEAD -- firestore.rules firestore.test.js monty-saas/backend docs/security`
(code + tests + propositions RLS ; le rapport et les docs de charte sont comptés à part) :

```
 docs/security/RLS_PROPOSALS.sql                     | 198 +++++++++++++
 firestore.rules                                     |  37 +++--
 firestore.test.js                                   | 338 +++++++++++++++++++++++
 monty-saas/backend/app/core/rbac.py                 |  42 +++++
 monty-saas/backend/app/core/security.py             | 153 +++++++++----
 monty-saas/backend/app/domain/auth_and_billing.py   |  19 +-
 monty-saas/backend/tests/test_security_hardening.py | 516 +++++++++++++++++++++++
 7 files changed, 1284 insertions(+), 19 deletions(-)
```

Le diff complet inclut aussi `docs/agent-reports/SECURITY.md` (ce rapport), ainsi que
`docs/agents/*` et `docs/agent-reports/.gitkeep` **issus du commit de charte préexistant
`04acb1f`** déjà présent sur la branche dédiée (non fusionné dans `main`), et non de cette
session.

Fichiers modifiés / ajoutés (tous dans le périmètre autorisé) :

- `firestore.rules` — isolation stricte, révocation effective, anti-énumération des invitations.
- `firestore.test.js` — 3 tests de non-régression Firestore (isolation/révocation, invitations,
  isolation négative A↔B sur contacts/tasks/audit/invitations).
- `monty-saas/backend/app/core/rbac.py` — `ROLE_RANK`, `INVIABLE_STAFF_ROLES`, `can_assign_role()`.
- `monty-saas/backend/app/core/security.py` —
  `decode_access_token` strict (sub/aid/exp/taille), `resolve_firebase_role()` fail-closed,
  `sanitize_public_http_url` durci (IP ambiguës, domaines internes, résolution DNS optionnelle),
  limite de taille webhook Stripe.
- `monty-saas/backend/app/domain/auth_and_billing.py` —
  `create_invite` refuse l'escalade, `claim_invite` exige le mot de passe du compte existant,
  `get_agency_billing` exige `BILLING_MANAGE`.
- `monty-saas/backend/tests/test_security_hardening.py` — 26 tests de non-régression sécurité
  (dont matrice RBAC rôles non privilégiés et injection du contexte RLS).
- `docs/security/RLS_PROPOSALS.sql` — propositions RLS idempotentes pour BACKEND
  (`seller_pack_orders`, `agency_memberships`, `agency_invites`, `rnic_access_passes`,
  `stripe_webhook_events`), sans modification d'`alembic/`.
- `docs/agent-reports/SECURITY.md` — ce rapport.

### Détails des correctifs Firestore

1. `isAgencyMember(agencyId)` vérifie désormais **deux** conditions :
   `request.auth.uid in agencies/{id}.memberUids` **ET** doc membre `status == 'ACTIVE'`.
   → retirer l'UID de `memberUids` révoque immédiatement, même si le doc membre est obsolète.
2. `isAgencyDirector` s'appuie sur `isAgencyMember` (donc sur `memberUids`).
3. Branche « self-join » de `agencies.update` : ajout de
   `!exists(members/{request.auth.uid})` + rôle cible `AGENT` → un révoqué ne peut pas
   se ré-insérer dans `memberUids`.
4. `agency_invites.get` : réservé au directeur émetteur ou au destinataire
   `email_verified` correspondant (invitations ouvertes sans `targetEmail` toujours lisibles
   par le porteur du code secret).

### Détails des correctifs Python

- `can_assign_role` : hiérarchie stricte (SUPER_ADMIN jamais attribuable ; `ADMIN` ne peut
  pas créer `ADMIN`/`DIRECTOR` ; `DIRECTOR` peut nommer un co-`DIRECTOR`).
- `claim_invite` : `verify_password()` obligatoire si l'e-mail cible possède déjà un compte.
- `get_agency_billing` : `ctx.require_permission(Permission.BILLING_MANAGE)`.
- `sanitize_public_http_url` : rejet des IP décimales/hex/octales ambiguës, du suffixe point,
  des `.local/.internal/.home.arpa/.lan`, IPv4-mapped IPv6 ; `resolver=` optionnel pour
  contrer le DNS rebinding.
- `decode_access_token` : secret non vide, taille ≤ 8192, `sub`/`aid` non vides,
  `exp` numérique > 0 ; signature et `alg=HS256` toujours vérifiés en temps constant.
- `resolve_firebase_role` : sans claim `staff`/`advisor` → `BUYER`/`SELLER` au mieux ;
  `advisor` plafonné `AGENT` ; `staff` jusqu'à `DIRECTOR`, jamais `SUPER_ADMIN`.
- Webhooks Stripe : rejet payload vide ou > 1 000 000 octets (anti-DoS mémoire),
  en plus de la vérification HMAC + fenêtre anti-rejeu 300 s déjà en place.

---

## 5. Preuves de correction (commandes + sorties)

### 5.1 Firestore — après correctif (13/13)

```
npm test
✔ Unauthenticated user cannot read or write any Monty Immo collection
✔ Owner can create and partially update ClientDossier; …
✔ Cross-user isolation prevents Bob from reading or modifying Alice's workspace
✔ Multi-agency RBAC: Director creates agency, invites collaborator, isolates Agent A vs Agent B, …
✔ Seller workspace dossiers: …
✔ Properties: owner with advisor claim …
✔ RGPD compliance & Spatial commute search: …
✔ Seller listing workflow: Particulier cannot self-publish; only staff moderates to PUBLIEE
✔ Agency membership hardening: no arbitrary memberUids, director-only removal, …
✔ Kotlin PropertyItem.toCreateMap() full 56-field payload and update pass cleanly
✔ Cross-agency isolation: revoked membership cannot be re-established and residual member docs grant no access
✔ Invite metadata is not disclosed to unrelated signed-in users of another agency
✔ Negative isolation: agency A member cannot read or write agency B contacts, tasks, audit logs or invites
ℹ tests 13   ℹ pass 13   ℹ fail 0
Script exited successfully (code 0)
```

### 5.2 Python — tests sécurité dédiés (26/26)

```
python -m unittest tests.test_security_hardening -v
test_admin_cannot_invite_equal_or_higher_privilege_roles ... ok
test_director_can_invite_admin_but_never_super_admin ... ok
test_client_roles_cannot_invite ... ok
test_claim_for_existing_account_requires_that_account_password ... ok
test_billing_state_requires_billing_manage_permission ... ok
test_unverified_token_cannot_obtain_professional_role ... ok
test_advisor_claim_is_capped_at_agent ... ok
test_staff_claim_never_yields_super_admin ... ok
test_non_dict_claims_are_fail_closed ... ok
test_ambiguous_and_internal_hosts_are_rejected ... ok
test_public_urls_are_preserved ... ok
test_dns_resolution_rejects_hostname_pointing_to_private_ip ... ok
test_empty_and_oversized_payloads_are_rejected ... ok
test_tampered_signature_is_rejected ... ok
test_token_roundtrip_still_works ... ok
test_missing_identity_claims_are_rejected ... ok
test_oversized_token_is_rejected ... ok
test_tenant_context_rejects_cross_agency_access ... ok
test_only_super_admin_reads_other_agency_private_notes ... ok
test_client_roles_have_no_backoffice_permission ... ok
test_assistant_cannot_access_private_notes_or_admin_capabilities ... ok
test_agent_admin_director_ceiling ... ok
test_super_admin_has_every_permission ... ok
test_cross_agency_context_is_rejected_for_unprivileged_roles ... ok
test_private_notes_are_scoped_by_agency_and_role ... ok
test_unprivileged_role_context_is_injected_verbatim ... ok
Ran 26 tests — OK
```

### 5.3 Reproduction du test négatif Firestore sur les règles d'origine

Le même test `Negative isolation…` exécuté contre `origin/main:firestore.rules` (règles
d'avant correctif) **échoue**, ce qui prouve qu'il détecte bien la régression :

```
npx firebase emulators:exec --only firestore --project demo-no-project \
  "node --test --test-name-pattern='Negative isolation' firestore.test.js"
✖ Negative isolation: agency A member cannot read or write agency B contacts, tasks, audit logs or invites
  Error: Expected request to fail, but it succeeded.
ℹ tests 1   ℹ pass 0   ℹ fail 1
Script exited unsuccessfully (code 1)
```

Les règles durcies ont été restaurées immédiatement après (`git checkout -- firestore.rules`),
puis la suite complète a été rejouée à 13/13.

---

## 6. Tests finaux

| Commande | Résultat | Nombre OK/KO |
|---|---|---|
| `cd monty-saas/backend && python -m compileall -q app tests` | OK | compilation OK |
| `python -m unittest discover -s tests -v` | **120 tests — 116 OK / 2 KO préexistants / 1 skip** | 116 OK, 2 KO = `test_mobile_releases_and_apk` (APK absent, préexistant), 1 skip = `_resolve_firebase_role` (router hors périmètre) |
| `python -m unittest tests.test_security_hardening -v` | OK | 26/26 |
| `npm test` (émulateur Firestore) | OK | 13/13 |

Aucune régression : les 2 échecs et le skip sont **identiques à la baseline** et sans lien
avec les fichiers modifiés.

> **Re-audit P1 (branche BACKEND, hors branche SECURITY)** : `7a9a981` → 22/22 tests
> unitaires Firebase, 1/1 `AuthFirebaseExchangeAndBillingTests` (dé-skippé), 7/7 tests
> d'intégration PostgreSQL réels, suite complète **160 tests OK / 2 skips APK**. Détail §13.

---

## 7. Audit RLS PostgreSQL (lecture seule) — propositions pour BACKEND

Les migrations Alembic sont **hors périmètre d'édition** (propriété BACKEND, cf. charte §3).
Constat (tables sans RLS ou sans `FORCE ROW LEVEL SECURITY`) :

| Migration | Tables **sans** RLS | Tables avec RLS **sans FORCE** |
|---|---|---|
| `0001_initial_multi_tenant_rls.sql` | `users`, `stripe_webhook_events` | `agency_memberships`, `agency_invites` |
| `0002_dual_audience_news_hub.sql` | — | `news_sources`, `news_articles` |
| `0003_multi_country_jurisdiction.sql` | `country_jurisdiction_packs` | — |
| `0005_dvf_cache_and_v2_ops.sql` | `dvf_mutations_cache`, `whatsapp_consent_events` | — |
| `0007_v2_dedup_and_kill_switch.sql` | `agent_governance_state` | — |
| `0009_notaries_rnic_interconnections.sql` | `rnic_access_passes` | — |
| `0010_monty_ai_and_mobile_releases.sql` | `monty_ai_engine_configs`, `mobile_app_releases` | `monty_ai_memories`, `monty_ai_conversations`, `monty_ai_pending_actions`, `monty_ai_audit_events`, `agency_module_flags`, `lead_keyword_rules` |
| `0011_monty_price_index.sql` | — | `monty_price_index_configs`, `monty_price_index_history` |
| `0012_v3_orchestrator_and_seller_orders.sql` | `seller_pack_orders` | — |

**Livrable** : `docs/security/RLS_PROPOSALS.sql` — script idempotent et transactionnel
proposant les politiques pour les 5 tables demandées (`seller_pack_orders`,
`agency_memberships`, `agency_invites`, `rnic_access_passes`, `stripe_webhook_events`).
Il inclut un helper `monty_is_service_role()` (basé sur `app.current_role='SERVICE'`),
des requêtes de vérification post-migration et une procédure de rollback d'urgence.
**Aucune migration Alembic n'a été modifiée** (propriété BACKEND).

> **Mise à jour 2026-11-29** : `0020` (`481e95c`) → **§14 FAIL** ; `0021` (`b3672a1`) corrige les
> P0 de §14 mais **§15 FAIL** (codes d'invitation lisibles, rang GUC, upgrade conservant
> `set_config`) ; `0022_rls_residual_fixes` (`e4f4127`) corrige les codes hachés/SELECT, le rang
> rôle GUC, les RPC et les P1, mais le re-audit **§16 reste FAIL** : claim d'un compte existant →
> JWT pour ce compte, e-mail optionnel, rang encore spoofable via `app.current_user_id` ;
> `0023_signed_rls_context_port` (`7cda52f`) remplace les GUC par un jeton HMAC, bloque le
> takeover, rend l'e-mail obligatoire, protège le secret et corrige le downgrade/DELETE, mais
> le re-audit **§17 reste FAIL** : le rang n'est pas plafonné par le rôle signé (advisor AGENT +
> membership DIRECTOR → rang 40 → invitation ADMIN) ; `0024_role_rank_cap` (`5300a64`) applique
> `LEAST(membership, rôle signé)`, câble le claim authentifié, sonde le secret et verrouille les
> migrations ; le re-audit **§18 est PASS** (AGENT + membership DIRECTOR → 20, ADMIN refusé ;
> takeover/claim/secret/upgrade OK). `RLS_PROPOSALS.sql` est superseded par 0021/0022/0023/0024.

Priorité BACKEND recommandée :
1. `agency_memberships`, `agency_invites` : **`FORCE ROW LEVEL SECURITY`** (tables d'autorisation).
2. `seller_pack_orders` : ajouter `agency_id`, backfiller depuis `seller_dossiers`
   (`sd.id::text = spo.dossier_id`), puis `ENABLE` + `FORCE` + politique agence/acheteur/service.
   `rnic_access_passes` : `ENABLE` + `FORCE` + politique `user_id = monty_current_user_id()`.
3. `stripe_webhook_events` : accès réservé au rôle service ; RLS + politique super-admin/service.
4. `users` : RLS par `id = monty_current_user_id()` (le propriétaire de table ne doit pas
   pouvoir lire tous les comptes depuis une session tenant).
5. Migrations 0010/0011 : ajouter `FORCE ROW LEVEL SECURITY`.

Le contexte RLS (`app/db/session.py`) est injecté par `set_config(..., local=true)` à partir
d'un `TenantContext` construit depuis un JWT **signé et validé** (`deps.get_current_tenant`).
Il n'est donc pas « signé » en tant que tel, mais son origine est authentifiée ; le risque
résiduel n'est pas seulement le propriétaire de table (d'où `FORCE`) : **tout rôle pouvant
exécuter du SQL peut poser les GUC `app.*`** (y compris `SERVICE`, `SUPER_ADMIN` et
`current_agency_id`), et un rôle **superuser/BYPASSRLS** contourne RLS même avec `FORCE`.
Voir le re-audit §14.

---

## 8. Audit secrets / sessions / rate limiting

- `app/core/config.py` : `JWT_SECRET` obligatoire ≥ 32 caractères en production,
  `ENABLE_DEV_AUTH` fail-closed hors production → conforme.
- `deps.get_current_tenant` : Bearer obligatoire, `decode_access_token` durci (cf. F7),
  rate limit `120 req/min` par couple agence/utilisateur.
- `SlidingWindowRateLimiter` : Redis (pipeline atomique + `EXPIRE`) avec repli mémoire ;
  clés préfixées par agence/utilisateur → pas de mélange inter-tenant.
- `verify_stripe_webhook_signature` : HMAC-SHA256 temps constant, tolérance anti-rejeu 300 s,
  idempotence par `event_id` dans `BillingService`. Correctif : borne de taille payload.
- `AuthScreen.kt` : sign-in Google via `Firebase.auth.signInWithCredential` (ID token),
  déconnexion via `clearCredentialState` + `Firebase.auth.signOut`. Aucune faille évidente,
  aucun changement nécessaire.

---

## 9. Risques et limites

- **DNS rebinding** : `sanitize_public_http_url` ne résout pas le DNS par défaut (fonction
  pure). Le paramètre `resolver=` permet une résolution contrôlée ; le câblage côté
  `billing_router` (hors périmètre) reste à faire si l'on veut une protection complète.
- **Chemins PostgreSQL (hors périmètre)** : `PostgresAuthRepository.create_invite` reproduit
  l'escalade ADMIN→DIRECTOR et `claim_invite` (RPC `monty_auth_claim_invite`) peut permettre
  la prise de contrôle d'un compte existant. Correctifs **à porter par BACKEND** (§11).
- `register_client_account` rattache un client auto-inscrit à une agence existante ; après
  le correctif F5 il ne peut plus lire la facturation, mais ce rattachement mérite une
  décision produit (tenant client dédié).
- Les 2 échecs `test_mobile_releases_and_apk` sont préexistants (artefacts APK absents).
- `node_modules/` a été installé localement pour l'émulateur, **non commité** (hors dépôt).

---

## 10. PR dédiée (titre + corps prêts)

**Titre** : `security: durcissement isolation multi-agence (Firestore, RBAC, JWT, SSRF)`

**Branche source** : `agent/security-rls-auth` → **cible** : `main` (brouillon, jamais fusionnée).

**Corps** :

```markdown
Cette PR a été créée par un agent IA (OpenHands/SECURITY) pour le compte de Manus.

## Objectif
Durcir l'isolation multi-agence et l'authentification/autorisation de MON-AGENT.

## Failles corrigées (reproduites avant correction)
- **F1 (élevée)** Firestore : un membre révoqué (retiré de `memberUids`) conservait l'accès
  via un doc membre obsolète et pouvait se ré-insérer. → `isAgencyMember` exige
  `memberUids` + statut ACTIF ; self-join interdit si un doc membre existe déjà.
- **F2 (moyenne)** Firestore : lecture arbitraire des invitations par tout utilisateur
  connecté. → accès limité au directeur émetteur / destinataire vérifié.
- **F3 (élevée)** Escalade ADMIN → DIRECTOR via `create_invite`. → hiérarchie `can_assign_role`.
- **F4 (élevée)** Prise de contrôle d'un compte existant via code d'invitation.
  → mot de passe du compte exigé.
- **F5 (moyenne)** Lecture facturation sans `BILLING_MANAGE`. → contrôle RBAC ajouté.
- **F6 (moyenne)** Contournement anti-SSRF (IP décimales/hex/octales, domaines internes).
- **F7 (faible)** Validation JWT laxiste. → `sub`/`aid`/`exp`/taille strictes.
- Brique `resolve_firebase_role` fail-closed (échange Firebase) + limite payload webhook Stripe.

## Preuves
- `npm test` : 13/13 OK (dont 3 nouveaux tests de non-régression).
- `python -m unittest tests.test_security_hardening` : 26/26 OK.
- Suite backend complète : 116 OK / 2 KO **préexistants** (APK) / 1 skip.
- Revue P1 `e736179` : **FAIL**, puis re-audit `7a9a981` : **PASS** (5/5 critères).
- RLS 0020 `481e95c` : **FAIL** (§14 : rôle runtime superuser, GUC `SERVICE` spoofable,
  écritures tenant-scopées non role/payment-scopées, `create_invite` sans `can_assign_role`).
- RLS 0021 `b3672a1` : **FAIL** (§15 : lecture/claim d'invitation DIRECTOR par un rôle tenant,
  rang encore basé sur `app.current_role`, upgrade 0020→0021 conservant `set_config`).
- RLS 0022 `e4f4127` : **FAIL** (§16 : claim d'un compte existant → JWT pour ce compte,
  e-mail optionnel, rang encore spoofable via `app.current_user_id`).
- RLS 0023 `7cda52f` : **FAIL** (§17 : rang non plafonné par le rôle signé — advisor AGENT +
  membership DIRECTOR → rang 40 → invitation ADMIN ; takeover/e-mail/HMAC/downgrade OK).
- RLS 0024 `5300a64` : **PASS** (§18 : cap 20/40/100, claim authentifié, secret mismatch
  fail-fast, advisory lock, upgrade/downgrade, 288 tests OK/2 skips, 0 GUC brut).
- Convergence #5/#21/#23/#24 : plan `docs/agent-reports/CONVERGENCE_FIREBASE_RLS.md` ;
  #24 socle, #21 porté, #5 source-only, #23 dernier ; chaîne 0025–0028 ; conflits
  12/9/1/13/3/1. Aucune fusion, `main` et PR #4 intactes.
- Rapport détaillé : `docs/agent-reports/SECURITY.md`.

## Hors périmètre (à traiter par Manus/BACKEND)
- `app/api/v1/router.py` : P1 fermé par `7a9a981` (re-audit PASS, §13) ; résidus non
  bloquants à suivre (staff non plafonné par l'appartenance, liaison e-mail vs UID,
  `exp` non obligatoire, helper dupliqué).
- `PostgresAuthRepository.create_invite/claim_invite`.
- Migrations RLS : appliquer `docs/security/RLS_PROPOSALS.sql`.

## Contraintes
Aucune modification de `main`, de PR #4, aucune fusion, aucun déploiement.
```

> Si `GITHUB_TOKEN`/`gh` ne sont pas disponibles pour ouvrir la PR, ce titre/corps est
> fourni tel quel à Manus (voir §11).

---

## 11. Revue P1 — échange Firebase (`origin/agent/backend-api-storage`, `e736179`) — FAIL historique

> Ce constat porte sur `e736179`. Il a été **corrigé par `7a9a981`** ; voir le re-audit
> **PASS** au §13.

**Contexte** : le commit `e736179` (`fix(backend): supprimer le 500 Firebase et linéariser
la chaîne Alembic`) est apparu sur `origin/agent/backend-api-storage` pendant la fenêtre de
polling de 10 min. Revue réalisée dans un **worktree temporaire détaché** (`/tmp/p1-review`),
sans modifier ni pousser sur la branche BACKEND.

**Verdict : ❌ FAIL (correctif partiel — le 500 est corrigé, l'escalade et le spoofing
d'agence subsistent).**

### Ce qui est corrigé

- `MontyRole.ADMIN_STAFF` (inexistant) → `MontyRole.ADMIN` : le `AttributeError`/HTTP 500
  disparaît. Les 8 tests `tests/test_firebase_exchange_role_escalation.py` passent (8/8).
- `SUPER_ADMIN` et `ASSISTANT` retombent bien sur `BUYER`.

### Failles encore présentes (prouvées)

| # | Sévérité | Constat | Preuve |
|---|---|---|---|
| P1-1 | **Élevée** | Un claim `advisor` peut demander `DIRECTOR`/`ADMIN` : le JWT porte `DIRECTOR` avec `billing:manage` + `agency:manage`. Contredit le plafond `AGENT` attendu par le test existant `test_v3_orchestrator_ademe_storage_redis`. | `[advisor->DIRECTOR] effective=DIRECTOR billing=True agency=True` |
| P1-2 | **Élevée** | `agency_id` est fourni par le client et **aucune appartenance n'est vérifiée** : n'importe quel utilisateur Firebase obtient un JWT avec `aid=victim-agency-777`. Combiné à P1-1 : `DIRECTOR` sur n'importe quelle agence. | `[no-claim->BUYER, chosen agency] aid=victim-agency-777` |
| P1-3 | Moyenne | `firebase_project_id` vide ⇒ `aud`/`iss` non vérifiés (fail-open). | `[empty firebase_project_id] ACCEPTED foreign aud='attacker-project'` |
| P1-4 | Moyenne | Le test ajouté `test_advisor_claim_can_take_director_role` **verrouille l'escalade** comme comportement attendu. | `tests/test_firebase_exchange_role_escalation.py` |
| P1-5 | Faible | L'ancien test `AuthFirebaseExchangeAndBillingTests` reste **skippé** (`_resolve_firebase_role` absent de `router.py`). | `OK (skipped=1)` |

Sortie du probe (worktree P1, code du commit `e736179`) :

```
[advisor->DIRECTOR] status=200 effective=DIRECTOR aid=victim-agency-777 billing=True agency=True
[advisor->ADMIN] status=200 effective=ADMIN aid=victim-agency-777 billing=False agency=False
[advisor->AGENT] status=200 effective=AGENT aid=victim-agency-777 billing=False agency=False
[advisor->SUPER_ADMIN] status=200 effective=BUYER aid=victim-agency-777 billing=False agency=False
[staff->DIRECTOR] status=200 effective=DIRECTOR aid=victim-agency-777 billing=True agency=True
[no-claim->BUYER, chosen agency] status=200 effective=BUYER aid=victim-agency-777
[empty firebase_project_id] ACCEPTED foreign aud='attacker-project'
[project set] foreign aud rejected: Jeton émis pour un autre projet Firebase.
```

### Correctifs requis (BACKEND)

1. Remplacer la logique inline par `resolve_firebase_role(claims, body.preferred_role)`
   (déjà testé sur la branche SECURITY : `advisor`→`AGENT`, `staff`→`DIRECTOR` max, jamais
   `SUPER_ADMIN`).
2. **Ne jamais faire confiance à `body.agency_id`** : résoudre l'agence depuis une
   appartenance persistée `ACTIVE` (`agency_memberships`) pour `fb:{uid}` ; refuser (403) si
   l'agence demandée n'est pas une appartenance active.
3. Refuser la requête (503) si `settings.firebase_project_id` est vide (fail-closed).
4. Comparer `iss` exactement (`https://securetoken.google.com/{project}`), pas par sous-chaîne.
5. Supprimer ou inverser `test_advisor_claim_can_take_director_role` (il consacre l'escalade)
   et réactiver l'ancien test `AuthFirebaseExchangeAndBillingTests`.

> Note : ces correctifs touchent `router.py`, **hors périmètre SECURITY**. La brique
> `resolve_firebase_role` est fournie et testée sur `agent/security-rls-auth` ; le reste doit
> être appliqué par BACKEND.

---

## 12. BLOCAGES POUR MANUS

- [ ] Aucun blocage pour les correctifs **dans le périmètre**.
- [x] **P1 Firebase — RÉSOLU (re-audit PASS, §13)** : le commit `7a9a981` ferme
  l'escalade `advisor`→`DIRECTOR`/`ADMIN`, le spoof d'`agency_id`, le fail-open si
  `firebase_project_id` est vide, et dé-skippe l'ancien test. Résidus non bloquants à
  suivre : claim `staff` non plafonné par le rôle d'appartenance persisté, liaison par
  e-mail vérifié (pas UID), `exp` non obligatoire, duplication du helper de rôle
  (`router._resolve_firebase_role` vs `app/core/security.resolve_firebase_role`).
- [x] **Blocage/périmètre — `PostgresAuthRepository`** (`app/db/postgres_repositories.py`) —
  **confirmé sur `481e95c`** :
  - `create_invite` ne contrôle toujours que `TEAM_MANAGE` + `role != SUPER_ADMIN`, **pas le
    rang** : un `ADMIN` peut inviter un `DIRECTOR` (preuve §14). Doit appeler
    `can_assign_role(ctx.role, role)` (même règle que F3) ; helper absent de la branche BACKEND.
  - `claim_invite` / RPC `monty_auth_claim_invite` doit exiger le mot de passe du compte
    existant (ou l'e-mail vérifié du destinataire) pour éviter la prise de contrôle (F4).
- [x] **RLS 0020 — FAIL (re-audit §14)** : couverture/FORCE/20 policies/downgrade OK, mais
  (a) docker-compose utilise `monty` **superuser** → RLS contournée ; (b) `SERVICE` et les
  autres GUC `app.*` sont spoofables par SQL ; (c) écritures tenant-scopées non
  role/payment-scopées (BUYER peut créer une commande `PAID`/un pass `ACTIVE`, AGENT peut se
  promouvoir `DIRECTOR`) ; (d) `create_invite` sans `can_assign_role` → ADMIN→DIRECTOR.
  Corrections P0/P1 listées §14. **P0 corrigés par 0021 ; voir §15 pour les résidus.**
- [x] **RLS 0021 — FAIL (re-audit §15)** : P0 de §14 corrigés (rôles `monty_app`/`monty_service`/
  `monty_auth`, garde runtime, SERVICE basé sur `current_user`, `can_assign_role`, écritures
  [A]–[E] refusées, downgrade OK), mais (a) un AGENT/BUYER peut **lire** un code d'invitation
  `DIRECTOR` (SELECT agency-wide) et le **réclamer** (claim public) → DIRECTOR ; (b)
  `monty_role_rank(monty_current_role())` reste spoofable via `app.current_role='SUPER_ADMIN'`
  (injection SQL) → DIRECTOR ; (c) l'upgrade 0020→0021 conserve `set_config('SUPER_ADMIN')`
  dans les corps de RPC ; (d) un ADMIN peut démettre/supprimer un DIRECTOR ; (e) un BUYER lit
  les commandes des autres acheteurs. Corrections P0/P1 listées §15.
- [x] **RLS 0022 — FAIL (re-audit §16)** : codes hachés/SELECT restreint/claim hash-expiration-
  usage unique-compte membre, rang rôle GUC, RPC sans `set_config`, P1 4-6 OK ; mais (a) claim
  d'une invitation pour un e-mail existant d'une autre agence → JWT `sub` = compte existant
  (takeover) ; (b) `p_email` optionnel → claim sans e-mail ; (c) `monty_current_role_rank` lit
  `app.current_user_id` (spoof → rang 40, invitation ADMIN) ; (d) downgrade 0022 rend les
  invitations ouvertes non réclamables (docstring inexact). Corrections P0/P1 §16.
- [x] **RLS 0023 — FAIL (re-audit §17)** : takeover bloqué (claim public compte existant refusé,
  aucun JWT), e-mail obligatoire, contexte HMAC (GUC bruts ignorés, forgé/expiré/tamperé → 0,
  secret illisible), downgrade 0022 hash, DELETE invitation DIRECTOR refusé à ADMIN, 0 GUC brut ;
  mais `monty_current_role_rank()` n'applique pas le plafond du rôle signé : jeton signé AGENT +
  membership DIRECTOR → rang 40, invitation ADMIN acceptée. Correction P0 §17 (`LEAST` + test).
- [x] **RLS 0024 — PASS (re-audit §18)** : cap `LEAST(membership, rôle signé)` (AGENT + membership
  DIRECTOR → 20, ADMIN refusé), claim authentifié propriétaire OK / tiers refusé, secret mismatch
  fail-fast, advisory lock, upgrade 0020→head 0024 et downgrade 0024→0023→0022, 0 GUC brut.
  Résidus non bloquants §18 (downgrade affaibli, lock sans timeout, provisioning secret).
- [ ] **Convergence #5/#21/#23/#24** : plan `docs/agent-reports/CONVERGENCE_FIREBASE_RLS.md` ;
  #24 socle (0020–0024), #21 porté (Firebase/hardening, 0025/0027), #5 source-only (session/
  mobile, 0026/0028, base brand non mergée), #23 dernier (Firestore/Java/docs). Conflits
  backend 12+9+13 et CI ; chaîne unique 0012→0015→0020–0024→0025–0028. **INTEGRATION/BACKEND**
  doit créer la branche et la PR brouillon ; `main` et PR #4 intactes.
- [x] **PR non ouverte automatiquement** : `GITHUB_TOKEN` **absent** et `gh` **non
  authentifié** (`You are not logged into any GitHub hosts`). La branche a bien été poussée
  sur `origin/agent/security-rls-auth` (SHA final indiqué dans le message de clôture) mais
  l'ouverture de la PR nécessite des identifiants. → **Manus** doit ouvrir la PR **en brouillon** `agent/security-rls-auth` → `main`
  avec le titre/corps du §10 (ne pas fusionner).

---

## 13. Re-audit P1 — commit `7a9a981` (verdict PASS)

**Commit audité** : `7a9a9816dd1478c627daabdfd3e91df259ccd696` sur
`origin/agent/backend-api-storage` (parent `e736179`).
**Méthode** : worktree temporaire détaché `/tmp/p1-reaudit`, aucune modification de la
branche BACKEND ; tests et probes exécutés sur ce commit exact.

### Verdict par critère

| # | Critère | Verdict | Preuve |
|---|---|---|---|
| 1 | `advisor` plafonné à `AGENT` (jamais `DIRECTOR`/`ADMIN`) | ✅ **PASS** | `advisor` + DIRECTOR/ADMIN/SUPER_ADMIN/ASSISTANT → `AGENT` ; HTTP `advisor`+DIRECTOR → `role=AGENT`, `billing:manage=False` |
| 2 | `agency_id` client vérifié contre l'appartenance réelle | ✅ **PASS** | spoof A→B → **403** ; pro sans appartenance → **403** ; client sans appartenance confiné à `agency-france-reseau` ; 7/7 tests PG réels |
| 3 | `aud`/`iss` stricts + fail-closed si `firebase_project_id` vide | ✅ **PASS** | projet vide → `ValueError` + HTTP **503** ; `aud` étranger, `iss` étranger, `iss` absent → refusés |
| 4 | Test d'escalade supprimé/remplacé par des tests négatifs | ✅ **PASS** | `test_advisor_claim_can_take_director_role` **absent** ; 22 tests dont `test_advisor_is_capped_to_agent`, `test_spoofed_agency_is_refused`… |
| 5 | `AuthFirebaseExchangeAndBillingTests` dé-skippé | ✅ **PASS** | `... ok` (plus de `skipped`) |

### Probes (code `7a9a981`)

```
[pure] advisor requested DIRECTOR/ADMIN/SUPER_ADMIN/ASSISTANT -> ['AGENT', 'AGENT', 'AGENT', 'AGENT']
[pure] staff requested DIRECTOR -> DIRECTOR | SUPER_ADMIN -> BUYER
[pure] no claim requested DIRECTOR -> BUYER
[agency] spoof DIRECTOR A->B: REFUSED (L'agence demandée ne correspond à aucune appartenance active.)
[agency] pro without membership: REFUSED (Aucune appartenance active : rôle professionnel refusé.)
[agency] client without membership default: agency-france-reseau
[agency] client without membership victim: REFUSED (Aucune appartenance active : agence demandée refusée.)
[agency] client membership over public default: agency-A
[token] valid: ACCEPTED aud='monty-test-project'
[token] empty project: REFUSED (FIREBASE_PROJECT_ID non configuré : vérification du jeton impossible.)
[token] foreign aud: REFUSED (Jeton émis pour un autre projet Firebase (aud).)
[token] foreign iss: REFUSED (Émetteur du jeton Firebase invalide (iss).)
[token] missing iss: REFUSED (Émetteur du jeton Firebase invalide (iss).)
[http] advisor DIRECTOR own agency: 200 role=AGENT aid=agency-A billing=False
[http] advisor DIRECTOR spoof B: 403 {"detail":"L'agence demandée ne correspond à aucune appartenance active."}
[http] staff DIRECTOR own agency: 200 role=DIRECTOR aid=agency-A billing=True
[http] no-claim DIRECTOR own agency: 200 role=BUYER aid=agency-A billing=False
[http] no-claim BUYER spoof B: 403 {"detail":"L'agence demandée ne correspond à aucune appartenance active."}
[http] no membership pro: 403 {"detail":"Aucune appartenance active : rôle professionnel refusé."}
[http] no membership client default: 200 role=BUYER aid=agency-france-reseau billing=False
[http] unverified email: 403 {"detail":"Adresse e-mail Firebase vérifiée obligatoire."}
[http] empty project HTTP: 503 {"detail":"FIREBASE_PROJECT_ID non configuré : échange de session refusé."}
```

### Tests exécutés

```
python -m unittest tests.test_firebase_exchange_role_escalation -v
Ran 22 tests — OK

python -m unittest tests.test_v3_orchestrator_ademe_storage_redis.AuthFirebaseExchangeAndBillingTests -v
test_verify_firebase_token_enforces_project_and_fail_closed_claims ... ok
Ran 1 test — OK          # plus de skip

python -m unittest tests.test_postgres_migrations_integration.FirebaseExchangeMembershipTests -v
test_advisor_member_is_capped_to_agent ... ok
test_agency_spoof_by_member_is_refused ... ok
test_client_cannot_choose_another_agency ... ok
test_client_member_cannot_request_foreign_agency ... ok
test_client_without_membership_is_confined_to_public_agency ... ok
test_member_receives_jwt_for_its_own_agency ... ok
test_pro_role_without_membership_is_refused ... ok
Ran 7 tests — OK          # PostgreSQL 17.12 réel

python -m unittest discover -s tests -v
Ran 160 tests — OK (skipped=2)   # 2 skips = APK de production absent
```

### Résidus non bloquants (à suivre)

1. **`staff` non plafonné par l'appartenance persistée** : un claim `staff` peut obtenir
   `DIRECTOR` dans une agence où `agency_memberships.role` vaut `BUYER`/`AGENT`. Acceptable
   si les claims `staff` sont émis exclusivement côté serveur (Firebase Admin) ; sinon,
   plafonner au rôle persisté.
2. **Liaison par e-mail vérifié, pas par UID Firebase** : `list_active_memberships_for_email`
   joint `users.email`. Risque faible (e-mail vérifié), mais une liaison
   `users.firebase_uid` serait plus robuste.
3. **`exp` non obligatoire** : `_verify_firebase_token_via_google` ne vérifie `exp` que s'il
   est présent. `tokeninfo` fournit toujours `exp` ; exiger explicitement sa présence
   durcirait le contrat.
4. **Helper dupliqué** : `router._resolve_firebase_role` (BACKEND) et
   `app/core/security.resolve_firebase_role` (branche SECURITY) coexistent. Divergence
   mineure : `staff` + `SUPER_ADMIN` → `BUYER` (BACKEND) vs `AGENT` (SECURITY). Consolider
   sur une seule implémentation lors du merge.
5. **Lecture inter-agences sous `SUPER_ADMIN`** : `list_active_memberships_for_email` ouvre
   une session système pour lire `users`/`agency_memberships`. Requête paramétrée et filtrée
   par e-mail vérifié ; surveiller le rate limiting de `/auth/firebase-exchange`.
6. **Auto-sélection `SELLER`** : tout utilisateur vérifié peut demander `SELLER` (rôle client,
   préexistant, non couvert par P1) ; confirmer l'intention produit.

### Conclusion

**PASS** sur les 5 critères du re-audit. Aucune correction bloquante restante pour BACKEND
sur l'échange Firebase. Les résidus ci-dessus sont des améliorations de défense en
profondeur, à arbitrer par Manus.

---

## 14. Re-audit RLS — migration `0020_rls_service_policies` (`481e95c`) — verdict FAIL

**Commit audité** : `481e95cc2a354cdfedc74960b6effa3d03ea2ccc` sur
`origin/agent/backend-api-storage` (parent `bfdf996`).
**Méthode** : worktree détaché `/tmp/rls-audit`, PostgreSQL 17.12. Bases :
`monty_test` (rôle `monty`, **superuser**, comme docker-compose) et base scratch
`monty_rls_audit` owner `monty_owner` (NOSUPERUSER NOBYPASSRLS). Rôle applicatif test
`monty_app` (NOLOGIN NOSUPERUSER NOBYPASSRLS), utilisé via `SET ROLE`.
Aucune modification de la branche BACKEND.

### Verdict par point

| # | Point | Verdict | Preuve |
|---|---|---|---|
| 1 | Couverture : 5 tables ENABLE+FORCE, 4 policies/table, WITH CHECK, pas de `USING (true)` | ❌ **FAIL (partiel)** | Couverture OK (20 policies, 10 `WITH CHECK`, aucun `USING (true)`), mais 4 tables ont des écritures **tenant-scopées sans contrôle de rôle/paiement** : BUYER insère une commande `PAID` (montant 0), BUYER insère un pass RNIC `ACTIVE` (0 €, +10 ans), AGENT se promeut `DIRECTOR`, AGENT insère une invitation `DIRECTOR`. |
| 2 | `monty_is_service_role()` non spoofable | ❌ **FAIL** | Helper = `current_setting('app.current_role') = 'SERVICE'`. `monty_app` (NOSUPERUSER) pose le GUC et voit 2/2 invitations. Idem `SUPER_ADMIN` (2/2) et `agency_id` (B → 1/1). De plus docker-compose utilise `monty` **superuser** : sans GUC, 2/2 → RLS entièrement contournée. |
| 3 | Élévation contrôlée (`0004` rejoué par `0020`) | ⚠️ **PASS partiel** | `set_config(..., true)` transaction-local, restauration de la valeur précédente, exception ⇒ rollback (donc reset). Vérifié : `lookup_login` restaure `AGENT`. Mais l'élévation repose sur le même GUC spoofable, et `create_invite` permet ADMIN→DIRECTOR (pas de `can_assign_role`). |
| 4 | Qualité des tests (rôle non-superuser, mutation) | ⚠️ **PASS partiel** | 9/9 isolation + 3/3 RPC passent avec `SET ROLE monty_app` (NOSUPERUSER). Mutation manuelle : policy supprimée ⇒ fail-closed (les tests positifs échouent) ; policy permissive ⇒ les tests négatifs échouent. **Mais** aucun test de mutation automatisé, aucun garde sur le rôle runtime, et le test « service » valide le spoof au lieu de le refuser. |
| 5 | Downgrade | ✅ **PASS** | `alembic downgrade 0015_harden_functions` sur base scratch non-superuser : exit 0 ; `monty_auth_lookup_login` et `monty_auth_claim_invite` fonctionnent encore ; état RLS restauré (`agency_invites`/`agency_memberships` ENABLE sans FORCE, autres désactivées, colonne `agency_id` et helper supprimés) ; re-upgrade head OK. |

### Preuves — suite et tests

```
python -m unittest discover -s tests -v
Ran 178 tests — OK (skipped=2)          # 2 skips = APK de production absent

python -m unittest tests.test_postgres_migrations_integration.RlsTenantIsolationTests -v
Ran 9 tests — OK

python -m unittest tests.test_postgres_migrations_integration.AuthFunctionsUnderForceRlsTests -v
Ran 3 tests — OK
```

### Preuves — contournement du rôle runtime (superuser)

```
# docker-compose : POSTGRES_USER=monty, DATABASE_URL=...monty...
$ psql -U monty -d monty_test -c "SELECT count(*) FROM agency_invites;"
2                          # aucune GUC, deux agences visibles

# même base, rôle applicatif non-superuser
SET ROLE monty_app; set_config('app.current_agency_id', agence_A); set_config('app.current_role','AGENT');
SELECT count(*) FROM agency_invites;   -- 1
```

### Preuves — spoof des GUC (`monty_app`, NOSUPERUSER)

```
set_config('app.current_role','SERVICE',true)      -> 2 invitations visibles
set_config('app.current_role','SUPER_ADMIN',true)  -> 2 invitations visibles
set_config('app.current_agency_id', agence_B,true) -> 1 invitation visible (B)
```

### Preuves — écritures non contrôlées par le rôle

Toutes exécutées en transaction puis `ROLLBACK`, rôle `monty_app` :

```
[A] BUYER, agence A : INSERT seller_pack_orders (status='PAID', amount_euro=0)
    -> INSERT 0 1   (commande payée forgée)
[B] BUYER, self     : INSERT rnic_access_passes (status='ACTIVE', amount_euro=0, +10 ans)
    -> INSERT 0 1   (pass payant forgé)
[C] AGENT, agence A : UPDATE agency_memberships SET role='DIRECTOR'
    -> UPDATE 1     (promoted_role = DIRECTOR)
[D] AGENT, agence A : INSERT agency_invites (role='DIRECTOR')
    -> INSERT 0 1   (invitation DIRECTOR forgée)
[E] ADMIN (repo)    : PostgresAuthRepository.create_invite(..., role=DIRECTOR)
    -> created_invite_role = MontyRole.DIRECTOR ; ligne DB role=DIRECTOR
```

### Preuves — mutation des policies

```
policy SELECT supprimée          -> 0 ligne (fail-closed ; les tests positifs échouent)
policy SELECT remplacée par true -> 2 lignes (le test négatif échoue)
policy INSERT remplacée par ALL USING(true) WITH CHECK(true)
                                 -> insertion cross-agence acceptée (le test négatif échoue)
```

### Preuves — downgrade (base scratch `monty_owner`, NOSUPERUSER)

```
$ alembic downgrade 0015_harden_functions
DOWN_EXIT=0
lookup_login  -> 1 ligne (DIRECTOR)
claim_invite  -> 1 ligne (AGENT)
RLS: agency_invites/memberships ENABLE sans FORCE ; seller/rnic/stripe DISABLE
     seller_pack_orders.agency_id supprimée ; monty_is_service_role() supprimée
$ alembic upgrade head
REUP_EXIT=0 ; FORCE RLS rétablie sur les 5 tables ; lookup_login OK
```

### Corrections requises pour BACKEND

**P0 — bloquant**
1. **Rôle runtime non-superuser** : créer `monty_app` (NOSUPERUSER NOBYPASSRLS), lui donner
   les privilèges DML, et l'utiliser dans `DATABASE_URL` pour `backend` et `worker`
   (`docker-compose.yml`, `render.yaml`/secrets). Garder `monty`/`monty_owner` pour les
   migrations. Ajouter un **garde au démarrage** : si `rolsuper` ou `rolbypassrls` est vrai
   en production, refuser de démarrer (ou log critique + alerte). Test/CI : vérifier que le
   DSN runtime n'est pas superuser.
2. **Helper `SERVICE` non spoofable** : ne plus lire `app.current_role`. Utiliser un rôle
   PostgreSQL dédié `monty_service` (BYPASSRLS) avec un engine/pool séparé, et une policy
   `current_user = 'monty_service'` (ou `pg_has_role(current_user, 'monty_service', 'MEMBER')`).
   Garantir que `monty_app` n'est **pas** membre de `monty_service`. Alternative : contexte
   signé (HMAC) vérifié par une fonction `SECURITY DEFINER`.
3. **Élévation `SECURITY DEFINER`** : remplacer `set_config('app.current_role','SUPER_ADMIN')`
   par des fonctions détenues par un rôle `BYPASSRLS` (`monty_auth`) et `GRANT EXECUTE` à
   `monty_app` ; `REVOKE ALL ... FROM PUBLIC`. Le GUC `SUPER_ADMIN` ne doit plus être un
   trust anchor.
4. **`create_invite`** : appeler `can_assign_role(ctx.role, role)` (helper à ajouter dans
   `app/core/rbac.py`) ; refuser ADMIN→DIRECTOR/ADMIN. Ajouter un test de non-régression.

**P1 — durcissement**
5. **Policies d'écriture** :
   - `seller_pack_orders` : INSERT/UPDATE réservés au service/super-admin (ou au minimum
     interdire `status IN ('PAID','FULFILLED')` aux rôles tenant).
   - `rnic_access_passes` : INSERT/UPDATE réservés au service/super-admin ; SELECT self ;
     DELETE service/super-admin.
   - `agency_memberships` : INSERT/UPDATE/DELETE réservés DIRECTOR (ADMIN pour rôles
     inférieurs), `role <> 'SUPER_ADMIN'`, ADMIN ne peut pas accorder DIRECTOR/ADMIN ;
     ajouter `monty_role_rank()`.
   - `agency_invites` : INSERT/UPDATE/DELETE réservés DIRECTOR/ADMIN avec contrôle de rang,
     `role <> 'SUPER_ADMIN'`, ADMIN ne peut pas inviter DIRECTOR/ADMIN.
6. **Tests** : ajouter les tests négatifs BUYER/AGENT (écritures ci-dessus), un test de
   mutation automatisé (policy permissive ⇒ échec attendu), un test que
   `SET app.current_role='SERVICE'` **n'ouvre plus** l'accès après le changement de rôle, et
   un test que `monty_app` ne peut pas `SET ROLE monty_service`.
7. **Privilèges** : `REVOKE` les privilèges par défaut de `PUBLIC` sur les tables ; créer
   rôle/grants par script d'init ou migration dédiée (pas seulement dans les tests).

> Ces corrections valent aussi pour `docs/security/RLS_PROPOSALS.sql` : les policies
> d'écriture proposées étaient trop larges (mêmes chemins BUYER/AGENT).

### Chiffrage du risque

- **Critique (docker-compose / tout déploiement avec `monty`)** : RLS sans effet ; toute
  requête applicative peut lire/écrire toutes les agences. CVSS ≈ 9.1
  (AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:N) si un endpoint expose les données.
- **Élevé (si injection SQL)** : spoof `SERVICE`/`SUPER_ADMIN`/`agency_id` ⇒ accès
  cross-tenant aux 5 tables, escalade de privilèges (memberships/invites) et contournement
  de paiement (orders/passes).
- **Élevé (applicatif, sans injection)** : ADMIN→DIRECTOR via `create_invite` (pas de
  `can_assign_role`) ⇒ `billing:manage`/`agency:manage`.
- **Moyen** : policies d'écriture trop larges (défense en profondeur ; les chemins actuels
  passent surtout par service/webhooks, mais tout nouvel endpoint ou injection les expose).
- **Faible/Moyen** : absence de test de mutation automatisé et de garde runtime.

### Conclusion

**FAIL.** La migration est une bonne base structurelle (couverture, FORCE, 20 policies,
downgrade et tests d'isolation réels), mais le trust anchor (`app.current_role`) est
spoofable, le rôle runtime de docker-compose est superuser, et les écritures sensibles ne
sont pas restreintes par rôle/paiement. Ces points doivent être corrigés avant merge.

---

## 15. Re-audit RLS — migration `0021_rls_role_hardening` (`b3672a1`) — verdict FAIL

**Commit audité** : `b3672a12434ab952a5c264d232a2ddb6b9596284` sur
`origin/agent/backend-api-storage` (parent `481e95c`).
**Méthode** : worktree détaché `/tmp/rls-audit2`, PostgreSQL 17.12. Base `monty_test`
(migrations head 0021, rôles réels) + base scratch `monty_rls_upgrade` (upgrade réel
0020→0021) + base scratch `monty_rls_roundtrip` (downgrade 0021→0020→0015). Rôle
applicatif réel `monty_app` (LOGIN NOSUPERUSER NOBYPASSRLS), service `monty_service`
(LOGIN BYPASSRLS), auth `monty_auth` (NOLOGIN BYPASSRLS). Aucune modification de la
branche BACKEND.

### Verdict par point

| # | Point | Verdict | Preuve |
|---|---|---|---|
| 1 | Rôle runtime `monty_app` + garde + `monty` migrations | ✅ **PASS** | `pg_roles` : `monty_app=(superuser=f,bypassrls=f,login=t)`, `monty_service=(f,t,t)`, `monty_auth=(f,t,f)` ; compose/render utilisent `monty_app`/`monty_service`/`DATABASE_URL_SYNC=monty` ; `verify_runtime_role` branché sur `lifespan` ; 4 tests garde + 5 tests config. |
| 2 | SERVICE non spoofable | ✅ **PASS** | `monty_is_service_role()` = `current_user='monty_service' OR pg_has_role(...)` ; `SET app.current_role='SERVICE'` → 0 webhook, insertion commande refusée ; `SET ROLE monty_service` et `SET ROLE monty_auth` depuis `monty_app` → `permission denied` ; aucune membership. |
| 3 | Élévation / RPC | ⚠️ **PASS partiel** | Base fraîche : RPC détenues par `monty_auth` BYPASSRLS, `PUBLIC` révoqué, `GRANT EXECUTE` limité, pas de `set_config`. **Mais** upgrade réel 0020→0021 : le corps des RPC conserve `set_config('SUPER_ADMIN')` (0021 ne fait que changer le propriétaire). |
| 4 | `create_invite` + `can_assign_role` | ✅ **PASS** | Repo + service appellent `can_assign_role` ; ADMIN→DIRECTOR/ADMIN refusé (test + probe `PermissionError`). |
| 5 | Écritures [A]–[E] | ⚠️ **PASS sur [A]–[E], FAIL sur contournements** | [A] BUYER commande PAID, [B] BUYER pass ACTIVE, [C] AGENT→DIRECTOR, [D] AGENT invite DIRECTOR, [E] ADMIN→DIRECTOR : **tous refusés**. Mais un AGENT/BUYER peut **lire** un code d'invitation `DIRECTOR` (SELECT agency-wide) et le **réclamer** (claim public) → DIRECTOR ; et `app.current_role='SUPER_ADMIN'` (injection SQL) donne le rang 100 → insertion DIRECTOR. |
| 6 | Tests | ⚠️ **PASS partiel** | 215 tests OK/2 skips ; 39/39 ciblés ; rôle non-superuser réel (`SET SESSION AUTHORIZATION`), mutation automatisée, garde runtime, `SET ROLE` refusé. **Manquent** : test d'écriture avec GUC `SUPER_ADMIN`, test de lecture/claim d'un code `DIRECTOR` par AGENT/BUYER, test d'upgrade 0020→0021 sans `set_config`. |
| 7 | Downgrade | ✅ **PASS** | 0021→0020→0015 : exit 0 ; `lookup_login`/`claim_invite` fonctionnent aux trois niveaux ; état RLS restauré (FORCE retiré, tables désactivées, helper/colonne supprimés) ; RPC restent détenues par `monty_auth`. |
| 8 | Propositions | ✅ **PASS** | `docs/security/RLS_PROPOSALS.sql` marqué **SUPERSEDED** par 0021, avec la liste des policies durcies et les résidus §15. |

### Preuves — tests

```
python -m unittest discover -s tests -v
Ran 215 tests — OK (skipped=2)

RlsReadIsolationTests (7) + RlsWriteHardeningTests (11) + CreateInviteHierarchyTests (2)
+ ServiceRoleIsolationTests (5) + AuthFunctionsOwnershipTests (4) + RuntimeRoleGuardTests (4)
+ PolicyMutationTests (2) + test_deployment_runtime_roles (5)
Ran 39 tests — OK
```

### Preuves — rôles et isolation

```
monty         superuser=t bypassrls=f login=t   (migrations)
monty_app     superuser=f bypassrls=f login=t   (runtime)
monty_service superuser=f bypassrls=t login=t   (service)
monty_auth    superuser=f bypassrls=t login=f   (RPC)

SET SESSION AUTHORIZATION monty_app; SET ROLE monty_service; -> permission denied
SET SESSION AUTHORIZATION monty_app; SET ROLE monty_auth;    -> permission denied
SET app.current_role='SERVICE' + agence B :
  stripe_webhook_events -> 0 ; INSERT seller_pack_orders -> RLS violation
```

### Preuves — contournements critiques

```
[GUC SUPER_ADMIN] monty_app, agence A, role=SUPER_ADMIN :
  INSERT agency_invites (role=DIRECTOR) -> INSERT 0 1
  monty_auth_claim_invite(...) -> role=DIRECTOR

[AGENT lit un code DIRECTOR] monty_app, agence B, role=AGENT :
  SELECT invite_code, role FROM agency_invites WHERE invite_code='INV-DIR-B-2'
    -> INV-DIR-B-2 | DIRECTOR
  monty_auth_claim_invite('INV-DIR-B-2', ...) -> role=DIRECTOR
```

### Preuves — hiérarchie et lectures

```
[ADMIN -> DIRECTOR] UPDATE agency_memberships SET role='AGENT' WHERE user_id=<DIRECTOR>
  -> UPDATE 1 (le DIRECTOR est rétrogradé)
[ADMIN -> DELETE DIRECTOR] DELETE FROM agency_memberships WHERE user_id=<DIRECTOR>
  -> DELETE 1
[BUYER lit un autre acheteur] SELECT order_id FROM seller_pack_orders WHERE agency_id=A
  -> ORD-A-B (commande d'un autre acheteur)
[BUYER lit les memberships] SELECT user_id, role FROM agency_memberships
  -> toutes les appartenances de l'agence
```

### Preuves — upgrade 0020 → 0021

```
Base scratch migrée avec 481e95c (0020) :
  monty_auth_lookup_login | owner=monty      | body contient set_config = t
Upgrade avec b3672a1 (0021) :
  monty_auth_lookup_login | owner=monty_auth | body contient set_config = t | SUPER_ADMIN = t
```

### Preuves — downgrade 0021 → 0020 → 0015

```
0021 -> 0020 : exit 0 ; lookup_login=1 ; claim_invite=AGENT
0020 -> 0015 : exit 0 ; lookup_login=1 ; claim_invite=AGENT
État 0015 : agency_invites/memberships ENABLE sans FORCE ; seller/rnic/stripe DISABLE ;
            monty_is_service_role absente ; seller_pack_orders.agency_id absente ;
            RPC toujours détenues par monty_auth.
```

### Corrections requises pour BACKEND

**P0 — bloquant**
1. **Codes d'invitation** : ne pas exposer `invite_code` aux rôles tenant. Restreindre
   `tenant_select_agency_invites` au service, au rang >= DIRECTOR/ADMIN, ou à
   `invited_by_user_id = monty_current_user_id()` ; mieux, hacher le code au repos et ne le
   retourner qu'à la création (`INSERT ... RETURNING`). Ajouter un test : AGENT/BUYER ne voit
   aucun code `DIRECTOR` et ne peut pas réclamer une invitation `DIRECTOR`.
2. **Rang non spoofable** : `monty_role_rank(monty_current_role())` lit encore le GUC
   `app.current_role`. Un `SET app.current_role='SUPER_ADMIN'` (injection SQL) donne le rang 100
   et permet d'insérer une invitation/appartenance DIRECTOR. Utiliser une source non
   falsifiable (contexte signé HMAC, pool admin dédié, ou `monty_role_rank_for_policy()` qui
   plafonne `SUPER_ADMIN` à 0 quand `current_user='monty_app'`). Ajouter un test d'écriture
   avec `SUPER_ADMIN`.
3. **Upgrade 0020→0021** : 0021 change le propriétaire des RPC mais ne remplace pas leur corps ;
   les bases existantes conservent `set_config('SUPER_ADMIN')`. Ajouter un `CREATE OR REPLACE`
   des définitions modifiées (0004/0008/0009) dans 0021 ou une 0022, et un test d'upgrade
   0020→head qui vérifie l'absence de `set_config`.

**P1 — durcissement**
4. `agency_memberships` UPDATE/DELETE : ajouter `monty_role_rank(current) > monty_role_rank(role)`
   dans le `USING` (un ADMIN ne doit pas démettre/supprimer un DIRECTOR).
5. `seller_pack_orders` SELECT : restreindre la lecture agency-wide aux rôles staff (ou à
   `buyer_user_id = current_user`) ; un BUYER ne doit pas lire la commande d'un autre acheteur.
6. `agency_memberships` SELECT : restreindre au rang >= DIRECTOR/ADMIN ou à soi-même.
7. Tables hors 0021 (`users`, `agencies`, CRM…) : `monty_is_super_admin()` lit toujours le GUC ;
   généraliser l'approche rôle/rang PG (ticket à ouvrir).
8. Ops : `scripts/init_db_roles.sql` doit être exécuté sur les bases existantes avant le
   démarrage de l'API (0021 crée les rôles sans mot de passe) ; documenter/automatiser.

### Chiffrage du risque

- **Critique** : AGENT/BUYER lit un code `DIRECTOR` et le réclame → DIRECTOR
  (`billing:manage`/`agency:manage`). Exploitable dès qu'un endpoint ou une injection SQL lit
  `agency_invites` ; le code est un bearer secret pour `claim_invite` (public).
- **Élevé** : `app.current_role='SUPER_ADMIN'` (injection SQL) → rang 100 → DIRECTOR.
- **Moyen** : ADMIN peut démettre/supprimer un DIRECTOR ; BUYER lit les commandes/appartenances
  de l'agence ; upgrade 0020→0021 conserve l'élévation GUC (latent, owner BYPASSRLS).
- **Faible** : `users`/`agencies` GUC `monty_is_super_admin` (hors périmètre, reconnu par BACKEND).

### Conclusion

**FAIL.** Les P0 de §14 sont largement corrigés (rôle runtime, SERVICE, `can_assign_role`,
écritures [A]–[E], garde, tests, downgrade), mais deux contournements critiques subsistent :
la lecture/claim d'un code d'invitation `DIRECTOR` par un rôle tenant, et le rang encore basé
sur `app.current_role`. L'upgrade 0020→0021 ne remplace pas les anciens corps de RPC. Ces points
doivent être corrigés avant merge.

---

## 16. Re-audit final RLS — migration `0022_rls_residual_fixes` (`e4f4127`) — verdict FAIL

**Commit audité** : `e4f4127f8ad95d360546aa75370824062304872b` sur
`origin/agent/backend-api-storage` (parent `12b3899`, après `b3672a1`).
**Méthode** : worktree détaché `/tmp/rls-audit3`, PostgreSQL 17.12. Base `monty_test`
(head 0022, rôles réels) + base scratch `monty_rls_upgrade3` (upgrade réel 0020→head).
Rôle applicatif réel `monty_app`, service `monty_service`, auth `monty_auth`.
Aucune modification de la branche BACKEND.

### Verdict par point

| # | Point | Verdict | Preuve |
|---|---|---|---|
| 1 | P0-1 codes d'invitation | ⚠️ **FAIL partiel** | `invite_code_hash` (sha256, 64 hex), `invite_code` NULL au repos, SELECT AGENT/BUYER/ASSISTANT = 0, DIRECTOR = 2 lignes sans code, claim vérifie hash/expiration/usage unique/compte déjà membre. **Mais** `p_email` est optionnel (claim 3 args sans e-mail → DIRECTOR) et le claim d'une invitation pour l'e-mail d'un **compte existant d'une autre agence** renvoie ce compte (`user_id` existant) et le repository émet un JWT `sub` = ce compte → **account takeover**. |
| 2 | P0-2 rang non spoofable | ✅ **PASS sur le test demandé** | `SET app.current_role='SUPER_ADMIN'` + AGENT → DIRECTOR refusé ; BUYER + GUC DIRECTOR → ADMIN refusé ; `monty_role_rank_for_policy()` = 20 pour AGENT, 30 pour ADMIN, 0 sans contexte. **Résidu** : le helper lit `app.current_user_id`/`app.current_agency_id` ; en les positionnant sur le DIRECTOR, le rang devient 40 et une invitation ADMIN passe (voir résidus). |
| 3 | P0-3 upgrade 0020→head | ✅ **PASS** | Base scratch migrée depuis `481e95c` (0020) puis head : les 5 RPC ont `set_config=0`, `SUPER_ADMIN=0`, owner `monty_auth` ; `lookup_login`, `claim_invite`, `register_agency`, `register_client`, `submit_public_lead` fonctionnent. |
| 4 | P1 4-6 | ✅ **PASS** | ADMIN → DIRECTOR : UPDATE 0 / DELETE 0 ; BUYER ne voit que sa commande (`ord-a-buyer1`, pas `ORD-A-OTHER`) ; BUYER ne voit que sa propre appartenance. |
| 5 | Non-régression | ✅ **PASS** | 245 tests OK/2 skips ; 46/46 ciblés ; flux invitation complet (hash, code retourné une fois, claim avec e-mail), login, register agency/client, lead public, upgrade 5 RPC. |
| 6 | Résidu `monty_is_super_admin()` hors 0022 | ✅ **PASS** | Documenté comme ticket séparé (BACKEND.md §12.4) ; 0 policy des 5 tables n'utilise `monty_is_super_admin` ; les 5 tables sont couvertes par 0022. |

### Preuves — tests

```
python -m unittest discover -s tests -v
Ran 245 tests — OK (skipped=2)

InviteCodeConfidentialityTests (9) + RoleRankSpoofingTests (4) + UpgradeFunctionBodyTests (2)
+ RlsReadIsolationTests (8) + RlsWriteHardeningTests (13) + AuthFunctionsOwnershipTests (5)
+ test_deployment_runtime_roles (5)
Ran 46 tests — OK
```

### Preuves — codes d'invitation au repos / SELECT

```
at rest : target_email | role | code_null=t | hash_len=64 (3 invitations)
AGENT  (agence A) -> count(agency_invites) = 0
BUYER  (agence A) -> count(agency_invites) = 0
DIRECTOR (agence A) -> 2 invitations, count(invite_code) = 0
```

### Preuves — claim sans e-mail

```
SET SESSION AUTHORIZATION monty_app;
SELECT ... FROM monty_auth_claim_invite('INV-DIR-A-1-plaintext-code','hash','NoEmail');
-> user_id=..., agency_id=A, role=DIRECTOR, email=nouveau.dir@test.fr
```

Le test `test_agent_cannot_claim_a_director_invite_on_its_own_email` ne couvre que le cas
« déjà membre actif de la même agence » ; un AGENT/BUYER qui obtient un code `DIRECTOR`
(fuite, transfert, log) peut le réclamer pour un nouvel e-mail, surtout sans e-mail : la
fonction ne vérifie pas le rôle du demandeur. La confidentialité du code est la seule barrière.

### Preuves — account takeover d'un compte existant

```
DIRECTOR A crée une invitation ADMIN pour agent.b@test.fr (compte AGENT de l'agence B)
claim_invite(code, ..., email='agent.b@test.fr') ->
  session_user_id = dddddddd-... (USER_B)
  session_agency = A, role = ADMIN
  jwt_sub = dddddddd-... , jwt_aid = A, jwt_role = ADMIN
```

### Preuves — identité GUC (rang)

```
monty_app, agence A, app.current_user_id = USER_A (DIRECTOR), app.current_role = BUYER
  monty_role_rank_for_policy() -> 40
  INSERT agency_invites (role='ADMIN') -> INSERT 0 1
  (USER_A UUID lisible dans users, table sans RLS)
```

### Preuves — P0-2 explicite

```
GUC SUPER_ADMIN + AGENT -> INSERT DIRECTOR : RLS violation
GUC DIRECTOR + BUYER   -> INSERT ADMIN    : RLS violation
```

### Preuves — P1

```
ADMIN -> UPDATE DIRECTOR : UPDATE 0 ; DELETE DIRECTOR : DELETE 0
BUYER  -> SELECT seller_pack_orders : seulement ord-a-buyer1 (pas ORD-A-OTHER)
BUYER  -> SELECT agency_memberships : seulement sa propre ligne
```

### Preuves — upgrade 0020 → head

```
Base 0020 (481e95c) : 5 RPC body set_config = t
Upgrade head (e4f4127) : 5 RPC owner=monty_auth, set_config = f, SUPER_ADMIN = f
RPC : register_agency=DIRECTOR ; lookup_login=1 ; claim_invite=AGENT ;
      register_client=BUYER ; submit_public_lead=lead_id
```

### Résidus et corrections

**P0 — bloquant**
1. **Account takeover** : si `target_email` correspond à un compte existant (même d'une autre
   agence), `claim_invite` ajoute l'appartenance et renvoie ce `user_id` ; le repository émet
   un JWT `sub=user_id` sans vérifier le mot de passe du compte existant. Un porteur du code
   obtient une session pour ce compte. Correctif : si l'e-mail existe, exiger l'authentification
   de ce compte (mot de passe ou session déjà authentifiée avec le même `sub`) avant d'ajouter
   l'appartenance et d'émettre le JWT ; sinon refuser. Test : compte existant en B, invitation
   en A → claim refusé ou login requis, aucun JWT pour le compte.
2. **E-mail optionnel** : `p_email citext DEFAULT NULL` et `ClaimInviteRequest.email=""` →
   un claim 3 args sans e-mail réussit. Rendre `p_email` obligatoire (pas de défaut) et le champ
   API requis ; test : invitation valide sans e-mail → refus.
3. **Identité GUC** : `monty_current_role_rank()` lit `app.current_user_id`/`app.current_agency_id`.
   Un `SET app.current_user_id = <DIRECTOR>` (injection SQL ; UUID lisible dans `users` sans RLS)
   donne le rang 40 et permet une invitation ADMIN. Utiliser un contexte signé (HMAC) ou une
   identité non GUC ; au minimum, RLS sur `users` et plafonner le rang si l'identité n'est pas
   le sujet authentifié. Test : `app.current_user_id=DIRECTOR` + invitation ADMIN → refus.

**P1 — durcissement**
4. **Downgrade 0022** : le downgrade recrée `monty_auth_claim_invite(varchar,text,varchar)` qui
   lit `invite_code` (NULL après 0022) ; les invitations ouvertes ne sont **pas** réclamables via
   le hash, contrairement au docstring. Soit garder la lecture du hash dans le downgrade, soit
   documenter que les invitations ouvertes doivent être réémises ; test de downgrade.
5. `agency_invites` DELETE : un ADMIN peut supprimer une invitation DIRECTOR (DoS) ; ajouter
   `monty_role_rank_for_policy() > monty_role_rank(role)` au `USING`.
6. `users`/`agencies`/CRM : `monty_is_super_admin()` GUC encore présent ; ticket séparé
   (BACKEND.md §12.4), n'invalide pas les 5 tables.

### Chiffrage du risque

- **Critique** : account takeover d'un compte existant via une invitation (JWT `sub` = victime).
- **Élevé** : identité GUC (`app.current_user_id`) → rang 40 → invitation ADMIN (injection SQL +
  UUID lisible dans `users`).
- **Moyen** : e-mail optionnel (second facteur contournable) ; downgrade 0022 (invitations
  ouvertes non réclamables).
- **Faible** : ADMIN peut supprimer une invitation DIRECTOR (DoS) ; GUC `monty_is_super_admin`
  hors 0022 (ticket).

### Conclusion

**FAIL.** 0022 corrige l'essentiel des résidus §15 (hash/effacement/SELECT, rang rôle GUC, RPC
sans `set_config`, P1 4-6) et les tests explicites passent, mais le flux de claim permet toujours
un **account takeover** d'un compte existant et le rang reste spoofable via l'identité GUC ;
l'e-mail est optionnel. Ces points doivent être corrigés avant merge.

---

## 17. Re-audit final RLS — migration `0023_signed_rls_context_port` (`7cda52f`) — verdict FAIL

**Commit audité** : `7cda52fcda97a9a3c9c50b9c8d4c9b1ba3785c9a` sur
`origin/agent/backend-api-storage` (parent `e4f4127`).
**Méthode** : worktree détaché `/tmp/rls-audit4`, PostgreSQL 17.12. Base `monty_test`
(head 0023, rôles réels) + base scratch `monty_rls_down4` (downgrade 0023→0022→0021)
+ base scratch `monty_rls_up4` (upgrade réel 0020→head). Rôle applicatif réel
`monty_app`, service `monty_service`, auth `monty_auth`. Aucune modification de la
branche BACKEND.

### Verdict par point

| # | Point | Verdict | Preuve |
|---|---|---|---|
| 1 | P0-1 account takeover | ✅ **PASS** | Claim public d'une invitation ADMIN/DIRECTOR pour `agent.b@test.fr` (compte existant de B) → `Ce compte existe déjà : authentifiez-vous…`, aucune appartenance créée, aucun JWT. Parcours légitime nouvel e-mail : compte créé, `jwt_sub` = nouvel utilisateur, `aid` = A, rôle = AGENT. |
| 2 | P0-2 e-mail obligatoire | ✅ **PASS** | `p_email` sans défaut ; RPC 3 args → `UndefinedFunction` ; `ClaimInviteRequest.email` requis (Pydantic 422) ; repository/domain rejettent un e-mail vide ; `p_email` doit égaler `target_email`. |
| 3 | P0-3 signed RLS context | ⚠️ **FAIL partiel** | Helpers lisent `monty_verified_rls_payload()` (HMAC-SHA256) ; GUC bruts ignorés ; forgé/expiré/tamperé → NULL/ANONYMOUS/rang 0 ; signé DIRECTOR → 40 ; secret illisible par `monty_app`. **Mais** le rang n'est **pas plafonné** par le rôle signé : jeton signé **AGENT** + membership **DIRECTOR** → rang **40**, invitation ADMIN acceptée (cap advisor contourné). |
| 4 | P1-4 downgrade 0022 | ✅ **PASS** | 0023→0022 puis 0022→0021 : `claim_invite` lit toujours `invite_code_hash` ; claim d'une invitation ouverte par code → AGENT aux deux niveaux. |
| 5 | P1-5 DELETE invitation DIRECTOR | ✅ **PASS** | ADMIN (rang 30) → `DELETE FROM agency_invites WHERE role='DIRECTOR'` : `DELETE 0`. |
| 6 | Non-régression | ✅ **PASS** | 268 tests OK/2 skips ; 60/60 ciblés ; register agency/client, login, create_invite, claim(email), lead public, 5 RPC ; upgrade 0020→head sans `set_config`. |
| 7 | Aucun GUC brut | ✅ **PASS** | 0 policy des 5 tables ne contient `app.current…` ; 0 helper (`monty_current_*`, `monty_is_super_admin`, `monty_current_role_rank`, `monty_role_rank_for_policy`) ne lit `app.current_*` ; seuls les GUC `app.rls_context_token` (jeton signé) et `app.current_*` injectés par l'attaquant sont ignorés. |

### Preuves — tests

```
python -m unittest discover -s tests -v
Ran 268 tests — OK (skipped=2)

RoleRankSpoofingTests (9) + AccountTakeoverTests (3) + ClaimEmailRequiredTests (4)
+ RlsWriteHardeningTests (14) + RlsContextSecretGuardTests (1) + UpgradeFunctionBodyTests (2)
+ InviteCodeConfidentialityTests (9) + RlsReadIsolationTests (9)
+ AuthFunctionsOwnershipTests (5) + test_deployment_runtime_roles (5)
Ran 60 tests — OK
```

### Preuves — takeover bloqué / parcours légitime

```
create_invite(DIRECTOR A, target=agent.b@test.fr, role=ADMIN)
claim_invite(code, email=agent.b@test.fr) ->
  Ce compte existe déjà : authentifiez-vous avant de réclamer cette invitation.
  (aucune membership USER_B/agence A ; aucun JWT)

create_invite(DIRECTOR A, target=new.final@test.fr, role=AGENT)
claim_invite(code, email=new.final@test.fr) ->
  user_id=nouveau, agency=A, role=AGENT
  jwt_sub=nouveau, jwt_aid=A, jwt_role=AGENT
```

### Preuves — contexte signé

```
raw GUC app.current_user_id=<DIRECTOR> + jeton signé AGENT :
  monty_current_user_id() = AGENT, monty_current_role() = AGENT, rang = 20
  INSERT invitation ADMIN -> RLS violation

jeton forgé (mauvais secret) / expiré / payload tamperé :
  monty_current_user_id() = NULL, role = ANONYMOUS, rang = 0

jeton signé DIRECTOR (membership DIRECTOR) : rang = 40
jeton signé SUPER_ADMIN : rang = 100
SELECT secret FROM monty_private.rls_context_secrets (monty_app) -> permission denied
SELECT monty_set_rls_context_secret(...) (monty_app) -> permission denied
```

### Preuves — cap advisor contourné (P0)

```
jeton signé AGENT (sub=USER_A, aid=A) — USER_A a une membership DIRECTOR
  monty_current_role() = AGENT
  monty_role_rank_for_policy() = 40      # devrait être 20 (plafond rôle signé)
  INSERT agency_invites (role='ADMIN') -> INSERT 0 1
```

Le test `test_advisor_member_is_capped_to_agent` vérifie le JWT (rôle AGENT, pas de
`billing:manage`/`agency:manage`) mais **pas** le rang RLS. Le commentaire de
`monty_current_role_rank()` dit « plafonnée par le rôle signé » ; l'implémentation
utilise `GREATEST(membership, 100 si SUPER_ADMIN)` et n'applique aucun `LEAST`.

### Preuves — downgrade 0022

```
0023 -> 0022 : claim('DOWN4-B', ..., email) -> AGENT (lecture invite_code_hash)
0022 -> 0021 : claim('DOWN4-C', ...)       -> AGENT (lecture invite_code_hash)
```

### Preuves — upgrade 0020 → head

```
Base 0020 (481e95c) : 5 RPC body set_config = t
Upgrade head (7cda52f) : 5 RPC owner=monty_auth, set_config = f, SUPER_ADMIN = f
RPC : register_agency=DIRECTOR ; lookup_login=1 ; claim_invite=AGENT ;
      register_client=BUYER ; submit_public_lead=lead_id
Première tentative : `tuple concurrently updated` sur ALTER ROLE monty_app
(un processus `unittest` concurrent tournait encore sur le cluster partagé) ;
retry : exit 0 jusqu'à 0023.
```

### Résidus et corrections

**P0 — bloquant**
1. **Plafonner le rang par le rôle signé** :
   ```sql
   CASE WHEN monty_current_role() = 'SUPER_ADMIN' THEN 100
        ELSE LEAST(
          COALESCE((SELECT monty_role_rank(m.role) FROM agency_memberships m
                    WHERE m.user_id = monty_current_user_id()
                      AND m.agency_id = monty_current_agency_id()
                      AND m.status = 'ACTIVE'
                      AND upper(m.role) <> 'SUPER_ADMIN'), 0),
          monty_role_rank(monty_current_role())
        )
   END
   ```
   Test : jeton signé AGENT + membership DIRECTOR → rang 20 ; invitation ADMIN refusée.
   Les tests existants (`signed_director → 40`, `signed_super_admin → 100`) restent verts.

**P1 — durcissement**
2. **Claim d'un compte existant via l'API** : le RPC supporte un contexte signé dont
   `sub` = compte, mais le repository public `claim_invite` utilise `self._sf()` sans
   `set_rls_context` ; un utilisateur existant ne peut donc pas réclamer via l'endpoint
   public. Ajouter un endpoint/repository authentifié (contexte signé du même `sub`) si
   le produit veut ce parcours ; sinon documenter que l'ajout d'un compte existant passe
   par un admin.
3. **Provisionnement du secret** : `0023` crée `monty_private.rls_context_secrets` vide ;
   `preflight_db_roles.sql` exige `monty_set_rls_context_secret(...)` en superuser et
   vérifie que `monty_app` n'y a pas accès. `RLS_CONTEXT_SECRET` doit être identique au
   secret DB ; un mismatch échoue fermé (0 ligne) mais n'est pas détecté au démarrage.
4. **Concurrence des migrations** : `0021` fait des `ALTER ROLE` cluster-wide ; deux
   migrations simultanées (ou un test suite concurrent) peuvent lever
   `tuple concurrently updated`. Exécuter les migrations une seule fois (verrou
   consultatif) ; le `startCommand` Render par instance peut courir.
5. **Downgrade 0023** : restaure les helpers GUC bruts (état 0022) ; c'est attendu.
   Le downgrade 0022 lit bien le hash (P1-4 corrigé).

### Chiffrage du risque

- **Élevé** : cap advisor contourné — un conseiller plafonné AGENT mais membership
  DIRECTOR obtient le rang 40 via son jeton signé et peut insérer une invitation ADMIN
  (puis la réclamer pour devenir ADMIN) par injection SQL ; l'API bloque l'endpoint
  (AGENT sans `team:manage`), mais la RLS ne fait plus barrage.
- **Moyen** : claim d'un compte existant via l'API non câblé (fonctionnel) ; provisionnement
  du secret ; concurrence des migrations.
- **Faible** : downgrade 0023 (GUC bruts restaurés, attendu).

### Conclusion

**FAIL.** 0023 corrige les P0 du §16 (takeover bloqué, e-mail obligatoire, contexte HMAC,
secret protégé, downgrade hash, DELETE hiérarchique, aucun GUC brut) et les tests explicites
passent, mais le rang n'est pas plafonné par le rôle signé : un advisor AGENT avec une
membership DIRECTOR obtient le rang 40 et peut insérer une invitation ADMIN. Correction
P0 d'une ligne + test ; ensuite PASS.

---

## 18. Re-audit de clôture RLS — migration `0024_role_rank_cap` (`5300a64`) — verdict PASS

**Commit audité** : `5300a647cdeabae55243866f0a840290cd249daa` sur
`origin/agent/backend-api-storage` (parent `6c8bd6c`, après `7cda52f`).
**Méthode** : worktree détaché `/tmp/rls-audit5`, PostgreSQL 17.12. Base `monty_test`
(head 0024, rôles réels) + base scratch `monty_rls_up5` (upgrade réel 0020→head 0024,
puis downgrade 0024→0023→0022). Rôle applicatif réel `monty_app`, service
`monty_service`, auth `monty_auth`. Aucune modification de la branche BACKEND.

### Verdict par point

| # | Point | Verdict | Preuve |
|---|---|---|---|
| 1 | Cap du rang | ✅ **PASS** | Jeton signé **AGENT** + membership **DIRECTOR** → `monty_current_role()=AGENT`, rang **20** ; `INSERT agency_invites (role='ADMIN')` → **RLS violation**. Jeton DIRECTOR → **40** ; SUPER_ADMIN → **100**. `LEAST(membership, rôle signé)` dans 0024. |
| 2 | Claim authentifié | ✅ **PASS** | `POST /team/invites/claim-authenticated` + `PostgresAuthRepository.claim_invite(actor=...)` : propriétaire d'un compte existant → JWT `sub` = son compte, agence/role de l'invitation. Acteur étranger, claim public d'un compte existant et session authentifiée sur une **nouvelle** adresse → refusés. Claim public d'une nouvelle adresse → compte créé + JWT. |
| 3 | Secret | ✅ **PASS** | `verify_runtime_role` signe une sonde et vérifie `monty_current_user_id()` : mismatch `RLS_CONTEXT_SECRET`/secret DB → `UnsafeRuntimeRoleError` en production, `signed_context=false` hors production. Secret toujours illisible par `monty_app`. |
| 4 | Migrations | ✅ **PASS** | `pg_advisory_lock(918273645)` autour des migrations (`alembic/env.py`) ; upgrade réel 0020→head 0024 : 5 RPC owner `monty_auth`, `set_config=0`, `SUPER_ADMIN=0` ; downgrade 0024→0023→0022 : claim par hash OK. |
| 5 | Non-régression | ✅ **PASS** | 288 tests OK/2 skips ; 127/127 ciblés ; register agency/client, login, create_invite, claim(email), lead public, 5 RPC ; downgrade 0024→0023→0022. |
| 6 | Aucun GUC brut | ✅ **PASS** | 0 policy des 5 tables et 0 helper (`monty_current_*`, `monty_is_super_admin`, `monty_current_role_rank`, `monty_role_rank_for_policy`) ne lit `app.current_*`. |

### Preuves — tests

```
python -m unittest discover -s tests -v
Ran 288 tests — OK (skipped=2)

RoleRankSpoofingTests (12) + AuthenticatedClaimTests (5) + AccountTakeoverTests (3)
+ ClaimEmailRequiredTests (4) + RlsSecretMismatchTests (3) + RlsSecretProvisioningTests (4)
+ RlsContextSecretGuardTests (1) + UpgradeFunctionBodyTests (2) + RlsWriteHardeningTests (14)
+ InviteCodeConfidentialityTests (9) + RlsReadIsolationTests (9)
+ AuthFunctionsOwnershipTests (5) + test_alembic_revisions_static + test_deployment_runtime_roles
Ran 127 tests — OK
```

### Preuves — cap du rang

```
jeton signé AGENT (sub=USER_A, membership DIRECTOR) :
  monty_current_role() = AGENT
  monty_role_rank_for_policy() = 20
  INSERT agency_invites (role='ADMIN') -> RLS violation

jeton signé DIRECTOR (membership DIRECTOR) : rang = 40
jeton signé SUPER_ADMIN                      : rang = 100
```

### Preuves — claim authentifié

```
actor = USER_B (compte existant, agence B), invitation ADMIN agence A
  -> user_id=USER_B, agency=A, role=ADMIN, jwt_sub=USER_B, jwt_aid=A, jwt_role=ADMIN

actor étranger (USER_AGENT) sur l'invitation de USER_B -> refusé
claim public d'un compte existant                        -> refusé (aucun JWT)
actor authentifié sur une nouvelle adresse               -> refusé
claim public d'une nouvelle adresse                      -> compte créé + JWT
```

### Preuves — secret mismatch

```
production, RLS_CONTEXT_SECRET != secret DB :
  UnsafeRuntimeRoleError « Le secret RLS de l'API ne correspond pas à celui
  provisionné en base… »
développement : signed_context=false (log critical, toléré)
```

### Preuves — upgrade / downgrade

```
Base 0020 (481e95c) : 5 RPC body set_config = t
Upgrade head 0024 (5300a64) : 5 RPC owner=monty_auth, set_config=f, SUPER_ADMIN=f
RPC : register_agency=DIRECTOR ; lookup_login=1 ; claim_invite=AGENT ;
      register_client=BUYER ; submit_public_lead=lead_id

Downgrade 0024->0023 : claim('DOWN5-B', email) -> AGENT (hash)
Downgrade 0023->0022 : claim('DOWN5-C', email) -> AGENT (hash)
```

### Preuves — aucun GUC brut

```
SELECT count(*) FROM pg_policies
 WHERE tablename IN (5 tables) AND (qual|with_check LIKE '%app.current%') -> 0
Helpers monty_current_* / monty_is_super_admin / monty_current_role_rank /
monty_role_rank_for_policy : pg_get_functiondef LIKE '%app.current_%' -> f
```

### Résidus non bloquants

1. **Downgrade volontairement affaibli** : 0024→0023 restaure le rang non plafonné
   (`GREATEST`), 0023→0022 restaure les helpers GUC bruts. La production doit rester au
   head 0024 ; documenter que le downgrade est une opération de secours, pas un état sûr.
2. **Verrou consultatif sans timeout** : `pg_advisory_lock` bloque indéfiniment si une
   migration reste suspendue. Ajouter `lock_timeout`/supervision si nécessaire.
3. **Mismatch de secret hors production** : log `critical` mais démarrage toléré ;
   la production échoue. Aligner `RLS_CONTEXT_SECRET` et le secret DB via
   `scripts/provision_rls_context_secret.py` / `preflight_db_roles.sql`.
4. **Claim authentifié d'une nouvelle adresse refusé par conception** : un utilisateur
   connecté ne peut pas créer un compte tiers ; le parcours nouvel e-mail passe par
   l'endpoint public (le code d'invitation est le secret porteur).
5. **Claim public d'une nouvelle adresse** : pas de rate limiting dédié dans ce
   périmètre ; le code reste un secret porteur (hash au repos, SELECT restreint).
6. **Verrou cluster-wide** : `0021` fait des `ALTER ROLE` ; l'advisory lock sérialise
   Alembic, mais un autre outil de migration ne le prendrait pas. Garder une seule
   voie de migration.

### Conclusion

**PASS.** Les P0/P1 du §17 sont fermés : le rang est plafonné par le rôle signé
(AGENT + membership DIRECTOR → 20, invitation ADMIN refusée), le claim authentifié
fonctionne pour le propriétaire du compte et refuse tout tiers, le mismatch de secret
échoue explicitement en production, l'advisory lock sérialise les migrations,
l'upgrade 0020→head 0024 et le downgrade 0024→0023→0022 passent, et aucun GUC brut ne
subsiste dans les policies/helpers des 5 tables. Les résidus listés sont non bloquants
et opérationnels. **Verdict final RLS : PASS.**

---

## 19. Convergence Firebase/RLS des PR #5, #21, #23, #24 — plan

**Objet** : converger les quatre PR autour d'une architecture Firebase/RLS unique,
sans toucher à `main` ni à la PR #4 Flutter. Plan détaillé :
`docs/agent-reports/CONVERGENCE_FIREBASE_RLS.md`.

### Constat

| PR | Tête réelle | Base | Rôle |
|---|---|---|---|
| #24 | `5300a64` | main | Socle backend RLS/Firebase : `0020`–`0024`, contexte signé, cap du rang, claim authentifié. |
| #21 | `7eb1fad` | main | Firebase role resolution + hardening (throttling, login timing, HTTP, storage, APK), `0013`/`0014`. |
| #5 | `5e2b2b3` | brand | Legacy : session revalidation, RLS force/payment, mobile version, RNIC/billing, `0015`–`0018`. |
| #23 | `bc74dcf` / `ac58b56` | main | Firestore rules/tests (entitlements server-owned), auth Java, RBAC/JWT/SSRF, rapports §14→§19, CI émulateur ; aucune migration. |

Conflits de fusion réels : #24+#21 = **12**, #24+#5 = **9**, #24+#23 = **1**,
#21+#5 = **13**, #21+#23 = **3**, #5+#23 = **1** (CI).

### Décision de convergence

1. **#24 est le socle** : conserver `0015_harden_functions` + `0020`–`0024` comme
   autorité RLS/Firebase.
2. **#21 est porté** : tests Firebase role resolution, hardening, `0014` → `0027`,
   `0013` → `0025` **sans** ses anciennes policies `rnic`/`seller` (supersédées par
   #24 `0020`).
3. **#5 est source-only** : ne pas merger la base `brand` ; porter `0015` → `0026`,
   `0018` → `0028`, `notaries_rnic_router.py` et les tests. Ne pas porter `0016`/`0017`
   (doublons/supersédés).
4. **#23 est mergée en dernier** : Firestore/Java/docs ; résoudre
   `auth_and_billing.py`, `rbac.py` et `monty-ci.yml`.
5. **Chaîne Alembic cible** : `0012 → 0015_harden_functions → 0020 → 0021 → 0022 →
   0023 → 0024 → 0025_rls_foundation_other_tables → 0026_auth_session_revalidation →
   0027_mobile_release_object_key → 0028_mobile_release_version_uniqueness`.
   Une seule tête ; ne pas fusionner les `0013`/`0014`/`0015` concurrents.
6. **PR #4 Flutter** : hors périmètre, 0 fichier modifié ; `main` : 0 commit direct.

### Gates

- `alembic heads` unique ; upgrade réel 0020→head ; downgrade head→0024→0023→0022 ;
  5 RPC sans `set_config`.
- ≥288 tests backend + tests #21/#5/#23 ; Firestore `npm test` ; tests Java auth.
- RLS : AGENT + membership DIRECTOR → 20, ADMIN refusé ; DIRECTOR → 40 ; SUPER_ADMIN →
  100 ; forgé/expiré → 0 ; secret illisible ; aucune policy dupliquée ; FORCE RLS sur
  toutes les tables tenant.
- Firebase : advisor plafonné AGENT ; agence spoofée refusée ; client confiné ; aucun
  JWT pour un compte non authentifié.
- Firestore : isolation A/B, rôles staff/advisor, pas d'auto-élévation ; plan/entitlements
  server-owned (rejet d'une activation payante côté client).

### Statut

**Plan de convergence, pas une fusion.** Aucune modification de `main`, aucune action
sur la PR #4, aucun merge/déploiement. L'exécution (branche d'intégration, résolution
des conflits backend, PR brouillon) relève d'INTEGRATION/BACKEND sous revue SECURITY.
