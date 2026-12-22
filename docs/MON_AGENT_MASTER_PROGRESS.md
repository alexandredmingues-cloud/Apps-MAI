# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-22 22:12 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 → 0037+ sur main/branches) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Kotlin/Firebase/Room conservés.

**Évolution depuis audit précédent (2026-12-11, SHA alors `44a1286`) :**
- Main avancé à `03c5933` (17 déc. 2026) : fix B-008 — télémétrie Sentry ne peut plus empêcher le démarrage de l’API.
- Activité dense sur sécurité RLS et session publique (issue #93 backlog Hands actif).
- PRs ouvertes ~63 (majoritairement drafts), dont #126 (sonde RLS user_id), #125 (reprise anonyme 401 RNIC public).
- Migrations PostgreSQL : au-delà de 0029 sur main (0033 users RLS, 0034 Firebase RPC trust, 0035 Firebase identity, 0037 public client tenant, etc.).
- CI : runs récents verts sur branches sécurité (ex. #126 Web CRM Validation) ; Android instrumented et certaines branches docs encore instables.
- Aucune fusion ni déploiement effectué par ce cycle.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant renforcée (0034/0035/0037). PR #125 session publique RNIC. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching sur branches. Relances/Kanban E2E navigateur incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | `portfolio_router.py` présent. Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS FORCE (0025). |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | `billing_router.py` présent. Signature, idempotence, isolation multi-agences à confirmer par tests reproductibles ciblés. |
| Monty AI Core | Partiellement fonctionnel | `monty_ai_router.py` multi-moteurs. Mémoire contrôlée, coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + geospatial (0029), price index (0011). Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC | Partiellement fonctionnel | `notaries_rnic_router.py` ; isolation + session publique en cours (#125). |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS 0020–0037. PR #126 sonde user-scoped. Gaps résiduels (A-26 tables mixtes) documentés. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft intacte. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented à finaliser ; release dépend des secrets. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches et CI. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci sur branches ; tenant public client (0037). |

## 3. API et routes principales (FastAPI v1)

Routers présents sous `monty-saas/backend/app/api/v1/` :

- `router.py` (agrégateur)
- `billing_router.py`
- `crm_router.py`
- `interconnect_router.py`
- `legal_agents_router.py`
- `marketplace_router.py`
- `mobile_releases_router.py`
- `monty_ai_router.py`
- `news_router.py`
- `notaries_rnic_router.py`
- `portfolio_router.py`
- `price_index_router.py`
- `deps.py`

Préfixes attendus : `/api/v1/auth/*`, `/api/v1/crm/*`, `/api/v1/billing/*`, `/api/v1/marketplace/*`, `/api/v1/portfolio/*`, `/api/v1/monty-ai/*`, `/api/v1/notaries-rnic/*` / RNIC, `/api/v1/news/*`, `/api/v1/price-index/*`, `/api/v1/mobile-releases/*`, `/api/v1/interconnect/*`, `/api/v1/legal-agents/*`.

Statut : code présent, tests unitaires/API partiels, isolation multi-agences en cours de durcissement via PRs ouvertes.

## 4. Modèles de données & Migrations

- PostgreSQL Alembic : 0001 initial multi-tenant RLS → 0037 public client tenant (et au-delà sur branches).
- Points de durcissement notables : 0020–0025 RLS, 0024 role rank cap, 0033 users RLS, 0034 Firebase RPC trust, 0035 Firebase client identity, 0037 public client tenant.
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Issue #74 (certification CI PostgreSQL/RLS/ARQ/Firebase) toujours ouverte.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests + grants app role, frontend lint/typecheck/build, Android unit + release guard, Firestore rules), `web-crm-validation.yml`, `android-instrumented.yml`.
- CI main : Monty CI globalement verte sur derniers SHA stables ; instrumented Android et certaines branches d’intégration encore rouges ou partielles.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, sentry-sdk (plancher fixé B-008), etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer de façon reproductible : `pip-audit`, `npm audit`, Dependabot. Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~63 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**.
- Actives notables (sécurité / web) : #126 (RLS user_id), #125 (session RNIC 401), pile #119→#124, issue #93 plan fiabilisation site web.
- Branches `docs/master-progress-*` multiples pour audits continus.
- Aucune fusion ni suppression effectuée par ce cycle.

## 8. Tests et résultats

- Backend : unittest (centaines de tests) verts sur branches sécurité récentes (ex. 596 OK local sur #126 ; CI PostgreSQL 16).
- Frontend : typecheck + lint + build verts sur branches validées.
- Firestore rules : tests emulator.
- Android unit : verts. Instrumented : à surveiller.
- Playwright E2E : verts sur scénarios CRM/RNIC ciblés sur branches.
- Manquants / partiels : tests de charge, sécurité multi-agences exhaustifs sur SHA main, restauration backups, Flutter, non-régression exhaustive, Android release signé, ARQ restart réel complet en CI.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences complète (agency + user-scoped + tables mixtes) — renforcement en cours (#126).
2. Stripe webhooks (signature, idempotence, isolation tenant).
3. Secrets / configuration production / provisioning RLS.
4. Échecs CI Android instrumented récurrents.
5. Certification migrations + ARQ (issue #74).
6. Transparence données officielles (DVF/ADEME/IGN) — ne pas sur-vendre la fiabilité.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (à revalider).
9. Conflits / parité PR #4 Flutter (sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l’existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (finaliser pile RLS + tests négatifs) et Stripe.
3. Stabiliser CI (Android instrumented, branches d’intégration).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 et backlog #93).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-22 22:12 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. CI et PRs sécurité (#125, #126) prises en compte. Migrations jusqu’à 0037+ documentées. Routers API inventoriés. PR #4 vérifiée intacte. Issue #93/#74 ouvertes. Comparaison au cycle 2026-12-11 : progression sur branches, main stable depuis le 17. Document mis à jour. Aucune modification métier destructive. Clone local shallow observé puis abandonné (I/O sandbox) — travail via API GitHub uniquement.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. 42 PRs open. PR #82/#81 leads publics. Migrations main à 0029.
- **2026-12-06 et antérieurs** : Cycles Grok précédents, registre initial.
- Comparaison : Progression continue sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l’audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
