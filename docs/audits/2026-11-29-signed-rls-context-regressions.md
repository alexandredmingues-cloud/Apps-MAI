# Audit — intégration du contexte RLS signé (PR #11)

- **Date** : 2026-11-29
- **Périmètre** : `fix/p0-signed-rls-context-2026-11-28` (47 commits au-dessus de `fix/stripe-webhooks-integration-2026-11-28`)
- **Méthode** : revue statique, migrations rejouées sur PostgreSQL 16 vierge, tests unitaires et tests RLS réels, reproduction des flux sous un rôle runtime `NOSUPERUSER NOBYPASSRLS`.
- **Statut** : correctifs proposés dans la branche `fix/signed-rls-context-regressions-2026-11-29` (PR empilée, brouillon).

## Synthèse

Le cœur du correctif P0 est solide : après application de la migration `0021_signed_rls_context`, plus aucune policy PostgreSQL ne lit de GUC `current_setting(...)` falsifiable, toutes les tables applicatives sont en `ENABLE` + `FORCE ROW LEVEL SECURITY`, et les 13 tests RLS réels passent sur une base PostgreSQL 16.

L'intégration applicative était toutefois incomplète. Quatre régressions de production et deux défauts de contexte ont été démontrés. Les correctifs sont inclus dans cette branche avec des tests de non-régression.

## Anomalies démontrées

| ID | Gravité | Constat | Preuve | Correctif |
|---|---|---|---|---|
| AUD-001 | P1 | Le flux Stripe « Pack Vendeur » utilise encore `set_config('app.payment_processor','on')`, que 0021 ne reconnaît plus. La création, la lecture et la validation d'une commande échouent en RLS. | Sous `mon_agent_app`, `INSERT INTO seller_pack_orders` sans scope signé : `new row violates row-level security policy`. Avec `scopes=('payment_processor',)` : succès. | `PostgresV3OrchestratorRepository._open_system_session(scope="payment_processor")` et remplacement des trois GUC. |
| AUD-002 | P1 | Les routes `/ads/admin/requests` et `/ads/admin/{id}/review` posent `app.current_role='SUPER_ADMIN'`, ignoré par 0021. La liste renvoie 0 ligne et la revue renvoie 404. | Campagne `PENDING_REVIEW` présente : GUC legacy → 0 ligne ; jeton signé `SUPER_ADMIN` → 1 ligne. | `set_rls_context(...)` avec l'identité et le rôle authentifiés dans les deux routes. |
| AUD-003 | P1 | `alembic/env.py` ne normalise pas `postgresql://` vers `postgresql+psycopg://`. SQLAlchemy choisit alors `psycopg2`, absent des dépendances. Le `preDeployCommand` Render échoue avant démarrage. | `alembic upgrade head` avec `DATABASE_URL=postgresql://...` : `ModuleNotFoundError: No module named 'psycopg2'`. | `normalize_sync_pg_url()` dans `app/db/session.py`, utilisé par `env.py`. |
| AUD-004 | P1 | `render.yaml` ne déclare pas `RLS_CONTEXT_SECRET`. En production, `effective_rls_context_secret` lève une exception et toutes les requêtes authentifiées échouent en 503. | Lecture de `config.py` : branche `is_production` → `RuntimeError`. | Ajout de `RLS_CONTEXT_SECRET` (`sync: false`) au manifeste. |
| AUD-005 | P2 | `POST /price-index/evaluate` est public et acceptait `agency_id` depuis le corps JSON. Avec un identifiant valide, il ouvrait une session tenant sous cet identifiant. De plus, l'identité `"price-index-eval"` n'est pas un UUID : le jeton était rejeté et l'écriture d'historique échouait. | `set_rls_context(user_id="price-index-eval")` puis `INSERT monty_price_index_history` : `new row violates row-level security policy`. | Dépendance `get_optional_tenant`, accès base uniquement pour un tenant authentifié et revalidé ; l'`agency_id` du corps n'est plus utilisé pour la base. |
| AUD-006 | P2 | `list_module_flags()` utilisait `user_id="public-reader"` pour l'endpoint public. Le jeton non-UUID faisait retomber silencieusement les drapeaux de modules sur les valeurs par défaut. | Même mécanisme de rejet UUID que AUD-005. | Identité UUID système `00000000-...` pour la lecture publique. |

## Points d'attention non corrigés dans cette PR

| ID | Gravité | Constat | Recommandation |
|---|---|---|---|
| AUD-007 | P2 | Les endpoints publics de création de session Stripe (`/billing/rnic-pass`, `/billing/seller-pack/checkout`) et `/price-index/evaluate` ne sont pas couverts par le limiteur de débit de `get_current_tenant`. | Ajouter un limiteur par IP + empreinte de payload, ou un middleware global, avant exposition publique. |
| AUD-008 | P3 | `GET /billing/seller-pack/verify` est public et retourne le statut et le `dossier_id` d'une commande à partir de son `order_id`. | Exiger un jeton de vérification signé (HMAC court) généré à la création de la session. |
| AUD-009 | P3 | `POST /auth/dev-session` reste disponible si `ENABLE_DEV_AUTH=true` ; le drapeau est bien désactivé par défaut et refusé en production. | Conserver la double condition et ajouter un test de démarrage production explicite. |

## Validation exécutée

- `alembic upgrade head` sur PostgreSQL 16 vierge : **succès**, 21 révisions appliquées.
- Suite backend complète : **189 passed, 3 skipped** (avec PostgreSQL réel et `DATABASE_URL`).
- Tests RLS réels (`test_rls_cross_agency_bypass`, `test_rls_tenant_isolation`, `test_auth_session_revalidation`) : **13 passed**.
- Inventaire des policies après 0021 : **0 policy** utilisant `current_setting(...)`.
- Inventaire RLS : toutes les tables applicatives en `ENABLE` + `FORCE`; seule `alembic_version` est hors RLS.
- Validation des correctifs sous `mon_agent_app` : création de commande Pack Vendeur, liste publicitaire admin et lecture de configuration Price Index : **OK**.
- Migration Alembic avec `DATABASE_URL=postgresql://...` brut : **succès** après correctif.

## Risques résiduels

- Le secret `RLS_CONTEXT_SECRET` doit être provisionné dans PostgreSQL par un superutilisateur **et** dans le gestionnaire de secrets Render. Une valeur absente ou différente fait échouer toutes les requêtes protégées en mode fermé (comportement voulu).
- Le rôle runtime de production doit être `mon_agent_app` (ou `monty_app`), `NOSUPERUSER`, `NOBYPASSRLS`, sans droit DDL. Le garde-fou `get_db_session_factory` refuse les autres rôles en production.
- Les tests CI s'exécutent avec le rôle `postgres` superutilisateur ; les tests RLS réels créent explicitement un rôle non privilégié, mais la CI ne teste pas encore le parcours HTTP complet sous `mon_agent_app`.
- Aucune fusion, aucun déploiement et aucune modification de secret réel n'a été effectuée.

## Fichiers modifiés

- `monty-saas/backend/app/db/postgres_v3_orchestrator_repository.py`
- `monty-saas/backend/app/api/v1/ads_router.py`
- `monty-saas/backend/app/api/v1/price_index_router.py`
- `monty-saas/backend/app/api/v1/deps.py`
- `monty-saas/backend/app/db/session.py`
- `monty-saas/backend/alembic/env.py`
- `monty-saas/backend/tests/test_signed_context_regressions.py`
- `render.yaml`
