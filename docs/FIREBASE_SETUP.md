# Firebase — injection sécurisée et vérifications

Ce document décrit le mécanisme **sans jamais contenir de secret**. Aucune valeur réelle
(`google-services.json`, clé API, mot de passe, empreinte privée) ne doit être commitée.

## Identité Android

| Élément | Valeur |
| --- | --- |
| `applicationId` (package Play/Firebase) | `com.aistudio.montyimmo.kxmpzq` |
| `namespace` Kotlin | `com.example` |
| Activité de lancement | `com.example.MainActivity` |
| Base Firestore | `ai-studio-android-montyimm-cd75241a-b5fc-44ff-a2a6-4ccc33fec8d3` |

Le fichier `app/google-services.json` est **ignoré par git** (`app/google-services.json`,
`**/google-services.json`). Il est injecté à la volée en CI depuis un secret.

## Secrets GitHub Actions requis

Configurer dans **Settings → Secrets and variables → Actions** (valeurs jamais affichées) :

| Secret | Rôle |
| --- | --- |
| `GOOGLE_SERVICES_JSON_BASE64` | Contenu de `app/google-services.json` encodé en base64 (obligatoire release) |
| `FIREBASE_EXPECTED_PROJECT_ID` | `project_id` Firebase attendu |
| `FIREBASE_EXPECTED_PACKAGE` | Optionnel (défaut `com.aistudio.montyimmo.kxmpzq`) |
| `FIREBASE_EXPECTED_SHA1` | SHA-1 du certificat Android enregistré dans Firebase |
| `FIREBASE_EXPECTED_SHA256` | SHA-256 du même certificat (vérifié via keystore/APK) |
| `FIREBASE_TEST_EMAIL` | Compte Firebase Email/Password pour le test d'auth réelle |
| `FIREBASE_TEST_PASSWORD` | Mot de passe de ce compte de test |
| `RELEASE_KEYSTORE_BASE64` | Keystore de **production** (upload key), base64 |
| `RELEASE_STORE_PASSWORD` | Mot de passe du keystore de production |
| `RELEASE_KEY_ALIAS` | Alias de la clé de production |
| `RELEASE_KEY_PASSWORD` | Mot de passe de la clé de production |
| `TEST_KEYSTORE_BASE64` | Keystore de **test/staging** (distinct), base64 |
| `TEST_STORE_PASSWORD` / `TEST_KEY_ALIAS` / `TEST_KEY_PASSWORD` | Identifiants du keystore de test |

Encodage (à faire localement, ne jamais committer le résultat) :

```bash
# Linux
base64 -w0 app/google-services.json > /tmp/gs.b64
# macOS
base64 -i app/google-services.json -o /tmp/gs.b64

gh secret set GOOGLE_SERVICES_JSON_BASE64 --repo <owner>/<repo> < /tmp/gs.b64
rm -f /tmp/gs.b64
```

## Vérifications automatiques

```bash
# 1. Présence + structure + package + OAuth web + SHA-1
python3 scripts/verify_firebase_config.py \
  --expected-project "$FIREBASE_EXPECTED_PROJECT_ID" \
  --expected-sha1 "$FIREBASE_EXPECTED_SHA1"

# 2. Refus du stub Firebase pour une build Release (sans google-services.json)
bash scripts/check_firebase_stub.sh release

# 3. Après build : preuve que l'APK contient google_app_id (config réelle, pas le stub)
bash scripts/verify_apk_firebase_resources.sh app/build/outputs/apk/release/app-release.apk
```

`app/build.gradle.kts` applique aussi le garde Gradle :

- toute tâche contenant `Release` **échoue** si `app/google-services.json` est absent ;
- `missingGoogleServicesStrategy` passe à `ERROR` en Release, `WARN` en debug/staging ;
- le contenu du stub CI (`monty-ci-stub`, `AIzaSyCI-STUB-NOT-A-REAL-KEY`, `1:000000000000:android:`)
  est refusé en Release, même si le fichier existe ;
- un client OAuth Web (`client_type: 3`) est exigé ;
- la tâche `verifyFirebaseProdConfig` permet un contrôle explicite.

## Console Firebase / Google Cloud

1. **Ajouter l'app Android** avec le package `com.aistudio.montyimmo.kxmpzq`.
2. Enregistrer **les deux empreintes** :
   - SHA-1 et SHA-256 de la clé d'**upload** (celle utilisée pour signer l'AAB envoyé) ;
   - SHA-1 et SHA-256 de la clé d'**app signing** Google Play (si Play App Signing activé).
3. Télécharger `google-services.json` (contient le SHA-1 des clients Android et le client OAuth **Web**
   nécessaire à `default_web_client_id` pour Credential Manager).
4. Restreindre la clé API Firebase (`AIza...`) dans Google Cloud Console au package, aux empreintes
   SHA-1 et aux seules API Firebase requises.
5. Pour le test d'authentification réelle automatisé : activer le fournisseur
   **Email/Password** et créer un compte de test dédié.

## Diagnostic — `[FAIL] project_id=... != attendu '***'` (exit 4)

Symptôme observé en CI (`android-instrumented.yml` et `monty-ci.yml`, étape d'injection) :

```
[FAIL] project_id='gen-lang-client-0330245181' != attendu '***'.
##[error]Process completed with exit code 4.
```

Lecture correcte :

- **exit 4** est le code du contrôle de cohérence de `scripts/verify_firebase_config.py`
  (`return 4` en cas de mismatch), pas un échec de `base64 -d` : le décodage a réussi, le
  fichier est un JSON valide et il a été analysé.
- La valeur attendue s'affiche `***` parce que GitHub masque les valeurs de secrets dans les
  logs. Elle n'est pas lisible depuis la CI ni depuis l'API GitHub.
- Cause : le secret `FIREBASE_EXPECTED_PROJECT_ID` ne contient pas le `project_id` du
  `google-services.json` injecté depuis `GOOGLE_SERVICES_JSON_BASE64`.

Preuves (run `49043979693`, 2026-12-13, branche `docs/all-hands-mon-agent-team-2026-12-13`) :

- une seule ligne `[FAIL]` : le package, la clé API, le client OAuth Web et le SHA-1
  correspondent déjà ; seul `project_id` diverge. Le fichier injecté est donc cohérent avec
  l'application, c'est le secret « projet attendu » qui est décalé ;
- même échec sur `main` (runs `112`, `107`, `106`, `105`) : le défaut est préexistant et non
  lié au contenu de la branche ;
- premier échec : run `23` (2026-12-01T11:29Z), première exécution où le secret était
  renseigné. Le run `22` (07:29Z, vert) avait des secrets vides et l'étape avait été ignorée
  par `if: env.GOOGLE_SERVICES_JSON_BASE64 != ''`.

Reproduction locale (aucun secret requis) :

```bash
FIREBASE_EXPECTED_PROJECT_ID="projet-different" \
  python3 scripts/verify_firebase_config.py --file /tmp/google-services.json
# [FAIL] project_id='gen-lang-client-0330245181' != attendu 'projet-different'.  → exit 4
FIREBASE_EXPECTED_PROJECT_ID="gen-lang-client-0330245181" \
  python3 scripts/verify_firebase_config.py --file /tmp/google-services.json
# [OK] google-services.json valide                                               → exit 0
```

Correction (action humaine, secret) :

1. lire le `project_id` réellement contenu dans le `google-services.json` qui alimente
   `GOOGLE_SERVICES_JSON_BASE64` ;
2. aligner `FIREBASE_EXPECTED_PROJECT_ID` sur cette valeur, **ou** fournir le
   `google-services.json` du projet attendu si c'est l'inverse ;
3. relancer le job.

Ne pas supprimer ni affaiblir le contrôle : c'est la seule preuve automatique que la
configuration injectée appartient bien au projet Firebase visé.

## Ce qui n'est pas automatisable sans secret

Sans `GOOGLE_SERVICES_JSON_BASE64` et sans compte de test, les tests d'authentification réelle
sont **explicitement ignorés** (`Assume`), jamais déclarés réussis. Le job
`android-release-guard` liste alors les secrets absents et n'exécute pas la Release ; un build
Release local sans configuration réelle échoue avant toute signature.
