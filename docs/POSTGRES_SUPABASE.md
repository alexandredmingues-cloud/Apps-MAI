# PostgreSQL / Supabase — configuration et preuves

## Règles appliquées

- En production, `DATABASE_URL` est **obligatoire** et doit pointer vers PostgreSQL/Supabase.
  `Settings.assert_production_ready()` fait échouer le démarrage sinon (`app/main.py`).
- Aucun repli mémoire silencieux : `get_db_session_factory()` renvoie 503 en production sans base.
- Au démarrage en production, `verify_database_connectivity()` exécute un vrai `SELECT 1`
  (timeout `DATABASE_STARTUP_CHECK_TIMEOUT_SECONDS`, défaut 5 s).
- Le stockage local n'est considéré persistant que si `STORAGE_LOCAL_ROOT` est défini
  (ou si Supabase Storage / S3 est configuré).

## Preuve locale (PostgreSQL 16)

```bash
cd monty-saas/backend
DATABASE_URL_SYNC="postgresql+psycopg://monty_app:...@127.0.0.1:5432/monty_saas_test" \
  .venv/bin/alembic upgrade head
TEST_DATABASE_URL="postgresql+asyncpg://monty_app:...@127.0.0.1:5432/monty_saas_test" \
  .venv/bin/python -m unittest tests.test_postgres_persistence_integration -v
```

Résultat observé : `ok` (2 tests). Le test crée deux agences, écrit un contact pour A,
ferme le pool, rouvre un nouvel engine, relit le contact (persistance), vérifie que B ne le
voit pas et qu'une écriture inter-agence est refusée par RLS.

Preuve manuelle complémentaire : agence/utilisateur/contact créés, serveur de production
redémarré, `marker_found=True`, `contacts_visible=1`.

## Projet Supabase dédié

Le projet Supabase disponible (`supabase-citrine-grass`, région `us-east-1`) a été configuré
avec le schéma Alembic :

- 51 tables créées dans `public` ;
- `alembic_version` = `0012_v3_orchestrator_and_seller_orders` (head) ;
- 40 tables avec `ROW LEVEL SECURITY` activé ;
- rôle `monty_app` créé en `NOLOGIN NOSUPERUSER NOBYPASSRLS` avec les grants DML.

### Preuve RLS sur Supabase

Fixture temporaire : agence A + contact, agence B vide. Requêtes exécutées avec
`SET ROLE monty_app` et `set_config('app.current_agency_id', ...)` :

| Requête | Résultat |
| --- | --- |
| Agence A, `SELECT count(*) FROM crm_contacts` | `1` |
| Agence B, `SELECT count(*) FROM crm_contacts` | `0` |
| Agence B, `INSERT` avec `agency_id` de A | refusé : `42501 new row violates row-level security policy` |

La fixture a ensuite été supprimée (`contacts=0`, `agencies=0`) ; le schéma reste configuré.

## Point critique : rôle de connexion

Les migrations activent `FORCE ROW LEVEL SECURITY`, mais un rôle **superuser** ou
`BYPASSRLS` contourne malgré tout les policies. Le backend doit donc se connecter avec un
rôle applicatif dédié (`NOSUPERUSER NOBYPASSRLS`), par exemple `monty_app` avec `LOGIN` et un
mot de passe stocké uniquement dans les secrets de déploiement.

Ne jamais utiliser `postgres` (ou `service_role`) comme `DATABASE_URL` si l'isolation
multi-agence doit être garantie.

## Secret manquant (non inventé)

Le mot de passe / la chaîne de connexion du projet Supabase n'est pas disponible dans
l'environnement de cette mission. Le mécanisme est prêt :

```bash
# Render / GitHub Actions Secrets — valeur jamais commitée
DATABASE_URL=postgresql+asyncpg://monty_app:<mot-de-passe>@<host>:5432/postgres?sslmode=require
DATABASE_URL_SYNC=postgresql+psycopg://monty_app:<mot-de-passe>@<host>:5432/postgres?sslmode=require
```

Pour le pooler Supabase (port 6543), `normalize_async_pg_url()` convertit `sslmode` en `ssl`
et désactive le cache de requêtes préparées.

## Stockage persistant

- Option recommandée : Supabase Storage (`SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`,
  `SUPABASE_STORAGE_BUCKET`) — clés non disponibles ici.
- Option Render : disque persistant monté + `STORAGE_LOCAL_ROOT` (déjà défini dans
  `render.yaml`).
- Le test `StoragePersistenceTests` prouve que les octets écrits survivent à la recréation
  de l'adaptateur.
