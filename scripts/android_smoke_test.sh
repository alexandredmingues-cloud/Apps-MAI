#!/usr/bin/env bash
# Install and launch the Monty APK on a connected emulator/device, then capture proof.
# Usage: scripts/android_smoke_test.sh <apk> [applicationId] [activityClass] [outdir]
set -euo pipefail

APK="${1:?usage: android_smoke_test.sh <apk> [applicationId] [activityClass] [outdir]}"
PKG="${2:-com.aistudio.montyimmo.kxmpzq}"
ACTIVITY="${3:-com.example.MainActivity}"
OUT="${4:-artifacts/android-smoke}"

mkdir -p "$OUT"
adb wait-for-device

echo "== Installation de l'APK ==" | tee "$OUT/adb-install.log"
adb install -r -t "$APK" 2>&1 | tee -a "$OUT/adb-install.log"

# Réduit les animations pour des captures stables.
adb shell settings put global window_animation_scale 0 || true
adb shell settings put global transition_animation_scale 0 || true
adb shell settings put global animator_duration_scale 0 || true

adb logcat -c || true
echo "== Lancement de $PKG/$ACTIVITY ==" | tee "$OUT/am-start.log"
adb shell am start -W -n "$PKG/$ACTIVITY" 2>&1 | tee -a "$OUT/am-start.log"

sleep 6
adb shell dumpsys activity activities 2>/dev/null | grep -Ei "mResumedActivity|topResumedActivity" | tee "$OUT/resumed-activity.log" || true

adb shell screencap -p /sdcard/monty-smoke.png || true
adb pull /sdcard/monty-smoke.png "$OUT/screenshot.png" || true
adb shell uiautomator dump /sdcard/monty-ui.xml >/dev/null 2>&1 || true
adb pull /sdcard/monty-ui.xml "$OUT/ui-dump.xml" >/dev/null 2>&1 || true
adb logcat -d > "$OUT/logcat.txt" || true

if grep -q "$PKG" "$OUT/resumed-activity.log"; then
  echo "[OK] $PKG est bien l'activité au premier plan. Artefacts: $OUT"
else
  echo "[FAIL] $PKG n'apparaît pas comme activité au premier plan." >&2
  exit 1
fi
