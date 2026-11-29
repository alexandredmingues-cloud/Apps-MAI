# AGENTS.md

Connaissances durables sur ce dépôt. À lire avant toute intervention.

## Carte du dépôt

| Chemin | Rôle |
| --- | --- |
| `app/` | Application Android (Kotlin, Jetpack Compose, `com.example`) |
| `monty-saas/backend/` | API FastAPI + domaines + Alembic + tests |
| `monty-saas/frontend/` | Next.js (App Router, TypeScript) |
| `monty-saas/docs/` | Architecture, sécurité, audit, backlog |
| `.github/workflows/monty-ci.yml` | CI : backend, frontend, Android |

## Commandes

```bash
# Backend — tests unitaires (pytest ET unittest, la CI utilise unittest)
cd monty-saas/backend
python -m pytest -q
ENVIRONMENT=development ENABLE_DEV_AUTH=true python -m unittest discover -s tests

# Backend — migrations sur une base neuve (indispensable : voir piège ci-dessous)
docker run -d --name monty-pg -e POSTGRES_PASSWORD=test -e POSTGRES_DB=monty -p 55432:5432 postgres:16
DATABASE_URL=postgresql+psycopg://postgres:test@127.0.0.1:55432/monty alembic upgrade head
psql postgresql://postgres:test@127.0.0.1:55432/monty -f scripts/verify_rls_postgres.sql

# Frontend
cd monty-saas/frontend && npm ci && npm run build

# Android (nécessite JDK 21 + SDK 36 ; Java 17 casse Robolectric)
gradle :app:testDebugUnitTest
```

## Pièges vérifiés

1. **Alembic + `VARCHAR(32)`** — la révision `0008_portfolio_pipeline_and_public_leads`
   fait 39 caractères. `alembic/env.py` élargit `alembic_version.version_num`
   avant exécution ; ne pas retirer ce bloc, sinon toute base neuve échoue.
2. **Java 21 pour Android** — `@Config(sdk = [36])` exige Java 21 dans
   Robolectric 4.16 (`android-all` d'API 36). Sous Java 17, le job échoue en
   `UnsupportedOperationException` dans `DefaultSdkProvider`.
3. **`google-services.json` absent du dépôt** — la stratégie Gradle est
   `WARN`, donc aucune ressource `default_web_client_id` n'est générée : ne
   jamais référencer `R.string.default_web_client_id` à la compilation, utiliser
   `resources.getIdentifier(...)` (cf. `ui/auth/AuthScreen.kt`).
4. **RLS** — un contexte non-UUID est fail-closed ; chaque table portant
   `agency_id` doit avoir `FORCE ROW LEVEL SECURITY`.
5. **Jetons** — un seul type de jeton (`create_access_token`) : signature HMAC,
   `alg == HS256` et `exp` sont vérifiés, pas de `aud`. Toute nouvelle famille de
   jeton signée avec le même secret devrait porter un claim de type.

## Invariants de sécurité à ne pas casser

- `SecurityHeadersMiddleware` (`app/core/http_hardening.py`) enveloppe toutes les
  réponses ; `ALLOWED_HOSTS` active `TrustedHostMiddleware`. Ne pas poser d'en-tête
  à la main dans un handler : le middleware respecte un en-tête déjà présent.
- Un échec d'écriture sur un backend objet distant lève `StorageUploadError` (503).
  Ne pas réintroduire de repli local silencieux : `STORAGE_ALLOW_LOCAL_FALLBACK`
  existe uniquement pour un poste de développement assumé.
- `build_download_plan()` est la seule décision de service d'un APK : métadonnées
  PostgreSQL d'abord, `302` vers le bucket si le stockage est distant, fichier local
  vérifié par SHA-256 sinon. Ne pas réintroduire de lecture directe de l'état mémoire
  dans les routes de distribution.
- `object_key` est une donnée persistée (`mobile_app_releases.object_key`) : ne pas la
  recalculer à partir de `id` et `file_name` dans un handler.
- `tests/test_rls_migration_coverage.py` échoue pour toute table portant
  `agency_id` sans `ENABLE`/`FORCE ROW LEVEL SECURITY`. Ajouter une politique,
  jamais une exemption silencieuse.

- Toute route lisant des données d'agence passe par `get_current_tenant()` ;
  `agency_id` ne vient jamais du corps de la requête.
- Les points d'entrée non authentifiés (`/auth/*`, `/team/invites/claim`) sont
  limités en débit via `enforce_auth_rate_limit()`.
- Les champs internes (notes, marges, `agency_id`) ne sortent pas des DTO
  publics (`include_internal=False`).
- Les uploads sont bornés (`MAX_APK_BYTES`) et les noms de fichiers passent par
  `InputSanitizer.safe_file_name()`.

## Conventions de travail

- Une PR par thème, jamais de fusion, jamais de déploiement.
- Branche : `git rev-parse --abbrev-ref HEAD` ; ne pas commiter sur `main`.
- Toute correction non triviale arrive avec un test qui échoue sans elle.
- Points de passage partagés avec les autres agents (rebaser en premier) :
  `alembic/env.py`, `app/core/security.py`, `app/core/rbac.py`,
  `app/api/v1/deps.py`, `app/main.py`.

## Documents de référence

- `monty-saas/docs/SECURITY_AUDIT_2026-11-28.md` — constats, correctifs, preuves.
- `monty-saas/docs/HARDENING_BACKLOG.md` — suite de la boucle d'audit.
- `monty-saas/docs/SECURITY.md`, `ARCHITECTURE.md`, `DATABASE.md`,
  `DEPLOYMENT.md`.
