# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-25 11:05 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL (RLS, tête migrations main `0039_neutral_public_lead_assignment`) + Redis (rate limiting + ARQ) + Stripe + Monty AI Core multi-moteurs + DPE/DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés.

**Évolution depuis audit précédent (2026-12-25 09:15) :** Confirmation tête migrations main = 0039. ~64 PRs ouvertes (quasi toutes draft). Fort focus RLS : sondes exhaustives (#119-#127), révocation rang post-démotion (#128 : 0040/0041), isolation utilisateur Monty AI (#129 : 0042). Preuves tests avec mutations sur branches. CI récente montre des échecs sur Monty CI et Android Instrumented. PR #4 intacte. Aucune fusion ni déploiement.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Isolation multi-agences/user fortement avancée sur branches non fusionnées. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Isolation tenant renforcée sur branches (signed context, persisted role). Non vérifié E2E complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés (0030). Matching/persistance démontrés. Kanban/relances E2E partiels. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). RLS durci sur branches. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS force (0025). |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Isolation user-scope en cours (PR #129 / 0042). Mémoire/contrôle à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache géospatial (0029). Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code présent. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement fort | Migrations main à 0039 ; 0040-0042 sur branches. Sondes + tests mutations (PRs #119-#129). Firestore rules à ré-auditer. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft intacte. Parité non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Échecs récurrents | Unit verts. Instrumented souvent rouge. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée. |
| Public leads / Neutral queue | Partiellement fonctionnel | Migrations 0038/0039 sur main. |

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

Statut : code présent, tests partiels, isolation multi-agences fortement travaillée sur branches.

## 4. Modèles de données & Migrations

- PostgreSQL main : tête unique `0039_neutral_public_lead_assignment`.
- Branches ouvertes : `0040_demotion_rank_revocation`, `0041_persisted_role_tenant`, `0042_monty_ai_user_scoped` (empilées).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : chaîne Alembic main stable. Preuves upgrade/downgrade + mutations sur branches RLS. Issue #74 cible certification complète.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, urbanisme, etc.).
- Next.js frontend (pro + public).
- Workflows : `monty-ci.yml`, `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI : runs récents sur PRs montrent des échecs sur Monty CI et Android Instrumented. À surveiller.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit). Aucune inventée.

## 7. Branches et PRs

- ~64 PRs ouvertes, majoritairement draft (via OpenHands / agents).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**.
- Notables récentes : #129 (A-28 isolation user Monty AI), #128 (révocation rang post-démotion), #127/#126 (sondes RLS), #125 (RNIC retry), #114 (auth Bearer invalide), etc.
- Branches docs/master-progress-* et fix/rls-* actives.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest/pytest — sur branches RLS : 580-620+ tests OK (skipped ~19), avec preuves mutations.
- Frontend : typecheck/lint/build partiels.
- Firestore : tests emulator.
- Android unit : verts. Instrumented : échecs récurrents.
- Playwright E2E : sur branches CRM.
- Manquants : charge, restauration backups complète, Flutter, non-régression exhaustive, Android release signé, ARQ restart complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences + user-scope (RLS) — en cours de fermeture sur branches (A-28, A-33, A-35).
2. Stripe webhooks.
3. Secrets / config production / Supabase.
4. Échecs CI Android instrumented.
5. Preuves non-régression et restauration.
6. Dépendances vulnérables.
7. Protection données IA / mémoire / coûts.
8. Grants CI (issue #74).
9. Conflits potentiels PR #4 (non fusionner).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Finaliser et auditer les PRs RLS (#128, #129) sans fusion.
3. Stabiliser CI (Android instrumented, Monty CI sur branches).
4. Corriger bugs ouverts avec tests reproductibles (priorité #74 certification).
5. Compléter stratégie de tests (sécurité multi-agences, E2E, Android, restauration).
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre à chaque cycle.
9. Auditer Firebase rules et Stripe en profondeur.

## 11. Historique des notes

- **2026-12-25 11:05 (ce cycle)** : Audit actualisé et précisé. SHA main `03c5933`. Tête migrations main confirmée 0039. ~64 PRs draft. Progression majeure RLS (sondes, policies user-scope, révocation rang) via PRs #119-#129. PR #4 intacte. Comparaison à 09:15 et 2026-12-11 : focus sécurité RLS intensifié. Document mis à jour. Aucune modification métier destructive.
- **2026-12-25 09:15** : Audit précédent. ~65 PRs. CI rouge B-003 noté.
- **2026-12-11 14:15** : SHA `44a1286`. Migrations à 0029. 42 PRs.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée. Aucun 100 % déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
