# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2027-01-01 09:08 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations nombreuses, tête sur main au-delà de 003x, branches à 004x+) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Conflits potentiels avec main.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933`. CI Monty CI sur main : Backend, Frontend, Firestore, Release guard = success ; Android Kotlin Unit Tests = failure (B-003 connu : mismatch project_id Firebase via secrets GOOGLE_SERVICES_JSON_BASE64 vs FIREBASE_EXPECTED_PROJECT_ID). Android Instrumented récurrentement rouge. Nombreuses PRs draft ouvertes (sécurité RLS A-33/A-35/A-37/A-43/A-44/A-48, CI, docs cycles). Issue #74 (certification) toujours ouverte. PR #4 Flutter intacte. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés non démontrés de manière reproductible sur main. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit (PRs sécurité ouvertes). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés, matching amélioré. Tests sur branches. Relances / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture présente. Garde-fous coûts/mémoire à durcir (PRs A-44). |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Services présents. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS actives (0040+ sur branches). PRs sécurité ouvertes (#128 et suivantes). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests impactés par B-003. Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches et CI backend. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans PRs antérieures. |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`
- `/api/v1/crm/*`
- `/api/v1/billing/*`
- `/api/v1/marketplace/*`
- `/api/v1/portfolio/*`
- `/api/v1/monty-ai/*`
- `/api/v1/notaries-rnic/*`
- `/api/v1/news/*`
- `/api/v1/price-index/*`
- `/api/v1/mobile-releases/*`
- `/api/v1/interconnect/*`
- `/api/v1/legal-agents/*`

Statut : code présent, tests partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : nombreuses migrations SQL (0001–003x+ sur main ; 0040+ sur branches sécurité). RLS multi-tenant, signed context, role hardening, etc.
- Firestore : règles complexes + tests emulator verts en CI.
- Room Android : entities locales.
- Statut : migrations présentes et testées en CI backend. Certification complète (issue #74) en cours.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main (run 49939970671, SHA 03c5933) : Backend success, Frontend success, Firestore success, Release guard success, Android Kotlin failure (B-003 Firebase secrets). Instrumented failure.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- Nombreuses PRs ouvertes, majoritairement draft (sécurité RLS, CI A-48, docs cycles all-hands).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**.
- Branches actives : docs/*, fix/a48-*, fix/a44-*, fix/a43-*, etc.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : tests CI verts (PostgreSQL réel + RLS avec rôle monty_app).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : failure B-003 sur main (secrets). Instrumented à surveiller.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter, non-régression exhaustive, Android release signé, ARQ restart complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement actif (PRs #128+).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase B-003 (project_id mismatch).
4. Échecs CI Android récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts (PRs A-44).
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits potentiels sur PR #4 Flutter.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (résoudre B-003 Firebase secrets, Android instrumented).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2027-01-01 09:08 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. CI main : Backend/Frontend/Firestore/Release guard success ; Android Kotlin failure (B-003). Nombreuses PRs draft sécurité/CI/docs. PR #4 vérifiée intacte. Comparaison à cycle 2026-12-11 : main avancée, CI partiellement rouge (B-003), renforcement RLS actif. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. CI verte à l'époque.
- Cycles antérieurs : progression sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
