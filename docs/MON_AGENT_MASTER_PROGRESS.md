# MON-AGENT MASTER PROGRESS REGISTER

**Date de création :** 2026-11-29
**Commit de base (main) :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd`
**Statut global :** En audit initial — nombreuses PRs ouvertes par agents IA, aucune fusion effectuée.

## 1. État réel du projet (main)

### Architecture actuelle
- **Android Kotlin/Jetpack Compose** (`app/`) : fonctionnel (Room, Firestore, Firebase AI Logic, SaaS client). Tests unitaires présents.
- **Backend FastAPI + PostgreSQL + RLS** (`monty-saas/backend/`) : migrations Alembic 0001–0012 sur main. CI backend présente.
- **Frontend Next.js** (`monty-saas/frontend/`) : typecheck + build en CI.
- **Flutter** : **absent de main**. Client Flutter existe sur branches liées à PR #4 / #27. PR #4 doit rester ouverte, brouillon, non fusionnée.
- **Multi-agences / RLS** : présent en code, durcissements en cours dans PRs (#24, #23, etc.).

### CI Workflow
- `.github/workflows/monty-ci.yml` : backend Python tests, frontend typecheck/build (lint `|| true` — à corriger), Android unit tests.

## 2. Fonctionnalités (statut initial — non vérifié exhaustivement)

| Domaine | Statut | Notes |
|---------|--------|-------|
| CRM (contacts, matching) | Partiel | Améliorations dans PR #25 (tests OK) |
| Kanban / historique | Non vérifié | |
| Estimation / DVF | Partiel | Services Android + backend |
| DPE / diagnostics | Partiel | |
| Cadastre / urbanisme | Partiel | |
| Mandats / espaces vendeur/acquéreur | Partiel | |
| IA / Chatbot (Monty AI Core) | Partiel | Backend + Web Pro OK ; mobile contourne ; Web B2C absent (voir PR #36) |
| Stripe / webhooks | Non vérifié | Mentionné |
| Multi-agences isolation | Partiel → en durcissement | PRs #24/#23 |
| Android Release tests | Non vérifié | google-services.json absent du repo |
| Flutter multiplateforme | Absent de main | PR #4 + #27 |

**Légende :** Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

## 3. Bugs / risques ouverts (prioritaires)

- CI frontend : `npm run lint || true` masque des erreurs (interdit par les règles).
- P1 Firebase exchange : `MontyRole.ADMIN_STAFF` manquant → 500 (corrigé dans PR #24).
- Mobile IA hors gouvernance Monty AI Core.
- `google-services.json` non versionné (correct pour secrets, mais bloque build propre).
- Migrations Alembic non linéarisées complètement sur main (PRs avancent jusqu'à 0024).
- Nombreuses PRs draft ouvertes : risque de conflits.

## 4. Correctifs réalisés (dans PRs, non fusionnés)

- PR #24 : RLS durci, migrations, P1 Firebase — tests 288 OK.
- PR #25 : Matching CRM fiabilisé + isolation multi-agences — tests OK.
- PR #26 : Baseline tests, CI améliorée.
- PR #36 : Audit chatbot.
- Autres PRs d'audit et de docs.

## 5. Tests exécutés (rapportés dans PRs)

- Backend : multiples suites, résultats variables selon branche (main ~100 tests avec quelques KO APK).
- Frontend : typecheck/build OK.
- Android : unit tests OK sur certaines branches.
- Firestore rules : 10/10 dans certaines PRs.
- Flutter : 112 tests OK dans #27.

## 6. PRs et branches principales ouvertes

- #36 (draft) : audit chatbot
- #30 : docs roadmap
- #27 (draft) : Flutter consolidé (empilé sur #4)
- #26 (draft) : QA/perf/CI
- #25 (draft) : CRM
- #24 (draft) : backend/RLS
- #23 : security
- Branches `docs/master-progress-*` multiples.
- **PR #4 Flutter : doit rester ouverte, brouillon, non fusionnée.**

## 7. Risques de sécurité

- Isolation multi-agences en cours de durcissement (FORCE RLS, HMAC context, etc. dans PRs).
- Clés LLM côté serveur uniquement (bon).
- Mobile direct Gemini : hors quotas/RBAC backend.
- Pas de secrets exposés dans le repo (google-services ignoré).

## 8. Prochaines priorités

1. Corriger le `|| true` dans CI frontend (lint).
2. Auditer et documenter exhaustivement les routes API, modèles, workflows.
3. Vérifier statut réel de PR #4.
4. Stabiliser baseline tests sur main.
5. Continuer durcissement sécurité sans fusion.
6. Créer issues pour les tâches P0/P1 issues des audits.

## 9. Historique

- 2026-11-29 : Création du registre initial. Audit de structure, CI, PRs ouvertes, migrations 0001-0012, absence de Flutter sur main.

**Règle :** Ce document est mis à jour à chaque cycle AUDITER → CORRIGER → TESTER. Aucune déclaration de 100 % sans preuves.
