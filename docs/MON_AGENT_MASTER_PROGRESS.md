# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-17 15:30 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme + migration Flutter préparée :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu’à 0039 neutral_lead_assign, ~65 versions) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11 sur main, SHA 44a1286) :** Main avancé à SHA `03c5933` (fusion squash PR #108 B-008 Sentry init resilience + sentry-sdk 2.78.0). Nombreuses branches docs/all-hands et docs/master-progress. PRs ouvertes majoritairement draft (113+ récentes). Production Render signalée avec `database_configured:false` / in_memory_fallback (B-001). Android CI récurrentement rouge sur injection Firebase (B-003). Aucune déclaration de 100 %.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés non pleinement démontrés de manière reproductible sur le SHA courant de main.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus — non opérationnel par simple existence de code)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu’à 0039. PRs sécurité ouvertes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts sur certaines runs. Instrumented / Firebase injection souvent rouge (B-003). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans PRs précédentes : opt-in agences, file neutre, rate limit. |
| Health / Readiness probes | Partiellement fonctionnel | Liveness OK, readiness 200 même degraded en prod (correctif en PR #113 draft). Production actuellement dégradée (DB non configurée). |

## 3. API et routes principales (FastAPI v1)

Routes présentes (OpenAPI ~125-133 selon version déployée) :  
`/api/v1/auth/*`, `/api/v1/crm/*`, `/api/v1/billing/*`, `/api/v1/marketplace/*`, `/api/v1/portfolio/*`, `/api/v1/monty-ai/*`, `/api/v1/notaries-rnic/*`, `/api/v1/news/*`, `/api/v1/price-index/*`, `/api/v1/mobile-releases/*`, `/api/v1/interconnect/*`, `/api/v1/legal-agents/*`, `/api/v1/health`, `/api/v1/health/ready`.

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer. Production exécute un build antérieur (dernier deploy réussi ~2026-11-27).

## 4. Modèles de données & Migrations

- PostgreSQL : migrations Alembic jusqu’à `0039_neutral_lead_assign` (AGENTS.md). Nombreuses versions SQL + Python.
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé sur certaines PRs. Non toutes validées sur base vierge + production-like en continu. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, urbanism, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests PostgreSQL, frontend typecheck/lint/build, Android unit + release-guard, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : Backend FastAPI & PostgreSQL verts (~556 tests OK skipped=11), Frontend, Firestore, Release guard verts. Android Kotlin Unit + Instrumented souvent rouges (B-003 Firebase config). Vercel quota limité.

## 6. Dépendances

- Backend : FastAPI 0.168.0, Starlette 1.10.0, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, sentry-sdk[fastapi]==2.78.0 (post #108), etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer régulièrement : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée ici.

## 7. Branches et PRs

- Nombreuses branches (docs/master-progress-*, agent/*, docs/all-hands-*, etc.).
- PRs ouvertes majoritairement draft (ex. #113 readiness probe, #112/#110 docs all-hands, #111 progress 12-16, #4 Flutter, #27 Flutter stack, etc.).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés.
- Aucune fusion ni suppression effectuée par cet agent.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main récent, ex. Ran 556 tests OK skipped=11).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts sur certaines configs, rouges sur injection Firebase (B-003).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets exhaustifs, restauration backups, Flutter parité, non-régression exhaustive, Android release signé complet, ARQ restart réel complet en CI.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning (B-001 : prod DB non configurée).
4. Échecs CI Android instrumented / Firebase (B-003) récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter (à résoudre sans fusion).
10. Fusion sans revue indépendante (gouvernance, un seul compte GitHub).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented / Firebase B-003 et readiness).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification, B-001 config prod humaine).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-17 15:30 (ce cycle)** : Audit complet actualisé. SHA main `03c5933` (post-fusion #108 Sentry). Migrations tête 0039. CI backend/frontend/Firestore verts, Android rouge B-003. Production dégradée B-001 (DB non configurée). PR #4 vérifiée intacte (draft, CONFLICTING). Nombreuses PRs draft docs/all-hands. Comparaison à cycle 2026-12-11 : progression main (Sentry fix), production non alignée, CI Android stablement problématique. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu’à 0029 sur main). CI main verte. Issue #74 ouverte.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé.
- Comparaison : Progression continue sur branches et main (correctifs sécurité), production et Android CI en retard. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
