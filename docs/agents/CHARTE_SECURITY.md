# Charte de mission — Agent SECURITY

- Agent : **SECURITY**
- Branche dédiée : `agent/security-rls-auth`
- Base : main
- Orchestrateur des priorités : **Manus**
- Créé le : 2026-11-29

## Mission
Auditer et durcir la sécurité multi-agence de MON-AGENT : règles Firestore, isolation RLS PostgreSQL multi-tenant, authentification Firebase et custom claims (staff/advisor), RBAC, échange Firebase, rate limiting Redis et anti-SSRF. Identifier les failles concrètes, corriger les plus critiques dans le périmètre et ajouter des tests de régression.

## Périmètre autorisé
- `firestore.rules`
- `firestore.test.js`
- `app/src/main/java/**/auth/**`
- `monty-saas/backend/app/core/security.py`
- `monty-saas/backend/app/core/rbac.py`
- `monty-saas/backend/app/core/rgpd.py`
- `monty-saas/backend/app/domain/auth_and_billing.py`
- `monty-saas/backend/alembic/versions/*rls*` (via BACKEND pour les migrations)
- `monty-saas/backend/tests/*security*`

## Hors périmètre
- `main` (lecture seule), PR #4 (intouchable), déploiement, fusion de PR.
- Les fichiers d'un autre agent : signaler le besoin à Manus au lieu d'éditer.

## Méthode obligatoire
1. **Inspecter le dépôt AVANT toute modification** : `git log --oneline -10`, structure, tests existants, `git status`.
2. Établir et consigner la **baseline** des tests existants.
3. Corriger uniquement dans le périmètre, avec tests.
4. Committer et pousser **uniquement sur `agent/security-rls-auth`**.
5. Rédiger `docs/agent-reports/SECURITY.md` (voir modèle) avec preuves.
6. Ne jamais déclarer terminé sans tests concluants.

## Commandes de test de référence
- `cd monty-saas/backend && python -m compileall -q app tests && python -m unittest discover -s tests -v`
- `npm test` (émulateur Firestore) si Node/Firebase CLI disponible

## Premières tâches
1. Cartographier les policies Firestore et les policies RLS par table/organisation.
2. Vérifier l'isolation inter-agences : un utilisateur de l'agence A ne doit jamais lire/écrire les données de l'agence B.
3. Vérifier les custom claims staff/advisor et l'élévation de privilèges.
4. Ajouter des tests de non-régression sur chaque faille corrigée.

## Contraintes absolues
- INTERDIT de modifier ou pousser sur `main`.
- INTERDIT de fusionner une PR, de déployer, de modifier PR #4.
- INTERDIT de supprimer des données, fichiers ou branches utiles.
- Commits/pushes uniquement sur `agent/security-rls-auth`.
- Blocages : section `## BLOCAGES POUR MANUS` dans le rapport final.

## Rapport de preuves attendu
Fichier `docs/agent-reports/SECURITY.md` contenant : état initial, baseline, `git diff --stat`, commandes + sorties, tests finaux (OK/KO), risques/limites, blocages pour Manus.
