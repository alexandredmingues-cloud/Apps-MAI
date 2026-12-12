#!/usr/bin/env bash
# Locate any historical Android signing material without ever printing secrets.
# Usage: scripts/find_signing_key.sh
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PATTERN='\.(jks|keystore|p12|pfx|apk|aab)$'

echo "== 1. Fichiers suivis par git (branche courante) =="
git -C "$ROOT" ls-files | grep -Ei "$PATTERN" || echo "  (aucun)"

echo
echo "== 2. Fichiers présents dans l'historique git (toutes branches) =="
git -C "$ROOT" log --all --name-only --pretty=format: 2>/dev/null | sort -u | grep -Ei "$PATTERN" || echo "  (aucun)"

echo
echo "== 3. Recherche sur le disque (repo + HOME, profondeur 6) =="
find "$ROOT" "$HOME" -maxdepth 6 -type f \( -iname '*.jks' -o -iname '*.keystore' -o -iname '*.p12' -o -iname '*.pfx' -o -iname '*.apk' -o -iname '*.aab' \) 2>/dev/null | grep -v '/\.gradle/' || echo "  (aucun)"

echo
echo "== 4. Présence des variables d'environnement (valeurs jamais affichées) =="
for var in KEYSTORE_PATH STORE_PASSWORD KEY_PASSWORD KEY_ALIAS \
           RELEASE_KEYSTORE_BASE64 RELEASE_STORE_PASSWORD RELEASE_KEY_ALIAS RELEASE_KEY_PASSWORD \
           TEST_KEYSTORE_BASE64 TEST_STORE_PASSWORD TEST_KEY_ALIAS TEST_KEY_PASSWORD; do
  if [[ -n "${!var:-}" ]]; then
    echo "  $var=set"
  else
    echo "  $var=unset"
  fi
done

echo
echo "== 5. Artefacts de release (GitHub) =="
if command -v gh >/dev/null 2>&1; then
  gh release list --limit 20 2>/dev/null || echo "  (gh indisponible ou non authentifié)"
else
  echo "  (gh CLI absent)"
fi

echo
echo "Rappel: aucune clé de production ne doit être générée ou remplacée automatiquement."
