# Coordination des agents MON-AGENT — pilotage Manus

Créé le 2026-11-29. Orchestrateur : **Hands** depuis le protocole §10 (`9628ad8`).
**Manus est en pause** : aucune tâche, revue ou dépendance ne doit lui être attribuée.

> Exception d'intégration : `integration/firebase-rls-2026-11-29` est la branche de
> convergence autorisée par le propriétaire. Les agents n'y poussent que sur ordre de
> Hands, sans merge, sans `main` et sans toucher à PR #4.

## Règle d'or
Chaque agent travaille **uniquement** sur sa branche dédiée. `main` est en lecture seule.
Aucune fusion, aucun déploiement, PR #4 (`migration/flutter-multiplatform-2026-11`) reste en brouillon et n'est pas modifiée.

## Agents

| Agent | Branche | Domaine | Rapport |
|---|---|---|---|
| SECURITY | `agent/security-rls-auth` | Sécurité, RLS, isolation multi-agence, auth | `docs/agent-reports/SECURITY.md` |
| BACKEND | `agent/backend-api-storage` | API, PostgreSQL, migrations, stockage | `docs/agent-reports/BACKEND.md` |
| FLUTTER | `agent/flutter-multiplatform` | Flutter Android/iOS/Web, builds | `docs/agent-reports/FLUTTER.md` |
| CRM-REAL-ESTATE | `agent/crm-real-estate` | CRM, biens, mandats, matching | `docs/agent-reports/CRM-REAL-ESTATE.md` |
| QA-PERFORMANCE | `agent/qa-performance` | Tests, régressions, performances | `docs/agent-reports/QA-PERFORMANCE.md` |
| INTEGRATION | `agent/integration-orchestration` | Coordination, doublons, préparation PR | `docs/agent-reports/INTEGRATION.md` |

## Évitement des conflits
1. Un fichier n'a qu'un propriétaire principal (voir les chartes). En cas de besoin croisé, l'agent signale le besoin dans son rapport au lieu d'éditer hors périmètre.
2. INTEGRATION tient la carte d'ownership et signale les chevauchements (`docs/agents/INTEGRATION_STATUS.md`).
3. Toute modification de migration Alembic est réservée à BACKEND ; SECURITY propose des indexes/RLS via BACKEND.
4. Les règles Firestore et scripts Firestore sont réservés à SECURITY.
5. Les fichiers `monty-saas/mobile/**` sont réservés à FLUTTER.

## Flux de travail
1. Inspecter le dépôt (git log, structure, tests existants) avant toute modification.
2. Exécuter la baseline de tests et l'archiver dans son rapport.
3. Corriger dans le périmètre, avec tests.
4. Committer et pousser **sur sa branche uniquement**.
5. Rédiger `docs/agent-reports/<AGENT>.md` avec preuves (commandes + sorties + diffstat).
6. Remonter les blocages à Hands dans la section `## BLOCAGES POUR HANDS`.

## Contraintes absolues (rappel)
- INTERDIT de modifier ou pousser sur `main`.
- INTERDIT de fusionner une PR.
- INTERDIT de déployer (Render, Firebase, Play Store, S3, etc.).
- INTERDIT de modifier PR #4.
- INTERDIT de supprimer des données, fichiers ou branches utiles.
- Ne jamais déclarer une correction terminée sans tests concluants.
