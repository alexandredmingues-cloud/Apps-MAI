# Rapport de tests — PR #71

Date : 2026-12-02
Branche : `fix/crm-completion-http-403-2026-12-02`
PR : https://github.com/alexandredmingues-cloud/Apps-MAI/pull/71
Base de la PR : `fix/site-completion-2026-12-02`
Aucun merge dans #64, aucune modification de `main`, aucun déploiement Vercel/Supabase.

## 1. Objet

Vérifier le contrat HTTP de `POST /crm/followups/{task_id}/complete` : une tâche inconnue doit renvoyer HTTP 403, sans modifier le comportement métier.

## 2. État du test avant correction

Commande demandée, exécutée depuis `monty-saas/backend` :

```bash
pytest -q tests/test_crm_completion_http_contract.py
```

Résultat initial : **1 failed**, HTTP 401 au lieu de 403.

Cause : le test surchargeait `require_permission(Permission.CRM_WRITE)`, mais FastAPI enregistre une instance distincte de cette dépendance dans la route. La surcharge ne s'appliquait donc pas et `get_current_tenant` renvoyait 401 faute d'en-tête Bearer.

## 3. Correction du test

Le test surcharge désormais `get_current_tenant`, qui est la dépendance réellement utilisée par `require_permission` :

```python
app.dependency_overrides[get_current_tenant] = lambda: ctx
app.dependency_overrides[get_db_session_factory] = lambda: None
```

Le test a aussi été placé dans une classe `unittest.TestCase` afin d'être collecté par `python -m unittest discover`, la commande réellement utilisée par la CI backend. Aucun fichier applicatif n'est modifié par ce commit de test.

Commit de correction : `eca92fcc3b1cc115dc0f9fac6f18aef995f1c18c`

## 4. Test ciblé après correction

```text
$ pytest -q tests/test_crm_completion_http_contract.py
1 passed, 1 warning in 0.53s
```

Vérification HTTP directe :

```text
status_code= 403
body= {"detail":"Tâche introuvable ou hors périmètre agence."}
```

Collecte `unittest` :

```text
$ python -m unittest tests.test_crm_completion_http_contract -v
Ran 1 test in 0.028s
OK
```

## 5. Suite backend PostgreSQL

Environnement local :

- PostgreSQL **16** dans un conteneur Docker, base `monty_test`.
- Rôle applicatif `monty_app` : `NOSUPERUSER`, `NOBYPASSRLS`.
- Migrations Alembic jusqu'à `0031_signed_rls_policy_residuals`.
- `apksigner` et `openssl` installés.
- Mêmes variables que la CI : `DATABASE_URL_SYNC`, `MONTY_TEST_DATABASE_URL_SYNC`, `TEST_DATABASE_URL`, `TEST_DATABASE_URL_SYNC`.

Commande :

```bash
python -m unittest discover -s tests -v
```

Résultat :

```text
Ran 419 tests in 122.433s
OK
```

Le test `test_complete_unknown_followup_returns_http_403` apparaît bien dans la suite :

```text
test_complete_unknown_followup_returns_http_403
(test_crm_completion_http_contract.CrmCompletionHttpContractTests.test_complete_unknown_followup_returns_http_403) ... ok
```

Avant la correction de découverte, la même suite exécutait 418 tests et le nouveau test n'était pas collecté. Après correction : 419 tests, OK.

## 6. Contrôles CI complémentaires

```text
python -m compileall -q app tests   → OK
alembic heads                       → 0031_signed_rls_policy_residuals (head)
```

Aucune migration ajoutée par la PR.

## 7. Limites

- Les tests Vercel de #71 sont bloqués par le quota de déploiement, pas par le code.
- Aucun test frontend, Android, Supabase distant ou production n'est exécuté dans cette mission.
- La CI GitHub Actions est relancée sur le HEAD final ; son résultat exact est consigné dans le corps de la PR.
