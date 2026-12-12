# Signature Android — état des lieux et politique

## État vérifié (recherche réelle, voir `scripts/find_signing_key.sh`)

Recherche effectuée le 2026-11-30 :

- fichiers suivis par git : **aucun** `.jks`, `.keystore`, `.apk`, `.aab` ;
- historique git toutes branches : **aucun** de ces fichiers ;
- disque du runner (repo + HOME) : **aucun keystore ni APK/AAB de release** ; seul l'APK debug généré par AGP pour les tests locales existe ;
- releases GitHub : **0 release, 0 tag, aucun APK/AAB publié** ;
- secrets locaux : `KEYSTORE_PATH`, `STORE_PASSWORD`, `KEY_PASSWORD`, `KEY_ALIAS` **absents**.

**Conclusion : la clé de production historique n'est pas disponible dans ce dépôt ni sur ce
runner.** Elle est vraisemblablement détenue par AI Studio / Google Play Console (upload key +
app signing key). Aucune clé n'a été générée ni remplacée.

## Correctif appliqué au service de releases

`MobileReleasesService` ne copie plus automatiquement `app/build/outputs/apk/debug/app-debug.apk`
vers le stockage de production. Auparavant, un simple build debug local pouvait être publié comme
release « vérifiée ». Désormais, seul un APK explicitement copié dans
`storage/apk/monty-immo-v1.0.apk` (artefact release signé) est publié. Le test
`test_service_never_autopublishes_a_debug_apk` verrouille ce comportement.

## Politique (non négociable)

1. **Ne jamais générer** une nouvelle clé de production pour « débloquer » un build.
2. **Ne jamais remplacer** la clé de production sans :
   - preuve documentée de la clé historique (empreinte SHA-1/SHA-256, certificat) ;
   - plan de migration validé (Play App Signing, reset d'upload key, ou nouvelle application) ;
   - décision explicite du propriétaire du compte Play Console.
3. **Séparer strictement** debug / test / release (voir ci-dessous).
4. Les clés et mots de passe vivent **uniquement** dans GitHub Actions Secrets, jamais dans le
   dépôt, jamais dans un log.

## Trois clés distinctes

| Usage | Fichier | Variables d'environnement | Committé ? |
| --- | --- | --- | --- |
| Debug local | `~/.android/debug.keystore` | `DEBUG_KEYSTORE_PATH`, `DEBUG_STORE_PASSWORD`, `DEBUG_KEY_ALIAS`, `DEBUG_KEY_PASSWORD` | Non (hors dépôt, généré par AGP) |
| Test / staging CI | `test-keystore.jks` | `TEST_KEYSTORE_PATH`, `TEST_STORE_PASSWORD`, `TEST_KEY_ALIAS`, `TEST_KEY_PASSWORD` | Non (gitignored) |
| Release production | `my-upload-key.jks` (ou `KEYSTORE_PATH`) | `KEYSTORE_PATH`, `STORE_PASSWORD`, `KEY_ALIAS`, `KEY_PASSWORD` | Non (gitignored) |

Le build type `staging` est signé avec la clé de test ; `release` avec la clé de production.
Aucun repli automatique de `release` vers la clé debug n'est possible.

## Vérifier une empreinte (SHA-1 / SHA-256)

```bash
# Keystore (mot de passe lu via variable d'environnement, jamais affiché)
STORE_PASSWORD=... scripts/verify_signing_cert.sh /chemin/upload.jks upload

# APK / AAB (nécessite apksigner ou keytool)
scripts/verify_signing_cert.sh /chemin/app-release.apk
```

Comparer les empreintes avec :
- **Google Play Console → App integrity → App signing** (SHA-1 et SHA-256 de l'app signing key) ;
- **Play Console → App integrity → Upload key certificate** (SHA-1 et SHA-256 de l'upload key) ;
- **Firebase Console → Project settings → Your apps → Android** (empreintes enregistrées).

## Si la clé d'upload est perdue (cas probable ici)

1. Ne pas créer de nouvelle clé de *signature d'application*.
2. Utiliser la procédure officielle de **réinitialisation de clé d'upload** :
   <https://support.google.com/googleplay/android-developer/answer/9842756#zippy=%2Crequest-an-upload-key-reset>
3. Générer la nouvelle **upload key** hors du dépôt, l'enregistrer comme secret CI, et faire vérifier
   ses empreintes avant tout envoi.

Si l'application n'est **pas** gérée par Play App Signing et que la clé d'app signing est perdue,
il est impossible de mettre à jour l'application existante : seul un nouveau package (nouvelle
application) est possible. Cette décision relève du propriétaire, pas de l'agent.

## Secrets CI de signature

`RELEASE_KEYSTORE_BASE64`, `RELEASE_STORE_PASSWORD`, `RELEASE_KEY_ALIAS`, `RELEASE_KEY_PASSWORD`,
`TEST_KEYSTORE_BASE64`, `TEST_STORE_PASSWORD`, `TEST_KEY_ALIAS`, `TEST_KEY_PASSWORD`.

Le job `android-release-guard` ne construit **jamais** de release avec une clé inventée :

- si un secret release manque, il publie un avertissement listant les secrets absents et
  n'exécute pas `assembleRelease`/`bundleRelease` ;
- si un `google-services.json` de stub est présent, `scripts/check_firebase_stub.sh release` et
  la garde Gradle échouent ;
- un build Release local sans keystore échoue explicitement (vérifié : message
  « keystore de production introuvable »).
