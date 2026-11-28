-- Vérifie les rôles PostgreSQL MON-AGENT (runtime / readonly / migrator).

SELECT
  r.rolname,
  r.rolsuper,
  r.rolbypassrls,
  r.rolcreatedb,
  r.rolcreaterole,
  r.rolcanlogin
FROM pg_roles AS r
WHERE r.rolname IN ('monty_app', 'monty_readonly', 'monty_migrator')
ORDER BY r.rolname;

SELECT
  CASE
    WHEN NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'monty_app')
      THEN 'FAIL: rôle monty_app absent'
    WHEN EXISTS (
      SELECT 1 FROM pg_roles
      WHERE rolname = 'monty_app' AND (rolsuper OR rolbypassrls OR NOT rolcanlogin)
    )
      THEN 'FAIL: monty_app ne doit pas être superuser / BYPASSRLS / sans LOGIN'
    ELSE 'OK: monty_app conforme au contrat runtime RLS'
  END AS check_monty_app;

SELECT
  CASE
    WHEN NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'monty_readonly')
      THEN 'WARN: monty_readonly absent (optionnel si configure_postgres_roles non joué)'
    WHEN EXISTS (
      SELECT 1 FROM pg_roles
      WHERE rolname = 'monty_readonly' AND (rolsuper OR rolbypassrls)
    )
      THEN 'FAIL: monty_readonly ne doit pas être superuser / BYPASSRLS'
    ELSE 'OK: monty_readonly conforme'
  END AS check_monty_readonly;

SELECT
  CASE
    WHEN NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'monty_migrator')
      THEN 'WARN: monty_migrator absent (optionnel si configure_postgres_roles non joué)'
    WHEN EXISTS (
      SELECT 1 FROM pg_roles
      WHERE rolname = 'monty_migrator' AND (rolsuper OR rolbypassrls)
    )
      THEN 'FAIL: monty_migrator ne doit pas être superuser / BYPASSRLS'
    ELSE 'OK: monty_migrator conforme'
  END AS check_monty_migrator;

SELECT
  r.rolname,
  has_database_privilege(r.rolname, current_database(), 'CONNECT') AS can_connect
FROM pg_roles r
WHERE r.rolname IN ('monty_app', 'monty_readonly', 'monty_migrator')
ORDER BY 1;
