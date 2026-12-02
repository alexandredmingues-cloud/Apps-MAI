#!/usr/bin/env bash
# Prove that a built APK embeds a real Firebase config (google_app_id), i.e. was NOT built
# with the Firebase stub. Usage: scripts/verify_apk_firebase_resources.sh <apk>
set -euo pipefail

APK="${1:?usage: verify_apk_firebase_resources.sh <apk>}"
if [[ ! -f "$APK" ]]; then
  echo "[FAIL] APK introuvable: $APK" >&2
  exit 2
fi

TOOL=""
for candidate in aapt2 aapt; do
  if command -v "$candidate" >/dev/null 2>&1; then
    TOOL="$candidate"
    break
  fi
done

if [[ -z "$TOOL" ]]; then
  echo "[SKIP] aapt/aapt2 introuvable : impossible d'inspecter les ressources de l'APK." >&2
  exit 0
fi

OUTPUT=""
if [[ "$TOOL" == "aapt2" ]]; then
  OUTPUT="$("$TOOL" dump resources "$APK" 2>/dev/null || true)"
else
  OUTPUT="$("$TOOL" dump --values resources "$APK" 2>/dev/null || true)"
fi

if echo "$OUTPUT" | grep -q "google_app_id"; then
  echo "[OK] google_app_id présent dans $APK : configuration Firebase réelle embarquée."
  echo "$OUTPUT" | grep -m1 "google_app_id" || true
  exit 0
fi

echo "[FAIL] google_app_id absent de $APK : l'APK a été construit avec le stub Firebase." >&2
exit 1
