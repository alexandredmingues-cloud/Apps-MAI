# Rapport de preuves — SECURITY

- Agent : **SECURITY**
- Branche : `agent/security-rls-auth`
- Base : `main` (lecture seule)
- Date : 2026-11-29
- Commit(s) : voir section « PR dédiée » (commit unique sur la branche dédiée)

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
| F8 | **Élevée** (hors périmètre, voir §11) | `app/api/v1/router.py` (échange Firebase) | (a) `MontyRole.ADMIN_STAFF` **n'existe pas** → `AttributeError` (endpoint cassé pour staff/advisor). (b) logique inline : un claim `advisor` pouvait demander `DIRECTOR` (aurait accordé `BILLING_MANAGE`). (c) `agency_id` client non vérifié (spoofing d'agence). | Analyse statique + test existant `_resolve_firebase_role` skipé. **P1 `e736179` corrige (a) mais pas (b)/(c) → verdict FAIL (§11)**. Brique corrigée fournie (`resolve_firebase_role`). |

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
résiduel est le contournement par propriétaire de table (d'où `FORCE`).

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
- Revue P1 `e736179` : **FAIL** (escalade `advisor`→`DIRECTOR`, spoofing d'`agency_id`).
- Rapport détaillé : `docs/agent-reports/SECURITY.md`.

## Hors périmètre (à traiter par Manus/BACKEND)
- `app/api/v1/router.py` : escalade `advisor`→`DIRECTOR`, `agency_id` non vérifié,
  fail-open si `firebase_project_id` vide (voir §11).
- `PostgresAuthRepository.create_invite/claim_invite`.
- Migrations RLS : appliquer `docs/security/RLS_PROPOSALS.sql`.

## Contraintes
Aucune modification de `main`, de PR #4, aucune fusion, aucun déploiement.
```

> Si `GITHUB_TOKEN`/`gh` ne sont pas disponibles pour ouvrir la PR, ce titre/corps est
> fourni tel quel à Manus (voir §11).

---

## 11. Revue P1 — échange Firebase (`origin/agent/backend-api-storage`, `e736179`)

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
- [x] **Blocage/périmètre — `app/api/v1/router.py` (échange Firebase)** :
  - Le commit P1 `e736179` (branche `agent/backend-api-storage`) corrige le 500
    (`ADMIN_STAFF` → `ADMIN`) mais **laisse l'escalade `advisor`→`DIRECTOR`/`ADMIN`**
    (`billing:manage`, `agency:manage`), le **spoofing d'`agency_id`** et le fail-open si
    `firebase_project_id` est vide. **Verdict détaillé : §11 (FAIL)**.
  - `router.py` étant **hors périmètre SECURITY**, je ne l'ai pas modifié. Brique corrigée
    et testée fournie : `app.core.security.resolve_firebase_role`.
  - **Patch attendu (BACKEND/Manus)** :
    ```python
    from app.core.security import resolve_firebase_role
    ...
    eff_role = resolve_firebase_role(claims, body.preferred_role)
    # + vérifier body.agency_id contre une appartenance ACTIVE persistée
    # + refuser si settings.firebase_project_id est vide
    ```
  - Le test `test_advisor_claim_can_take_director_role` doit être retiré/inversé : il
    consacre l'escalade.
- [x] **Blocage/périmètre — `PostgresAuthRepository`** (`app/db/postgres_repositories.py`) :
  - `create_invite` doit appeler `can_assign_role(ctx.role, role)` (même règle que F3).
  - `claim_invite` / RPC `monty_auth_claim_invite` doit exiger le mot de passe du compte
    existant (ou l'e-mail vérifié du destinataire) pour éviter la prise de contrôle (F4).
- [x] **Blocage/périmètre — migrations RLS (BACKEND)** : voir §7 (tables sans RLS/FORCE,
  notamment `agency_memberships`, `agency_invites`, `seller_pack_orders`,
  `rnic_access_passes`, `stripe_webhook_events`). SECURITY propose les politiques, BACKEND
  applique la migration.
- [x] **PR non ouverte automatiquement** : `GITHUB_TOKEN` **absent** et `gh` **non
  authentifié** (`You are not logged into any GitHub hosts`). La branche a bien été poussée
  sur `origin/agent/security-rls-auth` (SHA final indiqué dans le message de clôture) mais
  l'ouverture de la PR nécessite des identifiants. → **Manus** doit ouvrir la PR **en brouillon** `agent/security-rls-auth` → `main`
  avec le titre/corps du §10 (ne pas fusionner).
