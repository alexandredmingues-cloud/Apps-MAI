# MON-AGENT — Registre de Pilotage Central

**Date de création :** 2026-12-01  
**Dernière mise à jour :** 2026-12-01 12:08 UTC (audit continu + intégration #58)  
**Commit de référence (main) :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Auditeur :** Agent autonome permanent (Grok / MON-AGENT)  
**Branche de travail :** `docs/master-progress-update-grok-2026-12-01`

## 1. État réel du projet

Plateforme immobilière multi-plateformes **MONTY IMMOBILIER / MON-AGENT** :

- **Android (Kotlin / Jetpack Compose)** : `app/` — CRM, portefeuille, estimation DVF, IA, Room hors-ligne, Firestore, Firebase Auth/App Check, Google Sign-In.
- **Backend SaaS (FastAPI + PostgreSQL 16 + RLS)** : `monty-saas/backend/` — multi-tenant, migrations Alembic 0001–0029, Stripe, AI Core multi-fournisseurs, RNIC, notaires, price index, stockage objet (S3/R2/Supabase), Redis + ARQ.
- **Frontend Web (Next.js 15 / React 19)** : `monty-saas/frontend/` — espace pro SaaS + portail public + i18n (fr-FR, pt-PT, en-GB).
- **Flutter** : migration progressive en cours. **PR #4 (feat(mobile): préparer la migration Flutter multiplateforme MON-AGENT) doit rester ouverte, en brouillon et non fusionnée.** Kotlin, Firebase, Firestore, Room et fonctionnalités existantes conservés.

**Branche main** : dernière activité autour du 30 novembre 2026. Nombreuses branches d’audit et de correctifs ouvertes.

**PR ouvertes prioritaires (2026-12-01)** :
- #4 : Flutter multiplateforme (draft, à conserver ouverte).
- #58 : Candidat d’intégration #54 + #56 — garde-fous stockage/RLS + corrections tenant/lint (draft, HEAD `1113035`).
- #56 : Durcissement P0/P1 PostgreSQL/Supabase fail-fast, garde Firebase et tests Android (draft).
- #54 : Audit web isolation tenant + lint bloquant + suppression données fictives (draft).
- #50 : Migrations backend débloquées depuis base vierge.
- #49 : Audit CRM + DPE ADEME.
- #48 : Audit sécurité RLS/Firebase.
- ~25 autres drafts.

**CI** : Workflow principal `Monty CI — Tri-Platform Verification` + Android Instrumented. 
Runs récents (ex. run 46638649895 sur #58) : Backend, Frontend, Firestore, Android Release guard → success ; Android unit + Instrumented → failure dû à mismatch Firebase project_id (`gen-lang-client-0330245181` vs secret `FIREBASE_EXPECTED_PROJECT_ID`). Garde-fou volontaire ; correction humaine des secrets requise. Aucune simulation de succès.

## 2. Inventaire des fonctionnalités (statut — code existant, runtime non vérifié dans cette session)

| Domaine | Fonctionnalité | Statut | Notes / Preuves |
|---------|----------------|--------|-----------------|
| Auth | Register / Login / Invite / Firebase exchange / Dev session | Partiellement fonctionnelle | Code + tests CI ; isolation à confirmer. |
| CRM | Contacts, acquéreurs, vendeurs, Kanban, relances, historique, visites, offres | Partiellement fonctionnelle | Routers + Firestore + Postgres ; corrections en #54/#49. Données demo supprimées. |
| Immobilier | Estimation DVF, DPE ADEME, cadastre/urbanisme, mandats, documents | Partiellement fonctionnelle | Services Android + backend ; connecteurs à valider. |
| Marketplace / Annonces | Publication, matching, portail | Partiellement fonctionnelle | RLS + rules. |
| Billing / Stripe | Abonnements, Pass RNIC, Pack Vendeur, webhooks | Partiellement fonctionnelle | Webhooks à auditer ; règles bloquent écriture client PAID. |
| AI | Multi-fournisseurs, chatbot, mémoire, protection, coûts | Partiellement fonctionnelle | Orchestrator ; audit partiel. |
| Portfolio | Portefeuille, pipeline | Partiellement fonctionnelle | Migration 0008. |
| RNIC / Notaires | Recherche, interconnect | Partiellement fonctionnelle | Routers présents. |
| Price Index | 6 paliers + DVF géolocalisés | Partiellement fonctionnelle | Migration 0029. |
| Mobile releases | APK SHA-256 | Partiellement fonctionnelle | Tests réels conservés dans #58. |
| Multi-agences | RLS Postgres + Firestore | En cours de durcissement | Signed context + fail-fast ; tests isolation OK dans #56/#58. |
| Offline | Room | Partiellement fonctionnelle | Entities/DAO. |
| Flutter | Migration multiplateforme | Absente / en préparation | Squelette + CI dans PR #4 (non fusionnée). |
| Web | Next.js pro + public | Partiellement fonctionnelle | Typecheck/build/lint CI OK dans #58. |
| Storage | S3/R2/Supabase + fail-fast | Partiellement fonctionnelle | Fail-fast production en #56/#58 ; pas de fallback silencieux. |

**Aucune fonctionnalité déclarée 100 % opérationnelle sans preuves d’exécution.**

## 3. API et routes principales (`/api/v1`)

- `/health` (expose storage_backend, storage_persistent, rls_enforced)
- Auth : register, login, invite, firebase-exchange, dev-session
- `/crm/*`
- `/marketplace/*`
- `/billing/*` (Stripe)
- `/portfolio/*`
- `/notaries-rnic/*` / interconnect
- `/monty-ai/*`
- `/price-index/*`
- `/mobile-releases/*`
- `/legal-agents/*`
- `/news/*`

Migrations Alembic : 0001 à 0029 (incl. 0029_dvf_geospatial_cache). RLS progressif + signed context.

## 4. Interfaces

- Android Compose (AdvisorWorkspace, BuyerPortal, Auth, Map, etc.)
- Web Next.js (espace pro + portail public)
- Flutter (squelette seulement)

## 5. Workflows GitHub

- `monty-ci.yml` : backend tests, Firestore rules, frontend typecheck/lint/build, Android unit.
- `android-instrumented.yml` : emulator tests.
- Autres : Flutter, Android Beta APK, audits.

## 6. Dépendances & sécurité

Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, multi-AI.  
Android : Firebase, Room, Compose.  
Frontend : Next.js 15, React 19.  
**Risques** : isolation tenant (en durcissement), secrets Firebase (mismatch project_id), Stripe webhooks, storage fallback (corrigé en fail-fast), vulnérabilités à scanner.

## 7. Tests

- Backend : unittest (383 OK sur #58 localement avec Postgres réel).
- Firestore : emulator OK.
- Android : unit + instrumented (en durcissement ; échecs CI secrets).
- Frontend : typecheck + lint + build OK.
- Manquants : E2E, charge, restauration, multi-agences exhaustifs, Release signing complet, Flutter.

## 8. Bugs ouverts / priorités P0-P1

1. Isolation multi-agences (Postgres + Firestore) — en cours (#58).
2. CI échecs Android (mismatch FIREBASE_EXPECTED_PROJECT_ID) — humain requis.
3. Migrations sur base vierge (corrigées en #50/#58).
4. Firebase config réelle vs stub, signing Android Release.
5. Stripe webhooks et persistance CRM.
6. Dépendances vulnérables.
7. Configuration production fail-fast (en place dans #58).

## 9. Correctifs réalisés (dans branches/PR drafts)

- Fail-fast stockage/DB production, isolation tenant, lint bloquant, suppression seeds, tests instrumented shell unique, signed RLS, DVF geospatial, etc. (#50, #54, #56, #58).

## 10. Résultats CI récents

- #58 : Backend/Frontend/Firestore/Release guard success ; Android unit/instrumented failure (project_id mismatch).
- #56 : mélange, instrumented parfois success.

## 11. Risques de sécurité

- Isolation tenant (superuser/BYPASSRLS — mitigé).
- Secrets Firebase (mismatch actuel).
- Stripe webhooks.
- Stockage (fail-fast en place).
- Claims elevation.

## 12. Prochaines priorités

1. Préserver l’existant.
2. Sécuriser isolation multi-agences (continuer hardening).
3. Stabiliser CI (corriger secrets Firebase humainement ; pas de neutralisation).
4. Finaliser tests Android Release + instrumented avec secrets réels.
5. Audit Stripe + webhooks.
6. Maintenir ce registre (comparer aux audits précédents).
7. Améliorations CRM / estimation / IA une fois stabilisé.
8. Recherche open source pertinente (uniquement si bénéfice réel).

## 13. Historique des notes

- **2026-12-01 (initial)** : Création sur docs/master-progress-init-grok-2026-12-01.
- **2026-12-01 (update 1)** : Enrichissement inventaire.
- **2026-12-01 (update 2)** : Intégration PR #58, CI Firebase mismatch, migrations jusqu’à 0029, tests 383 OK. Aucune fusion, aucun déploiement, aucun secret exposé, PR #4 intacte.

**Contraintes respectées** : Pas de fusion, pas de déploiement, pas de suppression destructive, PR #4 non modifiée, pas de simulation de réussite, pas de neutralisation de tests.

---
*Document vivant. Boucle : AUDITER → PRIORISER → PLANIFIER → CORRIGER → TESTER → CONTRÔLER → DOCUMENTER → RECOMMENCER.*
