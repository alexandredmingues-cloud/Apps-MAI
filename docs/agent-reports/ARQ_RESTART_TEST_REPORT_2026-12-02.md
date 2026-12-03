# Rapport — reprise réelle ARQ/API

Date : 2026-12-02
Branche : `test/arq-worker-restart-2026-12-02`
Base : `fix/site-completion-2026-12-02` (`c3f2b1f`)
Commit de test : `780e1de92506602404333ab447e6b965e20581e1`

Aucun merge dans #64, aucune modification de `main`, aucun déploiement Vercel/Supabase, aucune modification du comportement métier.

## Objet

Prouver réellement, avec PostgreSQL, Redis et des processus séparés :

- démarrage d'une API FastAPI et d'un worker ARQ ;
- import CSV en cours ;
- arrêt réel de l'API et du worker pendant le job ;
- redémarrage des deux processus ;
- reprise du job ARQ ;
- persistance PostgreSQL ;
- absence de doublons ;
- idempotence au rejeu.

## Fichiers ajoutés/modifiés

```text
.github/workflows/web-crm-validation.yml
monty-saas/backend/tests/test_arq_worker_restart.py
```

La CI backend reçoit un service `redis:7`, `TEST_REDIS_URL` et publie les logs sous `artifacts/arq-restart`.

## Exécution locale

Environnement :

- PostgreSQL 16, base `monty_test` ;
- rôle applicatif `monty_app` `NOSUPERUSER` / `NOBYPASSRLS` ;
- Redis 7 ;
- API FastAPI et worker ARQ lancés comme sous-processus réels ;
- migrations jusqu'à `0031_signed_rls_policy_residuals`.

Test ciblé :

```text
$ python -m unittest tests.test_arq_worker_restart -v
Ran 1 test in 16.387s
OK
```

Suite backend complète :

```text
$ python -m unittest discover -s tests -v
Ran 417 tests in 143.835s
OK
```

## Preuves du scénario

Job : `run_csv_excel_import_job`, 1500 contacts uniques.

Résumé produit par le test :

```json
{
  "expected_rows": 1500,
  "partial_count_before_restart": 26,
  "final_count": 1500,
  "distinct_emails": 1500,
  "replay_imported_count": 0,
  "replay_skipped_duplicates": 1500,
  "worker_retry_observed": true,
  "worker_try_2_observed": true,
  "api_restarted": true
}
```

Logs worker avant redémarrage :

```text
shutdown on SIGTERM ◆ 0 jobs complete ◆ 0 failed ◆ 0 retries ◆ 2 ongoing to cancel
↻ arq-restart-...:run_csv_excel_import_job cancelled, will be run again
```

Logs worker après redémarrage :

```text
→ arq-restart-...:run_csv_excel_import_job(...) try=2
← arq-restart-...:run_csv_excel_import_job ● {'status': 'completed', 'storage_mode': 'postgresql_rls', ...}
```

Logs API :

```text
GET /api/v1/health → 200 avant redémarrage
GET /api/v1/health → 200 après redémarrage
```

Vérifications PostgreSQL :

- 1500 lignes persistées ;
- 1500 e-mails distincts ;
- aucun doublon ;
- rejeu du même CSV : 0 importé, 1500 doublons ignorés ;
- résultat conservé après redémarrage des processus.

## Limites

- Le test tourne contre PostgreSQL/Redis locaux ou les services CI, jamais contre la production.
- Les contrôles Vercel restent soumis au quota du compte ; ils ne prouvent pas ce scénario backend.
- Aucun test Playwright, Android ou Supabase distant dans cette mission.
- La CI doit confirmer le résultat sur le HEAD poussé ; le rapport local ne remplace pas cette exécution.
