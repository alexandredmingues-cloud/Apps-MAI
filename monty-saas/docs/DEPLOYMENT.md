# Déploiement MONTY (Render + PostgreSQL/Supabase + Redis + Vercel)

## 1. Backend API (`render.yaml`)

Le blueprint racine `/render.yaml` décrit le service web `monty-saas-api` :

- `rootDir: monty-saas/backend`, `plan: starter`, runtime Python 3.11.
- Disque persistant `monty-storage` de 2 Go monté sur
  `/opt/render/project/src/monty-saas/backend/storage`.
- Démarrage : `alembic upgrade head`, provisionnement du secret RLS, puis
  `uvicorn app.main:app`.
- Health check : `GET /api/v1/health`.

La tête Alembic attendue est `0031_signed_rls_policy_residuals`.

### Variables Render obligatoires

| Variable | Rôle |
| --- | --- |
| `DATABASE_URL` | DSN asyncpg du rôle applicatif `monty_app` (`NOSUPERUSER NOBYPASSRLS`). |
| `DATABASE_URL_SYNC` | DSN psycopg du rôle propriétaire, réservé aux migrations. |
| `SERVICE_DATABASE_URL` | DSN du rôle `monty_service` pour les webhooks et traitements système. |
| `RLS_CONTEXT_SECRET` | Secret HMAC du contexte RLS, au moins 32 caractères, distinct de `JWT_SECRET`. |
| `REDIS_URL` | Redis pour le rate limiting distribué et la file ARQ. |
| `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` | Stockage objet Supabase (sinon `S3_*`). |
| `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` | Paiements. |
| `PLATFORM_ADMIN_USER_IDS` | Administrateurs plateforme. |

Le blueprint ne crée ni PostgreSQL ni Redis. La base Supabase/PostgreSQL et le
Redis doivent exister avant le déploiement, puis leurs DSN doivent être saisis
dans le dashboard Render. Les valeurs `sync: false` ne sont jamais lues depuis
le dépôt.

`STORAGE_LOCAL_ROOT` et `STORAGE_LOCAL_ROOT_PERSISTENT=true` sont définis dans
le blueprint pour utiliser le disque Render. Si Supabase Storage ou S3 est
configuré, le stockage objet est prioritaire.

### CORS

`ALLOWED_ORIGINS` est une liste d'origines exactes, séparées par des virgules.
Elle doit contenir chaque domaine frontend qui appelle l'API depuis un
navigateur, notamment :

- `https://monty-site.onrender.com` ;
- le domaine de production Vercel (`https://<projet>.vercel.app` ou domaine
  personnalisé) ;
- les alias de prévisualisation Vercel réellement testés.

Une origine absente reçoit une réponse sans `Access-Control-Allow-Origin` et le
navigateur bloque l'appel, même si `curl` renvoie HTTP 200.

Les previews Vercel sont protégées par SSO. Pour les tester dans un navigateur,
il faut soit un accès SSO, soit un domaine de production public, et ajouter son
origine exacte à `ALLOWED_ORIGINS`.

## 2. Frontend Next.js

Le frontend vit dans `monty-saas/frontend` (Next.js 15.5, React 19).

- Vercel : projet dont le **Root Directory** doit être `monty-saas/frontend`.
  Le fichier `monty-saas/frontend/vercel.json` fixe `npm ci`, `npm run build`
  et ignore les builds dont le diff ne touche pas le frontend
  (`ignoreCommand`), pour préserver le quota Vercel.
- Render : service `monty-site`, `rootDir: monty-saas/frontend`,
  `buildCommand: npm ci && npm run build`, health check `/`.
- Variable requise :
  `NEXT_PUBLIC_API_BASE_URL=https://monty-saas-api.onrender.com`.

Sans cette variable, le client utilise `http://localhost:8000` et le site
déployé ne peut pas joindre l'API.

## 3. CI/CD

`.github/workflows/web-crm-validation.yml` exécute sur les branches `agent/**`,
`fix/**` et les pull requests vers `main`, `develop` et `integration/**` :

1. backend : PostgreSQL 16, migrations, rôle `monty_app`, 423 tests ;
2. frontend : `npm ci`, lint, typecheck, build de production ;
3. Playwright : CRM acquéreur/vendeur, isolation inter-agences, site public.

Le workflow ne déploie rien. Les déploiements Render et Vercel restent pilotés
par leurs intégrations Git respectives. Une règle `concurrency` annule les runs
obsolètes lorsqu'un push et une PR déclenchent le même commit.

## 4. Checklist de go-live

```bash
# 1. Santé backend : database_configured et redis_configured doivent être true.
curl -s https://monty-saas-api.onrender.com/api/v1/health

# 2. CORS depuis le domaine frontend réel.
curl -s -D - -o /dev/null \
  -H "Origin: https://<domaine-frontend>" \
  https://monty-saas-api.onrender.com/api/v1/marketplace/listings?country_code=FR \
  | grep -i access-control-allow-origin

# 3. Pages publiques et CRM sur l'URL déployée.
# 4. Créer un contact, recharger, se déconnecter, se reconnecter : le contact doit persister.
```

## 5. Application Android

La livraison Android est hors périmètre de la mission site. Le backend conserve
les endpoints APK existants ; ne pas modifier leur configuration sans demande
explicite.
