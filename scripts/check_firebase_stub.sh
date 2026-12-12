#!/usr/bin/env bash
# Fail when a committed google-services.json is the CI stub or otherwise not a real Firebase config.
# A missing file is not a stub: app/build.gradle.kts already refuses Release builds in that case.
# Usage: scripts/check_firebase_stub.sh [release|debug]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODE="${1:-release}"
GS_FILE="$ROOT/app/google-services.json"
PROPS="$ROOT/gradle.properties"

if [[ "$MODE" != "release" ]]; then
  echo "[OK] mode '$MODE' : le repli Firebase sans google-services.json est toléré hors release."
  exit 0
fi

if [[ ! -f "$GS_FILE" ]]; then
  echo "[INFO] app/google-services.json absent : aucun stub n'est versionné."
  echo "[INFO] Une build Release sera refusée par app/build.gradle.kts tant que le fichier réel n'est pas injecté."
  exit 0
fi

status=0
if grep -Eq '"project_id"[[:space:]]*:[[:space:]]*"monty-ci-stub"|AIzaSyCI-STUB-NOT-A-REAL-KEY|1:000000000000:android:' "$GS_FILE"; then
  echo "[FAIL] app/google-services.json contient le stub CI : une build Release ne doit jamais l'utiliser."
  status=1
fi

if ! grep -Eq '"client_type"[[:space:]]*:[[:space:]]*3' "$GS_FILE"; then
  echo "[FAIL] app/google-services.json ne contient pas de client OAuth web (client_type 3)."
  status=1
fi

if grep -Eq '^[[:space:]]*googleServices\.missing\.passthrough[[:space:]]*=[[:space:]]*true' "$PROPS" 2>/dev/null; then
  echo "[WARN] googleServices.missing.passthrough=true présent (toléré seulement avec un google-services.json réel)."
fi

if [[ $status -eq 0 ]]; then
  echo "[OK] Release : google-services.json réel présent, stub absent."
fi
exit $status
