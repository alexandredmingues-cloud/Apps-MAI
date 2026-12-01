# MON-AGENT — Registre de Pilotage Central

**Date de création :** 2026-12-01  
**Dernière mise à jour :** 2026-12-01 (audit complet initial + inventaire détaillé)  
**Commit de référence (main) :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea` (Merge PR #40: Firebase/RLS convergence hardening)  
**Auditeur :** Agent autonome permanent (Grok / MON-AGENT)  
**Branche de travail :** `docs/master-progress-update-grok-2026-12-01`

## 1. État réel du projet

Plateforme immobilière multi-plateformes **MONTY IMMOBILIER / MON-AGENT** :

- **Android (Kotlin / Jetpack Compose)** : `app/` — CRM, portefeuille, estimation DVF, IA, Room hors-ligne, Firestore, Firebase Auth/App Check, Google Sign-In.
- **Backend SaaS (FastAPI + PostgreSQL 16 + RLS)** : `monty-saas/backend/` — multi-tenant, migrations Alembic (0001 à ~0029+), Stripe, AI Core multi-fournisseurs, RNIC, notaires, price index, stockage objet (S3/R2/Supabase), Redis + ARQ.
- **Frontend Web (Next.js 15 / React 19)** : `monty-saas/frontend/` — espace pro SaaS + portail public + i18n (fr-FR, pt-PT, en-GB).
- **Flutter** : migration progressive en cours. **PR #4 (feat(mobile): préparer la migration Flutter multiplateforme MON-AGENT) doit rester ouverte, en brouillon et non fusionnée.** Kotlin, Firebase, Firestore, Room et fonctionnalités existantes conservés.

**Branche main** : activité récente autour du 30 novembre 2026. Nombreuses branches d’audit/correctifs ouvertes.

**PR ouvertes prioritaires (état au 2026-12-01)** :
- #4 : Flutter multiplateforme (draft, à conserver ouverte).
- #56 : Durcissement P0/P1 PostgreSQL/Supabase fail-fast, garde Firebase et tests Android (draft).
- #54 : Audit web MON-AGENT — isolation tenant PostgreSQL, lint bloquant, suppression des données fictives (draft).
- #50 : fix(backend): débloquer les migrations depuis une base vierge + audit backend (draft).
- #49 : audit(crm): audit factuel CRM-REAL-ESTATE + réparation connecteur DPE ADEME (draft).
- #48 : audit(security): audit défensif 2026-11-30 — RLS, Firebase, tables sans RLS (draft).
- ~25 autres drafts (security, QA, CRM, integration, governance, etc.).

**CI** : Workflow principal `.github/workflows/monty-ci.yml` (Monty CI — Tri-Platform Verification) : 
- Backend FastAPI tests (Postgres service)
- Firestore security rules (emulator)
- Frontend Next.js typecheck + lint + build
- Android Kotlin compile & unit tests (avec stub google-services.json)

Nombreux runs ; échecs observés sur branches de correctifs (voir GitHub Actions). Android instrumented tests parfois réussis.

## 2. Inventaire des fonctionnalités (statut — code existant, runtime non vérifié dans cette session)

| Domaine | Fonctionnalité | Statut | Notes / Preuves |
|---------|----------------|--------|-----------------|
| Auth | Register / Login / Invite / Firebase exchange / Dev session | Partiellement fonctionnelle | Code dans `router.py` + `AuthService` ; tests CI ; isolation multi-tenant à confirmer. |
| CRM | Contacts, acquéreurs, vendeurs, Kanban, relances, historique échanges, visites, offres | Partiellement fonctionnelle | Routers CRM + Firestore + Postgres ; PRs de correction (#49, #54, #25). Données demo supprimées dans certaines branches. |
| Immobilier | Estimation DVF fiable, DPE ADEME, cadastre/urbanisme, mandats, documents, copropriété | Partiellement fonctionnelle | Services Android (`DvfValuationService`, `UrbanismCadastreService`) + backend engines ; connecteurs DPE à valider. |
| Marketplace / Annonces | Publication, matching, portail public | Partiellement fonctionnelle | `marketplace_router` + règles Firestore. |
| Billing / Stripe | Abonnements, Pass RNIC, Pack Vendeur, webhooks | Partiellement fonctionnelle | `billing_router` + Stripe ; règles Firestore bloquent écriture client directe de PAID. Audit webhooks nécessaire. |
| AI | Multi-fournisseurs, chatbot contextuel, mémoire contrôlée, protection données, coûts | Partiellement fonctionnelle | `monty_ai_router` + Android `MontyAiService` ; audit #36 (statut Partiel). |
| Portfolio | Portefeuille, pipeline, visites, transactions | Partiellement fonctionnelle | `portfolio_router` + migration 0008. |
| RNIC / Notaires | Recherche notaires, interconnect, accès différencié | Partiellement fonctionnelle | `notaries_rnic_router` + `interconnect_router`. |
| Price Index | Monty Price Index 6 paliers, DVF géolocalisés | Partiellement fonctionnelle | Migration + router ; commit récent sur geolocated DVF. |
| Mobile releases | Distribution APK, SHA-256 | Partiellement fonctionnelle | `mobile_releases_router` + chaîne APK (PR #20). |
| Multi-agences | Isolation RLS Postgres + Firestore memberUids | En cours de durcissement | Règles Firebase avec `isAgencyMember`, RLS signé (migrations 0020+). Risque superuser. |
| Offline | Room local database | Partiellement fonctionnelle | Entities/DAO pour Acquereur etc. |
| i18n | fr-FR, pt-PT, en-GB | Présent (web) | Next.js. |

**Statuts** : Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

**Aucune fonctionnalité n’est déclarée 100 % opérationnelle sans preuves d’exécution de tests + runtime.**

## 3. API et routes principales (`/api/v1`)

Inclus via `router.py` :
- `/health`
- Auth : register, login, invite, firebase-exchange, dev-session, etc.
- `/crm/*` (crm_router)
- `/marketplace/*`
- `/billing/*` (Stripe)
- `/portfolio/*`
- `/notaries-rnic/*` / interconnect
- `/monty-ai/*`
- `/price-index/*`
- `/mobile-releases/*`
- `/legal-agents/*` (pré-état daté, agents IA)
- `/news/*`

Modèles : Pydantic + SQLAlchemy (Postgres) + documents Firestore (agencies, members, clients, properties, visits, offers, CRM, seller_dossiers, etc.).

## 4. Migrations PostgreSQL / Alembic

Présentes : 0001_initial_multi_tenant_rls → 0002 dual audience news → 0003 multi country → 0004 v2 CRM marketplace → 0005 DVF cache → 0006 authorized feeds → 0007 dedup kill switch → 0008 portfolio pipeline → 0009 notaries RNIC → 0010 monty AI + mobile releases → 0011 price index → 0012 v3 orchestrator seller orders → 0015 harden auth → 0020 RLS service policies → 0021 RLS role hardening → 0022 residual fixes + d’autres (jusqu’à ~0029 selon commits récents).

RLS progressif + signed context.

## 5. Interfaces

- Android Compose : AdvisorWorkspace, BuyerPortal, Auth, Map/Urbanism, Analytics, etc. (nombreux fichiers UI).
- Web Next.js : espace pro + portail public.
- Flutter : squelette uniquement (PR #4).

## 6. Workflows GitHub

- `monty-ci.yml` : principal (backend, Firestore, frontend, Android unit).
- Autres dans branches (instrumented Android, release guards).

## 7. Dépendances

- Backend : FastAPI 0.115.6, SQLAlchemy 2.0.36, Alembic 1.14, Redis, Stripe 11.4, OpenAI, etc. (requirements.txt).
- Frontend : Next.js ^15.5.29, React 19, Tailwind, ESLint.
- Android : Firebase, Room, Compose, etc. (build.gradle.kts).

**Risques** : à auditer pour vulnérabilités (Dependabot / npm audit / pip).

## 8. Tests

- Backend : unittest (nombreux, rapports ~376 dans certaines PRs).
- Firestore rules : npm test + emulator.
- Android : unit JVM + instrumented (en durcissement).
- Frontend : typecheck + lint + build.
- **Manquants / à renforcer** : E2E, charge, restauration sauvegardes, multi-agences exhaustifs, Android Release signing complet avec secrets réels, Flutter, tests de non-régression systématiques.

## 9. Bugs ouverts / priorités P0-P1

1. Isolation multi-agences (Postgres RLS + Firestore) — en cours.
2. CI échecs (ESLint, TypeScript, migrations, tests Android).
3. Migrations PostgreSQL sur base vierge.
4. Firebase config réelle vs stub CI, signing Android Release.
5. Stripe webhooks et persistance CRM.
6. Dépendances vulnérables.
7. Configuration production fail-fast.
8. Données fictives / seeds demo (en cours de suppression).

## 10. Correctifs réalisés (dans branches/PR drafts)

Nombreux hardening RLS (signed context), tenant predicates, fail-fast storage/DB, lint bloquant, suppression seeds, tests instrumented, etc. (voir PRs #50, #54, #56, #48, #23, #11, etc.).

## 11. Résultats CI récents

Mélange success/failed sur branches de fix. Main relativement stable post-merge #40. Vérification continue nécessaire.

## 12. Risques de sécurité

- Isolation tenant (possible bypass si rôle superuser / GUCs forgeables — corrigé en partie par signed context).
- Secrets / google-services.json (gitignored ; stubs CI).
- Stripe webhooks.
- JWT / Firebase claims elevation.
- Stockage local fallback en prod.
- Règles Firebase : default-deny + checks memberUids + status ACTIVE.

## 13. Prochaines priorités (ordre)

1. Préserver l’existant (aucune suppression de fonctionnalité sans preuve).
2. Sécuriser isolation multi-agences.
3. Stabiliser CI (résoudre échecs, ESLint/TS strict, migrations).
4. Finaliser tests Android Release + instrumented (secrets humains requis pour certains).
5. Audit Stripe + webhooks.
6. Maintenir ce registre et comparer aux audits précédents.
7. Améliorations CRM / estimation / IA une fois stabilisé.
8. Recherche open source pertinente (CRM immobilier, carto, signatures, etc.) — uniquement si bénéfice réel et licence compatible.

## 14. Historique des notes

- **2026-12-01 (initial)** : Création du registre sur branche docs/master-progress-init-grok-2026-12-01. Audit basé sur arborescence main, liste branches/PRs, README, router.py, firestore.rules, workflows. Aucune exécution runtime.
- **2026-12-01 (update)** : Enrichissement inventaire API, migrations, dépendances, règles Firebase high-level. Confirmation PR #4 draft. Aucune fusion, aucun déploiement, aucun secret exposé.

**Contraintes respectées** : Pas de fusion, pas de déploiement, pas de suppression de branche/données, PR #4 non modifiée, pas de neutralisation de tests, pas de simulation de réussite.

---
*Document vivant. À mettre à jour après chaque correction significative, avec comparaison à l’audit précédent. Boucle : AUDITER → PRIORISER → PLANIFIER → CORRIGER → TESTER → CONTRÔLER → DOCUMENTER → RECOMMENCER.*
