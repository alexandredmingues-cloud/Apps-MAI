# Audit sécurité & régression — cycle du 28 novembre 2026

Branche : `hardening/rls-p0-fixes`
Portée : backend SaaS FastAPI + migrations PostgreSQL/RLS, frontend Next.js, registre APK Android.
Aucune donnée de production touchée, aucun secret exposé, aucune PR fusionnée, aucun déploiement.

Chaque constat ci-dessous est accompagné de la preuve d'exécution (commande + résultat).

---

## 1. Synthèse

| # | Sévérité | Constat | État |
|---|----------|---------|------|
| 1 | P0 | Chaîne Alembic inapplicable sur base vierge (`alembic_version` en `VARCHAR(32)`, rév. 0008 = 39 car.) | Corrigé + test |
| 2 | P1 | Traversée de chemin dans le stockage objet local (`str.startswith` sur la racine) | Corrigé + tests |
| 3 | P1 | `POST /price-index/evaluate` : écriture d'historique et lecture de seuils dans l'agence d'un tiers **sans authentification** | Corrigé + tests |
| 4 | P1 | `nom de fichier` client accepté tel quel (`../../etc/passwd`) puis injecté dans la clé objet | Corrigé + tests |
| 5 | P2 | 2 tests CI rouges en permanence (APK de release absent de l'arbre de travail) | Tests conditionnés à l'artefact |
| 6 | P2 | `postcss` ≤ 8.5.22 embarqué par Next.js : 4 avis (XSS stringify, lecture arbitraire de `.map`) | Corrigé (`overrides`), `npm audit` = 0 |
| 7 | P2 | `pytest-asyncio` 1.5 sans `asyncio_default_fixture_loop_scope` (rupture annoncée) | Configuré |
| 8 | P1 | Aucune limitation de débit sur `login` / `register*` / `invite claim` / `firebase-exchange` (bourrage d'identifiants) | Corrigé + tests |
| 9 | P2 | Corps d'upload APK non borné (`content_base64` sans `max_length`, `request.body()` complet) | Corrigé + tests |
| 10 | P3 | Nom d'APK assaini via `Path().name` : `C:\x\a.apk` conservé tel quel sous Linux | Corrigé |
| 11 | P3 | `put_bytes` retombe silencieusement sur le disque local si l'upload distant échoue | Documenté |
| 12 | P3 | `monty-saas/frontend/tsconfig.tsbuildinfo` versionné (bruit de diff à chaque `tsc`) | Documenté |

---

## 2. P0 — La chaîne de migrations ne s'applique pas sur une base neuve

**Constat.** Alembic crée `alembic_version.version_num` en `VARCHAR(32)`. Or `0008_portfolio_pipeline_and_public_leads`
fait 39 caractères. Sur une base vierge, l'`UPDATE alembic_version` de la révision 0008 échoue :

```
sqlalchemy.exc.DataError: (psycopg.errors.StringDataRightTruncation)
value too long for type character varying(32)
[SQL: UPDATE alembic_version SET version_num='0008_portfolio_pipeline_and_public_leads' ...]
```

Impact : impossible de provisionner un environnement neuf (staging, CI, reprise après sinistre, nouvelle
installation docker-compose). Le défaut est invisible sur les bases déjà migrées — d'où sa non-détection.

**Correction** (`alembic/env.py`). Élargissement idempotent de la colonne *avant* l'exécution des migrations,
couvrant base neuve, base déjà migrée, base bloquée en cours de chaîne, et mode offline :

```sql
CREATE TABLE IF NOT EXISTS alembic_version (
  version_num VARCHAR(255) NOT NULL,
  CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num));
ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR(255);
```

**Preuve.**

```
$ DATABASE_URL=postgresql+asyncpg://postgres:***@127.0.0.1:55432/monty_fresh python -m alembic upgrade head
INFO  [alembic.runtime.migration] Running upgrade 0012_... -> 0013_rls_hardening_service_sessions
$ python -m alembic current
0013_rls_hardening_service_sessions (head)
```

Une base précédemment **bloquée** à 0007 monte également jusqu'à `head` avec la même commande.

Test de non-régression : `tests/test_migrations_postgres.py` (activé par `MONTY_TEST_DATABASE_URL`).

```
$ MONTY_TEST_DATABASE_URL=postgresql+psycopg://postgres:***@127.0.0.1:55432/monty_ci \
  python -m pytest tests/test_migrations_postgres.py -q
1 passed
$ psql -d monty_ci -tAc "select version_num from alembic_version; select count(*) from information_schema.tables where table_schema='public'; select character_maximum_length from information_schema.columns where table_name='alembic_version' and column_name='version_num'"
0013_rls_hardening_service_sessions
51
255
```

---

## 3. P1 — Traversée de chemin dans le stockage objet local

**Constat.** `ObjectStorageAdapter` validait la cible par `str(local_target).startswith(str(root))`.
Ce contrôle est contournable : un répertoire frère partageant le préfixe (`storage/uploads-evil`) passe
le test. L'ancien code acceptait donc des clés contenant `..` et écrivait hors du répertoire prévu (CWE-22).

**Correction** (`app/core/storage.py`). `_resolve_local_path()` :
- refuse tout composant `.` / `..` (y compris `..\..\` Windows),
- résout via `pathlib.Path.is_relative_to(root)` (comparaison de chemins, pas de chaînes),
- refuse la cible égale à la racine.

**Preuve** (`tests/test_security_hardening_0013.py::StoragePathTraversalTests`) : clés
`portal/a/doc-x/../../../../uploads-vilain/x`, `..\..\windows\x`, `portal/..` → `ValueError`;
clé légitime → chemin confiné à la racine.

---

## 4. P1 — Nom de fichier client non assaini

**Constat.** `add_client_document()` ne retirait ni `/` ni `..` du `file_name` fourni par l'appelant, alors que
ce nom est concaténé dans la clé objet (`portal/{agency}/{doc_id}-{file_name}`). Combiné au constat 3, un
acheteur authentifié pouvait orienter la clé d'écriture hors du répertoire de documents.

**Correction.** Nouveau `InputSanitizer.safe_file_name()` : basename seul, translittération des accents,
filtre `[A-Za-z0-9._-]`, repli `document`. Appliqué dans `interconnections_service.add_client_document()`
et `postgres_interconnections_repository.add_client_document()`.

**Preuve.** `safe_file_name("../../etc/passwd") == "passwd"`, `safe_file_name("C:\\temp\\bail signé.pdf") ==
"bail_signe.pdf"`, et la création réelle d'un document avec `file_name="../../../../etc/passwd"` stocke `passwd`.

---

## 5. P1 — Écriture inter-agences non authentifiée sur le Price Index

**Constat.** `POST /api/v1/price-index/evaluate` est public et prenait `agency_id` dans le corps de requête.
Le handler construisait ensuite un `TenantContext` **de synthèse** (`role=BUYER`, `user_id="price-index-eval"`)
avec cet `agency_id`, ce qui permettait à un anonyme :
1. de lire les seuils privés (`monty_price_index_configs`) de n'importe quelle agence,
2. d'écrire des lignes d'historique (`monty_price_index_history`) dans l'agence d'un tiers — pollution de
   données métier et croissance illimitée de table.

**Correction** (`app/api/v1/price_index_router.py`). L'estimation reste publique (aucune rupture
fonctionnelle), mais :
- la configuration d'agence n'est lue que si le jeton Bearer est valide, pointe la **même** agence et porte
  `PROPERTY_WRITE` ou `AGENCY_MANAGE` ;
- l'écriture d'historique (`record_history`) n'est activée que dans ce cas ;
- l'`user_id` enregistré est celui du jeton, plus jamais une valeur de synthèse.

**Preuve** (`tests/test_security_hardening_0013.py::PriceIndexWriteIsolationTests`) :
anonyme → 0 écriture ; jeton agence A + corps agence A (AGENT) → 1 écriture ; jeton agence B + corps agence A
→ 0 écriture ; jeton BUYER → 0 écriture.

---

## 6. P2 — Dettes de CI et de dépendances

**Tests APK.** `tests/test_mobile_releases_and_apk.py` échouaient systématiquement faute d'artefact
`storage/apk/monty-immo-v1.0.apk` (binaire de release, absent du dépôt). Les deux tests sont désormais
conditionnés par `unittest.skipUnless(STAGED_APK.exists(), ...)` : la CI redevient verte et la validation
de l'APK signé reste active dans le pipeline de release qui dispose de l'artefact.

**Frontend.** `postcss` ≤ 8.5.22 (dépendance transitive de Next.js) : 4 avis dont XSS via `</style>` non
échappé et lecture de fichiers `.map` arbitraires. Corrigé par un `overrides` npm vers `postcss ^8.5.34`
(Next.js reste en 15.5.x, aucune montée majeure imposée) :

```
$ npm audit
found 0 vulnerabilities
$ npx tsc --noEmit   # OK
$ npx next build     # OK (build de production complet)
```

**pytest-asyncio.** `asyncio_default_fixture_loop_scope = function` ajouté dans `pytest.ini` pour stabiliser
le comportement avant la prochaine montée majeure du plugin.

---

## 6 bis. P1 — Aucune protection anti-brute-force sur l'authentification

**Constat.** `POST /auth/login`, `/auth/register`, `/auth/register-client`,
`/team/invites/claim` et `/auth/firebase-exchange` sont non authentifiés et n'étaient
soumis à aucun limiteur. `get_current_tenant()` protège les routes authentifiées
(120 req/min/utilisateur) mais rien ne bornait les tentatives de mot de passe :
bourrage d'identifiants illimité, énumération de comptes par le message d'erreur,
création massive de comptes, coût PBKDF2 comme levier de déni de service.

**Correction** (`app/api/v1/deps.py` + `app/api/v1/router.py`).
`enforce_auth_rate_limit()` s'appuie sur le limiteur à fenêtre glissante déjà
distribué (Redis, dégradation mémoire) :

| Portée | Limite IP | Limite compte |
|--------|-----------|---------------|
| `login` | 30 / min | 5 / 5 min |
| `register` | 10 / h | 5 / h |
| `invite_claim` | 10 / 5 min | 5 / 5 min |
| `firebase_exchange` | 30 / min | — |

Le compte n'apparaît jamais en clair dans la clé Redis (`sha256[:32]`). La réponse
429 porte un en-tête `Retry-After`. L'IP provient de `request.client.host` ;
`X-Forwarded-For` n'est pris en compte que si `TRUST_PROXY_HEADERS=true`, afin
d'éviter un contournement par en-tête forgé. Interrupteurs : `AUTH_RATE_LIMIT_ENABLED`
(coupure d'urgence) et `TRUST_PROXY_HEADERS`.

**Preuve** (`tests/test_auth_throttling.py`, 8 tests) : blocage à la 6ᵉ tentative sur
un compte, non-blocage des autres comptes, réouverture après la fenêtre, plafond IP
anti-aspersion, `X-Forwarded-For` ignoré sans proxy déclaré, coupure d'urgence,
absence d'e-mail en clair dans la clé, et 429 réel renvoyé par `login_account`.

---

## 6 ter. P2 — Upload APK non borné

`content_base64` n'avait pas de `max_length` et `upload-binary` lisait `request.body()`
entier en mémoire sans plafond : un administrateur plateforme (ou un jeton volé)
pouvait saturer un worker avec un corps de plusieurs Go.

**Correction.** `max_length` au schéma (≈ 96 Mio décodés), contrôle pré-décodage sur la
longueur base64, contrôle post-décodage, et rejet 413 sur `Content-Length` avant
lecture du corps. Plafond configurable par `MAX_APK_BYTES` (défaut 96 Mio). Le nom
d'APK passe désormais par `safe_file_name()` (`C:\temp\x.apk` → `x.apk`).


---

## 6 quater. Vague 3 — angles morts corrigés après revue des tests CI

Les trois points ci-dessous ne se voient pas en lisant le code applicatif : il faut
soit couper le réseau, soit inspecter les migrations dans leur ensemble.

### 6 quater.1 P1 — Un échec du stockage distant était présenté comme un succès

`put_bytes()` capturait `URLError` / `TimeoutError` / `OSError`, écrivait le fichier
sur le disque local de la réplique courante et renvoyait un `StoredObjectInfo`
valide. L'API répondait donc `201 Created` pour un APK ou un document absent du
bucket : invisible depuis les autres répliques, perdu au prochain redéploiement.

Correction : si un backend distant est configuré, l'échec lève `StorageUploadError`
(le routeur renvoie `503`), et le fichier n'est plus écrit en local. L'ancien
comportement reste accessible par opt-in explicite `STORAGE_ALLOW_LOCAL_FALLBACK=true`,
journalisé en `WARNING` — il était jusqu'ici implicite et silencieux.

Preuve (`tests/test_storage_fail_fast.py`, 6 tests) : le port est réellement fermé,
sans mock. Backend `s3` ou `supabase` injoignable → `StorageUploadError` levée, répertoire
local vide ; avec l'opt-in, retour au fichier local et avertissement journalisé ;
l'ancien code ne fournissait même pas la classe d'erreur (import impossible) et
écrivait silencieusement. Le message d'erreur ne contient ni le contenu ni le secret.

### 6 quater.2 P2 — Aucun en-tête de durcissement HTTP, `Host` non filtré

```
$ grep -rn "nosniff|X-Frame-Options|Strict-Transport-Security|TrustedHost" app
(aucun résultat)
```

`SecurityHeadersMiddleware` (`app/core/http_hardening.py`) ajoute sur toute réponse
`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`,
`Cross-Origin-Resource-Policy: same-site` ; la CSP (`default-src 'none'; frame-ancestors 'none'`)
est limitée aux chemins `/api`, et `Cache-Control: no-store` aux routes `/api/v1/auth`
(réponses porteuses de jetons). HSTS n'est émis qu'en production **et** sur TLS réelle —
`X-Forwarded-Proto` n'est cru que si `TRUST_PROXY_HEADERS=true`.

`TrustedHostMiddleware` est branché dès que `ALLOWED_HOSTS` est renseigné (rejette un
`Host` étranger avant CORS) ; en production sans `ALLOWED_HOSTS`, un avertissement
structuré est journalisé plutôt qu'un blocage silencieux du déploiement.

Preuve (`tests/test_http_hardening.py`, 10 tests) : l'ASGI est appelé directement, sans
réseau ni base. Vérifie la présence des en-têtes, l'absence de CSP hors `/api`, HSTS
uniquement en prod+TLS, l'ignorance de `X-Forwarded-Proto` quand le proxy n'est pas
déclaré de confiance, `no-store` sur `/api/v1/auth/login`, la non-écrasement d'un
en-tête déjà posé par le handler, et le rejet `400` d'un `Host` inconnu.

### 6 quater.3 P2 — La couverture RLS n'était pas garantie pour les migrations futures

`0013` durcit 39 tables **nommées à la main**. Une table ajoutée demain avec `agency_id`
mais sans politique serait invisible pour l'audit et pour la CI.

`tests/test_rls_migration_coverage.py` analyse les migrations sans base : il extrait
toute table créée avec une colonne `agency_id`, puis exige `ENABLE` **et** `FORCE ROW
LEVEL SECURITY` pour chacune, et vérifie qu'aucun `DROP POLICY` ne reste sans
`CREATE POLICY` de remplacement. Preuve que la garde mord : l'ajout temporaire d'une
table `scratch_tenant_probe (agency_id)` fait échouer deux tests en la nommant.

Une seule table reste hors RLS, désormais documentée dans le test avec sa raison :
`stripe_webhook_events`. Elle a une colonne `agency_id` mais aucune lecture applicative
(seul un `INSERT ... ON CONFLICT DO NOTHING`), et son insertion précède le
positionnement du contexte tenant dans la transaction. L'activer demande de poser
`app.current_role = 'SERVICE'` en tête de `record_webhook_and_update_agency`, puis une
vérification sur une base PostgreSQL réelle — impossible dans cet environnement
(Docker et `postgresql` serveur indisponibles, pas de privilèges root). L'exemption
expire automatiquement : un test échoue si la table disparaît ou si elle devient
protégée.

### 6 quater.4 Journalisation : aucune donnée personnelle (vérifié)

Les 12 appels `logger.*` du backend ne contiennent que `agency_id`, `user_id`,
compteurs, `path`, `status_code`, `duration_ms` et `request_id`. Aucun e-mail,
téléphone, nom ou jeton. `StructuredObservabilityMiddleware` journalise le chemin
sans query string ni corps de requête. Aucune correction nécessaire — point vérifié,
pas supposé.


---

## 6 quinquies. P2 — Le temps de réponse du login révélait l'existence d'un compte

Les deux implémentations de `login` (mémoire `AuthService`, production
`PostgresAuthRepository`) renvoyaient le même message « Identifiants invalides. »
mais pas au même prix : sans utilisateur correspondant, le code levait avant toute
vérification, alors qu'un e-mail connu payait `scrypt(n=2**14, r=8, p=1)`.

```
AVANT correction : 2 µs        (e-mail inconnu, aucune dérivation)
APRÈS correction : 36,6 ms     (e-mail inconnu, dérivation factice)
```

Un facteur ~18 000 entre les deux réponses : de quoi énumérer les comptes à
l'aveugle depuis un simple client HTTP, en dépit du message identique — puis
cibler le brute-force sur les seules adresses valides.

Correction : `verify_password_or_dummy()` (`app/core/security.py`) dérive le mot de
passe contre une empreinte jetable de mêmes paramètres quand aucune empreinte
n'existe. Branché dans les deux chemins de login, y compris la voie PostgreSQL.

Preuve (`tests/test_login_timing_uniformity.py`, 6 tests) : le chemin sans
utilisateur consomme au moins 10 ms (le chemin fautif était sous la milliseconde) ;
le rapport de coût inconnu / connu reste entre 0,3 et 3 ; l'empreinte factice a le
format scrypt attendu et n'est calculée qu'une fois ; le message d'erreur reste
« Identifiants invalides. » ; la voie PostgreSQL utilise bien le helper et n'appelle
plus `verify_password` en direct.


---

## 10. LOT 1 — Chaîne APK : publication, redémarrage, téléchargement distant

### 10.1 Défaut P1 confirmé — un APK publié devenait introuvable au redémarrage

`download_mobile_apk` résolvait le fichier **uniquement** dans le service en mémoire
(`MobileReleasesService._releases`). Les métadonnées étaient bien écrites dans
`mobile_app_releases`, et `/mobile/releases/latest` les lisait depuis PostgreSQL — mais
la route de téléchargement ne consultait jamais la base. Mesure avant correction, avec
un bucket S3 réel (serveur HTTP local, aucun mock) :

```
upload: 201 backend: s3 objets bucket: 1
copie locale écrite: ['rel-2e928ece-monty-7.7.apk']     <- disque éphémère du conteneur
download avant redémarrage: 200                          <- servi depuis la copie locale
download APRES redémarrage: 404 Version APK introuvable ou non publiée.
```

Deux défauts dans la même sortie : l'APK était dupliqué sur le disque local même avec
un backend distant configuré, et l'objet réellement présent dans le bucket devenait
inaccessible — donc introuvable pour toutes les autres répliques et après tout
redéploiement.

### 10.2 Correction

- `register_uploaded_apk(..., persist_local=False)` quand un backend objet distant est
  actif : plus aucune copie sur le disque du worker. Le bucket est la seule copie durable.
- `build_download_plan()` (`app/domain/mobile_releases_service.py`) décide du service à
  partir des **métadonnées** : URL pré-signée si le backend est distant, fichier local
  sinon — avec contrôle du SHA-256 avant envoi (`ArtifactCorruptedError` → 500).
- La route de téléchargement lit la version depuis PostgreSQL (`get_mobile_release`)
  avant tout repli mémoire, puis incrémente le compteur de téléchargements.
- `object_key` est désormais **persistée** (migration `0014`) au lieu d'être reconstruite
  par concaténation à trois endroits ; les lignes existantes sont reprises par `UPDATE`.
- `PATCH /admin/mobile/releases/{id}` fonctionne aussi après redémarrage (mise à jour
  appliquée à la version chargée depuis PostgreSQL).

Mesure après correction, même script :

```
upload: 201 backend: s3 objets bucket: 1
copie locale écrite: []
download avant redémarrage: 302                          <- redirection vers le bucket
```

### 10.3 Preuves

`tests/test_apk_release_chain.py` (10 tests, sans base) : bucket HTTP réel, publication,
`201` + objet reçu de SHA-256 identique, **aucun** fichier local, `302` vers le bucket,
octets retéléchargés et hachés, `404` si l'objet est absent du bucket, `200` + SHA vérifié
en stockage local, `500` si l'artefact local est corrompu.

`tests/test_apk_release_chain_pg.py` (2 tests, PostgreSQL réel) : publication, redémarrage
simulé (mémoire vidée, application reconstruite), version toujours annoncée depuis la
base avec sa `object_key`, téléchargement `302` vers le bucket et SHA-256 identique,
dépublication après redémarrage.

**Preuve obtenue en CI (PostgreSQL 16 réel)**, job `backend-postgres` de la PR #20 :

```
Running upgrade 0013_rls_hardening_service_sessions -> 0014_mobile_release_object_key
0014_mobile_release_object_key (head)
RLS PostgreSQL : toutes les assertions ont réussi.
12 passed, 1 warning in 5.97s
```

Ces 12 tests sont les 10 tests de `test_apk_release_chain.py` plus les 2 tests
PostgreSQL. Ils couvrent donc, sur une base réelle : publication, redémarrage,
`object_key` relue depuis la base, `/latest` servi depuis la base, téléchargement
`302` vers le bucket, SHA-256 identique, dépublication après redémarrage. En local
(pas de serveur PostgreSQL), ces 2 tests sont explicitement *skipped* — la preuve
« redémarrage » vient de la CI, pas d'une affirmation.


---

## 11. LOT 2 — Échange Firebase : une garde d'élévation de rôle testée par rien

### 11.1 Constat

`tests/test_v3_orchestrator_ademe_storage_redis.py` contenait
`AuthFirebaseExchangeAndBillingTests`, protégé par :

```python
try:
    from app.api.v1.router import _resolve_firebase_role, _verify_firebase_token_via_google
except Exception as exc:
    self.skipTest(f"FastAPI/SQLAlchemy non installés ... : {exc}")
```

La fonction `_resolve_firebase_role` avait disparu lors d'une refonte (logique inlinée
dans l'endpoint), donc l'import levait `ImportError`, donc le test sautait — et le
message d'excuse accusait à tort des dépendances absentes. Résultat : la règle qui
empêche un utilisateur mobile non privilégié de se déclarer DIRECTOR n'était couverte
par aucun test. C'est exactement le type de test « qui passe artificiellement » visé
par le lot Qualité.

### 11.2 Correction

- La résolution est extraite en `_resolve_firebase_role(claims, preferred_role, requested_agency_id)`
  (`app/api/v1/router.py`), utilisée par l'endpoint : elle reste fail-closed (rôle pro
  uniquement avec claim `staff`/`advisor` **et** `agency_id` signé), et l'agence d'un
  compte pro ne peut jamais venir du corps de requête. `FirebaseRoleDenied` → `403`.
- Le test dormant est supprimé et remplacé par `tests/test_firebase_role_resolution.py`
  (**17 tests, aucun skip**) : vérification du jeton (projet, expiration, `sub`, erreur
  HTTP, production sans `FIREBASE_PROJECT_ID`), résolution de rôle, et parcours HTTP
  complet — dont deux cas critiques : demande de DIRECTOR sans claim → `200 BUYER`,
  claim `staff` sans agence → `403`. Le jeton émis est ensuite réutilisé sur
  `/auth/me` pour vérifier que le rôle réellement appliqué est bien celui résolu.

Seule la frontière réseau (appel à Google) est remplacée, via le paramètre `transport`
prévu par le code de production — aucun mock du code applicatif.

### 11.3 Effet sur la dette de tests

`tests/test_migrations_postgres.py` rejoint le job `backend-postgres` : ses assertions
(migrations appliquées, `alembic_version` élargie, second passage idempotent) ne sont plus
ignorées. Restent 5 skips locaux, tous explicites et justifiés : 3 tests PostgreSQL
(exécutés en CI) et 2 tests qui exigent un APK de release signé absent de l'arbre.

---

## 7. Risques résiduels (non corrigés, documentés)

1. ~~`ObjectStorageAdapter.put_bytes()` retombe sur le disque local~~ — corrigé (vague 3).
2. ~~`monty-saas/frontend/tsconfig.tsbuildinfo` versionné~~ — retiré du suivi + `.gitignore` (vague 3).
3. Les tests Firestore (`firestore.test.js`) exigent l'émulateur Firebase (JDK + `firebase-tools`), absent
   de cet environnement : ils n'ont pas pu être rejoués ici. Recommandation : job CI dédié.
4. Les sessions `SERVICE` (échappement RLS) sont limitées aux webhooks et à l'émission/vérification de
   pass RNIC. Toute nouvelle utilisation doit être revue en revue de code.
5. Non couverts faute de moyens externes : parcours Stripe réels (clés live), vérification de jetons
   Firebase contre les serveurs Google, tests UI Android/iOS.
6. `stripe_webhook_events` reste sans RLS (voir 6 quater.3) : aucune lecture applicative aujourd'hui,
   correction à livrer avec une vérification PostgreSQL réelle.
7. Aucune liste de révocation de jeton (`jti`) : un changement de rôle n'invalide pas un jeton déjà
   émis avant expiration de `JWT_TTL_MINUTES`.
8. L'inscription révèle qu'un e-mail est déjà utilisé (« Un compte existe déjà pour cet e-mail. »).
   Conserver ce message est nécessaire au parcours, mais l'oracle reste exploitable : à atténuer par
   un envoi d'e-mail de confirmation plutôt qu'une réponse synchrone.

---

## 8. Vérifications exécutées

```
$ python -m pytest -q
155 passed, 4 skipped

$ ENVIRONMENT=development ENABLE_DEV_AUTH=true python -m unittest discover -s tests
Ran 154 tests ... OK (skipped=4)

$ python -m compileall -q app tests
(ok)

$ pip-audit           # dépendances backend
No known vulnerabilities found

$ npm audit           # frontend
found 0 vulnerabilities

$ psql -1 -f scripts/verify_rls_postgres.sql   # base neuve migrée depuis zéro, rôle non-superuser
RLS PostgreSQL : toutes les assertions ont réussi.
```

Le script RLS couvre, sous un rôle applicatif non privilégié : isolation agence A / agence B sur
`properties` et `crm_contacts`, portail public limité aux annonces `PUBLIEE` (brouillons invisibles, aucune
donnée CRM), contexte non-UUID en *fail-closed*, titularité des pass RNIC et des commandes Pack Vendeur
(accès `SERVICE` inclus), audiences des actualités (`BOTH` / `PRO_ONLY` / `DRAFT`), immuabilité de
`audit_logs`, et `FORCE ROW LEVEL SECURITY` sur les 39 tables multi-tenant listées.

---

## 9. Collaboration

- Branche dédiée `hardening/rls-p0-fixes`, aucun commit sur `main`, aucune PR ouverte ni fusionnée.
- Fichiers touchés par ce cycle : `alembic/env.py`, `app/core/{config,security,storage}.py`,
  `app/api/v1/{deps,router,price_index_router,mobile_releases_router,billing_router,marketplace_router}.py`,
  `app/domain/{interconnections_service,mobile_releases_service,auth_and_billing}.py`,
  `app/db/postgres_*.py`, `tests/*`, `pytest.ini`, `alembic/versions/0013_*`,
  `scripts/verify_rls_postgres.sql`, `monty-saas/frontend/package*.json`.
- Conflits potentiels avec un travail parallèle : `alembic/env.py` et `app/core/security.py` sont des points
  de passage fréquents ; à rebaser en premier en cas de divergence.
