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
# 0. Injection depuis le secret (jamais `base64 -d` brut : tolère les espaces,
#    l'alphabet URL-safe et les guillemets, et n'écrit jamais un fichier tronqué)
python3 scripts/inject_google_services.py --output app/google-services.json

# 1. Présence + structure + package + OAuth web + SHA-1
python3 scripts/verify_firebase_config.py \
  --expected-project "$FIREBASE_EXPECTED_PROJECT_ID" \
  --expected-sha1 "$FIREBASE_EXPECTED_SHA1"

# 2. Refus du stub Firebase pour une build Release (sans google-services.json)
bash scripts/check_firebase_stub.sh release

# 3. Après build : preuve que l'APK contient google_app_id (config réelle, pas le stub)
bash scripts/verify_apk_firebase_resources.sh app/build/outputs/apk/release/app-release.apk
```

### Codes de sortie

| Script | Code | Signification |
| --- | --- | --- |
| `inject_google_services.py` | `0` | fichier écrit (mode `0600`) |
| | `10` | secret absent : fichier existant conservé, ce n'est pas une erreur |
| | `3` | base64 invalide ou JSON invalide : **aucun** fichier écrit |
| `verify_firebase_config.py` | `0` | configuration valide |
| | `2` | fichier absent |
| | `3` | JSON ou structure invalide |
| | `4` | incohérence (project_id, package, OAuth web, SHA-1) |

### Règle des deux secrets

`GOOGLE_SERVICES_JSON_BASE64` et `FIREBASE_EXPECTED_PROJECT_ID` doivent décrire **le même
projet Firebase**. En cas de désaccord, la vérification échoue avec une annotation
`::error::` qui nomme le secret à corriger et affiche le `project_id` réellement présent
dans le fichier injecté (information publique). La valeur du secret attendu n'est jamais
affichée. Seule une différence de guillemets, d'espaces ou de casse est tolérée (avec
avertissement), car l'identifiant GCP est en minuscules.

### Tests

```bash
python3 -m unittest discover -s scripts/tests -v
```

Le job CI `Firebase config scripts (unit tests)` exécute cette suite.

### Dépannage — « Process completed with exit code 4 »

Symptôme dans le job `Android Kotlin Unit Tests & Firebase Config Check` :

```text
[FAIL] project_id='gen-lang-client-0330245181' ne correspond pas au secret FIREBASE_EXPECTED_PROJECT_ID
##[error]Process completed with exit code 4.
```

Le code `4` vient de `verify_firebase_config.py` (incohérence), **pas** de `base64 -d`.
Le fichier injecté est authentique : son empreinte SHA-1 correspond au secret
`FIREBASE_EXPECTED_SHA1`. Le seul écart est le `project_id`, ce qui signifie que les deux
secrets désignent deux projets Firebase différents. Correction possible uniquement par un
humain, dans **Settings → Secrets and variables → Actions** : aligner
`FIREBASE_EXPECTED_PROJECT_ID` sur le `project_id` du fichier injecté, ou remplacer
`GOOGLE_SERVICES_JSON_BASE64` par le `google-services.json` du projet attendu.

### Incident B-003 — injections Firebase en échec du 2026-12-01 au 2026-12-15

Chronologie vérifiée par l'API GitHub Actions :

| Moment | Preuve |
| --- | --- |
| Run `22` (2026-12-01T07:29Z) | vert : secrets vides, étape d'injection ignorée par `if: env.GOOGLE_SERVICES_JSON_BASE64 != ''` |
| Run `23` (2026-12-01T11:29Z) | premier échec, dès que le secret est renseigné |
| Runs `105`, `106`, `107`, `112` | échec identique sur `main` : le défaut n'est pas lié à une branche |
| Run `141`, job `152137670001`, étape 9 | commit `cfad5ad` (PR #105) : `[FAIL] project_id='gen-lang-client-0330245181' != attendu '***'.` puis exit 4 |
| Run `883`, job `152137670424`, étape 8 | même commit, même message dans `Android Kotlin Unit Tests & Firebase Config Check` ; les 4 autres jobs du workflow sont verts |
| Run `49426619674`, job `152140535545`, étape 9 | commit `f843f3e` (PR #98, 2026-12-15T00:11Z) : même message, exit 4 ; étape « Build, install, launch and run instrumented tests » sautée ; les 9 autres checks du commit sont verts, dont `Firebase config scripts (unit tests)` |
| Run `854` (2026-12-12T23:55Z), job `150853038247`, `main` `f623fbc4` | échec identique **avant** toute modification de la branche : `[FAIL] project_id='gen-lang-client-0330245181' != attendu '***'.`, exit 4 — l'échec est donc préexistant sur le tip de `main` |

Portée, vérifiée le 2026-12-15 : `main` n'est pas rouge en continu sur toute la période. Les
runs `835` (2026-12-07T22:05Z, `main` `44a1286d`) et `838` (2026-12-12T10:56Z, `main`
`2834c548`) sont **verts** : leur version de `monty-ci.yml` ne comportait pas encore l'étape
d'injection du `google-services.json`. La rougeur continue de `monty-ci` sur `main` commence
au run `839` (2026-12-12T23:25Z, `main` `bff78cc1`, merge de la PR #58), qui introduit cette
étape et les suites qui en dépendent.

Taille du secret attendu : `FIREBASE_EXPECTED_PROJECT_ID` compte **45 caractères** (mesure
affichée par le script, valeur jamais imprimée). Un identifiant de projet GCP en compte
**30 au maximum** : ce n'est donc pas un autre projet Firebase, c'est une valeur invalide.
La seule correction possible est de remplacer le secret ; aligner
`GOOGLE_SERVICES_JSON_BASE64` sur une valeur impossible n'aurait aucun sens. Le script
émet désormais cette conclusion en clair (test
`test_oversized_expected_project_is_flagged_as_impossible`).

Conséquences à connaître :

- les deux checks rouges de la PR #105 viennent de cette seule cause, sans lien avec son
  contenu (une suppression de code mort Python) ;
- l'étape « Build, install, launch and run instrumented tests » est **sautée** : aucune
  couverture instrumentée n'est exécutée depuis le 2026-12-01 sur les branches, et le
  workflow `android-instrumented.yml` n'a sur `main` que des runs en échec depuis sa
  création (run `97`, 2026-12-12T23:25Z) ;
- l'étape `Compile Android & run JVM unit tests` est **sautée** elle aussi, dès que l'étape
  d'injection échoue : sur les branches et les PR, aucune suite `:app:testDebugUnitTest` ne
  s'exécute depuis le run `820` (2026-12-01T20:43Z, `integration/pr54-pr56-2026-12-01`,
  étapes 9 et 10 sautées) ; sur `main`, la cécité ne commence qu'au run `839`
  (2026-12-12T23:25Z), le run `838` étant vert avec
  `gradle :app:testDebugUnitTest` → `BUILD SUCCESSFUL` ;
- la même panne touche les branches de documentation, qui ne modifient aucun code.

Reproduction locale sans secret (fixture synthétique au `project_id` observé, secret
attendu à la longueur mesurée en CI) :

```bash
FIREBASE_EXPECTED_PROJECT_ID="$(printf 'x%.0s' $(seq 1 45))" \
  python3 scripts/verify_firebase_config.py --file /tmp/gs_incident.json
# [FAIL] project_id='gen-lang-client-0330245181' ne correspond pas au secret FIREBASE_EXPECTED_PROJECT_ID (valeur masquée, 45 caractères).
# [HINT] Les deux secrets décrivent des projets Firebase différents : …
# [HINT] La valeur de FIREBASE_EXPECTED_PROJECT_ID ne peut pas être un identifiant de projet GCP : 45 caractères, alors qu'un identifiant de projet GCP en compte 30 au maximum. Le secret est donc erroné, pas seulement différent : …
# exit 4
```

Avec un attendu de forme plausible (`monty-production`), le message reste le générique
« deux projets Firebase différents » ; avec le `project_id` réel
(`gen-lang-client-0330245181`), le script sort en `0`. Ces trois cas sont couverts par la
suite `scripts/tests/`.

Le contrôle est correct : ne pas le supprimer, ne pas retirer `FIREBASE_EXPECTED_PROJECT_ID`
ni le rendre optionnel. Seule la paire de secrets est à corriger, et cette correction exige
un accès administrateur au dépôt.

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

## Ce qui n'est pas automatisable sans secret

Sans `GOOGLE_SERVICES_JSON_BASE64` et sans compte de test, les tests d'authentification réelle
sont **explicitement ignorés** (`Assume`), jamais déclarés réussis. Le job
`android-release-guard` liste alors les secrets absents et n'exécute pas la Release ; un build
Release local sans configuration réelle échoue avant toute signature.
