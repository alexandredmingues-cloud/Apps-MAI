#!/usr/bin/env bash
set -euo pipefail

# Restauration contrôlée d'un dump PostgreSQL Monty SaaS.
# Sécurités : confirmation explicite, refus d'une base non-test par défaut,
# vérification de l'empreinte SHA-256, restauration atomique.
: "${DATABASE_URL:?DATABASE_URL (cible, rôle propriétaire) doit être défini}"
: "${BACKUP_FILE:?BACKUP_FILE doit pointer vers un dump .dump}"

if [ "${CONFIRM_RESTORE:-}" != "YES" ]; then
  echo "Restauration refusée : définir CONFIRM_RESTORE=YES pour confirmer." >&2
  exit 1
fi

db_name="${DATABASE_URL%%\?*}"
db_name="${db_name##*/}"
if [[ "${db_name}" != *"_test"* && "${ALLOW_NON_TEST_RESTORE:-}" != "YES" ]]; then
  echo "Restauration refusée : '${db_name}' n'est pas une base de test." >&2
  echo "Pour une base réelle, définir explicitement ALLOW_NON_TEST_RESTORE=YES." >&2
  exit 1
fi

if [ ! -f "${BACKUP_FILE}" ]; then
  echo "Dump introuvable : ${BACKUP_FILE}" >&2
  exit 1
fi

if [ -f "${BACKUP_FILE}.sha256" ]; then
  sha256sum -c "${BACKUP_FILE}.sha256"
else
  echo "Attention : aucune empreinte ${BACKUP_FILE}.sha256 trouvée, intégrité non vérifiée." >&2
fi

pg_restore \
  --clean --if-exists \
  --no-owner --no-acl \
  --single-transaction \
  --dbname="${DATABASE_URL}" \
  "${BACKUP_FILE}"

echo "Restauration terminée dans ${db_name}. Vérifier GET /api/v1/health."
