# Audit BACKEND — MON-AGENT — 2026-11-30

Session OpenHands « MON-AGENT / agent BACKEND ».
Base : `main` @ `341a4816`. Branche de travail : `agent/backend-audit-2026-11-30`.

Périmètre audité : routes API, contrats, PostgreSQL/RLS (lecture), migrations Alembic,
stockage objet, webhooks et idempotence, workers, health/observabilité.
Hors périmètre (autres agents) : durcissement des migrations RLS (SECURITY / PR #23, #24),
code Kotlin/Flutter (PR #4, #27), performance/CI complète (QA, PR #26).

## 1. Méthode et environnement

| Élément | Valeur |
|---|---|
| Dépôt | `alexandredmingues-cloud/Apps-MAI`, branche `main` @ `341a4816` |
| Python | 3.13.5 (venv local) — `requirements.txt` épinglé |
| PostgreSQL | `postgres:16-alpine` (Docker), base jetable |
| Tests unitaires | `python -m unittest discover -s tests` (même commande que la CI) |
| Accès réseau | Aucun service externe appelé (Stripe/Supabase/ADEME non sollicités) |
| Données | Uniquement synthétiques |

## 2. Défauts constatés (reproduits)

### P0-1 — `alembic upgrade head` impossible depuis un DSN `postgresql://` (corrigé ici)

`alembic/env.py` ne réécrivait que `postgres://` et `postgresql+asyncpg://`.
Un DSN standard `postgresql://user:pass@host/db` laisse SQLAlchemy choisir `psycopg2`,
absent de `requirements.txt` (`psycopg[binary]` = psycopg 3).

```
$ DATABASE_URL_SYNC="postgresql://...@127.0.0.1:55432/monty_saas" alembic upgrade head
ModuleNotFoundError: No module named 'psycopg2'
```

Impact : la commande de démarrage Render/Docker (`alembic upgrade head && uvicorn ...`)
échoue avant de lancer l'API.

### P0-2 — `alembic_version.version_num` trop court : base vierge bloquée à 0007 (non corrigé ici, voir PR #24)

Alembic crée la table en `VARCHAR(32)`. Identifiants de révision trop longs :
`0008_portfolio_pipeline_and_public_leads` (40), `0012_v3_orchestrator_and_seller_orders` (38),
`0009_notaries_rnic_interconnections` (35), `0010_monty_ai_and_mobile_releases` (33).

```
$ alembic upgrade head        # depuis 0007
Running upgrade 0007 -> 0008_portfolio_pipeline_and_public_leads
psycopg.errors.StringDataRightTruncation: value too long for type character varying(32)
$ select version_num from alembic_version;  -- 0007_v2_dedup_and_kill_switch
```

Effet secondaire positif vérifié : la migration 0008 est annulée proprement (aucune table
`portfolio_*` / `public_inbound_leads` résiduelle), le rejeu est donc possible après correctif.

Deux stratégies possibles, **décision demandée** :
1. élargir la colonne avant migration (implémenté dans cette branche, compatible avec tout l'existant) ;
2. renommer les révisions en ≤ 32 caractères (choix de PR #24, réécrit des identifiants déjà publiés).

### P1 — Webhooks Stripe : l'événement est enregistré avant l'effet métier

`stripe_webhook_handler` (branche `SELLER_PACK`) appelle `record_webhook_and_update_agency`
(transaction 1) puis `mark_seller_pack_order_paid` (transaction 2). Si le second échoue
(crash, timeout, erreur SQL), Stripe rejoue l'événement, le handler répond
`duplicate_ignored`, et la commande reste `PENDING_PAYMENT` : paiement encaissé, livrable
jamais débloqué.

Reproduction (PostgreSQL réel, données synthétiques) :

```
1er passage processed = True
statut commande apres panne = PENDING_PAYMENT
rejeu Stripe processed = False -> reponse handler = duplicate_ignored
statut final = PENDING_PAYMENT | paid_at = None
```

Même schéma sur le chemin `RNIC_PARTICULIER`. **Corrigé par PR #24** (effet métier avant
enregistrement de l'événement) : non dupliqué ici.

### P1 — Isolation multi-agence dépend du rôle PostgreSQL (vérifié fonctionnel, non garanti par le déploiement)

Test réel avec un rôle `NOSUPERUSER NOBYPASSRLS` et des contacts synthétiques :

| Contexte RLS | Contacts visibles |
|---|---|
| `app.current_agency_id` = Agence A | 1 (`Contact A`) |
| `app.current_agency_id` = Agence B | 1 (`Contact B`) |
| aucun contexte | 0 (fail-closed) |

Mais `render.yaml` (main) ne fixe que `DATABASE_URL` : si ce DSN est un rôle superuser
(ou `BYPASSRLS`), les politiques ne s'appliquent pas. De plus `users` et 10 autres tables
n'ont **aucune** RLS sur `main` (51 tables, 43 politiques, 28 en `FORCE RLS`).
**Couvert par PR #24** (rôles `monty_app` / `monty_service`) et PR #23.

### P2 — Build Docker cassé depuis un clone propre

```
$ docker build .            # copie propre de main
ERROR: ... "/storage": not found        (Dockerfile:14  COPY storage ./storage)
```

Le répertoire `monty-saas/backend/storage` n'existe que si les tests ont déjà tourné.
Corrigé ici par un `.gitkeep` versionné (+ `.gitignore` des artefacts d'exécution).
Vérifié : `docker build` passe depuis une archive propre du commit.

### P2 — Suite de tests rouge sur `main`

```
Ran 94 tests — FAILED (failures=2, skipped=1)
test_staged_production_apk_is_present_signed_and_verifiable
test_admin_upload_publish_recommend_and_download_counter
```

Cause : l'APK signé `storage/apk/monty-immo-v1.0.apk` n'est pas versionné ; les tests
supposent sa présence. Ce n'est pas une régression applicative. PR #24 les passe en
`skipUnless`. Conformément à la règle « ne pas désactiver un test pour verdir », aucune
modification de ces tests n'est faite ici : **décision demandée** (artefact dans le runner
ou test rendu autonome).

### P2 — Rate limiting : bascule mémoire par processus si Redis tombe

`SlidingWindowRateLimiter` retombe sur un compteur local (`dict` + `deque`) quand Redis est
injoignable. Fail-open volontaire et documenté, mais avec N instances la limite effective
est multipliée par N, sans alerte. Aucun test de ce chemin en multi-instance.

### P3 — Fuites d'information dans les erreurs

- `deps.get_current_tenant` renvoie `detail=f"Session invalide ou expirée : {exc}"` (401) :
  expose le message interne du décodage JWT.
- `router.claim_team_invite` attrape `Exception` et renvoie `str(exc)` en 400 : une erreur
  SQL devient un message client.
- `GET /api/v1/health` (public) expose `environment`, `storage_mode`, `dev_auth_enabled`,
  présence des clés Stripe/OpenAI.

### P3 — Stockage objet : clé non normalisée, bascule silencieuse

`file_name` fourni par le client est concaténé dans la clé objet
(`portal/{agency}/{id}-{file_name}`). `storage.py` valide le chemin local par
`str(target).startswith(str(root))`, sensible au préfixe (`uploads_evil/`), et ne refuse ni
`..` ni `\`. Exploitabilité actuelle limitée (aucun répertoire frère `uploads*`), mais la clé
part telle quelle vers Supabase/S3. De plus, un échec Supabase/S3 retombe silencieusement sur
le disque local (backend annoncé différent de la configuration). **Corrigé par PR #24** pour
la traversée ; la bascule silencieuse reste ouverte.

### P3 — Import CSV asynchrone non atomique

`run_csv_excel_import_job` crée les contacts un par un (une transaction par contact) sans clé
d'idempotence : un rejeu ARQ après échec partiel duplique les lignes déjà insérées (seule la
déduplication e-mail limite les dégâts). PR #24 remanie ce worker.

## 3. Points vérifiés conformes

| Contrôle | Résultat |
|---|---|
| Chaîne Alembic 0001→0012 | linéaire, sans branche ni cycle |
| `downgrade base` (base vide, puis base migrée) | OK, retour à 1 table (`alembic_version`) |
| Ré-upgrade après downgrade | OK (12 migrations rejouées, version `0012`) |
| Rejeu `upgrade head` sur base à jour | no-op |
| Upgrade depuis base représentative 0007 (colonne 32 car.) | OK après correctif |
| Tables/politiques après migration | 51 tables, 43 politiques, 0 table RLS sans politique |
| Contrat frontend ↔ backend | 147 routes ; tous les chemins appelés par le frontend existent |
| RBAC | `dev-session SUPER_ADMIN` → 403 ; `AGENT` sur facturation → 403 ; `DIRECTOR` → 200 |
| RNIC sans pass | 200 `access_tier=PAID_REQUIRED`, `records=[]` (aucune donnée fuitée) |
| Webhook Stripe sans signature | 400 `STRIPE_WEBHOOK_SECRET non configuré` (fail-closed) |
| Latence in-process (30 itérations) | `/health` p50 1,96 ms / p95 2,35 ms ; `/billing/plans` 1,23/1,50 ; estimation 1,46/2,13 |

## 4. Modifications de cette branche

| Fichier | Raison |
|---|---|
| `monty-saas/backend/app/db/alembic_support.py` | helpers purs : normalisation du DSN + DDL d'élargissement de `alembic_version` |
| `monty-saas/backend/alembic/env.py` | utilise ces helpers ; échappe `%` (mots de passe encodés) |
| `monty-saas/backend/tests/test_alembic_support.py` | 8 tests de régression (DSN, largeur de colonne, longueur des révisions) |
| `monty-saas/backend/storage/.gitkeep` | rend `docker build` reproductible |
| `.gitignore` | ignore `storage/*` sauf `.gitkeep` (uploads/APK non versionnés) |

Aucune migration, aucun contrat API, aucune configuration de production modifiés.

## 5. Tests exécutés / non exécutés

Exécutés :
- `python -m unittest discover -s tests` → 102 tests, 99 OK, 2 échecs préexistants (APK), 1 skip.
- `alembic upgrade head` sur base vierge (DSN `postgresql://`) → 0012, 51 tables, 43 politiques.
- `alembic upgrade head` depuis 0007 (colonne 32) → OK ; rejeu → no-op.
- `alembic downgrade base` puis `alembic upgrade head` → OK.
- Isolation RLS (rôle non-superuser, 2 agences synthétiques).
- Reprise webhook Stripe (échec simulé entre événement et effet métier).
- `docker build` depuis une archive propre de `main` (échec) puis du commit corrigé (succès).
- Smoke API (health, plans, calculs publics, 401/403, webhook non signé).

Non exécutés (et pourquoi) :
- Appels réels Stripe / Supabase / S3 / ADEME / data.gouv : aucun secret, aucun accès réseau métier.
- Tests de charge et latence réseau réelle : nécessiterait un déploiement ; mesure in-process seulement.
- Tests `tests/test_postgres_migrations_integration.py` de PR #24 : fichier absent de `main`.
- Redémarrage du service en cours de job ARQ : pas d'infrastructure Render locale.
- Rotation/restauration de sauvegarde PostgreSQL : aucun dump réel autorisé.

## 6. Risques et régressions possibles

- Élargir `alembic_version.version_num` est sans perte et idempotent ; un downgrade ne
  rétrécit pas la colonne (choix délibéré, sans impact).
- L'échappement `%`→`%%` corrige les mots de passe URL-encodés ; vérifié par aller-retour
  `Config` Alembic.
- Le `.gitkeep` ne change rien au runtime ; il rend seulement le contexte de build non vide.
- Chevauchement de fichiers avec PR #24 : `alembic/env.py` (hunks différents : DSN en tête,
  verrou consultatif en fin) et `alembic/versions/0008…0012` (PR #24 uniquement). Une fusion
  des deux est possible, mais l'ordre doit être décidé par l'intégrateur.

## 7. Dépendances avec les autres agents

| Agent / PR | Dépendance |
|---|---|
| BACKEND historique (PR #24) | corriger P0-2, P1 webhook, P1 rôles PostgreSQL, P2 tests APK ; conflit potentiel sur `alembic/env.py` |
| SECURITY (PR #23) | RLS manquante sur `users` + 10 tables, rôles runtime |
| QA (PR #26) | intégration PostgreSQL dans la CI (aujourd'hui aucun service Postgres dans `monty-ci.yml`) |
| INTEGRATION (PR #22) | ordre de fusion des migrations 0013→0024 |

## 8. Décisions demandées

1. **P0-2** : élargir `alembic_version` (cette branche) ou renommer les révisions (PR #24) ?
   Les deux sont compatibles, mais une seule doit être retenue comme référence.
2. **P2 tests APK** : fournir l'artefact signé au runner, ou rendre les tests autonomes
   (fixture ZIP signée synthétique) plutôt que `skipUnless` ?
3. **P2 rate limiting** : accepter le fail-open mémoire en production multi-instance, ou
   exiger Redis et échouer explicitement ?
4. **P3 health** : restreindre les champs exposés publiquement ?
