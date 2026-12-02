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
- `scripts/android_ci_instrumented.sh` exécute `assembleDebug`, `connectedDebugAndroidTest` et le
  smoke install/lancement dans un seul shell : le runner exécute chaque ligne YAML dans un shell
  séparé, donc un script unique est indispensable pour propager réellement les codes de sortie.
- Publication en artefacts : rapports de tests, résultats instrumentés, APK, logcat, capture,
  dump UI (même en cas d'échec via `if: always()`).

## Résultats réellement observés

- **Local, 2026-11-30** : `./gradlew :app:testDebugUnitTest` → `BUILD SUCCESSFUL`,
  13 tests JVM/Robolectric, 0 échec, 0 ignoré. Rapport :
  `app/build/reports/tests/testDebugUnitTest/index.html`.
- **Local** : `:app:assembleRelease` sans `google-services.json` → échec attendu
  (« Build Release refusée : app/google-services.json est absent »).
- **Local** : `:app:assembleRelease` avec le stub CI → échec attendu
  (« contient le stub CI »).
- **Local** : `scripts/check_firebase_stub.sh release` → exit 0 sur configuration réaliste,
  exit 1 sur stub.
- **CI émulateur (run `46502688316`)** : 5 tests instrumentés, **2 passés, 0 échec, 3 ignorés**
  (`backendHealthEndpointIsReachable`, `useAppContext`), smoke install/lancement **PASS**
  (`topResumedActivity=com.aistudio.montyimmo.kxmpzq/com.example.MainActivity`).
  Artefacts téléchargés et vérifiés : `screenshot.png`, `ui-dump.xml`, `logcat.txt`,
  `adb-install.log`, `am-start.log`, `resumed-activity.log`, `TEST-emulator-5554 - 14-_app-.xml`.
- Le workflow postérieur au correctif de propagation des codes de sortie est relancé sur le head
  final ; ses résultats sont dans l'onglet Actions de la PR #56.

## Limites honnêtes

- La sélection interactive d'un compte Google ne peut pas être automatisée sans humain ; le test
  d'auth réelle utilise donc un compte Email/Password de test.
- Sans `google-services.json` réel et sans compte de test, les tests instrumentés d'auth sont
  ignorés. Ils ne doivent pas être présentés comme exécutés.
- L'environnement **local** de la mission ne dispose pas de `/dev/kvm` : aucun émulateur n'y a
  démarré. Seul le runner GitHub Actions peut exécuter les tests instrumentés.
