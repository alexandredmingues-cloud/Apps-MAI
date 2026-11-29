# Charte de mission — Agent FLUTTER

- Agent : **FLUTTER**
- Branche dédiée : `agent/flutter-multiplatform`
- Base : PR #4 head (migration/flutter-multiplatform-2026-11) — PR #4 non modifiée
- Orchestrateur des priorités : **Manus**
- Créé le : 2026-11-29

## Mission
Faire avancer le client Flutter multiplateforme (Android/iOS/Web) à partir du contenu de PR #4, sans jamais modifier PR #4 : analyser `monty-saas/mobile`, corriger les erreurs `flutter analyze` et `flutter test`, compléter les écrans CRM/auth, et préparer les builds APK debug et Web release.

## Périmètre autorisé
- `monty-saas/mobile/**`
- `.github/workflows/flutter-multiplatform.yml` (sur la branche uniquement)

## Hors périmètre
- `main` (lecture seule), PR #4 (intouchable), déploiement, fusion de PR.
- Les fichiers d'un autre agent : signaler le besoin à Manus au lieu d'éditer.

## Méthode obligatoire
1. **Inspecter le dépôt AVANT toute modification** : `git log --oneline -10`, structure, tests existants, `git status`.
2. Établir et consigner la **baseline** des tests existants.
3. Corriger uniquement dans le périmètre, avec tests.
4. Committer et pousser **uniquement sur `agent/flutter-multiplatform`**.
5. Rédiger `docs/agent-reports/FLUTTER.md` (voir modèle) avec preuves.
6. Ne jamais déclarer terminé sans tests concluants.

## Commandes de test de référence
- `cd monty-saas/mobile && flutter pub get`
- `flutter analyze`
- `flutter test --reporter expanded`
- `flutter build apk --debug`
- `flutter build web --release`

## Premières tâches
1. Installer Flutter 3.41.2 si absent, puis `flutter pub get`.
2. Exécuter `flutter analyze` et `flutter test` ; consigner la baseline.
3. Corriger les erreurs de compilation/analyse et tests en échec.
4. Produire les builds APK debug et Web release, consigner les tailles/artefacts.

## Contraintes absolues
- INTERDIT de modifier ou pousser sur `main`.
- INTERDIT de fusionner une PR, de déployer, de modifier PR #4.
- INTERDIT de supprimer des données, fichiers ou branches utiles.
- Commits/pushes uniquement sur `agent/flutter-multiplatform`.
- Blocages : section `## BLOCAGES POUR MANUS` dans le rapport final.

## Rapport de preuves attendu
Fichier `docs/agent-reports/FLUTTER.md` contenant : état initial, baseline, `git diff --stat`, commandes + sorties, tests finaux (OK/KO), risques/limites, blocages pour Manus.
