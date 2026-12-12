# PostgreSQL / Supabase — configuration et preuves

## Règles appliquées

- En production, `DATABASE_URL` est **obligatoire** et doit pointer vers PostgreSQL/Supabase.
  `Settings.assert_production_ready()` fait échouer le démarrage sinon (`app/main.py`).
- Aucun repli mémoire silencieux : `get_db_session_factory()` renvoie 503 en production sans base.
- `use_postgres_tenant_store()` renvoie aussi 503 en production si l'agence n'est pas un UUID :
  `monty_ai`, `crm`, `interconnect` et `price_index` ne peuvent plus retomber sur leurs stores
  mémoire. Hors production, le repli reste autorisé pour les tests et le développement.
- Au démarrage en production, `verify_database_connectivity()` exécute un vrai `SELECT 1`
  (timeout `DATABASE_STARTUP_CHECK_TIMEOUT_SECONDS`, défaut 5 s).
- Le stockage local n'est considéré persistant que si `STORAGE_LOCAL_ROOT` est défini **et**
  `STORAGE_LOCAL_ROOT_PERSISTENT=true` (volume monté confirmé). Sinon, Supabase Storage ou S3.
- `STORAGE_ALLOW_LOCAL_FALLBACK=true` est refusé en production : une panne cloud ne doit jamais
  écrire silencieusement sur un disque local.
- Un échec d'upload Supabase/S3 lève `StorageUnavailableError` et renvoie HTTP 503. Le repli local
  n'est possible qu'en développement avec `STORAGE_ALLOW_LOCAL_FALLBACK=true`.

## Preuve locale (PostgreSQL 17, et CI PostgreSQL 16)

```bash
cd monty-saas/backend
DATABASE_URL_SYNC="postgresql+psycopg://monty_app:...@127.0.0.1:5432/monty_saas_test" \
  .venv/bin/alembic upgrade head
TEST_DATABASE_URL="postgresql+asyncpg://monty_app:...@127.0.0.1:5432/monty_saas_test" \
  .venv/bin/python -m unittest tests.test_postgres_persistence_integration -v
```

Résultat observé le 2026-11-30 : `OK` (2 tests). Le test crée deux agences, écrit un contact
pour A, ferme le pool, rouvre un nouvel engine, relit le contact, puis un **processus Python
neuf** relit la ligne (preuve de persistance après redémarrage). Il vérifie aussi que B ne voit
pas la ligne et qu'une écriture inter-agence est refusée par RLS.

Suite complète exécutée le même jour avec `TEST_DATABASE_URL` et
`TEST_DATABASE_URL_SYNC` : `python -m unittest discover -s tests` →
**376 tests, OK, 0 skipped**, y compris la persistance et la RLS PostgreSQL réelles.

## Projet Supabase dédié — état vérifié, migration non terminée

Projet : `supabase-citrine-grass` (`hruzjbedmcpdmguytsdq`, région `us-east-1`, statut
`ACTIVE_HEALTHY`). Interrogation du 2026-11-30 :

- 51 tables dans `public` ;
- 40 tables avec `ROW LEVEL SECURITY` activé ;
- rôle `monty_app` existant, `NOLOGIN NOSUPERUSER NOBYPASSRLS` ;
- `alembic_version` = `0012_v3_orchestrator_and_seller_orders`.

Cette révision est **ancienne** : le head du dépôt après cette PR est
`0029_dvf_geospatial_cache`. Le projet Supabase n'a donc **pas** été déclaré aligné. La mise à
jour n'a pas été lancée car la chaîne de connexion (`DATABASE_URL_SYNC` avec le mot de passe
`monty_app`) n'est pas disponible dans l'environnement de la mission, et une migration de
production ne doit pas être improvisée sans sauvegarde ni validation. Secret manquant précis :
`SUPABASE_DB_PASSWORD` (ou `DATABASE_URL`/`DATABASE_URL_SYNC` du projet).

Procédure à exécuter une fois le secret fourni, sur une copie de sauvegarde d'abord :

```bash
cd monty-saas/backend
DATABASE_URL_SYNC="postgresql+psycopg://monty_app:<mot-de-passe>@db.hruzjbedmcpdmguytsdq.supabase.co:5432/postgres?sslmode=require" \
  .venv/bin/alembic current
DATABASE_URL_SYNC="..." .venv/bin/alembic upgrade head
DATABASE_URL_SYNC="..." .venv/bin/alembic current   # doit afficher 0029_dvf_geospatial_cache
```

Les preuves RLS multi-agence de cette PR sont produites sur PostgreSQL local/CI avec le rôle
applicatif `monty_app` (voir `test_postgres_persistence_integration`) ; elles ne remplacent pas
une validation sur le projet Supabase distant.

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
- Option Render : disque persistant monté + `STORAGE_LOCAL_ROOT` + 
  `STORAGE_LOCAL_ROOT_PERSISTENT=true`. Le chemin seul ne prouve pas la persistance.
- Le test `StoragePersistenceTests` prouve que les octets écrits survivent à la recréation
  de l'adaptateur.
