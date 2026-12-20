# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-20 22:10 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (fix Sentry B-008)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (mergeable_state: dirty, conflits), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient. Unit tests verts. Instrumented tests souvent en échec (émulateur).
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0039 sur main, 33 fichiers .py) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet. Tests : ~500+ unitaires (skipped intégration sans base).
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK. Pages : annonces, coproprietes, mon-compte, pro, actualites, etc.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : dirty (conflits). PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11 sur main) :** Main avancé à SHA `03c5933` (correctif Sentry non-bloquant). Nombreuses branches docs/ et test/security. ~61 PRs ouvertes (majoritairement draft). Activité récente sur sondes RLS (PRs #123/#124), auth fail-closed (#114), all-hands cycles. CI Monty CI souvent verte sur main ; Android instrumented rouge récurrent. Issue #74 (certification) toujours ouverte. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés non démontrés de manière exhaustive. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests. PR #114 durcit fail-closed sur Bearer invalide (draft). Isolation tenant sous audit. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching. Tests unitaires + API. Relances / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py. Signature, idempotence, isolation multi-agences à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Mémoire contrôlée, protection données, coûts à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services + PR #90 (draft) pour IGN APICarto. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore (993+ lignes). Migrations jusqu'à 0039. Sondes RLS actives (PRs #123/#124). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (dirty). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts. Instrumented à finaliser. Release guards secrets. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur CI et branches. |
| Public leads / Neutral queue | Partiellement fonctionnel | Migrations 0038/0039. |

## 3. API et routes principales (FastAPI v1)

Routers présents : auth (dans deps), crm_router, billing_router, marketplace_router, portfolio_router, monty_ai_router, notaries_rnic_router, news_router, price_index_router, mobile_releases_router, interconnect_router, legal_agents_router.

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer par tests reproductibles complets.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL jusqu'à 0039 sur main (0001 initial multi-tenant RLS → 0039 neutral public lead assignment). 33 fichiers .py.
- Firestore : règles complexes + tests (firestore.test.js).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées exhaustivement sur base vierge + production-like. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : généralement verte pour Monty CI. Android instrumented souvent rouge. Vercel quota limité.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~61 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state: dirty. Branch: migration/flutter-multiplatform-2026-11.
- Actives notables : #124/#123 (sondes RLS), #114 (auth fail-closed P0), #86 (all-hands config), #90 (urbanisme), #92 (backup/restore), etc.
- Branches docs/master-progress-* et test/security multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main, skipped intégration sans base réelle dans certains runs).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : à surveiller (échecs récurrents).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets exhaustifs, restauration backups prouvée, Flutter, non-régression exhaustive, Android release signé complet, ARQ restart réel.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (sondes).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels.
9. Conflits sur PR #4 Flutter (à résoudre sans fusion).
10. Auth fail-closed (PR #114 draft).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification, #114 auth).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-20 22:10 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. Migrations à 0039. ~61 PRs open (drafts). PR #4 vérifiée intacte (dirty). Sondes RLS actives. Auth fail-closed en draft. Comparaison à cycle 2026-12-11 : progression sur branches, main avancé (Sentry fix). Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent sur main `44a1286`. 42 PRs. CI verte. PR #4 intacte.
- Cycles antérieurs documentés sur branches.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
