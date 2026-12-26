# AGENTS.md — mémoire de travail MON-AGENT

## Architecture

- `monty-saas/frontend` : Next.js (App Router) + TypeScript. `npm run lint`, `npx tsc --noEmit`, `npm run build`.
- `monty-saas/backend` : FastAPI + SQLAlchemy async + Alembic + PostgreSQL (RLS). Tests : `python -m unittest discover -s tests` (pytest fonctionne aussi).
- `app/` : application Android Kotlin + Firebase, **indépendante** du SaaS web. Ne pas mélanger les deux périmètres.
- Migrations Alembic : `monty-saas/backend/alembic/versions` (tête actuelle : `0043_agency_policy_role_gates`).

## Dépendances backend

- Runtime (image Docker) : `monty-saas/backend/requirements.txt` — aucune dépendance de test.
- Développement local : `pip install -r monty-saas/backend/requirements-dev.txt` (ajoute `pytest`).

## Tests backend avec PostgreSQL réel

Les tests d'intégration s'activent seulement si une base est joignable, et le nom doit finir par `_test` :

```bash
cd monty-saas/backend
env ENVIRONMENT=development ENABLE_DEV_AUTH=true \
  DATABASE_URL_SYNC="postgresql+psycopg://<user>:<pass>@127.0.0.1:5432/monty_test" \
  MONTY_TEST_DATABASE_URL_SYNC="postgresql+psycopg://<user>:<pass>@127.0.0.1:5432/monty_test" \
  python -m unittest discover -s tests
```

Pour la preuve RLS avec le rôle applicatif (comme la CI) :

```bash
env TEST_DATABASE_URL="postgresql+asyncpg://monty_app:<pass>@127.0.0.1:5432/monty_test" \
  TEST_DATABASE_URL_SYNC="postgresql+psycopg://<superuser>:<pass>@127.0.0.1:5432/monty_test" \
  python -m pytest tests/test_postgres_persistence_integration.py
```

Rôles attendus : `monty_app` (NOSUPERUSER, NOBYPASSRLS) pour l'exécution, un rôle privilégié pour les migrations.
Bootstrap : `scripts/init_db_roles.sql`.

## Pièges connus

- `_cached_session_factory` est global : chaque `TestClient` crée sa propre boucle asyncio, donc appeler `cache_clear()` dans `setUp` de tout test qui utilise `TestClient` (sinon « Future attached to a different loop »).
- Un test qui provisionne `monty_set_rls_context_secret()` doit restaurer la valeur précédente et `RLS_CONTEXT_SECRET` en `tearDownClass`, sinon les tests suivants échouent.
- `RLS_CONTEXT_SECRET` doit être identique à la valeur stockée en base, sinon les lectures tenant renvoient zéro ligne (garde-fou au démarrage).

## Conventions produit

- Aucune donnée simulée présentée comme réelle : les composants de score sans donnée renvoient `null`, jamais une valeur inventée.
- Toute estimation expose sa source, sa date et son niveau de confiance.

## État de convergence (2026-12-12)

- Chaîne fusionnée : #58 → #63 → #64 → #60 → #75 → #81 → #82 → #85, puis intégration finale #88.
- Tête migrations : `0043_agency_policy_role_gates`.
- Validation du tip `main` : 533 tests backend OK (PostgreSQL 17 + Redis réels), frontend typecheck/lint/build OK, 21/21 E2E Playwright.
- RLS : rôle runtime `monty_app` `NOSUPERUSER`/`NOBYPASSRLS` ; ne jamais désactiver RLS pour faire passer un test.
- Reste bloqué : #5 (migrations 0013–0018 incompatibles avec la chaîne actuelle, thèmes déjà couverts) ; #2 identité (périmètre Claude) ; #4 Flutter (brouillon).
