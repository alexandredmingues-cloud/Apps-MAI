# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-27 22:05 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (2026-12-17T00:17:58Z)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Aucune neutralisation de test.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient. Conservé.
- **Backend SaaS** : FastAPI + PostgreSQL (RLS, migrations jusqu'à 0039 sur main) + Redis + Stripe + Monty AI Core multi-moteurs + DPE/DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Préparation sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : CONFLICTING avec main.

**Évolution depuis audit précédent (2026-12-11) :** Main avancé de `44a1286` à `03c5933` avec correctifs sécurité (Sentry fail-safe B-008, upgrades deps, revalidation session, cap Firebase staff). Migrations main à 0039. CI Monty CI sur dernier push main : Backend success (556+ tests), Frontend success, Firestore rules success, Android Unit failure (injection google-services / B-003), Android Release guard success (skip signed build). Nombreuses PRs draft (~73 open, majoritairement agents docs/all-hands et correctifs RLS/A-43). Issues prioritaires #93, #87, #74 ouvertes. Aucune fusion ni déploiement effectué.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration backups, Android Release signés et parité Flutter non démontrées. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + CI connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests. Isolation renforcée (migrations 0026+, session revalidation). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés (0030+), matching. Tests unitaires/API/Playwright partiels. Relances/Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Routers présents. Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | RLS + feeds. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py. Signature, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Mémoire contrôlée, protection données, coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039 sur main, 0044 sur branches (A-43). PRs sécurité ouvertes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts hors B-003. Instrumented à finaliser. Release signé non prouvé (secrets manquants). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur CI et branches. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (0038/0039). |

## 3. API et routes principales (FastAPI v1)

Routers présents : auth (dans router.py), crm_router, billing_router, marketplace_router, portfolio_router, monty_ai_router, notaries_rnic_router, news_router, price_index_router, mobile_releases_router, interconnect_router, legal_agents_router.

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à 0039_neutral_public_lead_assignment sur main. Sur branches : jusqu'à 0044 (monty_ai_identity_gate, A-43).
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests emulator verts en CI.
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like en continu. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub actifs : monty-ci.yml (backend, frontend, Android unit, Firestore), android-instrumented.yml, flutter-multiplatform.yml, web-crm-validation.yml, etc.
- Statut CI main (run 49939970671, SHA 03c5933) : Backend success, Frontend success, Firestore success, Android Unit failure (B-003 google-services inject), Android Release guard success (skips).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI/Sentry, etc. (requirements.txt). Upgrades récents (security).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer régulièrement : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée ici.

## 7. Branches et PRs

- ~73 PRs ouvertes, majoritairement draft (agents OpenHands/Grok docs cycles, correctifs RLS).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés. Branch: migration/flutter-multiplatform-2026-11.
- Actives notables : #133 (A-43 RLS identity gate 0044, draft), #132 et empilements, docs cycles 00-xxx.
- Branches docs/master-progress-* et agent/* multiples.
- Main non protégée (B-002), rulesets vides. Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main dernier, 556+ tests, RLS avec monty_app).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : failure B-003 sur inject google-services (project_id mismatch connu). Instrumented : récurrents rouges.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter parité, non-régression exhaustive, Android release signé, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (A-43, etc.).
2. Stripe webhooks (signature, idempotence, isolation) — à auditer avec tests.
3. Secrets / configuration production / Firebase google-services en CI (B-003).
4. Échecs CI Android unit/instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Main non protégée (B-002).
9. Conflits sur PR #4 Flutter (à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (intégrer A-43 après revues) et Stripe.
3. Stabiliser CI (résoudre B-003 Android unit sans neutraliser tests, instrumented).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-27 22:05 (ce cycle)** : Audit complet actualisé. SHA main `03c5933` (10 jours). CI main : Backend/Frontend/Firestore verts, Android Unit rouge (B-003). Migrations main à 0039, branches à 0044. ~73 PRs open (drafts). PR #4 vérifiée intacte (CONFLICTING). Issues #93/#87/#74 ouvertes. Comparaison à cycle 2026-12-11 : progression sécurité sur main, CI Android toujours problématique. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. CI verte hors Android. 42 PRs.
- Cycles antérieurs documentés.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
