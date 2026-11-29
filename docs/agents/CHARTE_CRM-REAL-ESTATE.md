# Charte de mission — Agent CRM-REAL-ESTATE

- Agent : **CRM-REAL-ESTATE**
- Branche dédiée : `agent/crm-real-estate`
- Base : main
- Orchestrateur des priorités : **Manus**
- Créé le : 2026-11-29

## Mission
Auditer le CRM immobilier : biens, mandats, acquéreurs, vendeurs et logique de matching. Corriger les défauts des services CRM, marketplace, portefeuille et leads, puis ajouter des tests de cas limites sur le matching.

## Périmètre autorisé
- `monty-saas/backend/app/domain/crm_service.py`
- `monty-saas/backend/app/domain/real_estate_engines.py`
- `monty-saas/backend/app/domain/marketplace_service.py`
- `monty-saas/backend/app/domain/portfolio_and_leads_service.py`
- `monty-saas/backend/app/domain/pre_etat_date.py`
- `monty-saas/backend/app/db/postgres_*repository.py`
- `monty-saas/frontend/src/**` (écrans CRM uniquement)
- `monty-saas/backend/tests/test_phase2_crm_marketplace.py` et tests CRM liés

## Hors périmètre
- `main` (lecture seule), PR #4 (intouchable), déploiement, fusion de PR.
- Les fichiers d'un autre agent : signaler le besoin à Manus au lieu d'éditer.

## Méthode obligatoire
1. **Inspecter le dépôt AVANT toute modification** : `git log --oneline -10`, structure, tests existants, `git status`.
2. Établir et consigner la **baseline** des tests existants.
3. Corriger uniquement dans le périmètre, avec tests.
4. Committer et pousser **uniquement sur `agent/crm-real-estate`**.
5. Rédiger `docs/agent-reports/CRM-REAL-ESTATE.md` (voir modèle) avec preuves.
6. Ne jamais déclarer terminé sans tests concluants.

## Commandes de test de référence
- `cd monty-saas/backend && python -m unittest tests.test_phase2_crm_marketplace -v`
- `cd monty-saas/backend && python -m unittest discover -s tests -v`

## Premières tâches
1. Cartographier les entités bien/mandat/acquéreur/vendeur et leurs liens.
2. Auditer l'algorithme de matching (critères, pondérations, cas vides).
3. Corriger les défauts reproductibles avec tests.
4. Ajouter des tests de cas limites (prix, surface, localisation, statut).

## Contraintes absolues
- INTERDIT de modifier ou pousser sur `main`.
- INTERDIT de fusionner une PR, de déployer, de modifier PR #4.
- INTERDIT de supprimer des données, fichiers ou branches utiles.
- Commits/pushes uniquement sur `agent/crm-real-estate`.
- Blocages : section `## BLOCAGES POUR MANUS` dans le rapport final.

## Rapport de preuves attendu
Fichier `docs/agent-reports/CRM-REAL-ESTATE.md` contenant : état initial, baseline, `git diff --stat`, commandes + sorties, tests finaux (OK/KO), risques/limites, blocages pour Manus.
