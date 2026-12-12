#!/usr/bin/env bash
# Single entrypoint for reactivecircus/android-emulator-runner.
# The runner executes each YAML line in a separate `sh -c`, so shell variables
# must stay inside one script or test failures are silently lost.
set -uo pipefail

APK="app/build/outputs/apk/debug/app-debug.apk"
PACKAGE="com.aistudio.montyimmo.kxmpzq"
ACTIVITY="com.example.MainActivity"
ARTIFACTS="artifacts/android-smoke"
BACKEND_BASE_URL="${BACKEND_BASE_URL:-http://10.0.2.2:8000}"

./gradlew :app:assembleDebug
BUILD_EXIT=$?
if [[ $BUILD_EXIT -eq 0 ]]; then
  ./gradlew :app:connectedDebugAndroidTest \
    -Pandroid.testInstrumentationRunnerArguments.backendBaseUrl="$BACKEND_BASE_URL" \
    -Pandroid.testInstrumentationRunnerArguments.firebaseTestEmail="${FIREBASE_TEST_EMAIL:-}" \
    -Pandroid.testInstrumentationRunnerArguments.firebaseTestPassword="${FIREBASE_TEST_PASSWORD:-}"
  TEST_EXIT=$?
else
  TEST_EXIT=$BUILD_EXIT
fi

bash scripts/android_smoke_test.sh "$APK" "$PACKAGE" "$ACTIVITY" "$ARTIFACTS"
SMOKE_EXIT=$?

echo "build_exit=$BUILD_EXIT instrumented_exit=$TEST_EXIT smoke_exit=$SMOKE_EXIT"
if [[ $BUILD_EXIT -ne 0 || $TEST_EXIT -ne 0 || $SMOKE_EXIT -ne 0 ]]; then
  exit 1
fi
