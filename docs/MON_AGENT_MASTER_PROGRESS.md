# MON-AGENT — Registre de Pilotage Central

**Date de création / dernière mise à jour :** 2026-12-03  
**SHA de référence (main) :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Branche de travail :** `docs/master-progress-init-2026-12-03`  
**Agent :** Mission Autonome Permanente (Grok)

> Document vivant. Chaque cycle d'audit doit comparer au précédent et documenter les deltas. Aucune affirmation sans preuve.

## 1. État réel du projet (2026-12-03)

### Architecture
- **Android Kotlin/Compose** (`app/`) : CRM, estimation DVF, cartographie/urbanisme, espaces vendeur/acquéreur, IA, documents, Room + Firestore + App Check + Google Sign-In. **Conservé tant que le remplacement n'est pas démontré.**
- **Backend FastAPI** (`monty-saas/backend/`) : PostgreSQL 16 + RLS, Redis/ARQ, Stripe, IA multi-fournisseurs, migrations Alembic.
- **Frontend Next.js** (`monty-saas/frontend/`) : cockpit pro + portail public.
- **Flutter** : **uniquement hors `main`** (PR #4 draft ouverte + PRs empilées #27/#51). **Doit rester ouverte, brouillon, non fusionnée.**

### Inventaire fonctionnel (statut initial)
| Domaine | Fonctionnalité | Statut | Notes |
|---------|-----------------|--------|-------|
| CRM | Contacts, acquéreurs, vendeurs, critères | Partiellement fonctionnelle | Tests E2E Playwright dans PRs récentes (#64, #73) |
| CRM | Kanban, historique, relances, visites/offres | Partiel / Non vérifié bout-en-bout | Code présent |
| Immobilier | Estimation, DVF, DPE, Cadastre, mandats, documents | Présent (Android + services backend) | Non vérifié E2E complet |
| IA | Multi-fournisseurs, chatbot, coûts | Présent | Protection données à auditer |
| Sécurité | Isolation multi-agences (RLS + filtres) | En cours de durcissement | PRs #63, #64 et autres |
| Paiements | Stripe Checkout + webhooks | Présent | À auditer (idempotence, isolation) |
| Apps | Android Kotlin | Fonctionnel (code + CI unit tests) | Non re-vérifié release |
| Apps | Flutter | Socle uniquement | PR #4 draft |
| Apps | Web Next.js | Partiel | Lint/typecheck dans CI |

**Statuts :** Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

## 2. PRs ouvertes prioritaires (extrait)

- **#4** : Flutter multiplateforme — **DRAFT, OUVERTE, NON FUSIONNÉE** (obligatoire).
- **#27 / #51** : Consolidation et audit Flutter (empilées sur #4).
- **#64** : CRM web + critères + Playwright E2E — draft, CI déclarée verte (423 tests backend).
- **#63** : Isolation tenant interconnexions.
- **#75** : Migration Coolify (infra).
- **#60 / #59** : RLS Supabase et plan migration Firebase→Supabase.

## 3. CI et tests

- Workflow principal `monty-ci.yml` : backend unittest + Postgres, Firestore rules, frontend typecheck/lint/build, Android unit tests.
- Workflows additionnels : Flutter, web-crm-validation, audits, Android instrumented, etc.
- **Observations :** Échecs récents de monty-ci sur certaines branches d'intégration (ex. runs autour du 2026-12-02 sur `integration/pr54-pr56-2026-12-01`).
- Tests backend récents déclarés jusqu'à ~423 OK dans PRs.

## 4. Risques prioritaires

1. Isolation multi-agences encore en cours de durcissement.
2. Échecs CI sur branches d'intégration à investiguer.
3. Convergence Firebase → Supabase planifiée mais non terminée (Android dépend toujours de Firebase).
4. Protection de `main` (issue ouverte).
5. Flutter hors main : parité métier non atteinte.

## 5. Prochaines priorités

1. Préserver l'existant (Kotlin, Firebase, Room, fonctionnalités prouvées).
2. Sécuriser (isolation, règles Firebase, Stripe, multi-agences).
3. Stabiliser CI (corriger échecs, ESLint, migrations, grants).
4. Certifier CRM web (PR #64 et tests).
5. Étendre stratégie de tests (E2E, multi-agences, Android release, backups).
6. Progresser Flutter uniquement sur branches dédiées sans fusionner #4.
7. Mettre à jour ce registre à chaque cycle.

## 6. Historique

| Date | Action | Résultat |
|------|--------|----------|
| 2026-12-03 | Initialisation + raffinement du registre | Document créé/mis à jour sur branche dédiée. Aucune fusion, aucun déploiement, PR #4 intacte. |

---

**Règles absolues respectées :** Aucune fusion, aucun déploiement production, aucune suppression de fonctionnalité, PR #4 reste ouverte/draft/non fusionnée, aucun secret exposé, aucun résultat de test inventé.
