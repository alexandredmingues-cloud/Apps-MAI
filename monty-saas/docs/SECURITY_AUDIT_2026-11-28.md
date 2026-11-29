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

## 7. Risques résiduels (non corrigés, documentés)

1. `ObjectStorageAdapter.put_bytes()` retombe sur le disque local si Supabase/S3 échoue, sans distinguer
   prod et dev : un incident distant peut écrire un document sur un disque éphémère. Recommandation :
   lever une erreur explicite en production (`ENVIRONMENT=production`).
2. `monty-saas/frontend/tsconfig.tsbuildinfo` est versionné : chaque `tsc` produit un diff parasite.
   Recommandation : `git rm --cached` + `.gitignore`.
3. Les tests Firestore (`firestore.test.js`) exigent l'émulateur Firebase (JDK + `firebase-tools`), absent
   de cet environnement : ils n'ont pas pu être rejoués ici. Recommandation : job CI dédié.
4. Les sessions `SERVICE` (échappement RLS) sont limitées aux webhooks et à l'émission/vérification de
   pass RNIC. Toute nouvelle utilisation doit être revue en revue de code.
5. Non couverts faute de moyens externes : parcours Stripe réels (clés live), vérification de jetons
   Firebase contre les serveurs Google, tests UI Android/iOS.

---

## 8. Vérifications exécutées

```
$ python -m pytest -q
128 passed, 4 skipped

$ ENVIRONMENT=development ENABLE_DEV_AUTH=true python -m unittest discover -s tests
Ran 132 tests ... OK (skipped=4)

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
