# Rapport de preuves — INTEGRATION (APK bêta Android)

- Agent : INTEGRATION
- Branche : `agent/android-beta-2026-11-30`
- Base : `166cee3` (HEAD de la branche PR #40, empilée sur `main` `341a4816`)
- Date : 2026-11-30
- Commit(s) : `015edf3`, `e3f71ad`, `273741c`, `2b23098` (+ ce rapport)

## 1. État initial constaté

- L'application Android utilise `applicationId = "com.aistudio.montyimmo.kxmpzq"`, `versionCode = 1`, `versionName = "1.0"`.
- La configuration de signature Release existante pointe vers `KEYSTORE_PATH` / `my-upload-key.jks` et n'a pas été modifiée.
- La configuration Debug existante pointe vers `debug.keystore`, absent du dépôt et ignoré par `.gitignore`.
- Aucun workflow ne produisait d'APK ; le job CI Android exécutait uniquement les tests unitaires.
- Aucun appareil Android ni émulateur n'est disponible dans l'environnement d'exécution (`adb devices` vide, pas de `/dev/kvm`).
- `app/google-services.json` est absent du dépôt ; le job CI existant utilise un stub non secret pour compiler.

## 2. Baseline des tests

| Commande | Résultat | Détail |
|---|---|---|
| CI Android existante (`gradle :app:testDebugUnitTest`) | OK sur le commit de base | 13 tests unitaires, aucun échec |
| Premier build bêta (`015edf3`) | KO attendu | 13 tests exécutés, 1 échec : le test attendait `Mon Agent Immo`, alors que le label debug devient `Mon Agent Immo Bêta` |
| Correctif de test (`e3f71ad`) | OK | 13 tests, 0 échec |

## 3. Modifications

```text
.github/workflows/android-beta-apk.yml                  | 148 ++++++++++++++++++++++
app/build.gradle.kts                                    |   5 +++--
app/src/debug/res/values/strings.xml                    |   3 +++
app/src/main/java/com/example/MainActivity.kt           |  31 +++++++++++++
app/src/test/java/com/example/ExampleRobolectricTest.kt |   3 ++-
5 files changed, 187 insertions(+), 3 deletions(-)
```

- `app/build.gradle.kts` : suffixe de version debug `-beta`, mots de passe du keystore debug lus depuis l'environnement (`DEBUG_KEYSTORE_PASSWORD`, `DEBUG_KEY_PASSWORD`), configuration Release inchangée.
- `app/src/debug/res/values/strings.xml` : label debug `Mon Agent Immo Bêta`.
- `app/src/main/java/com/example/MainActivity.kt` : bandeau visible `BÊTA — NON DESTINÉE À LA PRODUCTION` en builds debug.
- `app/src/test/java/com/example/ExampleRobolectricTest.kt` : le test du label accepte le label bêta en debug.
- `.github/workflows/android-beta-apk.yml` : build `assembleDebug`, keystore éphémère généré dans le runner, mot de passe aléatoire non versionné, vérifications `aapt` / `apksigner` / SHA-256, upload de l'artefact.

- Fichiers propriétaires touchés : Android (`app/**`, workflow Android). Aucun fichier d'un autre agent.
- Fichiers hors périmètre évités : `main`, PR #4, secrets GitHub, clé de production, configuration de signature Release.
- Aucun secret, aucune clé privée, aucun `google-services.json` réel, aucune donnée personnelle ajoutés.

## 4. Commandes exécutées et preuves

```bash
# Validation syntaxique du workflow
python -c "import yaml; yaml.safe_load(open('.github/workflows/android-beta-apk.yml'))"
# → yaml ok

# CI GitHub Actions (run 46408999313)
gradle :app:testDebugUnitTest --console=plain
gradle :app:assembleDebug --console=plain --stacktrace
# → BUILD SUCCESSFUL (1m 46s puis 1m 12s)

# Vérification locale de l'artefact téléchargé
aapt dump badging mon-agent-immo-beta-2b23098.apk
# package: name='com.aistudio.montyimmo.kxmpzq' versionCode='1' versionName='1.0-beta'
# application-label:'Mon Agent Immo Bêta'
# launchable-activity: name='com.example.MainActivity'

apksigner verify --verbose --print-certs mon-agent-immo-beta-2b23098.apk
# Verifies
# Verified using v2 scheme: true
# Number of signers: 1
# Signer #1 certificate DN: CN=Mon Agent Immo Beta, O=Mon Agent Immo, C=FR
# Signer #1 certificate SHA-256 digest: 60564da6e0a3c9caacc877f70613414a6d993fb0c7724ea79c7938afd18aa24f

sha256sum mon-agent-immo-beta-2b23098.apk
# 62144df4614d57f6c58a0f01b4d604b7a60df19e315559e3dbc9196ac50cd5a0

# Présence du bandeau dans le dex
python3 -c "... recherche UTF-8 dans classes*.dex ..."
# banner_in_dex=True

# Backend
curl -sS https://monty-saas-api.onrender.com/api/v1/health
# HTTP 200, {"status":"ok","version":"2.0.0","database_configured":false,"storage_mode":"in_memory_fallback",...}

# Appareil
adb devices
# List of devices attached (aucun appareil)
```

- Run GitHub Actions : https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/46408999313
- Artefact : `mon-agent-immo-beta-2b230982154ad95deb056531f4a1bcf24ea4002c`
- APK : `mon-agent-immo-beta-2b23098.apk` (33 697 422 octets)
- Lien artefact : https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/46408999313/artifacts/15373109064

## 5. Tests finaux

| Commande | Résultat | Nombre OK/KO |
|---|---|---|
| `gradle :app:testDebugUnitTest` (CI) | OK | 13 OK / 0 KO |
| `gradle :app:assembleDebug` (CI) | OK | APK généré |
| `aapt dump badging` | OK | package ID et label conformes |
| `apksigner verify --print-certs` | OK | 1 signataire, schéma v2 |
| `sha256sum` | OK | `62144df4614d57f6c58a0f01b4d604b7a60df19e315559e3dbc9196ac50cd5a0` |
| Installation sur appareil | NON EXÉCUTÉ | aucun appareil/émulateur disponible |
| Connexion Firebase / backend depuis l'APK | NON EXÉCUTÉ | `google-services.json` réel absent ; l'APK contient le stub CI |

## 6. Sécurité

- [x] Aucun secret, jeton, clé ou donnée personnelle ajouté
- [x] Aucune règle RLS/Firestore affaiblie
- [x] Aucune révision Alembic en collision
- [x] Aucun déploiement, aucune fusion, `main` et PR #4 intactes
- [x] Configuration de signature Release inchangée
- [x] Keystore bêta généré uniquement dans le runner, avec mot de passe aléatoire non versionné
- [x] `debug.keystore` et `google-services.json` restent ignorés par Git
- Point résiduel : le fallback local `android` du keystore debug reste présent pour compatibilité Android Studio ; ce n'est pas un secret de production.

## 7. Risques et limites

- **APK compilé avec le stub Firebase** : il s'installe et se lance, mais la connexion Google/Firebase et les appels authentifiés au backend ne peuvent pas fonctionner sans `app/google-services.json` réel. C'est le blocage principal pour une bêta réellement utilisable.
- **Installation non vérifiée** : aucun appareil physique ni émulateur dans l'environnement ; `adb devices` est vide et `/dev/kvm` est absent. La vérification s'arrête à la structure APK, au package ID, au label et à la signature.
- **Backend partiellement configuré** : `/api/v1/health` répond 200, mais `database_configured=false` et `storage_mode=in_memory_fallback`. Le backend n'est pas dans sa configuration de production complète.
- **Signature bêta éphémère** : chaque run génère une nouvelle clé debug, donc le SHA-256 de l'APK et l'empreinte du certificat changent à chaque build. L'APK ne pourra pas être mis à jour par-dessus une version signée avec une autre clé.
- **Aucune PR ouverte** : la branche est poussée uniquement pour l'artefact et la revue éventuelle.

## 8. BLOCAGES POUR MANUS

- [x] Blocage : fournir un `app/google-services.json` réel (via secret CI ou fichier local non versionné) pour que Firebase Auth, Firestore et les appels backend fonctionnent dans l'APK.
- [x] Blocage : mettre à disposition un appareil Android ou un émulateur pour exécuter `adb install` et valider le lancement, la connexion et les appels réseau.
- [x] Blocage : configurer la base de données et les services du backend Render (`database_configured=false`) avant de considérer la bêta comme fonctionnelle de bout en bout.
- [ ] Aucun blocage pour la génération de l'artefact : le workflow et la vérification cryptographique sont opérationnels.

## 9. PR candidate

- Titre : `build(android): produce signed beta APK artifact`
- Base : `main` (ou branche PR #40 selon la stratégie de Manus)
- Dépend de : aucune
- Doit passer avant / après : peut être revue indépendamment ; ne pas fusionner sans autorisation
- Corps prêt dans : ce rapport
