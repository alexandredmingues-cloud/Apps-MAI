# Dossier de preuves — certification MON-AGENT

Date : 2026-12-02
Branche corrective : `fix/certification-2026-12-02`
Base exacte : PR #64 / `fix/site-completion-2026-12-02`, HEAD `aa7e95a6b3faf42ee33193f3f098969817e768f7`
Correctif : `9519ef532748ba260e98510b0852007137a86640`
CI du correctif : https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/46961025549

Aucun merge, aucun déploiement Render/Vercel/Supabase, aucune modification de `main`, PR #4 non touchée.

## 1. Périmètre et SHA audité

Le travail part du HEAD exact de la PR #64, puis ajoute uniquement le correctif de certification. Le SHA `9519ef5` est le SHA du code correctif. Le commit de rapport ne contient que ce fichier de documentation ; le code audité reste donc `9519ef5`.

Ce dossier ne déclare pas la certification atteinte : il fournit les preuves reproductibles pour l'audit indépendant.

## 2. Fichiers et lignes modifiés

```text
.github/workflows/web-crm-validation.yml
  - lignes 87-98  : chemin de migration 0031 -> head et vérification de schéma
  - lignes 99-120 : reset, provisionnement minimal, assertions de privilèges
  - lignes 202-218 : même contrat pour le job Playwright

monty-saas/backend/alembic/versions/0037_certification_security_fixes.sql
  - lignes 11-74  : monty_client_document_notify lié au contexte signé
  - lignes 76-174 : monty_auth_firebase_resolve_client limité à l'agence publique
monty-saas/backend/alembic/versions/0037_certification_security_fixes.py
  - migration forward-only, chaînée après 0036

monty-saas/backend/app/api/v1/router.py
  - lignes 770-784 : refus explicite 503 PUBLIC_AGENCY_NOT_CONFIGURED

monty-saas/backend/scripts/verify_runtime_privileges.sql
  - matrice de privilèges des rôles réels et allowlist des fonctions
monty-saas/backend/scripts/verify_certification_schema.sql
  - tête Alembic unique, RLS forcée, search_path des SECURITY DEFINER, propriétaires

monty-saas/backend/tests/test_alembic_revisions_static.py
  - tests statiques 0037 : contexte signé, absence de fallback Firebase
monty-saas/backend/tests/test_postgres_migrations_integration.py
  - tests négatifs documents, privilèges runtime, Firebase sans agence publique
  - mise à jour de HEAD_REVISION vers 0037_certification_security
```

## 3. Anomalies reproduites avant correction

### 3.1 Le workflow neutralisait les restrictions de sécurité

Sur `aa7e95a`, le workflow exécutait après `alembic upgrade head` :

```sql
GRANT ALL ON SCHEMA public TO PUBLIC;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO monty_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO monty_app;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO monty_app;
```

Ces grants annulaient notamment `REVOKE INSERT, UPDATE, DELETE ON users FROM monty_app` (0033), les `REVOKE DELETE` des tables globales (0036) et l'allowlist des fonctions. Preuve statique :

```text
$ git show aa7e95a:.github/workflows/web-crm-validation.yml | grep -n "GRANT .*ALL"
... GRANT ALL ON SCHEMA public TO PUBLIC;
... GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO monty_app;
... GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO monty_app;
... GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO monty_app;
```

### 3.2 `monty_client_document_notify` faisait confiance au client

La fonction 0032 recevait `p_user_id` et `p_agency_id` et vérifiait seulement qu'ils correspondaient à une appartenance active. Elle ne les comparait pas au contexte signé et ne vérifiait pas la propriété du document. Un appelant runtime pouvait donc notifier une autre agence où il était membre, ou viser un document d'un autre tenant.

### 3.3 Firebase retombait sur une agence arbitraire

La fonction 0035 sélectionnait la première agence du pays, puis n'importe quelle agence, et créait `Monty Réseau France` si la table était vide. Un particulier Firebase pouvait donc être rattaché à une agence privée arbitraire.

## 4. Correction technique et risque résiduel

- Le workflow ne réaccorde plus aucun droit global. Les privilèges sont ceux établis par les migrations ; deux scripts SQL échouent si un droit excessif apparaît.
- `monty_client_document_notify` exige :
  - un contexte signé non vide (`monty_current_user_id`, `monty_current_agency_id`) ;
  - `p_user_id` et `p_agency_id` égaux au contexte signé ;
  - un document du même tenant, appartenant à l'utilisateur appelant ;
  - une appartenance active et un compte actif.
- `monty_auth_firebase_resolve_client` ne cherche plus la première agence : elle exige `slug = 'monty-reseau-france'`, `plan_code = 'NETWORK'`, `subscription_status = 'ACTIVE'` et le pays demandé. Si cette agence manque, la fonction lève `PUBLIC_AGENCY_NOT_CONFIGURED` ; l'API répond 503.
- La migration 0037 est forward-only. Un downgrade restaurerait les deux comportements vulnérables ; il est refusé.

Risque résiduel : l'agence publique doit exister en exploitation avec le slug et le plan attendus. Ce n'est pas un fallback silencieux : l'absence est désormais une erreur explicite.

## 5. Commandes et résultats exécutés

### 5.1 Tests ciblés

```text
$ python -m unittest \
    tests.test_alembic_revisions_static.CertificationSecurityMigrationTests \
    tests.test_postgres_migrations_integration.RuntimeFunctionPrivilegeTests \
    tests.test_postgres_migrations_integration.ClientDocumentNotifySecurityTests \
    tests.test_postgres_migrations_integration.FirebaseClientIdentityTests -v
Ran 15 tests in 10.693s
OK
```

### 5.2 Suite backend complète locale

```text
$ python -m unittest discover -s tests -v
Ran 485 tests in 156.990s
OK (skipped=8)
```

Les 8 skips locaux sont les tests APK qui exigent `apksigner` et `openssl` ; le workflow CI installe ces outils. Aucun test critique de sécurité, migration ou ARQ n'est skippé.

### 5.3 Migration sur base vierge

```text
$ alembic upgrade head
...
INFO  [alembic.runtime.migration] Running upgrade 0036_global_no_runtime_delete -> 0037_certification_security
$ psql ... -f scripts/verify_certification_schema.sql
DO
$ psql ... -f scripts/verify_runtime_privileges.sql
DO
```

### 5.4 Migration depuis le dernier schéma antérieur

```text
$ alembic upgrade 0031_signed_rls_policy_residuals
$ alembic upgrade head
$ psql ... -f scripts/verify_certification_schema.sql
DO
$ psql ... -f scripts/verify_runtime_privileges.sql
DO
$ alembic current
0037_certification_security (head)
```

### 5.5 ARQ réel

Le test `test_arq_worker_restart.ArqWorkerRestartIntegrationTests.test_api_and_worker_restart_during_arq_import` a été exécuté dans la suite complète avec PostgreSQL et Redis réels, API et worker en sous-processus séparés. Artefacts locaux :

```json
{
  "expected_rows": 1500,
  "partial_count_before_restart": 34,
  "final_count": 1500,
  "distinct_emails": 1500,
  "replay_imported_count": 0,
  "replay_skipped_duplicates": 1500,
  "worker_retry_observed": true,
  "worker_try_2_observed": true,
  "api_restarted": true
}
```

Fichiers : `api-before.log`, `api-after.log`, `worker-before.log`, `worker-after.log`, `summary.json`.

## 6. CI sur le SHA final

Run : https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/46961025549

Statut final : **success**.

```text
Backend tests with PostgreSQL 16          success
Frontend lint, typecheck and production build  success
Playwright E2E (CRM acquéreur/vendeur)    success
```

Preuves dans le log backend :

```text
Certify migration path from 0031 to head  success
Reset database and provision least-privilege app role  success
Run backend tests against real PostgreSQL  Ran 485 tests in 124.005s / OK
```

Le job Playwright a également exécuté `verify_runtime_privileges.sql` et `verify_certification_schema.sql` avant les tests navigateur.

## 7. Migrations vérifiées

| Révision | Vérification | Downgrade |
|---|---|---|
| 0032 | appliquée sur base vierge et depuis 0031 | sûr : `DROP FUNCTION` (documenté) |
| 0033 | RLS forcée sur `users`, écritures runtime retirées | refusé : forward-only |
| 0034 | échange Firebase sans booléen appelant, liaison service-only | refusé : forward-only |
| 0035 | identité Firebase UUID réelle, e-mail existant non rattaché | refusé : forward-only |
| 0036 | `DELETE` retiré des tables globales | refusé : forward-only |
| 0037 | contexte signé documents, agence publique Firebase | refusé : forward-only |

`alembic heads` retourne une seule tête : `0037_certification_security`.

## 8. Matrice des permissions PostgreSQL

| Objet / rôle | `monty_app` | `monty_service` | `monty_auth` |
|---|---|---|---|
| Attributs | LOGIN, NOSUPERUSER, NOBYPASSRLS, NOCREATEDB, NOCREATEROLE | LOGIN, NOSUPERUSER, BYPASSRLS | NOLOGIN, NOSUPERUSER, BYPASSRLS |
| Schéma `public` | USAGE, pas CREATE | USAGE | USAGE |
| Tables tenant | SELECT/INSERT/UPDATE/DELETE sous RLS | ALL | ALL |
| `users` | SELECT seulement ; écritures via RPC | lecture/écriture | ALL |
| Tables globales 0036 | pas de DELETE | DELETE | ALL |
| Fonctions `monty_*` | allowlist de 22 fonctions | allowlist + fonctions service | propriétaire |
| Fonctions privées | `monty_set_rls_context_secret`, `monty_verified_rls_payload`, `monty_service_link_firebase_identity` refusées | selon allowlist | propriétaire |

Les assertions sont exécutées par `scripts/verify_runtime_privileges.sql` avec les rôles réels et échouent en `ON_ERROR_STOP`.

## 9. Cas négatifs de sécurité

- `p_user_id` usurpé : refus `42501`.
- `p_agency_id` usurpé : refus `42501`.
- document d'un autre tenant : refus `42501`.
- absence de contexte signé : refus `42501`.
- Firebase sans agence publique : `PUBLIC_AGENCY_NOT_CONFIGURED`, API 503, testé par `FirebaseExchangeMembershipTests.test_missing_public_agency_is_refused_with_503`.
- e-mail Firebase existant : aucun rattachement.
- rôle professionnel Firebase sans appartenance : refus 403.
- `monty_app` ne peut pas exécuter les fonctions privées.
- `monty_app` n'a ni TRUNCATE, ni REFERENCES, ni TRIGGER sur les tables.
- `monty_app` ne peut pas créer d'objet dans `public`.
- `monty_app` ne peut pas prendre le rôle `monty_service`.

## 10. Éléments non vérifiés et raisons

- Aucun déploiement Render/Vercel/Supabase : interdit par la mission.
- Aucun test avec un vrai jeton Firebase émis par Google : l'échange est testé avec un vérificateur injecté et les contrôles d'audience/émetteur sont couverts par les tests existants.
- Android/Flutter non revendiqués : la CI web ne prouve pas leur certification.
- Pas d'audit indépendant : ce dossier est une base de preuves, pas une certification finale.
- Les 8 skips APK locaux sont dus à l'absence de `apksigner`/`openssl` sur la machine locale ; la CI les installe.

## Reproductibilité

```bash
# base neuve
alembic upgrade head
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/verify_certification_schema.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/verify_runtime_privileges.sql

# upgrade depuis 0031
alembic upgrade 0031_signed_rls_policy_residuals
alembic upgrade head
alembic heads

# tests
python -m unittest discover -s tests -v
```
