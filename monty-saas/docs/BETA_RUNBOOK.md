# Runbook bêta MON-AGENT — Coolify

Ce runbook décrit un déploiement **de test** de la pile web MON-AGENT. Il ne migre aucune donnée réelle, ne modifie aucun DNS de production et ne remplace pas les services existants.

## 1. Prérequis

- Un hôte Linux avec Docker et Coolify, accessible en SSH par clé.
- Deux noms DNS de test, par exemple `beta-app.example.test` et `beta-api.example.test`.
- Un volume de stockage suffisant et une sauvegarde externe au VPS.
- Dimensionnement : un VPS à 7 €/mois (souvent 2 vCPU / 4 Go) est généralement insuffisant pour builder Next.js et faire tourner PostgreSQL, Redis, l'API, le worker et un Ollama 7B. Prévoir 8 Go de RAM ou plus, ou un Ollama externe, puis valider par un test de charge.
- Le dépôt `alexandredmingues-cloud/Apps-MAI`, branche de validation, chemin Compose `monty-saas/coolify.compose.yml`.
- Un secret par variable ci-dessous, créé dans Coolify, jamais dans Git.

## 2. Variables obligatoires

| Variable | Rôle |
|---|---|
| `POSTGRES_PASSWORD` | propriétaire PostgreSQL `monty` |
| `MONTY_APP_PASSWORD` | rôle runtime `monty_app`, ≥ 32 caractères |
| `MONTY_SERVICE_PASSWORD` | rôle service `monty_service`, ≥ 32 caractères |
| `DATABASE_URL` | DSN async `monty_app` vers `postgres:5432` |
| `DATABASE_URL_SYNC` | DSN psycopg `monty` pour Alembic |
| `SERVICE_DATABASE_URL` | DSN async `monty_service` |
| `REDIS_PASSWORD` | secret Redis |
| `REDIS_URL` | `redis://:<password>@redis:6379/0` |
| `JWT_SECRET` | secret JWT indépendant, ≥ 32 caractères |
| `RLS_CONTEXT_SECRET` | secret HMAC RLS, ≥ 32 caractères, distinct du JWT |
| `ALLOWED_ORIGINS` | origine HTTPS exacte du frontend |
| `NEXT_PUBLIC_API_BASE_URL` | URL HTTPS publique de l'API, injectée au build |
| `STORAGE_LOCAL_ROOT` | `/app/storage` |
| `STORAGE_LOCAL_ROOT_PERSISTENT` | `true` |

Variables IA recommandées :

| Variable | Valeur bêta |
|---|---|
| `OLLAMA_BASE_URL` | URL interne du serveur Ollama, par exemple `http://ollama:11434` |
| `LOCAL_LLM_MODEL` | `qwen2.5:7b-instruct` |
| `LOCAL_LLM_ALLOW_PRIVATE_HOSTS` | `true` uniquement si Ollama est sur un réseau privé maîtrisé |
| `PLATFORM_ADMIN_USER_IDS` | UUID du compte plateforme autorisé à configurer les clés |

`LOCAL_LLM_ALLOW_PRIVATE_HOSTS=true` ne désactive pas le blocage des métadonnées cloud/link-local. Ne jamais exposer Ollama, PostgreSQL ou Redis sur Internet.

## 3. Déploiement

1. Dans Coolify, créer une ressource Docker Compose depuis le dépôt et sélectionner le commit validé.
2. Renseigner `monty-saas/coolify.compose.yml`.
3. Configurer les domaines : frontend port `3000`, backend port `8000`.
4. Ne publier aucun port `5432` ou `6379`.
5. Déployer **une seule réplique backend** pendant la première mise en service : les migrations Alembic s'exécutent au démarrage.
6. Attendre que les healthchecks passent.
7. Vérifier le rôle runtime et le secret RLS avec `backend/scripts/preflight_db_roles.sql` après la première migration.

## 4. Vérifications après démarrage

```bash
curl -fsS https://beta-api.example.test/api/v1/health | jq
curl -fsSI https://beta-app.example.test/ | head
```

Attendu :

- `status: ok`
- `environment: production`
- `database_reachable: true`
- `rls_enforced: true`
- `storage_persistent: true`
- `redis_reachable: true`
- `dev_auth_enabled: false`

Vérifier les conteneurs :

```bash
docker ps --format 'table {{.Names}}\t{{.Status}}'
docker logs --tail=100 <backend>
docker logs --tail=100 <worker>
```

Le worker doit journaliser ses 7 fonctions et la connexion Redis.

## 5. Contrôle RLS multi-agences

Créer deux agences de test distinctes via l'API, puis vérifier qu'un jeton A ne peut pas lire ni modifier les contacts de B. Le contrôle doit être fait avec le rôle runtime `monty_app`, jamais avec un superuser.

```bash
# Exemple de contrôle attendu : 403 sur une écriture inter-agence
curl -sS -o /dev/null -w '%{http_code}\n' -X PATCH \
  "https://beta-api.example.test/api/v1/crm/contacts/<contact-de-B>" \
  -H "Authorization: Bearer <jeton-A>" \
  -H 'Content-Type: application/json' \
  -d '{"notes":"tentative inter-agence"}'
```

Attendu : `403`. Une lecture directe sans contexte doit retourner 0 ligne.

## 6. Contrôle IA

```bash
curl -fsS -X POST https://beta-api.example.test/api/v1/monty-ai/chat \
  -H "Authorization: Bearer <jeton-directeur>" \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"Réponds uniquement : capitale de la France ?","task_type":"CONVERSATION"}' | jq
```

Attendu : `execution_mode: LOCAL_OPEN_SOURCE` et une réponse non vide. Tester ensuite une question HCSF et vérifier que `tools_invoked` contient `compute_hcsf_borrowing_capacity` et que les montants recopiés sont exacts.

Si Ollama est indisponible, l'API doit basculer en `TOOL_ASSISTED_OFFLINE` sans inventer de données. Ce n'est pas un succès IA : c'est un mode dégradé à signaler.

## 7. Sauvegarde et restauration

Avant toute donnée réelle :

1. Sauvegarder PostgreSQL avec `pg_dump` cohérent.
2. Sauvegarder le volume de stockage documentaire avec contrôle des checksums.
3. Restaurer dans une base **de test** et comparer schéma, migrations Alembic et comptages métier.
4. Tester le rollback applicatif avant la bascule.

Le volume Docker seul n'est pas une sauvegarde. La sauvegarde doit être externe, chiffrée et testée.

## 8. Retour arrière

- Remettre le DNS vers l'ancien frontend/API.
- Réactiver les services sources.
- Ne pas pointer l'ancienne application vers une base ayant reçu des migrations incompatibles sans procédure testée.
- Conserver la base de test en lecture seule pour analyse jusqu'à décision.

## 9. Critères go / no-go bêta

Go si :

- les 6 services sont healthy ;
- health `rls_enforced:true`, `storage_persistent:true`, `dev_auth_enabled:false` ;
- 12/12 E2E passent sur l'URL de bêta ;
- l'isolation inter-agences renvoie 403/0 ligne ;
- un chat Ollama réel répond, un outil autorisé est invoqué et les montants HCSF recopiés sont exacts ;
- une sauvegarde/restauration scratch est vérifiée.

No-go si :

- un test RLS échoue ou est exécuté en superuser ;
- l'IA invente des montants non présents dans les faits outils ;
- le stockage n'est pas persistant ;
- la restauration n'a pas été testée ;
- les migrations ne sont pas reproductibles depuis une base vierge.

## 10. Preuves locales déjà obtenues

- Backend : 496 tests, 488 réussis, 0 échec, 8 ignorés (APK).
- E2E : 12/12 sur backend 8100 / frontend 3100.
- IA : `qwen2.5:7b-instruct`, outil `compute_hcsf_borrowing_capacity`, montants 1 820 / 350 484 / 362 230 € exacts.
- Migrations : base vierge → `0037_public_client_tenant`, 51 tables, preflight OK.
- Sauvegarde/restauration : dump/restore scratch, 51 tables, preflight OK.
- Captures : `monty-saas/docs/evidence/`.

## 11. Limites connues

- Supabase distant n'est pas validé : aucun projet accessible dans cet environnement.
- Le cache DVF peut être vide : les estimations doivent afficher `DONNEES_INSUFFISANTES` plutôt qu'un faux prix.
- Cadastre/PLU ne sont pas exposés par l'API actuelle.
- Flutter/APK sont hors périmètre de cette bêta web.
