# Déploiement MON-AGENT sur Coolify

## Périmètre et état

Ce profil Docker Compose prépare le déploiement des services web MON-AGENT sur un serveur administré par Coolify :

- frontend Next.js ;
- API FastAPI ;
- worker ARQ ;
- PostgreSQL 16 ;
- Redis 7 avec authentification et persistance ;
- stockage local des fichiers déjà géré par le backend.

Ce fichier ne prouve pas qu'une migration de données ou une mise en production a eu lieu. Il ne faut pas supprimer Render, Vercel, Supabase ou leurs volumes avant validation de la copie et du retour arrière.

## Prérequis

1. Un VPS Linux administré, avec Docker et Coolify installés, DNS configurable et ports web 80/443 accessibles.
2. Un volume/disque suffisant, des sauvegardes hors serveur et une surveillance de l'espace disque.
3. Deux noms DNS, par exemple `app.mondomaine.fr` et `api.mondomaine.fr`, pointant vers le VPS.
4. Le dépôt GitHub connecté à Coolify.

Le dimensionnement doit être confirmé par un test de charge. Pour une pile complète (Next.js, API, worker, PostgreSQL, Redis et builds), ne pas considérer le minimum technique Coolify comme une taille de production.

## Configuration Coolify

Créer une ressource **Docker Compose** depuis le dépôt, sélectionner le commit/branche de cette migration, puis définir le chemin du fichier :

`monty-saas/coolify.compose.yml`

Configurer les domaines dans Coolify :
- service `frontend`, port interne `3000`, domaine public HTTPS de l'application ;
- service `backend`, port interne `8000`, domaine public HTTPS de l'API.

Ne publier aucun port PostgreSQL (5432) ou Redis (6379) sur Internet. Le réseau Docker interne est le seul chemin d'accès à ces services.

## Variables obligatoires

Créer les secrets dans l'environnement Coolify, jamais dans Git :

| Variable | Usage |
|---|---|
| `POSTGRES_PASSWORD` | compte propriétaire PostgreSQL `monty` |
| `MONTY_APP_PASSWORD` | compte applicatif `monty_app`, au moins 32 caractères |
| `MONTY_SERVICE_PASSWORD` | compte service `monty_service`, au moins 32 caractères |
| `DATABASE_URL` | DSN async du rôle `monty_app` |
| `DATABASE_URL_SYNC` | DSN psycopg du rôle de migration `monty` |
| `SERVICE_DATABASE_URL` | DSN async du rôle `monty_service` |
| `REDIS_PASSWORD` | secret Redis fort |
| `REDIS_URL` | URL Redis authentifiée vers `redis:6379/0` |
| `JWT_SECRET` | secret JWT indépendant, au moins 32 caractères |
| `RLS_CONTEXT_SECRET` | secret HMAC indépendant, au moins 32 caractères |
| `ALLOWED_ORIGINS` | origine exacte HTTPS du frontend |
| `NEXT_PUBLIC_API_BASE_URL` | URL HTTPS publique de l'API, injectée au build Next.js |

Utiliser des secrets alphanumériques compatibles URL pour les mots de passe intégrés aux DSN, ou encoder correctement les caractères réservés. Les DSN doivent cibler les services Docker `postgres` et `redis`, pas `localhost`. Les valeurs des trois DSN doivent respecter la séparation des rôles : runtime `monty_app` (NOSUPERUSER/NOBYPASSRLS), migrations `monty`, service `monty_service` (BYPASSRLS séparé).

Variables optionnelles : clés IA, Stripe, SMTP/Resend, Sentry, Supabase ou S3 selon les fonctionnalités réellement activées. Les variables de stockage doivent rester cohérentes entre API et worker.

Variables LLM local (backend et worker) :

| Variable | Usage |
|---|---|
| `OLLAMA_BASE_URL` | URL du serveur Ollama, par exemple `http://ollama:11434` |
| `LOCAL_LLM_BASE_URL` | alias de secours si `OLLAMA_BASE_URL` est absent |
| `LOCAL_LLM_MODEL` | modèle réellement installé, par exemple `qwen2.5:7b-instruct` |
| `LOCAL_LLM_ALLOW_PRIVATE_HOSTS` | `true` uniquement pour un Ollama sur réseau privé maîtrisé |
| `PLATFORM_ADMIN_USER_IDS` | UUID(s) autorisés à configurer les clés fournisseurs |

`LOCAL_LLM_ALLOW_PRIVATE_HOSTS=true` n'autorise pas les endpoints de métadonnées cloud ni la plage link-local. Sans cette variable, une URL Ollama privée est refusée par la protection anti-SSRF.

## Validation locale déjà réalisée (8 décembre 2026)

La pile a été construite et démarrée en local avec un override de test (`127.0.0.1:8200` backend, `127.0.0.1:3200` frontend) :

- 6 services `healthy` : backend, frontend, worker ARQ, PostgreSQL, Redis, Ollama ;
- health backend : `environment=production`, `database_reachable=true`, `rls_enforced=true`, `storage_persistent=true`, `redis_reachable=true`, `dev_auth_enabled=false` ;
- 9/9 tests Playwright réussis contre cette pile lors du cycle précédent ; le cycle du 8 décembre a rejoué **12/12** E2E sur le backend/frontend de développement local, dont matching, visite, offre/compromis, notification et isolation UI ;
- redémarrage backend sans perte de données (contacts 4 → 4) ;
- RLS PostgreSQL prouvée avec le rôle `monty_app` : agence A visible, agence B à 0, jeton falsifié à 0.

Cette validation ne remplace pas un déploiement Coolify réel : DNS, TLS, pare-feu, sauvegarde externe et rollback restent à tester. Voir `docs/BETA_RUNBOOK.md`.

Le Compose a été validé par `docker compose config -q` (services `postgres`, `redis`, `backend`, `frontend`, `worker`) mais n'a pas été déployé. Un VPS à 7 €/mois (2 vCPU/4 Go) est généralement insuffisant pour la pile complète et un Ollama 7B ; prévoir 8 Go de RAM ou plus, ou un Ollama externe.

## Points de contrôle bloquants avant production

- **Migration PostgreSQL non faite** : le volume Coolify est une base neuve. Faire un dump cohérent de la base source, restaurer sur une cible de préproduction, comparer schéma, migrations Alembic, volumes et comptages métier. Ne jamais démarrer une base vide en pensant qu'elle contient les données existantes.
- **Stockage documentaire non certifié** : le volume `monty_backend_storage` ne migre pas les objets Supabase Storage/S3 existants. Auditer le backend storage et transférer les fichiers avec contrôle des checksums avant bascule. Si aucun stockage objet n'est configuré, le Compose active `STORAGE_LOCAL_ROOT=/app/storage` et `STORAGE_LOCAL_ROOT_PERSISTENT=true` sur le volume monté ; ces deux variables sont obligatoires pour que l'API démarre en mode production.
- **Sauvegardes** : configurer des sauvegardes PostgreSQL quotidiennes vers un stockage externe au VPS, chiffrées, avec rétention et test de restauration. Le volume Docker seul n'est pas une sauvegarde.
- **Migrations Alembic** : le Dockerfile backend exécute actuellement `alembic upgrade head` au démarrage de l'API. Garder une seule réplique API pendant la première mise en service pour éviter les migrations concurrentes. À terme, déplacer la migration dans une tâche de release unique.
- **RLS** : vérifier après restauration que `monty_app` est NOSUPERUSER et NOBYPASSRLS, que `monty_service` est isolé, et exécuter les tests d'isolation inter-agences contre la base restaurée.
- **APK** : le Dockerfile backend installe désormais `apksigner` et `openssl` (avec le JRE requis par apksigner). Vérifier au démarrage que `which apksigner` répond dans le conteneur, et renseigner `APK_SIGNING_CERT_SHA256` avec l'empreinte du certificat de signature attendu. Sans cette empreinte, les uploads APK restent refusés (fail-closed).
- **Réseau et sécurité** : TLS via le proxy Coolify, firewall restrictif, SSH par clés, mises à jour, accès admin Coolify protégé, aucun port DB/cache public.
- **Observabilité** : vérifier logs, alertes disque, redémarrage, healthchecks, sauvegardes et procédure de rollback.

## Ordre de migration recommandé

1. Déployer cette pile sur un environnement de préproduction isolé, sans toucher aux services actuels.
2. Injecter les secrets et vérifier les healthchecks frontend/API/worker/PostgreSQL/Redis.
3. Restaurer une copie de la base source et transférer les fichiers vers la cible ; exécuter les tests de sécurité et E2E.
4. Tester une interruption/reprise du worker ARQ et une restauration complète depuis la sauvegarde externe.
5. Geler les écritures pendant la bascule finale, refaire un dump incrémental/final, synchroniser les fichiers, puis changer le DNS.
6. Conserver Vercel/Render et les sauvegardes sources pendant la période de retour arrière convenue.
7. Ne résilier/supprimer les anciens services qu'après validation explicite et période d'observation.

## Retour arrière

Si les contrôles échouent, remettre le DNS vers l'ancien frontend/API et réactiver les services sources. Ne pas faire pointer l'ancienne application vers une base ayant subi des migrations incompatibles sans procédure testée. Conserver la base Coolify en lecture seule pour analyse jusqu'à décision.

## Limites de cette livraison

Cette configuration est un point de départ d'infrastructure à auditer et tester. Elle ne contient aucun secret, n'effectue aucune copie de données, ne crée aucun VPS, ne configure aucun DNS et ne déclenche aucun déploiement. La migration du stockage objet et la validation réelle du Compose restent à faire.
