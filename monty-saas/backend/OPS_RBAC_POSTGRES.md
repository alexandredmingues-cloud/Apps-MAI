# RBAC PostgreSQL — MON-AGENT

## Deux couches (ne pas les confondre)

| Couche | Où | Rôle |
|---|---|---|
| **Métier** | `app/core/rbac.py` (`MontyRole`, `Permission`) | Qui peut appeler quel endpoint |
| **Isolation données** | GUCs `app.current_*` + policies RLS | Quelles lignes sont visibles |
| **Rôles OS Postgres** | scripts ci-dessous | Avec quel compte la base est ouverte |

## Rôles de connexion

| Rôle | Usage | Attributs clés |
|---|---|---|
| **monty_app** | Runtime FastAPI (`DATABASE_URL`) | `LOGIN NOSUPERUSER NOBYPASSRLS` — DML |
| **monty_readonly** | Reporting / support lecture | `LOGIN NOSUPERUSER NOBYPASSRLS` — SELECT |
| **monty_migrator** | Alembic (`alembic upgrade`) | `LOGIN NOSUPERUSER NOBYPASSRLS` + `CREATE` sur `public` |

Aucun de ces rôles ne doit avoir `BYPASSRLS` ni `SUPERUSER`.

## Configuration

```bash
# Complet (recommandé)
psql "$ADMIN_DATABASE_URL" -v ON_ERROR_STOP=1 -f monty-saas/backend/scripts/configure_postgres_roles.sql

# Minimal (monty_app seul)
psql "$ADMIN_DATABASE_URL" -v ON_ERROR_STOP=1 -f monty-saas/backend/scripts/create_monty_app_role.sql

# Vérification
psql "$ADMIN_DATABASE_URL" -f monty-saas/backend/scripts/verify_monty_app_role.sql
```

Définir les mots de passe **hors dépôt** :

```bash
psql -c "ALTER ROLE monty_app PASSWORD '...';"
psql -c "ALTER ROLE monty_readonly PASSWORD '...';"
psql -c "ALTER ROLE monty_migrator PASSWORD '...';"
```

`DATABASE_URL` de l’API doit utiliser **monty_app**, pas un superuser.

## Lien avec les migrations

- Les policies RLS et helpers `monty_*` sont dans Alembic (`0001` … `0020`).
- La migration **0020** révoque `EXECUTE` PUBLIC sur les fonctions SECURITY DEFINER et accorde `monty_app` si présent.
- Créer les rôles **avant** ou **après** les migrations : le script de rôles est idempotent.

## CI

Le job backend CI se connecte souvent en `postgres` (owner du service éphémère) pour appliquer les migrations et les tests RLS (`SET LOCAL ROLE` vers un rôle de test `NOBYPASSRLS`). En production, préférer `monty_migrator` / `monty_app`.
