# Plan de Sauvegarde Quotidienne & Retour Arrière (Rollback) — Monty SaaS

## 1. Sauvegarde quotidienne PostgreSQL
- **Railways / Render Managed Postgres** : activer les sauvegardes automatiques quotidiennes (PITR + snapshots quotidiens sur 7 à 30 jours).
- **Script autonome (`scripts/backup_postgres.sh`)** : exécute `pg_dump --format=custom --compress=9` + empreinte `sha256sum` + purge > 14 jours.
- Planification cron recommandée (02h30 UTC) :
  ```cron
  30 2 * * * /app/scripts/backup_postgres.sh >> /var/log/monty-backup.log 2>&1
  ```

## 2. Procédure de Retour Arrière Applicatif & Base de Données
1. **Activer le Kill-Switch IA** (`POST /api/v1/agents/kill-switch` avec `enabled: true`) si un incident concerne les agents.
2. **Rollback applicatif** : redéployer le tag/commit précédent dans Railway ou Render (`Deployments -> Rollback`).
3. **Rollback schéma Alembic (si une migration a échoué)** :
   ```bash
   alembic downgrade -1
   ```
4. **Restauration complète depuis snapshot** :
   ```bash
   sha256sum -c monty_saas_YYYYMMDD_HHMMSSZ.dump.sha256
   CONFIRM_RESTORE=YES BACKUP_FILE=monty_saas_YYYYMMDD_HHMMSSZ.dump \
     DATABASE_URL="$DATABASE_URL_ADMIN" ./scripts/restore_postgres.sh
   ```
   Le script refuse par défaut une base dont le nom ne contient pas `_test`
   (définir `ALLOW_NON_TEST_RESTORE=YES` pour une restauration réelle) et restaure
   en une seule transaction (`--single-transaction`).
5. **Vérification post-retour arrière** : contrôler `GET /api/v1/health` (`status: "ok"` et `database_reachable: true`).

## 3. Test automatisé de sauvegarde/restauration

`tests/test_backup_restore_roundtrip.py` exécute la chaîne complète sur une base de test :

1. `pg_dump --format=custom` de la base de test,
2. création d'une base jetable `monty_restore_*_test`,
3. `pg_restore` dans cette base,
4. comparaison des comptes de lignes (`agencies`, `properties`, `crm_contacts`, `alembic_version`),
5. suppression de la base jetable.

Il est ignoré si les outils PostgreSQL sont absents ou si la cible n'est pas une base
de test. Exécution :

```bash
MONTY_TEST_DATABASE_URL_SYNC=postgresql+psycopg://postgres:postgres@127.0.0.1:5432/monty_test \
  python -m unittest tests.test_backup_restore_roundtrip -v
```
