# Tests Android — émulateur, appareil, artefacts

## Ce qui est exécuté

| Niveau | Commande | Où |
| --- | --- | --- |
| Tests JVM (Robolectric/JUnit) | `./gradlew :app:testDebugUnitTest` | CI `monty-ci.yml` / local |
| Tests instrumentés (UI + Firebase + backend) | `./gradlew :app:connectedDebugAndroidTest` | CI `android-instrumented.yml` / appareil |
| Smoke install + lancement + captures | `scripts/android_smoke_test.sh <apk>` | CI / appareil |
| Auth réelle + appel backend authentifié | arguments d'instrumentation (voir plus bas) | CI si secrets présents |

## Prérequis locaux

- JDK 17+, Android SDK (`ANDROID_HOME`), un émulateur ou un appareil `adb devices` non vide.
- Le keystore de debug est créé automatiquement par AGP dans `~/.android/debug.keystore`
  (jamais commité). Pour le forcer :

```bash
mkdir -p ~/.android
keytool -genkeypair -v -keystore ~/.android/debug.keystore -storepass android \
  -alias androiddebugkey -keypass android -keyalg RSA -keysize 2048 -validity 10000 \
  -dname "CN=Android Debug,O=Android,C=US"
```

## Smoke test (installation, lancement, session)

```bash
./gradlew :app:assembleDebug
bash scripts/android_smoke_test.sh \
  app/build/outputs/apk/debug/app-debug.apk \
  com.aistudio.montyimmo.kxmpzq \
  com.example.MainActivity \
  artifacts/android-smoke
```

Produit et publie : `adb-install.log`, `am-start.log`, `resumed-activity.log`,
`screenshot.png`, `ui-dump.xml`, `logcat.txt`.

## Tests instrumentés

- `AuthUiInstrumentedTest` : l'écran de connexion expose le bouton Google
  (`google_sign_in_button`) et la déconnexion vide la session Firebase.
- `FirebaseBackendAuthInstrumentedTest` :
  - `/api/v1/health` joignable et `database_configured` présent ;
  - **auth réelle** Email/Password Firebase → ID token → `POST /api/v1/auth/firebase-exchange`
    → `GET /api/v1/auth/me` avec `Authorization: Bearer` → déconnexion.

Arguments d'instrumentation (absents ⇒ test **ignoré explicitement**, jamais vert par défaut) :

```bash
./gradlew :app:connectedDebugAndroidTest \
  -Pandroid.testInstrumentationRunnerArguments.backendBaseUrl=https://monty-saas-api.onrender.com \
  -Pandroid.testInstrumentationRunnerArguments.firebaseTestEmail="$FIREBASE_TEST_EMAIL" \
  -Pandroid.testInstrumentationRunnerArguments.firebaseTestPassword="$FIREBASE_TEST_PASSWORD"
```

## CI `android-instrumented.yml`

- Runner Ubuntu + KVM + `reactivecircus/android-emulator-runner` (API 34, google_apis, x86_64).
- Injection optionnelle de `google-services.json` depuis `GOOGLE_SERVICES_JSON_BASE64`.
- `debug.keystore` généré automatiquement par AGP dans `~/.android/debug.keystore` (aucun secret).
- `assembleDebug` + `connectedDebugAndroidTest` + smoke install/lancement.
- Publication en artefacts : rapports de tests, résultats instrumentés, APK, logcat, capture,
  dump UI (même en cas d'échec via `if: always()`).

## Limites honnêtes

- La sélection interactive d'un compte Google ne peut pas être automatisée sans humain ; le test
  d'auth réelle utilise donc un compte Email/Password de test.
- Sans `google-services.json` réel et sans compte de test, les tests instrumentés d'auth sont
  ignorés. Ils ne doivent pas être présentés comme exécutés.
- L'environnement **local** de la mission ne dispose pas de `/dev/kvm` : aucun émulateur n'y a
  démarré. En revanche, le workflow `android-instrumented.yml` a réellement exécuté les tests sur
  l'émulateur GitHub Actions (API 34) : 5 tests, 2 passés, 3 ignorés (config Firebase/identifiants
  absents), et le smoke test install/lancement est passé.
