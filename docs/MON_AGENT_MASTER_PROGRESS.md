# MON-AGENT — Registre de Pilotage Central

**Date de création / dernière mise à jour :** 2026-12-01 (session continue)  
**Commit de référence (main) :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Auditeur :** Agent autonome permanent (Grok / MON-AGENT)

## 1. État réel du projet

Plateforme immobilière multi-plateformes **MONTY IMMOBILIER / MON-AGENT** :
- **Android (Kotlin / Jetpack Compose)** : `app/` — CRM, portefeuille, estimation DVF, IA, Room hors-ligne, Firestore, Firebase Auth/App Check.
- **Backend SaaS (FastAPI + PostgreSQL 16 + RLS)** : `monty-saas/backend/` — multi-tenant, migrations Alembic 0001–0029, Stripe, AI Core, RNIC, notaires, price index, stockage objet.
- **Frontend Web (Next.js 15 / React 19)** : `monty-saas/frontend/` — espace pro + portail public.
- **Flutter** : migration progressive en cours (**PR #4 obligatoirement ouverte, draft, non fusionnée**). Kotlin/Firebase/Room conservés jusqu'à preuve de parité.

**Branche main** : dernière activité autour de fin novembre 2026. Nombreuses branches d’audit et de correctifs ouvertes (dont plusieurs docs/master-progress*).

**PR ouvertes prioritaires (extrait)** :
- #4 : Flutter multiplateforme (draft, à conserver ouverte et non fusionnée).
- #56 : Durcissement P0/P1 PostgreSQL/Supabase/Firebase/Android tests (draft).
- #54 : Audit web isolation tenant + lint + suppression data fictives.
- #58 : Candidat d'intégration #54+#56.
- #50 : Migrations backend débloquées.
- #49 : Audit CRM + DPE ADEME.
- #48 : Audit sécurité RLS/Firebase.
- #60 : Fix Supabase RLS secret provisioning (WIP draft).
- #59 : Migration Firebase vers Supabase (plan draft).
- Et de nombreux autres drafts d’audits.

**CI** : Workflow `Monty CI — Tri-Platform Verification` (backend tests avec Postgres service, Firestore rules, Next.js typecheck/lint/build, Android unit tests). Runs récents mélangés success/failed selon branches. Échecs Android souvent liés à configuration Firebase secrets (project_id mismatch).

## 2. Inventaire des fonctionnalités (statut — non vérifié runtime sans secrets/DB réelle)

| Domaine | Fonctionnalité | Statut | Notes |
|---------|----------------|--------|-------|
| Auth | Register/Login/Invite/Firebase exchange | Partiellement fonctionnelle | Code + tests CI partiels ; isolation à confirmer. |
| CRM | Contacts, acquéreurs, vendeurs, Kanban, relances, historique | Partiellement fonctionnelle | Routers + Firestore + Postgres ; PRs de correction. Données demo supprimées dans #54. |
| Immobilier | Estimation DVF, DPE ADEME, cadastre/urbanisme, mandats, documents | Partiellement fonctionnelle | Services Android + backend engines ; connecteurs à valider. |
| Marketplace / Annonces | Publication, matching, portail | Partiellement fonctionnelle | RLS + rules Firestore. |
| Billing / Stripe | Abonnements, Pass RNIC, Pack Vendeur, webhooks | Partiellement fonctionnelle / à auditer | Code présent ; webhooks et isolation à sécuriser. |
| IA | Monty AI Core multi-moteurs, chatbot, estimation | Partiellement fonctionnelle | Orchestrator documenté ; coûts/protection à renforcer. |
| Multi-agences | RLS PostgreSQL + Firestore rules | Partiellement fonctionnelle | Migrations hardening (0020–0026) ; tests d’isolation dans PRs. Risque superuser/BYPASSRLS identifié et adressé dans drafts. |
| Android | App Compose, Room, offline, tests instrumentés | Partiellement fonctionnelle | CI unit OK ; instrumented en durcissement (#56). Secrets Firebase requis pour full. |
| Flutter | Migration multiplateforme | Absente / en préparation | Squelette + CI dans PR #4 (non fusionnée). |
| Web | Next.js pro + public | Partiellement fonctionnelle | Typecheck/build CI ; lint récemment bloquant. |
| Storage | S3/R2/Supabase + local fallback | Partiellement fonctionnelle | Fail-fast production en cours (#56). |
| RNIC / Notaires | Recherche, accès différencié | Partiellement fonctionnelle | Routers présents. |

**Statuts** : Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

**Note critique** : Aucune fonctionnalité déclarée 100 % opérationnelle sans preuve d’exécution de tests + runtime. L’existence du code ne suffit pas.

## 3. API et routes principales (`/api/v1`)

- `/health`
- `/auth/*` (register, login, firebase-exchange, dev-session)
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

Modèles : Pydantic + SQLAlchemy (Postgres) + Firestore documents.

Migrations Alembic : 0001 à 0029 (RLS progressif, signed context, residual fixes, DVF geospatial, etc.).

## 4. Interfaces

- Android Compose (AdvisorWorkspace, BuyerPortal, Auth, Map, etc.)
- Web Next.js (espace pro SaaS + portail public)
- Flutter (squelette seulement)

## 5. Workflows GitHub

- `monty-ci.yml` : backend tests (Postgres service), Firestore rules, frontend typecheck/lint/build, Android unit tests.
- Autres workflows Android instrumented / release guards (présents dans branches de correctifs).

## 6. Dépendances & sécurité

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI/multi-providers, etc.
- Android : Firebase, Room, Compose, etc.
- Frontend : Next.js 15, React 19.
- **Risques identifiés** (d’après PRs) : isolation multi-tenant (superuser bypass RLS), migrations bloquées sur bases vierges, stub Firebase en Release, fallback stockage silencieux, données demo, ESLint non bloquant (corrigés ou en cours dans drafts).

## 7. Tests

- Backend : unittest (nombreux, ~376-383 reportés dans PRs récentes).
- Firestore rules : npm test + emulator.
- Android : unit JVM + instrumented (en durcissement).
- Frontend : typecheck + lint + build.
- Manquants / à renforcer : E2E, charge, restauration sauvegardes, multi-agences exhaustifs, Android Release signing complet, Flutter.

## 8. Bugs ouverts / priorités P0-P1 (d’après audits récents)

1. Isolation multi-agences (Postgres + Firestore) — en cours de durcissement.
2. CI échecs / ESLint / TypeScript strict.
3. Migrations PostgreSQL sur base vierge.
4. Firebase config réelle vs stub, signing Android Release (secrets requis — intervention humaine).
5. Stripe webhooks et persistance CRM.
6. Dépendances vulnérables (audit à faire).
7. Configuration production fail-fast (en cours #56).

## 9. Correctifs réalisés (dans branches/PR drafts)

- Nombreux hardening RLS, signed context, tenant predicates, fail-fast storage/DB, lint bloquant, suppression seeds demo, tests instrumented shell unique, etc. (voir PRs #50, #54, #56, #48, #23, #58, #60, etc.).

## 10. Résultats CI récents

- Runs sur branches de fix : mélange success/failed (Android instrumented parfois OK, Monty CI parfois failed sur Firebase project_id).
- Main : à vérifier.

## 11. Risques de sécurité

- Isolation tenant (RLS bypass possible si rôle superuser).
- Secrets / google-services.json (gitignored, stubs CI).
- Stripe webhooks non fully audited.
- JWT / Firebase claims elevation.
- Stockage local fallback en prod.

## 12. Prochaines priorités

1. Préserver l’existant (pas de suppression de features).
2. Sécuriser isolation multi-agences (Postgres + Firestore).
3. Stabiliser CI (ESLint, TypeScript, migrations, tests Android).
4. Finaliser tests Android Release + instrumented avec secrets réels (humain requis).
5. Audit Stripe + webhooks.
6. Maintenir ce registre et comparer aux audits précédents.
7. Améliorations CRM / estimation / IA une fois stabilisé.

## 13. Historique des notes

- **2026-12-01** : Création / mise à jour du registre. Audit initial basé sur arborescence main, liste des branches/PRs, README, router.py, workflows. Aucune exécution de tests runtime dans cette session (environnement sandbox sans secrets ni DB réelle). Toutes les fonctionnalités restent « non vérifiées » ou « partiellement fonctionnelles » jusqu’à preuve d’exécution. Comparaison : document similaire existait déjà sur branches docs/master-progress* précédentes ; cette version consolide et actualise avec PR #58/#59/#60.

**Contraintes respectées** : Aucune fusion, aucun déploiement, aucun secret exposé, PR #4 non touchée, pas de modification destructive, pas de simulation de réussite.

---
*Ce document doit être mis à jour après chaque correction significative, avec comparaison à l’audit précédent.*
