# Rapport de preuves — FLUTTER

- Agent : FLUTTER (OpenHands, encadré par Manus)
- Branche : `agent/flutter-multiplatform`
- Date : 2026-11-29
- Commit(s) de code : `6ff50f6` (socle), `c5b9c4e` (réseau/accessibilité)
- Rapport : commit suivant
- Base : PR #4 (`migration/flutter-multiplatform-2026-11`, head `b808623`) + charte `ce04563`
- Périmètre modifié : `monty-saas/mobile/**` et `.github/workflows/flutter-multiplatform.yml` uniquement

## 1. État initial constaté

- Branche dédiée `agent/flutter-multiplatform`, arbre propre, HEAD `ce04563`.
- `origin/pr4` = `origin/migration/flutter-multiplatform-2026-11` = `b808623` (non modifiés).
- `origin/main` = `341a481` (lecture seule).
- Le client Flutter existait sous forme de `main.dart` monolithique (AuthGate, LoginScreen, HomeScreen), sans :
  - scaffolding Android/iOS/Web,
  - stockage de session sécurisé,
  - contrôleur de session ni routeur,
  - écran d'inscription agence/client,
  - fiche contact, notes privées, échanges, relances,
  - gestion typée des erreurs réseau.
- Aucun SDK Android n'était configuré au départ ; Flutter 3.41.2 a été installé, puis le SDK Android présent dans `/opt/android-sdk` a été configuré.

## 2. Baseline des tests (AVANT modification)

| Commande | Résultat | Détail |
|---|---|---|
| `flutter pub get` | OK | dépendances `http` et `flutter_secure_storage` résolues |
| `flutter analyze` | OK | `No issues found!` |
| `flutter test` | OK | **12 tests / 12 réussis** (modèles CRM + client API existants) |

## 3. Modifications

`git diff --stat origin/main...HEAD` (inclut l'apport de PR #4 déjà présent sur la branche) :

```
.github/workflows/flutter-multiplatform.yml        |  87 +++
 README.md                                          |   2 +
 .../main/java/com/example/ui/auth/AuthScreen.kt    |  22 +-
 .../java/com/example/ExampleRobolectricTest.kt     |   2 +-
 docs/agent-reports/.gitkeep                        |   0
 docs/agent-reports/FLUTTER.md                      | 285 +++++++++
 docs/agents/CHARTE_FLUTTER.md                      |  49 ++
 docs/agents/COORDINATION.md                        |  41 ++
 docs/agents/RAPPORT_PREUVES_TEMPLATE.md            |  38 ++
 monty-saas/backend/app/api/v1/router.py            | 164 ++++--
 .../backend/app/domain/mobile_releases_service.py  |   9 +-
 monty-saas/backend/requirements.txt                |   1 +
 .../tests/test_firebase_exchange_security.py       | 187 ++++++
 .../backend/tests/test_mobile_releases_and_apk.py  |  38 +-
 .../test_v3_orchestrator_ademe_storage_redis.py    |  61 +-
 monty-saas/docs/ADR_FLUTTER_MULTIPLATFORM.md       | 100 ++++
 monty-saas/docs/ANDROID_SAAS_SYNC_STRATEGY.md      |  97 ++--
 monty-saas/docs/ARCHITECTURE.md                    |  85 ++-
 .../docs/AUTH_PORTING_CONTRACT_2026-11-27.md       |  68 +++
 monty-saas/docs/CI_AUDIT_2026-11-27.md             |  67 +++
 monty-saas/docs/FLUTTER_PORTING_INVENTORY.md       |  96 ++++
 monty-saas/docs/TECHNICAL_AUDIT_2026-11-27.md      |  74 +++
 monty-saas/mobile/.gitignore                       |  45 ++
 monty-saas/mobile/.metadata                        |  36 ++
 monty-saas/mobile/README.md                        | 103 ++++
 monty-saas/mobile/analysis_options.yaml            |   7 +
 monty-saas/mobile/android/.gitignore               |  14 +
 monty-saas/mobile/android/app/build.gradle.kts     |  44 ++
 .../android/app/src/debug/AndroidManifest.xml      |   7 +
 .../android/app/src/main/AndroidManifest.xml       |  46 ++
 .../kotlin/app/monagent/mobile/MainActivity.kt     |   5 +
 .../main/res/drawable-v21/launch_background.xml    |  12 +
 .../src/main/res/drawable/launch_background.xml    |  12 +
 .../app/src/main/res/mipmap-hdpi/ic_launcher.png   | Bin 0 -> 544 bytes
 .../app/src/main/res/mipmap-mdpi/ic_launcher.png   | Bin 0 -> 442 bytes
 .../app/src/main/res/mipmap-xhdpi/ic_launcher.png  | Bin 0 -> 721 bytes
 .../app/src/main/res/mipmap-xxhdpi/ic_launcher.png | Bin 0 -> 1031 bytes
 .../src/main/res/mipmap-xxxhdpi/ic_launcher.png    | Bin 0 -> 1443 bytes
 .../app/src/main/res/values-night/styles.xml       |  18 +
 .../android/app/src/main/res/values/styles.xml     |  18 +
 .../android/app/src/profile/AndroidManifest.xml    |   7 +
 monty-saas/mobile/android/build.gradle.kts         |  24 +
 monty-saas/mobile/android/gradle.properties        |   2 +
 .../android/gradle/wrapper/gradle-wrapper.jar      | Bin 0 -> 53636 bytes
 .../gradle/wrapper/gradle-wrapper.properties       |   5 +
 monty-saas/mobile/android/gradlew                  | 160 ++++++
 monty-saas/mobile/android/gradlew.bat              |  90 +++
 monty-saas/mobile/android/settings.gradle.kts      |  26 +
 monty-saas/mobile/ios/.gitignore                   |  34 ++
 .../mobile/ios/Flutter/AppFrameworkInfo.plist      |  24 +
 monty-saas/mobile/ios/Flutter/Debug.xcconfig       |   1 +
 monty-saas/mobile/ios/Flutter/Release.xcconfig     |   1 +
 .../mobile/ios/Runner.xcodeproj/project.pbxproj    | 620 ++++++++++++++++++++
 .../project.xcworkspace/contents.xcworkspacedata   |   7 +
 .../xcshareddata/IDEWorkspaceChecks.plist          |   8 +
 .../xcshareddata/WorkspaceSettings.xcsettings      |   8 +
 .../xcshareddata/xcschemes/Runner.xcscheme         | 101 ++++
 .../Runner.xcworkspace/contents.xcworkspacedata    |   7 +
 .../xcshareddata/IDEWorkspaceChecks.plist          |   8 +
 .../xcshareddata/WorkspaceSettings.xcsettings      |   8 +
 monty-saas/mobile/ios/Runner/AppDelegate.swift     |  16 +
 .../AppIcon.appiconset/Contents.json               | 122 ++++
 .../AppIcon.appiconset/Icon-App-1024x1024@1x.png   | Bin 0 -> 10932 bytes
 .../AppIcon.appiconset/Icon-App-20x20@1x.png       | Bin 0 -> 295 bytes
 .../AppIcon.appiconset/Icon-App-20x20@2x.png       | Bin 0 -> 406 bytes
 .../AppIcon.appiconset/Icon-App-20x20@3x.png       | Bin 0 -> 450 bytes
 .../AppIcon.appiconset/Icon-App-29x29@1x.png       | Bin 0 -> 282 bytes
 .../AppIcon.appiconset/Icon-App-29x29@2x.png       | Bin 0 -> 462 bytes
 .../AppIcon.appiconset/Icon-App-29x29@3x.png       | Bin 0 -> 704 bytes
 .../AppIcon.appiconset/Icon-App-40x40@1x.png       | Bin 0 -> 406 bytes
 .../AppIcon.appiconset/Icon-App-40x40@2x.png       | Bin 0 -> 586 bytes
 .../AppIcon.appiconset/Icon-App-40x40@3x.png       | Bin 0 -> 862 bytes
 .../AppIcon.appiconset/Icon-App-60x60@2x.png       | Bin 0 -> 862 bytes
 .../AppIcon.appiconset/Icon-App-60x60@3x.png       | Bin 0 -> 1674 bytes
 .../AppIcon.appiconset/Icon-App-76x76@1x.png       | Bin 0 -> 762 bytes
 .../AppIcon.appiconset/Icon-App-76x76@2x.png       | Bin 0 -> 1226 bytes
 .../AppIcon.appiconset/Icon-App-83.5x83.5@2x.png   | Bin 0 -> 1418 bytes
 .../LaunchImage.imageset/Contents.json             |  23 +
 .../LaunchImage.imageset/LaunchImage.png           | Bin 0 -> 68 bytes
 .../LaunchImage.imageset/LaunchImage@2x.png        | Bin 0 -> 68 bytes
 .../LaunchImage.imageset/LaunchImage@3x.png        | Bin 0 -> 68 bytes
 .../Assets.xcassets/LaunchImage.imageset/README.md |   5 +
 .../ios/Runner/Base.lproj/LaunchScreen.storyboard  |  37 ++
 .../mobile/ios/Runner/Base.lproj/Main.storyboard   |  26 +
 monty-saas/mobile/ios/Runner/Info.plist            |  70 +++
 .../mobile/ios/Runner/Runner-Bridging-Header.h     |   1 +
 monty-saas/mobile/ios/Runner/SceneDelegate.swift   |   6 +
 .../mobile/ios/RunnerTests/RunnerTests.swift       |  12 +
 monty-saas/mobile/lib/app/app.dart                 |  82 +++
 monty-saas/mobile/lib/app/app_router.dart          | 278 +++++++++
 monty-saas/mobile/lib/app/app_routes.dart          |  39 ++
 monty-saas/mobile/lib/app/splash_screen.dart       |  34 ++
 monty-saas/mobile/lib/app/theme.dart               |  66 +++
 monty-saas/mobile/lib/app/url_strategy.dart        |   1 +
 monty-saas/mobile/lib/app/url_strategy_io.dart     |   1 +
 monty-saas/mobile/lib/app/url_strategy_web.dart    |   3 +
 monty-saas/mobile/lib/core/config/app_config.dart  |  17 +
 .../mobile/lib/core/formatting/formatters.dart     |  49 ++
 monty-saas/mobile/lib/core/network/api_client.dart | 278 +++++++++
 monty-saas/mobile/lib/core/ui/responsive.dart      |  48 ++
 monty-saas/mobile/lib/core/ui/status_views.dart    | 140 +++++
 .../auth/application/session_controller.dart       | 159 +++++
 .../lib/features/auth/data/session_repository.dart | 147 +++++
 .../lib/features/auth/data/session_store.dart      | 121 ++++
 .../mobile/lib/features/auth/domain/session.dart   | 139 +++++
 .../features/auth/presentation/login_screen.dart   | 241 ++++++++
 .../auth/presentation/register_screen.dart         | 351 +++++++++++
 .../lib/features/crm/data/crm_repository.dart      | 125 ++++
 .../lib/features/crm/domain/crm_api_models.dart    | 199 +++++++
 .../mobile/lib/features/crm/domain/crm_models.dart | 363 ++++++++++++
 .../crm/presentation/contact_detail_screen.dart    | 640 +++++++++++++++++++++
 .../lib/features/crm/presentation/crm_dialogs.dart | 410 +++++++++++++
 .../lib/features/crm/presentation/crm_screen.dart  | 532 +++++++++++++++++
 .../features/home/presentation/home_screen.dart    | 360 ++++++++++++
 monty-saas/mobile/lib/main.dart                    |  25 +
 monty-saas/mobile/pubspec.lock                     | 503 ++++++++++++++++
 monty-saas/mobile/pubspec.yaml                     |  22 +
 monty-saas/mobile/test/api_client_test.dart        | 334 +++++++++++
 .../mobile/test/app/app_navigation_test.dart       | 164 ++++++
 monty-saas/mobile/test/app/app_router_test.dart    |  40 ++
 monty-saas/mobile/test/app/app_routes_test.dart    |  45 ++
 .../test/core/formatting/formatters_test.dart      |  32 ++
 .../mobile/test/core/ui/responsive_test.dart       |  19 +
 .../auth/presentation/login_screen_test.dart       | 208 +++++++
 .../auth/presentation/register_screen_test.dart    | 158 +++++
 .../features/auth/session_repository_test.dart     | 435 ++++++++++++++
 .../features/crm/data/crm_repository_test.dart     | 205 +++++++
 .../features/crm/domain/crm_api_models_test.dart   | 146 +++++
 .../test/features/crm/domain/crm_models_test.dart  |  77 +++
 .../crm/presentation/contact_detail_test.dart      | 291 ++++++++++
 .../features/crm/presentation/crm_screen_test.dart | 359 ++++++++++++
 .../home/presentation/home_screen_test.dart        | 183 ++++++
 monty-saas/mobile/test/support/test_helpers.dart   | 201 +++++++
 monty-saas/mobile/web/favicon.png                  | Bin 0 -> 917 bytes
 monty-saas/mobile/web/icons/Icon-192.png           | Bin 0 -> 5292 bytes
 monty-saas/mobile/web/icons/Icon-512.png           | Bin 0 -> 8252 bytes
 monty-saas/mobile/web/icons/Icon-maskable-192.png  | Bin 0 -> 5594 bytes
 monty-saas/mobile/web/icons/Icon-maskable-512.png  | Bin 0 -> 20998 bytes
 monty-saas/mobile/web/index.html                   |  47 ++
 monty-saas/mobile/web/manifest.json                |  35 ++
 140 files changed, 11587 insertions(+), 164 deletions(-)
```

Synthèse des apports de ce commit :

- **Session/auth** : `Session`, `SessionStore` sécurisé avec repli mémoire, `SessionRepository`, `SessionController` (restauration, refresh silencieux, expiration 401), écrans connexion et inscription agence/client.
- **Réseau** : `ApiClient` typé (`ApiErrorKind`), mapping 401/403/404/422/500, timeouts, retries GET limités, `onUnauthorized`, contrats `/auth/login`, `/auth/register`, `/auth/register-client`, `/auth/me`.
- **CRM** : modèles API, repository tenant-scoped, liste responsive avec recherche temporisée et filtres de rôle, relances automatiques, fiche contact, notes privées, échanges, création avec consentement RGPD.
- **Navigation** : routeur déclaratif `Router`/`RouteInformationParser`/`RouterDelegate`, URLs web `/login`, `/register`, `/home`, `/crm`, `/crm/contact/<id>`, garde d'authentification, rejeu d'un lien profond après connexion, retour système.
- **UI/UX** : accueil responsive (1/2/3 colonnes), bannière hors ligne, états chargement/erreur/vide, libellés français, cibles accessibles, tooltips, `Semantics`, échelle de texte bornée à 2.0.
- **Plateformes** : scaffolding Android/iOS/Web, identité `MON-AGENT`, `app.monagent.mobile`, permission Internet Android, métadonnées web/PWA, stratégie d'URL par chemin sur le Web.
- **CI** : workflow existant conservé, déclenchement ajouté sur `agent/flutter-multiplatform`, étapes `flutter create` retirées (elles auraient réécrit l'identité et le manifeste déjà commités). Wrapper Gradle ajouté explicitement au dépôt pour que la CI puisse builder sans régénération.

## 4. Commandes exécutées et preuves

Environnement :

```
Flutter 3.41.2 (stable) • Dart 3.11.0
Java OpenJDK 21.0.13
Android SDK 36.0.0 (/opt/android-sdk), build-tools 36.0.0
NDK 28.2.13676358, CMake 3.22.1 (installés par Gradle au premier build)
```

Résolution et analyse :

```
$ cd monty-saas/mobile && flutter pub get
Changed 3 dependencies!

$ flutter analyze
Analyzing mobile...
No issues found! (ran in 3.9s)
```

Tests :

```
$ flutter test --reporter expanded
...
00:13 +96: All tests passed!
```

Build Web release :

```
$ flutter build web --release
Compiling lib/main.dart for the Web...                             40.3s
✓ Built build/web
```

Build APK debug :

```
$ flutter build apk --debug
Running Gradle task 'assembleDebug'...                              3.7s
✓ Built build/app/outputs/flutter-apk/app-debug.apk
```

Artefacts vérifiés :

```
build/web/main.dart.js                         3.1 Mo
  sha256 d17ff36e9c411a9ab8120e7bc992645f4436fec5d00a1e0c45b7d4f00d1123f5
build/app/outputs/flutter-apk/app-debug.apk    168 Mo
  sha256 fce9d42d4fa3494a81e82b40a3c3f45a5b6ad0aa262590a9aa2362462a711479
  sha1   006ae6c04d79f1aecd9da64914af2dc80a53f29c36
```

Contrôles d'intégrité :

- APK : archive valide, 154 entrées, contient `AndroidManifest.xml`, `classes.dex`, `lib/arm64-v8a/libflutter.so`.
- Web : `build/web/index.html` contient `<title>MON-AGENT — Espace immobilier</title>` ; `manifest.json` contient `"short_name": "MON-AGENT"`.

## 5. Tests finaux

| Commande | Résultat | Nombre OK/KO |
|---|---|---|
| `flutter analyze` | OK | 0 erreur, 0 warning |
| `flutter test --reporter expanded` | OK | **112 OK / 0 KO** |
| `flutter build web --release` | OK | artefact `build/web` |
| `flutter build apk --debug` | OK | artefact `app-debug.apk` |

Couverture des 112 tests :

- client API : contrats auth, mapping d'erreurs, retries, timeout, encodage des requêtes ;
- session : persistance, restauration `/auth/me`, mode hors ligne, expiration JWT, refresh silencieux, 401 global ;
- CRM : modèles, repository, création, échanges, notes privées, relances ;
- UI : connexion, inscription agence/client, accueil (rôles/permissions), CRM mobile et grand écran, fiche contact, accessibilité de base et responsive ;
- navigation : routes, redirection auth, rejeu de lien profond, retour système, déconnexion, expiration.

## 6. Risques et limites

- **URL API obligatoire** : sans `--dart-define=API_BASE_URL=https://...`, l'écran de connexion bloque volontairement l'authentification et affiche un message explicite. Les artefacts générés ici n'embarquent aucune URL de production.
- **iOS non compilé localement** : l'environnement est Linux sans Xcode. Le code iOS et les identifiants sont fournis, mais la compilation iOS doit être validée par le job macOS de la CI ou par Manus.
- **WebAssembly non supporté** : `flutter_secure_storage_web` utilise `dart:js_util` ; le build Web release JS fonctionne, mais un build WASM échouerait. Avertissement non bloquant.
- **APK release non signé pour la production** : le scaffolding Flutter utilise la clé debug pour `release`. Aucun keystore de production n'est fourni. Le build demandé est `--debug`.
- **Fiche contact** : `contactById` s'appuie sur la liste `GET /api/v1/crm/contacts` car aucun endpoint `GET /contacts/{id}` n'est exposé côté backend. Coût acceptable pour un petit portefeuille, à remplacer si l'API ajoute une route dédiée.
- **Hors ligne** : la session locale et le profil sont lisibles hors ligne, mais les mutations (création, notes, relances) ne sont pas mises en file d'attente.
- **CI** : le workflow s'exécute sur PR et sur les branches `migration/...` et `agent/flutter-multiplatform`. Le wrapper Gradle est volontairement versionné malgré le `.gitignore` Flutter pour garantir un build reproductible sans `flutter create`.
- **PR #4** : non modifiée, non fusionnée, non poussée. Aucune écriture sur `main`, aucun déploiement.


## 7. BLOCAGES POUR MANUS

- [x] Aucun blocage bloquant pour la mission demandée.
- [ ] À décider par Manus :
  - fournir l'URL d'API de production pour produire un build Web/APK réellement connecté ;
  - valider le build iOS sur macOS (Xcode absent ici) ;
  - fournir un keystore et la configuration de signature pour un APK/AAB de release ;
  - confirmer si le fallback mémoire du stockage sécurisé sur origine Web non-HTTPS est acceptable, ou imposer HTTPS uniquement.

## 8. Continuation — réseau/session et accessibilité (commit `c5b9c4e`)

### 8.1 Corrections réseau/session

- `SessionRepository.restore` conserve désormais le profil local en mode hors ligne sur **500/5xx**, **timeout** et erreur transitoire, au lieu de déconnecter l'utilisateur sur une panne backend. Seuls 401/403 invalident explicitement le jeton.
- `SessionController.refresh` revalide `/auth/me` sans repasser par le splash et conserve la session hors ligne si le serveur tombe.
- Les 401 non authentifiés (mauvais identifiants au login) ne déclenchent plus la déconnexion globale.
- Les notes privées 403 affichent un message dédié et un bouton « Réessayer ».

### 8.2 Corrections accessibilité/responsive

- Filtres CRM passés d'une liste horizontale à hauteur fixe (44 px) à un `Wrap` : plus de clipping et cibles tactiles de 48 dp.
- Onglets CRM et sélecteur agence/client rendus défilables horizontalement : plus de débordement à 320 px avec texte x2.
- Champs Pays/Profil empilés sous 420 px et `DropdownButtonFormField` en `isExpanded` : correction d'un débordement RenderFlex de 41 px.
- Bandeau « Hors ligne » déplacé sous l'identité pour rester lisible sur petit écran.
- Titres d'AppBar en `TextOverflow.ellipsis` sous forte mise à l'échelle.
- `SegmentedButton` garanti à 48 dp via le thème ; boutons de chargement login/inscription accompagnés d'un libellé texte (« Connexion en cours… »).
- Cartes modules et contacts : sémantique explicite avec `onTap`, `excludeSemantics`, libellé complet et état sélectionné.

### 8.3 Tests ajoutés (96 → 112)

| Domaine | Nouveaux cas |
|---|---|
| API | 401 non authentifié sans callback global |
| Session | 403 explicite, 500 hors ligne, timeout hors ligne, jeton proche expiration, refresh sur panne serveur |
| CRM | bandeau hors ligne, petit écran 320 px + texte x2, cibles tactiles |
| Contact | 403 notes privées, petit écran 320 px + texte x2 |
| Auth | petit écran 320 px + texte x2, libellés sémantiques, annonce « Connexion en cours… » |
| Accueil | petit écran 320 px + texte x2, sémantique module CRM et action Déconnexion |

### 8.4 Preuves de la continuation

```
$ flutter analyze
Analyzing mobile...
No issues found! (ran in 3.9s)

$ flutter test --reporter expanded
00:17 +112: All tests passed!
```

Aucun rebuild APK/Web n'a été nécessaire : les changements de cette continuation sont uniquement Dart/UI/tests, sans modification native Android/iOS.
