# Charte de mission — Agent QA-PERFORMANCE

- Agent : **QA-PERFORMANCE**
- Branche dédiée : `agent/qa-performance`
- Base : main
- Orchestrateur des priorités : **Manus**
- Créé le : 2026-11-29

## Mission
Établir la baseline de tests de MON-AGENT (backend unittest, règles Firestore, typecheck/build Next.js, tests unitaires Android), détecter les régressions et tests fragiles, ajouter les tests manquants et mesurer les performances des requêtes critiques. Corriger les tests fragiles sur la branche.

## Périmètre autorisé
- `monty-saas/backend/tests/**`
- `firestore.test.js`
- `.github/workflows/monty-ci.yml`
- `monty-saas/frontend` (tests/typecheck)
- `app/src/test/**`

## Hors périmètre
- `main` (lecture seule), PR #4 (intouchable), déploiement, fusion de PR.
- Les fichiers d'un autre agent : signaler le besoin à Manus au lieu d'éditer.

## Méthode obligatoire
1. **Inspecter le dépôt AVANT toute modification** : `git log --oneline -10`, structure, tests existants, `git status`.
2. Établir et consigner la **baseline** des tests existants.
3. Corriger uniquement dans le périmètre, avec tests.
4. Committer et pousser **uniquement sur `agent/qa-performance`**.
5. Rédiger `docs/agent-reports/QA-PERFORMANCE.md` (voir modèle) avec preuves.
6. Ne jamais déclarer terminé sans tests concluants.

## Commandes de test de référence
- `cd monty-saas/backend && python -m compileall -q app tests && python -m unittest discover -s tests -v`
- `npm test` (règles Firestore)
- `cd monty-saas/frontend && npm ci && npm run typecheck && npm run build`
- `gradle :app:testDebugUnitTest`

## Premières tâches
1. Exécuter chaque suite et consigner la baseline (OK/KO, durée).
2. Identifier les tests fragiles ou dépendants de l'environnement.
3. Ajouter des tests manquants sur les zones critiques.
4. Mesurer des scénarios de performance simples (requêtes, migrations) et documenter.

## Contraintes absolues
- INTERDIT de modifier ou pousser sur `main`.
- INTERDIT de fusionner une PR, de déployer, de modifier PR #4.
- INTERDIT de supprimer des données, fichiers ou branches utiles.
- Commits/pushes uniquement sur `agent/qa-performance`.
- Blocages : section `## BLOCAGES POUR MANUS` dans le rapport final.

## Rapport de preuves attendu
Fichier `docs/agent-reports/QA-PERFORMANCE.md` contenant : état initial, baseline, `git diff --stat`, commandes + sorties, tests finaux (OK/KO), risques/limites, blocages pour Manus.
