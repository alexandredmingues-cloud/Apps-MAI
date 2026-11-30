# Audit indépendant — migrations 0025 à 0028 et runtime 0026

- Agent : **INTEGRATION**
- Date : 2026-11-30
- HEAD audité : `integration/firebase-rls-2026-11-29` @ `4138435`
- PR associée : **#40** (brouillon)
- Base : PostgreSQL 17.12 locale, base `monty_test`
- Périmètre : `alembic/versions/0025`–`0028`, fonctions 0026, branchement runtime, CI exact-HEAD
- Aucun code applicatif modifié, aucune fusion, aucun déploiement, `main` et PR #4 inchangées.

## 1. Verdict exécutif

| Question | Verdict |
|---|---|
| Chaîne Alembic 0025→0028 | **OK** : une seule tête `0028_mobile_version_unique` ; upgrade et downgrade s'exécutent sans erreur. |
| 0025 RLS / marketplace | **OK sur le fond** : 12 tables passent en `FORCE ROW LEVEL SECURITY` ; policy anonyme testée (publiée visible, brouillon masqué). |
| 0026 fonctions SQL | **OK en isolation** : owner `monty_auth`, `SECURITY DEFINER`, ACL minimales, échange et validation testés. |
| 0026 branchement runtime | **KO / PARTIAL** : aucune fonction 0026 n'est appelée par l'application ; la revalidation de session n'existe pas au runtime. |
| 0027 clé d'objet | **KO / dead code** : colonne créée et backfillée, mais le runtime ne la lit ni ne l'écrit ; les nouvelles lignes ont `object_key=''`. |
| 0028 unicité | **OK en base** : l'index unique rejette bien un doublon ; **KO côté API** : le repository ne gère que `ON CONFLICT (id)`, pas la violation `(package_id, version_code)`. |
| Réversibilité downgrade | **KO** : `alembic downgrade 0024` retourne 0 mais laisse la policy 0025, le FORCE RLS, la colonne 0027 et retire seulement les fonctions 0026 et l'index 0028. |
| CI exact-HEAD | **OK** sur `4138435` : Backend, Firestore, Frontend, Android et Vercel `success`. |
| Recette Firebase réelle | **NON FAITE** : la CI Firestore utilise l'émulateur et Android un `google-services.json` stub. |

**Conclusion** : les migrations sont applicables et les fonctions 0026 sont correctement durcies *en SQL*, mais le contrat « revalidation de session / échange Firebase » n'est **pas opérationnel** dans l'application. Le vert CI ne doit pas être présenté comme une recette Firebase.

## 2. Preuves de chaîne et de schéma

```text
$ DATABASE_URL_SYNC=postgresql+psycopg://monty:monty@127.0.0.1:5432/monty_test \
  python -m alembic heads
0028_mobile_version_unique (head)

$ python -m alembic current
0028_mobile_version_unique (head)

$ python -m alembic downgrade 0024_role_rank_cap
INFO  Running downgrade 0028 -> 0027
INFO  Running downgrade 0027 -> 0026
INFO  Running downgrade 0026 -> 0025
INFO  Running downgrade 0025 -> 0024
rc=0

$ python -m alembic upgrade head
INFO  Running upgrade 0024 -> 0025
INFO  Running upgrade 0025 -> 0026
INFO  Running upgrade 0026 -> 0027
INFO  Running upgrade 0027 -> 0028
rc=0
```

### 2.1 Ce que le downgrade laisse réellement

Après `alembic downgrade 0024_role_rank_cap` :

| Objet | Attendu à 0024 | Constaté |
|---|---|---|
| Policy `public_marketplace_read_published` | absente | **présente (1)** |
| `FORCE ROW LEVEL SECURITY` sur `agency_invites`, `monty_ai_conversations` | désactivé | **toujours `true`** |
| Fonctions 0026 | absentes | absentes (OK) |
| Colonne `mobile_app_releases.object_key` | absente | **présente** |
| Index `uq_mobile_app_releases_package_version` | absent | absent (OK) |

Les downgrades 0025 et 0027 sont explicitement `pass` ; 0026 conserve `firebase_uid`. Le retour à 0024 n'est donc **pas** un retour à l'état 0024, malgré un code de sortie 0.

## 3. Audit de 0025 — FORCE RLS et marketplace

Fichiers : `0025_rls_force_marketplace.py` / `.sql`.

### Constats positifs

- 12 tables passent en `FORCE ROW LEVEL SECURITY` : `agency_memberships`, `agency_invites`, `news_sources`, `news_articles`, `monty_ai_memories`, `monty_ai_conversations`, `monty_ai_pending_actions`, `monty_ai_audit_events`, `agency_module_flags`, `lead_keyword_rules`, `monty_price_index_configs`, `monty_price_index_history`.
- La policy `public_marketplace_read_published` exige `publication_status='PUBLIEE'`, `monty_current_agency_id() IS NULL` et `monty_current_role()='ANONYMOUS'`.
- Les helpers `monty_current_*` restent ceux du contexte signé 0023 ; aucun GUC brut n'est réintroduit.

### Preuve fonctionnelle

Sonde dans une transaction, avec `SET LOCAL ROLE monty_app` :

```text
anonymous_published_visible | 1
anonymous_draft_hidden      | 0
anonymous_total             | 1
```

La policy publique fonctionne : une annonce publiée est visible sans contexte, un brouillon ne l'est pas.

### Limites

- `users` et `mobile_app_releases` ne sont **pas** sous RLS (0 policy, `relrowsecurity=false`). Pour `users`, l'accès passe par des repositories filtrés ; pour `mobile_app_releases`, les releases publiées sont publiques par conception, mais toute ligne reste lisible par un rôle DB qui a `SELECT`.
- Le downgrade 0025 est un no-op : il ne restaure pas l'état antérieur.
- Aucun test fonctionnel 0025 dans la suite ; les tests `test_convergence_migrations.py` ne vérifient que des chaînes de caractères. La sonde ci-dessus est la preuve indépendante.

## 4. Audit de 0026 — fonctions et runtime

Fichiers : `0026_auth_session_revalidation.py` / `.sql`.

### 4.1 Objets SQL créés

| Objet | Constat |
|---|---|
| `users.firebase_uid` + index unique partiel | présents |
| `monty_auth_validate_session(uuid, uuid, varchar)` | présente, owner `monty_auth`, `SECURITY DEFINER`, `search_path=pg_catalog, public, pg_temp` |
| `monty_auth_firebase_exchange(varchar, citext, boolean, uuid)` | présente, même owner et durcissement |
| ACL | `REVOKE ALL ... FROM PUBLIC` ; `GRANT EXECUTE ... TO monty_app, monty_service` |

### 4.2 Preuve fonctionnelle en isolation

Sonde avec `SET LOCAL ROLE monty_app` :

```text
exchange_new :
  user_id     = 22222222-...
  agency_id   = 11111111-...
  role        = AGENT
  is_active   = true

validate :
  is_active         = true
  is_super_admin    = false
  membership_role   = AGENT
  membership_status = ACTIVE

Après passage de la membership à SUSPENDED :
  exchange_suspended count = 0
```

Les fonctions se comportent correctement lorsqu'elles sont appelées directement.

### 4.3 Le branchement runtime est absent

```text
$ git grep -n 'monty_auth_validate_session\|monty_auth_firebase_exchange' \
    origin/integration/firebase-rls-2026-11-29 -- monty-saas/backend/app
(aucun résultat)
```

Les seules occurrences sont dans les migrations, les tests statiques et les rapports. L'application utilise :

- `router.py:610-664` : `PostgresAuthRepository(sf).list_active_memberships_for_email(email)` puis `create_access_token` ;
- `deps.py:21-51` : `decode_access_token` + rate limiting, **sans requête DB** ;
- aucune lecture de `users.firebase_uid`.

### 4.4 Preuve de l'absence de revalidation de session

Jeton signé pour un utilisateur et une agence **inexistants en base** :

```text
$ python - <<'PY'
from app.core.security import create_access_token
from app.api.v1.deps import get_current_tenant
...
ctx = get_current_tenant(authorization=f"Bearer {tok}", settings=settings)
print(ctx.user_id, ctx.agency_id, ctx.role)
PY
00000000-0000-0000-0000-000000000000 00000000-0000-0000-0000-000000000000 AGENT
```

Le jeton est accepté sans lookup d'utilisateur, sans vérification d'appartenance `ACTIVE` et sans contrôle `is_active`. Une membership suspendue ne révoque donc pas le JWT avant son expiration.

### 4.5 Risque de confiance dans la fonction d'échange

`monty_auth_firebase_exchange` reçoit `p_firebase_uid` et `p_email_verified` **du caller** (`0026...sql:33-58`). La fonction ne vérifie pas elle-même le jeton Firebase ; elle fait confiance au booléen. Elle est exécutable par `monty_app` et `monty_service`.

Si elle est un jour câblée naïvement, un appelant capable d'exécuter la fonction pourrait passer `p_email_verified=true` et lier un UID Firebase arbitraire à un e-mail existant. Le contrôle doit rester dans un service d'auth de confiance, ou la fonction doit recevoir une preuve vérifiée (pas un booléen client).

### 4.6 Verdict 0026

- **SQL** : PASS en isolation.
- **Runtime** : FAIL/PARTIAL ; la fonctionnalité annoncée « revalidation de session » n'est pas livrée.
- **Sécurité** : P1 pour l'absence de révocation de session ; P1 latent pour la confiance `p_email_verified` si câblage direct.

## 5. Audit de 0027 — clé d'objet APK

Fichiers : `0027_mobile_object_key.py` / `.sql`.

- `ALTER TABLE ... ADD COLUMN object_key ... DEFAULT ''` : OK.
- Backfill `apk/{id}-{file_name}` : OK pour les lignes existantes.
- Index `idx_mobile_releases_object_key` : OK.

### Preuve du défaut de branchement

```text
INSERT INTO mobile_app_releases (...) sans object_key;
SELECT object_key FROM mobile_app_releases WHERE id='audit-rel-1';
→ object_key = '' (chaîne vide)
```

Le repository `PostgresV3OrchestratorRepository.upsert_mobile_release` (`postgres_v3_orchestrator_repository.py:650-659`) n'insère ni ne met à jour `object_key`. Le routeur reconstruit toujours la clé avec `f"apk/{rel.id}-{rel.file_name}"` (`mobile_releases_router.py:43, 182, 226`).

Conséquence : 0027 ne change pas le comportement runtime ; les nouvelles lignes ont une clé vide, et la colonne n'est pas une source de vérité. Le backfill est correct mais inutilisé.

**Verdict** : P2 — migration morte, pas de bénéfice fonctionnel, risque de divergence si un futur code lit `object_key`.

## 6. Audit de 0028 — unicité des versions

Fichier : `0028_mobile_version_unique.py` / `.sql`.

- Le bloc `DO` détecte les doublons `(package_id, version_code)` et lève une exception explicite : bon comportement de sécurité, pas de suppression silencieuse.
- L'index unique est créé après contrôle.

### Preuve en base

```text
INSERT ... (package_id='com.audit.app', version_code=100) ; OK
INSERT ... (package_id='com.audit.app', version_code=100) ;
ERROR: duplicate key value violates unique constraint
       "uq_mobile_app_releases_package_version"
```

### Limite runtime

`upsert_mobile_release` ne gère que `ON CONFLICT (id)` (`postgres_v3_orchestrator_repository.py:659`). Une deuxième release avec le même couple package/version mais un autre `id` lève une `IntegrityError` non interceptée par `admin_upload_mobile_apk` ; l'API retournera probablement 500 au lieu d'un 409 métier. Aucun test E2E ne couvre ce cas.

**Verdict** : P2 — contrainte correcte, gestion d'erreur applicative manquante.

## 7. CI exact-HEAD et distinction avec la recette Firebase

### 7.1 CI observée sur `4138435`

Run `46333079829` — **tous les checks `success`** :

| Check | Conclusion |
|---|---|
| Backend FastAPI & Domain Tests | success |
| Firestore Security Rules | success |
| Frontend Next.js Typecheck & Build | success |
| Android Kotlin Compile & Unit Tests | success |
| Vercel Preview Comments | success |

### 7.2 Ce que la CI prouve

- Backend : compilation Python + suite `unittest` sur PostgreSQL 16 de service.
- Firestore : `npm test` = **émulateur Firestore** (`firebase emulators:exec --only firestore --project demo-no-project`), 13/13.
- Frontend : `tsc`, ESLint, build Next.js.
- Android : `gradle :app:testDebugUnitTest` avec un **stub** `google-services.json` sans clé réelle.
- Aucun test sur un projet Firebase réel, aucun émulateur Android, aucun parcours Auth/Firestore de bout en bout.

### 7.3 Ce que la CI ne prouve pas

- Un vrai login Firebase (Google/Apple/e-mail) et l'échange de jeton contre un JWT SaaS.
- Les règles Firestore avec de vrais utilisateurs et de vrais claims.
- Le runtime mobile Firebase AI Logic (`MontyAiService`) et l'authentification réelle.
- Le paiement Stripe réel (RNIC Pass, Seller Pack, abonnements).
- Les connecteurs externes réels : data.gouv RNIC, ADEME, DVF.

**Conclusion** : CI verte = compilation + tests automatisés + émulateur. **Ce n'est pas une recette Firebase réelle.**

## 8. Couverture de tests constatée

```text
Backend local (PostgreSQL 17.12) :
Ran 338 tests — OK

Firestore :
13 tests, 13 pass, 0 fail (émulateur)

Frontend :
npm run typecheck → 0
npm run lint      → 0 (warnings)
npm run build     → 0

Android :
CI success ; exécution locale non rejouée (Gradle/SDK absents)
```

Les tests 0025–0028 sont surtout statiques (`test_convergence_migrations.py`) ; il n'existe pas de test fonctionnel dédié aux fonctions 0026 ni à la policy 0025. Les sondes de ce rapport complètent cette lacune mais ne remplacent pas des tests permanents.

## 9. Constat annexe — doublons dans `rbac.py`

Le fichier `app/core/rbac.py` contient **deux définitions** de `ROLE_RANK` et `can_assign_role` :

- `ROLE_RANK` lignes 45 et 190 ;
- `can_assign_role` lignes 64 et 209.

La seconde définition écrase la première. Les rangs et la règle « DIRECTOR peut nommer un co-DIRECTOR » diffèrent entre les deux blocs. C'est un résidu de fusion à corriger par le propriétaire SECURITY/BACKEND ; les tests actuels ne détectent pas l'ambiguïté.

## 10. Actions recommandées

| Priorité | Action | Propriétaire |
|---|---|---|
| P1 | Câbler `monty_auth_validate_session` dans `get_current_tenant` (ou un service équivalent) et vérifier `users.is_active`, membership `ACTIVE`, rôle courant à chaque requête. | BACKEND |
| P1 | Ne jamais exposer `monty_auth_firebase_exchange` avec un booléen `p_email_verified` fourni par l'appelant ; vérifier le jeton dans un service de confiance ou restreindre l'ACL. | BACKEND/SECURITY |
| P2 | Câbler `object_key` dans `upsert_mobile_release` et les lectures/download ; backfill des nouvelles lignes. | BACKEND |
| P2 | Gérer `IntegrityError` 0028 en 409 métier et ajouter un test de doublon. | BACKEND |
| P2 | Rendre les downgrades 0025/0027 explicites ou documenter officiellement le forward-only ; ne pas présenter `downgrade` comme une restauration. | BACKEND |
| P2 | Ajouter des tests fonctionnels 0025 (policy anonyme) et 0026 (fonctions + runtime) dans la suite permanente. | BACKEND/QA |
| P2 | Nettoyer les doublons `ROLE_RANK` / `can_assign_role`. | SECURITY/BACKEND |
| P2 | Ajouter une vraie recette Firebase staging (Auth + Firestore + mobile) distincte de la CI. | QA/Manus |

## 11. Limites de cet audit

- Pas de projet Firebase réel ni de secrets de production.
- Pas de Stripe réel, pas de data.gouv/ADEME/DVF réel.
- Pas de device Android/émulateur ; le job CI Android est la seule preuve.
- Les sondes SQL ont été exécutées sur `monty_test` (PostgreSQL 17.12) et annulées par `ROLLBACK` pour les données de test.
- Aucune fusion, aucun déploiement, aucune modification de `main` ou de PR #4.
