# Charte de mission — Agent BACKEND

- Agent : **BACKEND**
- Branche dédiée : `agent/backend-api-storage`
- Base : main
- Orchestrateur des priorités : **Manus**
- Créé le : 2026-11-29

## Mission
Auditer et fiabiliser le backend FastAPI / PostgreSQL / Supabase : cohérence des migrations Alembic (SQL vs Python), contrats des endpoints API v1, repositories, stockage objet S3/R2/Supabase et workers Redis/ARQ. Corriger les défauts de cohérence et de contrat, puis ajouter les tests manquants.

## Périmètre autorisé
- `monty-saas/backend/app/api/**`
- `monty-saas/backend/app/domain/**`
- `monty-saas/backend/app/db/**`
- `monty-saas/backend/app/core/storage.py`
- `monty-saas/backend/app/workers/**`
- `monty-saas/backend/alembic/**`
- `monty-saas/backend/tests/**`
- `monty-saas/backend/requirements.txt`

## Hors périmètre
- `main` (lecture seule), PR #4 (intouchable), déploiement, fusion de PR.
- Les fichiers d'un autre agent : signaler le besoin à Manus au lieu d'éditer.

## Méthode obligatoire
1. **Inspecter le dépôt AVANT toute modification** : `git log --oneline -10`, structure, tests existants, `git status`.
2. Établir et consigner la **baseline** des tests existants.
3. Corriger uniquement dans le périmètre, avec tests.
4. Committer et pousser **uniquement sur `agent/backend-api-storage`**.
5. Rédiger `docs/agent-reports/BACKEND.md` (voir modèle) avec preuves.
6. Ne jamais déclarer terminé sans tests concluants.

## Commandes de test de référence
- `cd monty-saas/backend && python -m compileall -q app tests && python -m unittest discover -s tests -v`

## Premières tâches
1. Comparer chaque migration SQL et sa version Python Alembic ; signaler toute divergence.
2. Auditer les endpoints API v1 (validation, codes HTTP, idempotence).
3. Vérifier le stockage objet (chemins, ACL, types MIME) et les workers.
4. Ajouter des tests ciblés sur les défauts corrigés.

## Contraintes absolues
- INTERDIT de modifier ou pousser sur `main`.
- INTERDIT de fusionner une PR, de déployer, de modifier PR #4.
- INTERDIT de supprimer des données, fichiers ou branches utiles.
- Commits/pushes uniquement sur `agent/backend-api-storage`.
- Blocages : section `## BLOCAGES POUR MANUS` dans le rapport final.

## Rapport de preuves attendu
Fichier `docs/agent-reports/BACKEND.md` contenant : état initial, baseline, `git diff --stat`, commandes + sorties, tests finaux (OK/KO), risques/limites, blocages pour Manus.
