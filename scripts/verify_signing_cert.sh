#!/usr/bin/env bash
# Print SHA-1 / SHA-256 fingerprints of a signing certificate from an APK, AAB or keystore.
# Never prints passwords. The STORE_PASSWORD environment variable is read via keytool's
# `-storepass:env`, so the value never appears on the command line or in logs.
#
# Usage:
#   STORE_PASSWORD=... scripts/verify_signing_cert.sh path/to/app.apk
#   STORE_PASSWORD=... scripts/verify_signing_cert.sh path/to/upload.jks [alias]
set -euo pipefail

TARGET="${1:?usage: verify_signing_cert.sh <apk|aab|jks|keystore> [alias]}"
ALIAS="${2:-upload}"

if [[ ! -f "$TARGET" ]]; then
  echo "[FAIL] fichier introuvable: $TARGET" >&2
  exit 2
fi

echo "== fichier =="
ls -l "$TARGET"
echo "sha256(file)=$(sha256sum "$TARGET" | awk '{print $1}')"

case "$TARGET" in
  *.apk|*.aab)
    echo "== certificat de signature de l'archive =="
    if command -v apksigner >/dev/null 2>&1; then
      apksigner verify --verbose --print-certs "$TARGET" | grep -Ei "Signer|SHA-1|SHA-256|Verified using"
    else
      keytool -printcert -jarfile "$TARGET"
    fi
    ;;
  *.jks|*.keystore|*.p12|*.pfx)
    echo "== certificat du keystore (alias=$ALIAS) =="
    if [[ -n "${STORE_PASSWORD:-}" ]]; then
      keytool -list -v -keystore "$TARGET" -alias "$ALIAS" -storepass:env STORE_PASSWORD
    else
      echo "[INFO] STORE_PASSWORD non défini : saisie interactive du mot de passe par keytool."
      keytool -list -v -keystore "$TARGET" -alias "$ALIAS"
    fi
    ;;
  *)
    echo "[FAIL] extension non reconnue: $TARGET" >&2
    exit 3
    ;;
esac

echo
echo "[OK] empreintes ci-dessus à comparer avec Google Play Console / Firebase (SHA-1 et SHA-256)."
