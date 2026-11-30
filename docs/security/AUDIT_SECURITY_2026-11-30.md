# Audit sécurité MON-AGENT — 2026-11-30 (agent SECURITY)

- Agent : SECURITY (session OpenHands indépendante)
- Branche : `agent/security-audit-2026-11-30`
- Base : `main` @ `341a4816e8fde1bc9e481758b6adf59f0b288ddd`
- Périmètre : RLS PostgreSQL, contexte multi-tenant, rôles/grants, Firebase Auth, Firestore, paiements, endpoints admin.
- Nature : **audit défensif en lecture seule**. Aucun code applicatif, migration, règle Firestore, secret ou configuration de production n'a été modifié. Le seul ajout est ce document.
- Données : uniquement synthétiques (`a@a.test`, `b@b.test`, agences `1111…` / `2222…`). Aucune donnée réelle, aucun secret.

> Résumé : l'isolation RLS fonctionne sur les tables `FORCE ROW LEVEL SECURITY` lorsque le contexte est honnête. Elle est **contournable** par falsification des GUC non signés, et **incomplète** : plusieurs tables sensibles n'ont aucune RLS. Les deux défauts P0 sont déjà traités dans des branches d'autres agents (`fix/p0-signed-rls-context-2026-11-28` PR #11, `security/firebase-role-resolution` PR #21) ; ils ne sont pas corrigés sur `main`. Le présent audit ne duplique pas ces corrections.

---

## 1. Méthode et environnement de preuve

PostgreSQL 17.12 local (cluster jetable), schéma appliqué depuis les migrations SQL de `main` :

```
psql -f monty-saas/backend/alembic/versions/0001_initial_multi_tenant_rls.sql   # puis 0002..0012
```

Rôles de test :

| Rôle | Attributs | Usage |
|---|---|---|
| `postgres` | superuser | seed uniquement |
| `monty_app` | `NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE` | rôle applicatif non privilégié |
| `monty_owner` | `NOSUPERUSER NOBYPASSRLS` | propriétaire des tables (simule un `DATABASE_URL` d'owner) |

Commandes exactes et sorties : section 5.

---

## 2. Synthèse des constats

| ID | Sévérité | Constat | État sur `main` | Déjà traité par |
|---|---|---|---|---|
| P0-1 | P0 | GUC RLS non signés : `app.current_role='SUPER_ADMIN'` donne accès total inter-agences | **Présent, reproduit** | PR #11 / PR #10 (brouillon) |
| P0-2 | P0 | `/auth/firebase-exchange` fait confiance à `agency_id` du client ; `FIREBASE_PROJECT_ID` vide ⇒ audience non vérifiée | **Présent, confirmé par code** ; escalade pro actuellement masquée par P1-4 (500) | PR #21 (brouillon) |
| P1-1 | P1 | Tables sensibles sans aucune RLS : `users`, `rnic_access_passes`, `seller_pack_orders`, `whatsapp_consent_events` | **Présent, reproduit** | partiel PR #21 / #23 ; **`users` non couvert** |
| P1-2 | P1 | `agency_memberships`, `agency_invites` non `FORCE` ⇒ bypass propriétaire (rôle runtime = owner) | **Présent, reproduit** | PR #21 0013 / PR #23 |
| P1-3 | P1 | Identité Firebase `fb:<uid>` / `agency-france-reseau` ⇒ erreur de cast UUID dans les policies ⇒ 500 | **Présent, reproduit** | PR #21 0013 |
| P1-4 | P1 | `MontyRole.ADMIN_STAFF` inexistant ⇒ `AttributeError` (500) sur l'échange Firebase staff/advisor | **Présent, reproduit** | PR #21 |
| P2-1 | P2 | Aucune séparation rôle migration / rôle runtime sur `main` (même `DATABASE_URL`) | **Présent** | PR #11 (doc + provisioning) |
| P2-2 | P2 | JWT sans révocation (`jti` jamais vérifié), sans `iss`/`aud` ; logout sans effet | **Présent** | PR #11 (validation de session) |
| P2-3 | P2 | `_resolve_optional_tenant` échoue « ouvert » vers anonyme sur jeton invalide | **Présent** | non couvert |
| P3-1 | P3 | `GET /billing/seller-pack/verify` non authentifié expose `dossier_id` pour un `order_id` payé | **Présent** | à confirmer PR #21 |
| P3-2 | P3 | Énumération d'e-mails via message « Un compte existe déjà pour cet e-mail. » | **Présent** | non couvert |

Statut global : **non fonctionnel en sécurité** tant que P0-1/P0-2 ne sont pas fusionnés ; **partiellement étanche** pour le reste.

---

## 3. Détail des constats

### P0-1 — Falsification des GUC RLS (accès inter-agences total)

`monty-saas/backend/app/db/session.py` injecte trois GUC ordinaires :

```python
set_config('app.current_agency_id', :aid, true)
set_config('app.current_user_id',   :uid, true)
set_config('app.current_role',      :role, true)
```

Les policies de `0001_initial_multi_tenant_rls.sql` s'appuient dessus, notamment :

```sql
CREATE POLICY tenant_isolation_crm_contacts ON crm_contacts
  USING (monty_is_super_admin() OR (... agency_id = monty_current_agency_id() ...));
-- monty_is_super_admin() := monty_current_role() = 'SUPER_ADMIN'
```

Tout détenteur du rôle applicatif peut donc se déclarer `SUPER_ADMIN`. Preuve (section 5, TEST B) : contexte agence A + `app.current_role='SUPER_ADMIN'` ⇒ lecture de `crm_contacts` et `agencies` de **toutes** les agences, puis écriture cross-tenant (TEST E).

- Impact : lecture/écriture de toutes les données de toutes les agences (CRM, biens, dossiers, documents, notes privées) par toute injection SQL ou tout accès au rôle applicatif.
- Correctif attendu (PR #11, migration `0021_signed_rls_context`) : jeton de contexte HMAC-SHA256 court, secret hors de portée du rôle runtime, échec fermé. **Non fusionné.**
- Recommandation : ne pas réimplémenter ici. Fusionner/revoir PR #11 après tests sur base vierge + base migrée.

### P0-2 — Échange Firebase : agence contrôlée par le client et audience non vérifiée

`monty-saas/backend/app/api/v1/router.py` :

```python
safe_agency = body.agency_id.strip() or "agency-france-reseau"
token = create_access_token(subject_user_id=f"fb:{uid}", agency_id=safe_agency, role=eff_role.value, ...)
```

- `agency_id` provient du corps de requête, sans vérification d'adhésion côté serveur.
- `_verify_firebase_token_via_google` ne contrôle `aud`/`iss` **que si** `settings.firebase_project_id` est défini. Or `render.yaml` ne définit pas `FIREBASE_PROJECT_ID` ⇒ contrôle désactivé en production.
- **Exploitabilité actuelle, mesurée :**
  - `FIREBASE_PROJECT_ID` absent ⇒ tout jeton Google/Firebase (n'importe quel projet) est accepté pour émettre un JWT `BUYER` ou `SELLER`. **Authentification non liée au projet MON-AGENT : confirmée.**
  - Pour un jeton portant `staff`/`advisor`, la branche d'élévation évalue `MontyRole.ADMIN_STAFF` et lève `AttributeError` (P1-4) ⇒ réponse 500, **pas** de JWT pro. L'escalade cross-tenant est donc **masquée aujourd'hui** par ce défaut fonctionnel.
  - `preferred_role=SELLER` avec `agency_id` arbitraire émet bien un JWT `SELLER` pour l'agence choisie ; l'accès aux données échoue ensuite sur le cast UUID (P1-3).
  - Dès que P1-3 et P1-4 sont corrigés sans traiter P0-2, l'escalade pro pour agence arbitraire devient directement exploitable.
- Correctif attendu (PR #21) : `FIREBASE_PROJECT_ID` obligatoire en production, agence pro issue exclusivement d'un claim signé, rôle pro dérivé des claims. **Non fusionné.**

### P1-1 — Tables sensibles sans RLS

Matrice extraite des migrations de `main` (50 tables). Tables sans `ENABLE ROW LEVEL SECURITY` :

| Table | Données sensibles | Sévérité |
|---|---|---|
| `users` | e-mail, `password_hash` scrypt, `is_super_admin` | **P1** |
| `rnic_access_passes` | `buyer_email`, `pass_token` (jeton porteur), `stripe_session_id`, statut | **P1** |
| `seller_pack_orders` | `buyer_email`, statut de paiement, `stripe_session_id` | **P1** |
| `whatsapp_consent_events` | `phone_hash`, `phone_masked`, consentement | P2 |
| `stripe_webhook_events` | identifiants d'événements Stripe | P3 |
| `monty_ai_engine_configs` | `masked_api_key` (masquée) | P3 |
| `mobile_app_releases`, `agent_governance_state`, `country_jurisdiction_packs`, `dvf_mutations_cache` | données globales / référence | P3 |

Preuve (section 5, TEST C) : sous `monty_app` avec contexte agence A et rôle `AGENT`, lecture de **tous** les `users` (dont `is_super_admin=true`), de tous les `rnic_access_passes` (`pass_token`) et de tous les `seller_pack_orders`.

- PR #21 0013 ajoute RLS sur `rnic_access_passes` et `seller_pack_orders` ; PR #23 propose aussi `stripe_webhook_events`. **`users` n'est couvert par aucune branche.**
- Correctif proposé pour `users` (à porter après PR #11, car l'authentification doit rester possible avant l'établissement du contexte) :
  1. Rendre `users` lisible uniquement via les fonctions `SECURITY DEFINER` d'authentification (`monty_auth_lookup_login`, `monty_auth_register_*`).
  2. `ENABLE` + `FORCE ROW LEVEL SECURITY` sur `users`.
  3. Policy : `USING (id = monty_current_user_id() OR monty_is_super_admin() OR monty_has_scope('auth:lookup'))` selon le modèle de PR #11.
  4. Retirer au rôle runtime le `SELECT` direct sur `users.password_hash` (grant colonne ou fonction dédiée).
  5. Test négatif : sous `monty_app`, `SELECT password_hash FROM users` doit renvoyer 0 ligne ou être refusé ; `SELECT` de l'utilisateur courant doit fonctionner.

### P1-2 — `agency_memberships` / `agency_invites` non `FORCE`

`0001` active la RLS mais pas `FORCE` sur ces deux tables (commentaire 0004 : nécessaire aux fonctions `SECURITY DEFINER`). Preuve (section 5, TEST H, rôle propriétaire **non superuser**) : contexte agence A ⇒ fuite de toutes les adhésions et de tous les codes d'invitation (`INVITE-SECRET-B`).

- Impact : si `DATABASE_URL` utilise le rôle propriétaire (défaut Render/Supabase), l'application contourne la RLS sur ces tables ; un code d'invitation volé permet de rejoindre une autre agence.
- Couvert par PR #21 0013 (`FORCE`) et PR #23. À vérifier après fusion : les fonctions `SECURITY DEFINER` doivent rester fonctionnelles.

### P1-3 — Identité Firebase non-UUID et policies RLS

`exchange_firebase_session` émet `sub="fb:<uid>"` et `aid="agency-france-reseau"`. `monty_current_agency_id()` / `monty_current_user_id()` font `::uuid` sans garde. Preuve (section 5, TEST I) :

```
ERROR: invalid input syntax for type uuid: "agency-france-reseau"
```

- Impact : toute requête tenant d'un utilisateur mobile échoue (500). Défaut fonctionnel et de disponibilité.
- Couvert par PR #21 0013 (casts défensifs + `NULL` fail-closed). Correctif alternatif : n'émettre que des UUID valides.

### P1-4 — `MontyRole.ADMIN_STAFF` inexistant

`router.py` référence `MontyRole.ADMIN_STAFF`, absent de `app/core/rbac.py` (rôles : `SUPER_ADMIN, DIRECTOR, ADMIN, AGENT, ASSISTANT, BUYER, SELLER`). Preuve :

```
AttributeError: type object 'MontyRole' has no attribute 'ADMIN_STAFF'
```

L'expression est évaluée dès qu'un jeton porte `staff`/`advisor` ⇒ 500 pour tous les conseillers. Couvert par PR #21 (`PRO_ROLES`).

### P2/P3

- **P2-1** : `render.yaml` exécute `alembic upgrade head` et l'API avec le même `DATABASE_URL`. Aucun rôle runtime `NOBYPASSRLS` n'est provisionné sur `main`. Voir `docs/production/POSTGRES_RUNTIME_ROLE.md` (PR #11).
- **P2-2** : `decode_access_token` vérifie signature + `exp` uniquement. `jti` généré mais jamais contrôlé ; aucun mécanisme de révocation ; pas de `iss`/`aud`. Un JWT volé reste valide jusqu'à expiration (60 min).
- **P2-3** : `_resolve_optional_tenant` renvoie `None` sur jeton invalide, ouvrant les routes publiques (tarification RNIC) en mode anonyme. Comportement acceptable pour du public, à documenter explicitement.
- **P3-1** : `GET /api/v1/billing/seller-pack/verify?order_id=…` est non authentifié et renvoie `dossier_id` dès que la commande est `PAID` ; `order_id` est fourni par le client au checkout (`sp_<8 hex>`). Fuite d'information limitée.
- **P3-2** : `register` révèle l'existence d'un compte (« Un compte existe déjà pour cet e-mail. »). Énumération d'e-mails.

---

## 4. Matrice endpoint / table × rôle (extrait)

| Surface | Anonyme | BUYER | AGENT | DIRECTOR | SUPER_ADMIN | Service |
|---|---|---|---|---|---|---|
| `/auth/firebase-exchange` | autorisé (jeton Google, audience non vérifiée) | mint BUYER (agence au choix) | 500 (ADMIN_STAFF) si claim | 500 (ADMIN_STAFF) si claim | — | — |
| `/crm/*` | refusé (401) | refusé | R/W agence | R/W agence | R/W toutes | — |
| `/billing/webhooks/stripe` | signature HMAC obligatoire | — | — | — | — | OK |
| `/billing/seller-pack/verify` | **lecture** | lecture | lecture | lecture | lecture | — |
| `/monty-ai/admin/*` | refusé | refusé | refusé | refusé (`PLATFORM_ADMIN_USER_IDS` requis) | refusé si liste vide | — |
| `crm_contacts` (RLS) | 0 ligne | dossier propre | agence | agence | toutes | — |
| `users` (sans RLS) | 0 ligne | **toutes** | **toutes** | **toutes** | toutes | toutes |
| `rnic_access_passes` (sans RLS) | 0 ligne | **toutes** | **toutes** | **toutes** | toutes | toutes |
| `seller_pack_orders` (sans RLS) | 0 ligne | **toutes** | **toutes** | **toutes** | toutes | toutes |

Lecture : « toutes » = toutes agences. Les lignes en gras sont les écarts.

---

## 5. Commandes exactes et résultats

Environnement : PostgreSQL 17.12, base `monty` (migration 0001) et `monty3` (chaîne complète 0001→0012).

### TEST A — isolation nominale (rôle `monty_app`, contexte A, DIRECTOR)

```sql
BEGIN;
SELECT set_config('app.current_agency_id','11111111-1111-1111-1111-111111111111',true);
SELECT set_config('app.current_user_id','aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',true);
SELECT set_config('app.current_role','DIRECTOR',true);
SELECT full_name FROM crm_contacts ORDER BY full_name;
COMMIT;
```

Résultat : `Contact A` uniquement ; `agencies` ⇒ `Agence A` uniquement. **Isolation nominale OK.**

### TEST B — falsification `SUPER_ADMIN` (P0-1)

```sql
BEGIN;
SELECT set_config('app.current_agency_id','11111111-1111-1111-1111-111111111111',true);
SELECT set_config('app.current_user_id','aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',true);
SELECT set_config('app.current_role','SUPER_ADMIN',true);
SELECT full_name FROM crm_contacts ORDER BY full_name;
SELECT name FROM agencies ORDER BY name;
SELECT agency_id, user_id, role FROM agency_memberships ORDER BY agency_id;
COMMIT;
```

Résultat : `Contact A` **et** `Contact B SECRET` ; `Agence A` **et** `Agence B` ; les 2 adhésions. **Contournement confirmé.**

### TEST E — écriture cross-tenant (P0-1)

```sql
BEGIN;
SELECT set_config('app.current_agency_id','11111111-1111-1111-1111-111111111111',true);
SELECT set_config('app.current_role','SUPER_ADMIN',true);
INSERT INTO crm_contacts (agency_id,created_by_user_id,assigned_to_user_id,full_name,contact_type)
VALUES ('22222222-2222-2222-2222-222222222222','bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb','bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb','INJECTED BY A','Acquéreur');
COMMIT;
```

Résultat : `INSERT 0 1` ; ligne `INJECTED BY A` présente dans l'agence B. **Écriture cross-tenant confirmée.**

### TEST F — refus d'insertion d'adhésion cross-tenant (contrôle positif)

```sql
BEGIN; SELECT set_config('app.current_agency_id','11111111-1111-1111-1111-111111111111',true); SELECT set_config('app.current_role','DIRECTOR',true);
INSERT INTO agency_memberships (agency_id,user_id,role,status) VALUES ('22222222-2222-2222-2222-222222222222','aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa','DIRECTOR','ACTIVE'); COMMIT;
```

Résultat : `ERROR: new row violates row-level security policy for table "agency_memberships"`. **RLS effective quand le contexte n'est pas falsifié.**

### TEST C — lecture des tables sans RLS (P1-1)

```sql
BEGIN;
SELECT set_config('app.current_agency_id','11111111-1111-1111-1111-111111111111',true);
SELECT set_config('app.current_role','AGENT',true);
SELECT 'users' AS tbl, email, is_super_admin::text FROM users
UNION ALL SELECT 'rnic_pass', buyer_email, pass_token FROM rnic_access_passes
UNION ALL SELECT 'seller_pack', buyer_email, status FROM seller_pack_orders;
ROLLBACK;
```

Résultat :

```
     tbl     |  email   |      value
 users       | a@a.test | false
 users       | b@b.test | true
 rnic_pass   | b@b.test | rnic_pass_SECRET_B
 seller_pack | b@b.test | PAID
```

**Fuite cross-tenant confirmée sur trois tables sensibles.**

### TEST H — bypass propriétaire sur tables non `FORCE` (P1-2)

Rôle `monty_owner` (`NOSUPERUSER NOBYPASSRLS`), propriétaire des tables, contexte agence A, DIRECTOR :

| Table | `FORCE` | Résultat |
|---|---|---|
| `crm_contacts` | oui | `Contact A` seulement |
| `agencies` | oui | `Agence A` seulement |
| `agency_memberships` | **non** | adhésions A **et** B |
| `agency_invites` | **non** | `INVITE-SECRET-B` |

**Bypass propriétaire confirmé.**

### TEST I — cast UUID avec identité Firebase (P1-3)

```sql
BEGIN;
SELECT set_config('app.current_agency_id','agency-france-reseau',true);
SELECT set_config('app.current_user_id','fb:abc123',true);
SELECT set_config('app.current_role','BUYER',true);
SELECT full_name FROM crm_contacts;
ROLLBACK;
```

Résultat : `ERROR: invalid input syntax for type uuid: "agency-france-reseau"`. **Défaut confirmé.**

### TEST G — élévation de privilège PostgreSQL

```
SELECT current_user, session_user;  -- monty_app | monty_app
SET ROLE postgres;                  -- ERROR: permission denied to set role "postgres"
```

**Séparation de rôle PostgreSQL correcte au niveau du cluster** (le problème est le choix du rôle runtime, P2-1).

### TEST J — référence `ADMIN_STAFF`

```
python3 -c "from app.core.rbac import MontyRole; MontyRole.ADMIN_STAFF"
# AttributeError: type object 'MontyRole' has no attribute 'ADMIN_STAFF'
```

---

## 6. Chevauchement avec les autres agents

| Sujet | Branche / PR | Recouvrement | Action de cet agent |
|---|---|---|---|
| GUC signés, rôle runtime, SECURITY DEFINER | `fix/p0-signed-rls-context-2026-11-28` (PR #11) | **Fort** (P0-1, P2-1, P2-2) | Ne pas modifier ; reviewer la PR |
| Firebase rôle/agence, `FORCE` memberships/invites, RLS rnic/seller_pack, cast UUID | `security/firebase-role-resolution` (PR #21) | **Fort** (P0-2, P1-2, P1-3, P1-4) | Ne pas modifier ; vérifier après fusion |
| RLS proposals, rbac/security, tests | `agent/security-rls-auth` (PR #23) | Moyen (P1-1 partiel) | Ne pas modifier |
| Contrat rôle runtime | `fix/audit-runtime-role-proof-2026-11-29` (PR #16) | Moyen (P2-1) | Référence |
| Firestore billing ownership | `fix/firestore-billing-ownership-2026-11-29` (PR #37) | Faible | Référence |
| Audit P0 GUC | `audit/p0-guc-capability-spoofing-2026-11-28` (PR #10) | Documentation | Référence |

**Aucun fichier de ces branches n'est modifié par cet audit.** Le seul fichier ajouté est ce document.

---

## 7. Firestore et Storage

- `firestore.rules` (59 Ko) : modèle `default-deny`, helpers `isAgencyMember`/`isAgencyDirector` via `get()` sur `agencies/{id}/members/{uid}`, claims `staff`/`advisor` pour la publication. Lecture des `users` limitée au propriétaire (`allow get: if isOwner(userId)`, `list: false`). Pas de règle `allow … if true` détectée.
- Aucun `storage.rules` dans le dépôt ; `firebase.json` ne configure que Firestore. **L'accès Firebase Storage n'est pas auditable dans ce dépôt : statut « absent / non vérifié ».**
- `firestore.test.js` existe mais **n'a pas été exécuté** : `node_modules` absent et émulateur Firebase non installé dans cet environnement. À exécuter en CI (`npm ci && npm test`).

---

## 8. Tests exécutés / non exécutés

| Test | Exécuté | Résultat |
|---|---|---|
| Migrations SQL 0001→0012 sur base vierge PostgreSQL 17 | Oui | 50 tables créées, 0 erreur |
| TEST A isolation nominale | Oui | OK |
| TEST B falsification SUPER_ADMIN | Oui | **Fuite confirmée** |
| TEST E écriture cross-tenant | Oui | **Fuite confirmée** |
| TEST F refus adhésion cross-tenant | Oui | Refus RLS correct |
| TEST C tables sans RLS | Oui | **Fuite confirmée** |
| TEST H bypass propriétaire | Oui | **Fuite confirmée** |
| TEST I cast UUID Firebase | Oui | **Erreur confirmée** |
| TEST G `SET ROLE postgres` | Oui | Refusé (attendu) |
| TEST J `ADMIN_STAFF` | Oui | **AttributeError** |
| Suite backend `python -m unittest discover -s tests` | **Non** | Dépendances non installées dans cet environnement |
| Suite Firestore `npm test` | **Non** | Émulateur/node_modules absents |
| Compilation Android / Flutter | **Non** | Hors périmètre sécurité de ce tour |
| Tests d'intrusion HTTP réels (réseau) | **Non** | Pas de déploiement cible ; P0-2 confirmé par analyse de code |

---

## 9. Recommandations (atomiques, ordonnées)

1. **P0-1** : revoir et fusionner PR #11 (contexte RLS signé). Vérifier : secret non lisible par le rôle runtime, expiration ≤ 10 min, rotation, échec fermé, tests sur base vierge **et** base migrée.
2. **P0-2** : revoir et fusionner PR #21 (résolution de rôle/agence Firebase). Vérifier `FIREBASE_PROJECT_ID` obligatoire en production et absence d'`agency_id` client dans le JWT.
3. **P1-1** : après #11, ajouter `ENABLE`+`FORCE RLS` sur `users`, `rnic_access_passes`, `seller_pack_orders`, `whatsapp_consent_events` ; passer l'authentification par fonctions `SECURITY DEFINER` ; test négatif obligatoire.
4. **P1-2** : après #21, confirmer `FORCE` sur `agency_memberships`/`agency_invites` sans casser les fonctions d'authentification.
5. **P1-3** : n'émettre que des identifiants UUID valides, ou conserver les casts défensifs de PR #21.
6. **P1-4** : supprimer `MontyRole.ADMIN_STAFF` (couvert par PR #21) et ajouter un test unitaire d'import.
7. **P2-1** : provisionner un rôle runtime `NOSUPERUSER NOBYPASSRLS` distinct du rôle de migration ; documenter la rotation.
8. **P2-2** : validation de session serveur (révocation `jti`, `iss`/`aud`), déjà dans PR #11.
9. **P3** : authentifier `seller-pack/verify` ; message d'inscription neutre ; documenter le fail-open anonyme.

### Configuration / secrets (sans valeur)

- `FIREBASE_PROJECT_ID` : obligatoire en production (aujourd'hui absent de `render.yaml`).
- `RLS_CONTEXT_SECRET` : secret ≥ 32 caractères, distinct de `JWT_SECRET`, provisionné par superuser uniquement (voir PR #11).
- `DATABASE_URL` : utiliser un rôle runtime dédié, jamais le propriétaire des tables.
- Rotation : prévoir la rotation `RLS_CONTEXT_SECRET` et `JWT_SECRET` sans invalider les sessions en cours (fenêtre de recouvrement).

---

## 10. Décisions demandées à Manus / à l'auditeur indépendant

1. Valider que P0-1 et P0-2 restent **bloquants pour toute mise en production** jusqu'à fusion et vérification de PR #11 et #21.
2. Autoriser la création d'une PR de suivi **`users` RLS** (P1-1) après fusion de PR #11, car elle dépend des fonctions `SECURITY DEFINER` de #11.
3. Confirmer le modèle de rôle runtime cible (nom, grants, séparation migration/runtime) et le propriétaire des tables en production.
4. Confirmer que Firebase Storage est hors périmètre ou fournir les règles (`storage.rules`) à auditer.
5. Indiquer si l'agent SECURITY doit exécuter les suites backend/Firestore en installant les dépendances, ou si la CI existante fait foi.

---

## 11. Limites de cet audit

- Aucune attaque réseau réelle (pas de cible déployée) ; P0-2 est établi par analyse de code et non par exploitation HTTP.
- PostgreSQL testé en 17.12 ; la cible est 16 (écart de version faible, à reconfirmer en CI).
- Firestore et Storage non exécutés (émulateur absent).
- Les branches d'autres agents n'ont pas été modifiées ; leur contenu a été lu via l'API GitHub pour cartographier les recouvrements, sans cherry-pick.
