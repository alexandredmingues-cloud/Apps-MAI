# Audit FLUTTER — 30 novembre 2026

- Agent : FLUTTER (session OpenHands indépendante, encadrée par Manus)
- Branche de travail : `agent/flutter-audit-2026-11-30`
- Base de la branche : `agent/flutter-multiplatform` (`070ad2ad56618494a9ed34fc77b1750e9ed3cda3`, head de PR #27)
- Justification de la base : le code Flutter n'existe **que** dans PR #4 (`migration/flutter-multiplatform-2026-11`) et PR #27 (empilée sur #4). `main` (`341a4816`) ne contient aucun fichier Dart. Partir de `main` aurait dupliqué tout l'apport de PR #4/#27. Aucune branche existante n'a été modifiée.
- Périmètre modifié : `monty-saas/mobile/**`, `.github/workflows/flutter-multiplatform.yml`, `docs/agent-reports/**`
- PR #4 : ouverte, brouillon, non fusionnée, non modifiée. Kotlin et ressources existantes intactes.

## 1. État réel constaté (vérifié, pas supposé)

| Élément | Valeur vérifiée | Source |
|---|---|---|
| `main` | `341a4816e8fde1bc9e481758b6adf59f0b288ddd` | `git rev-parse` |
| PR #4 (brouillon) | head `aed6a5501b63ec0b8c42a9331809d22091ec086d`, base `main`, 37 fichiers, +2313/−164 | API GitHub |
| PR #27 (brouillon, empilée sur #4) | head `070ad2ad56618494a9ed34fc77b1750e9ed3cda3`, 122 fichiers, +9963/−493 | API GitHub |
| PR #47 (brouillon, docs) | `21ea61c8e3`, 1 fichier | API GitHub |
| PR #51 (brouillon, cette session) | `agent/flutter-audit-2026-11-30`, base `agent/flutter-multiplatform`, 6 fichiers | API GitHub |
| PR ouvertes | 25 au total, toutes en brouillon sauf #1, #2, #30 | API GitHub |
| Dernier CI Flutter sur `070ad2a` | run `46253927429` : succès (analyze, 112 tests, APK debug, Web release, iOS simulateur) | API GitHub Actions + logs téléchargés |
| Contenu Dart sur `main` | 0 fichier (`find -name "*.dart"`) | arborescence |
| Contenu Kotlin sur `main` | 54 fichiers, 32 094 lignes sous `app/src/main/java` | `wc -l` |

Conclusion factuelle : **le client Flutter n'existe que dans les PR #4 et #27**. `main` reste l'application Kotlin (Compose) + frontend Next.js + backend FastAPI.

## 2. Inventaire Flutter vérifié

| Mesure | Valeur |
|---|---|
| Fichiers Dart `lib/` | 25 fichiers, 4 848 lignes |
| Fichiers Dart `test/` | 16 fichiers, 2 897 lignes |
| Tests | **112 avant audit, 115 après** (+3 tests de non-régression) |
| Dépendances runtime | `http`, `flutter_secure_storage` uniquement |
| Écrans | connexion, inscription (agence/client), accueil, CRM (liste + relances), fiche contact (notes privées, échanges) |
| Routes | `/splash`, `/login`, `/register`, `/home`, `/crm`, `/crm/contact/<id>` |
| Scaffolding | `android/`, `ios/`, `web/` présents |

## 3. Matrice de parité Kotlin / Flutter / Web

Statuts : **FV** = fonctionnelle et vérifiée (test automatisé exécuté) · **PF** = partiellement fonctionnelle · **AB** = absente · **DF** = défectueuse · **NV** = non vérifiée · **SIM** = simulée (API mockée).

| Domaine | Kotlin (source `main`) | Flutter | Web (build Flutter) | Preuve Flutter |
|---|---|---|---|---|
| Connexion e-mail / mot de passe | présent (`AuthScreen.kt`) | **PF** — `POST /auth/login` | PF (même code) | tests `login_screen_test`, `session_repository_test` (API **SIM**) |
| Connexion Google / Firebase | présent (`firebase-exchange` via `MontySaasApiClient`) | **AB** — aucune dépendance Firebase, aucun `google_sign_in` | AB | `grep` sur `lib/` : 0 occurrence |
| Inscription agence / client | présent | **PF** — `/auth/register`, `/auth/register-client` | PF | tests `register_screen_test` (API **SIM**) |
| Restauration de session | Firebase + cache | **PF** — `/auth/me`, profil local, mode hors ligne | PF, mais jeton en `localStorage` (voir R1) | tests `session_repository_test` (API **SIM**) |
| Rafraîchissement de jeton | ré-échange Firebase implicite | **AB** — aucun refresh token, expiration JWT sèche | AB | `grep refresh_token` : 0 |
| Garde de routes / deep links | navigation Compose | **PF** — `/crm/contact/<id>`, rejeu après connexion | PF — dépend d'une réécriture SPA côté hébergeur (R8) | tests `app_routes_test`, `app_router_test`, `app_navigation_test` |
| CRM : liste, recherche, filtres rôle | présent (`CrmContactsAndTasksTab.kt`) | **PF** — `GET /crm/contacts` | PF | tests `crm_screen_test` (API **SIM**) |
| CRM : création contact + consentement | présent | **PF** — `POST /crm/contacts` | PF | test « crée un contact avec le consentement RGPD » |
| Fiche contact | présent (`CrmContactModals.kt`) | **PF** — reconstruction via liste (pas de `GET /contacts/{id}`) | PF | tests `contact_detail_test` (API **SIM**) |
| Notes privées | présent | **PF** — lecture/écriture, 403 géré | PF | tests `contact_detail_test` |
| Échanges | présent | **PF** — `POST /exchanges` | PF | tests `contact_detail_test` |
| Relances automatiques | présent | **PF** — `GET /followups/auto`, `POST /followups/{id}/complete` | PF | tests `crm_screen_test` |
| Import / export CSV | présent (`ExcelCsvCodec.kt`) | **AB** | AB | aucune route Flutter |
| Biens, mandats, visites, offres | présent (`AdvisorPortfolioTabs.kt`, ~1 100 l.) | **AB** (tuile « Bientôt disponible ») | AB | `home_screen.dart:67-73` |
| Acquéreurs / matching | présent (`AcquereursScreen.kt`, 810 l.) | **AB** | AB | idem |
| Portail acheteur / dossier | présent (`BuyerPortalScreen.kt`, 1 793 l.) | **AB** | AB | idem |
| Espace vendeur / ALUR | présent (`SellerWorkspaceScreen.kt`, 1 788 l.) | **AB** | AB | idem |
| Coffre documents | présent (`BuyerDocumentVaultDialogs.kt`) | **AB** | AB | tuile « Bientôt disponible » |
| Estimation DVF / délai de vente | présent (`DvfValuationService.kt`) | **AB** | AB | tuile « Bientôt disponible » |
| Financement HCSF | présent (`HcsfCapacityScreen.kt`, 1 109 l.) | **AB** | AB | aucune route Flutter |
| Carte, PLU, cadastre | présent (`AdvisorMapUrbanismTab.kt`, 1 064 l.) | **AB** | AB | aucune route Flutter |
| Assistant IA (Monty AI Core) | présent (`MontyAiService.kt`) | **AB** | AB | aucune route Flutter |
| Paiement Stripe Pack Vendeur | présent (`MontySaasApiClient`) | **AB** | AB | aucune route Flutter |
| Notifications push | Firebase | **AB** | AB | aucune dépendance |
| Signature release Android | keystore à fournir | **AB** — `release` signé avec la clé debug | s.o. | `android/app/build.gradle.kts` |
| Hébergement Web | s.o. | **AB** — `render.yaml` ne déclare que l'API | AB | `render.yaml` |

Synthèse honnête : le client Flutter couvre **authentification + CRM de base**. Sur les 13 domaines de `FLUTTER_PORTING_INVENTORY.md`, 2 sont partiellement portés (auth, CRM), 11 sont absents. La tuile « Bientôt disponible » de l'accueil est correcte : elle n'annonce pas une fonctionnalité inexistante.

## 4. Défauts constatés et corrigés dans cette session

Trois défauts reproduits par un test rouge **avant** correction, puis verts après.

### D1 — La liste CRM affichait une réponse obsolète
- Avant : `CrmScreen._load` n'avait aucune protection contre les réponses hors séquence. Une recherche lente (« dupont ») suivie d'un changement de filtre rapide faisait réafficher le résultat de la recherche périmée, en écrasant le filtre courant.
- Après : compteur `_loadGeneration` incrémenté à chaque `_load()`; toute réponse dont la génération n'est plus courante est ignorée.
- Test : `test/features/crm/presentation/crm_screen_test.dart` → « une réponse lente n'écrase pas une recherche plus récente ».

### D2 — La fiche contact affichait le contact précédent
- Avant : `_loadContact()` relisait `widget.contactId` avant l'`await`, puis appliquait le résultat sans vérifier que le contact affiché n'avait pas changé. Un basculement A→B rapide (master-detail grand écran, deep link) laissait A remplacer B.
- Après : même garde de génération, propagée à `_loadContact` et `_loadNotes`.
- Test : `contact_detail_test.dart` → « une réponse lente n'écrase pas la fiche suivante ».

### D3 — `setState()` après `dispose()` sur la fiche contact
- Avant : `_load()` enchaînait `await _loadContact(); await _loadNotes();` sans revérifier `mounted`. Si l'écran était fermé pendant le chargement, `_loadNotes` appelait `setState` sur un `State` démonté. Exception réelle capturée : `setState() called after dispose(): _ContactDetailViewState`.
- Après : `_load()` s'arrête si `!mounted`, et `_loadNotes` vérifie `mounted` avant son premier `setState`.
- Test : `contact_detail_test.dart` → « ne met pas à jour un écran déjà fermé pendant le chargement ».

Aucun test n'a été désactivé, aucune règle de lint ni étape CI contournée.

## 5. Risques constatés, non corrigés (décision requise)

| Id | Risque | Gravité | Preuve |
|---|---|---|---|
| R1 | Sur le Web, `flutter_secure_storage_web` 1.2.1 stocke valeur **et** clé WebCrypto dans `window.localStorage`. Le jeton Bearer est donc lisible par tout script de l'origine (XSS) et persiste entre sessions. Le frontend Next.js, lui, utilise `sessionStorage`. | Élevée (Web) | `~/.pub-cache/.../flutter_secure_storage_web-1.2.1/lib/...dart:29,61,116,152` |
| R2 | `ApiClient` n'impose pas HTTPS, alors que `MontySaasApiClient` (Kotlin) refuse toute URL non `https://` (hors `10.0.2.2`/`localhost`). Un build avec `API_BASE_URL=http://…` est accepté côté Flutter. | Moyenne | `api_client.dart` vs `MontySaasApiClient.isSafePublicHttpUrl` |
| R3 | Pour un HTTP 5xx, `_extractDetail` renvoie le `detail` serveur tel quel à l'utilisateur. | Faible | `api_client.dart:_httpError` |
| R4 | Pas de refresh token : à l'expiration JWT, reconnexion obligatoire (le Kotlin ré-échange Firebase). | Moyenne | `grep refresh_token` : 0 |
| R5 | `supportedLocales` déclare `en` alors que toutes les chaînes sont en français. | Faible | `app.dart` |
| R6 | 16 fichiers sur 43 ne sont pas conformes à `dart format`; la CI ne vérifie pas le formatage. Mes 4 fichiers modifiés sont conformes. | Faible | `dart format --set-exit-if-changed` → exit 1 |
| R7 | Aucun `integration_test/`; aucun test ne touche le backend réel. Tous les tests utilisent `MockClient`. | Moyenne | arborescence + `test/support/test_helpers.dart` |
| R8 | Les deep links Web (`/crm/contact/<id>`) exigent une réécriture SPA côté hébergeur; `render.yaml` ne déclare aucun site statique, et `ALLOWED_ORIGINS` ne contient pas d'origine Flutter. | Élevée (Web) | `render.yaml`, `app/main.py` (CORS) |
| R9 | Android : `allowBackup` non désactivé; `release` signé avec la clé debug (déjà documenté dans PR #27). | Moyenne | `AndroidManifest.xml`, `build.gradle.kts` |
| R10 | `contactById` télécharge toute la liste des contacts (pas de `GET /contacts/{id}`). Coût O(n) à chaque ouverture de fiche. | Faible | `crm_repository.dart` |

## 6. Commandes exactes exécutées et résultats

Environnement : Flutter **3.41.2** / Dart **3.11.0** (version épinglée par la CI), téléchargé localement dans `/tmp/sdk/flutter`. Linux, sans JDK, sans Android SDK, sans Xcode.

```
$ git fetch origin --prune
$ git ls-remote --heads origin            # 40+ branches distantes
$ curl api.github.com/.../pulls?state=open # 25 PR ouvertes
$ curl api.github.com/.../commits/070ad2a/check-runs
  → 2/2 success (Flutter analyze/test/Android/Web, iOS)
$ cd monty-saas/mobile && flutter pub get
Got dependencies!
$ flutter analyze
No issues found! (ran in 13.0s)
$ flutter test --reporter compact     # AVANT modification
00:21 +112: All tests passed!
$ flutter test --reporter compact     # APRÈS modification
00:14 +115: All tests passed!
$ flutter build web --release
✓ Built build/web                     # 38.2s
$ dart format --output=none --set-exit-if-changed lib test
exit 1 — 16 fichiers sur 43 non formatés (aucun des 4 fichiers modifiés)
```

Reproduction des défauts (avant correctif, sur les 3 nouveaux tests) :

```
00:11 +16 -3: Some tests failed.
  setState() called after dispose(): _ContactDetailViewState#a7077 (lifecycle state: defunct)
  Found 0 widgets with text "Bruno Petit"
  Found 0 widgets with text "Acheteur Récent"
```

CI sur le commit d'audit `a26c628` (branche poussée, runs `46412348051` et `46412373612`, tous deux **succès**) :

```
Static analysis        → No issues found! (15.6s)
Widget tests           → 00:14 +115: All tests passed!
Build Android APK debug→ ✓ Built build/app/outputs/flutter-apk/app-debug.apk
Build Flutter Web      → ✓ Built build/web
iOS simulateur         → No issues found! / 00:29 +115: All tests passed!
                         ✓ Built build/ios/iphonesimulator/Runner.app
```

## 7. Tests non exécutés et raisons

| Test exigé | Statut | Raison |
|---|---|---|
| Build APK debug local | **non exécuté localement** | Ni JDK ni Android SDK dans cet environnement. **Vérifié en CI sur le commit d'audit** (`a26c628`, run `46412348051`). |
| Build APK/AAB **release signé** | **non exécuté** | Aucun keystore de production fourni; interdit d'utiliser une clé réelle. |
| Build iOS local | **non exécuté localement** | Pas de macOS/Xcode. **Vérifié en CI sur le commit d'audit** : `✓ Built build/ios/iphonesimulator/Runner.app`, sans signature. |
| Installation émulateur/appareil | **non exécuté** | Aucun émulateur ni appareil disponible. |
| Tests d'intégration bout-en-bout avec backend réel | **non exécuté** | Aucun backend démarré, aucune base PostgreSQL; les tests existants simulent l'API. |
| Comparaison fonctionnelle Kotlin ↔ Flutter sur appareil | **non exécutée** | Nécessite un build Kotlin instrumenté et un appareil. |

## 8. Comportement avant / après (résumé)

| Écran | Avant | Après |
|---|---|---|
| Liste CRM | Une réponse lente pouvait réafficher un résultat périmé après un changement de filtre | La dernière requête lancée est la seule appliquée |
| Fiche contact | Une fiche précédente pouvait remplacer la fiche courante; crash `setState after dispose` à la fermeture pendant un chargement | Réponses obsolètes ignorées, aucun `setState` après `dispose` |
| Reste de l'application | inchangé | inchangé |

## 9. Risques de régression de ce correctif

- Le compteur de génération est local à chaque `State`; il n'introduit aucun couplage inter-écrans.
- Effet de bord possible : si `_load()` est appelé deux fois, la première réponse est désormais ignorée au lieu d'être affichée brièvement. C'est le comportement attendu (pas de clignotement de données périmées).
- Aucun changement de contrat API, de route, de modèle ni de migration.

## 10. Dépendances et chevauchements avec les autres agents

| Agent / PR | Fichiers partagés | Risque |
|---|---|---|
| PR #27 (`agent/flutter-multiplatform`) | tout `monty-saas/mobile/**` | Ma branche est **empilée** sur son head. Si PR #27 reçoit de nouveaux commits, un rebase doit être demandé à son propriétaire — je ne réécris pas sa branche. |
| PR #4 (`migration/flutter-multiplatform-2026-11`) | `monty-saas/mobile/**`, `router.py` | Non modifiée. PR #4 doit rester brouillon. |
| PR #30 (`docs/chatbot-estimation-roadmap`) | base = branche de PR #4 | Aucun fichier commun avec mon périmètre. |
| Agent backend (#24) | `monty-saas/backend/app/api/v1/router.py`, `crm_router.py` | Toute pagination ou nouveau `GET /contacts/{id}` modifiera le comportement de `contactById`. Aucune modification de ma part. |
| Agent sécurité (#23) | RLS, JWT, permissions | Mes correctifs supposent le contrat `/auth/me` et les codes de permission inchangés. |
| Agent QA (#26) | `Monty CI — Tri-Platform` | Je n'ai pas touché à ce workflow; uniquement `flutter-multiplatform.yml`. |

## 11. Statut par fonctionnalité

| Fonctionnalité | Statut |
|---|---|
| Connexion e-mail / mot de passe | Partiellement fonctionnelle — vérifiée par tests avec API simulée, non vérifiée contre le backend réel |
| Inscription agence / client | Partiellement fonctionnelle — idem |
| Restauration de session / mode hors ligne | Partiellement fonctionnelle — idem |
| Connexion Google / Firebase | Absente |
| CRM liste / recherche / filtres | Partiellement fonctionnelle — idem; défaut de concurrence corrigé et vérifié |
| Fiche contact / notes / échanges / relances | Partiellement fonctionnelle — idem; 2 défauts corrigés et vérifiés |
| Deep links Web | Partiellement fonctionnelle — code vérifié, hébergement et réécriture SPA absents |
| Sécurité du jeton sur Web | Défectueuse au regard du risque XSS (R1) — non corrigée |
| Biens, acquéreurs, vendeur, documents, DVF, HCSF, carte, IA, paiement | Absentes |
| Build Web release | Fonctionnelle et vérifiée (build local + CI sur le commit d'audit) |
| Build Android debug | Fonctionnelle et vérifiée en CI sur le commit d'audit |
| Build Android release signé | Absente (pas de keystore) |
| Build iOS | Fonctionnelle et vérifiée en CI (simulateur, sans signature) sur le commit d'audit |
| Tests unitaires/widget | Fonctionnelle et vérifiée — 115/115 en local et en CI |
| Tests d'intégration réels | Absents |

## 12. Décisions demandées

1. **Manus** : faut-il traiter R1 (jeton Web en `localStorage`) avant toute mise en ligne du Web Flutter, ou le Web reste-t-il hors périmètre de livraison à ce stade ?
2. **Manus** : ordre de portage suivant — biens/mandats, portail acheteur ou espace vendeur ? Le CRM seul ne suffit pas à une parité utilisable.
3. **Auditeur indépendant** : valider la base de branche (`agent/flutter-multiplatform`, head de PR #27) comme point de départ, puisqu'aucun code Flutter n'existe sur `main`.
4. **Manus** : fournir l'URL d'API de recette pour transformer les tests « API simulée » en tests de contrat réels.
5. **Manus** : décider si la CI Flutter doit imposer `dart format` (R6) — cela exige d'abord de formater 16 fichiers existants dans une PR dédiée.
