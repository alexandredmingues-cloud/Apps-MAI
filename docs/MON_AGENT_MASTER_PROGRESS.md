# MON-AGENT MASTER PROGRESS

**Date de l'audit :** 2026-12-06 14:10 CET  
**Base commit :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea` (main — Merge PR #40: Firebase/RLS convergence hardening)  
**Agent :** Grok (xAI) — mission autonome permanente  

## 1. État réel du projet

MON-AGENT (ex-MONTY IMMOBILIER) est une plateforme immobilière tri-plateforme :

- **Android** (`app/`) : Jetpack Compose + Room + Firestore + App Check + Google Sign-In. ~54 fichiers Kotlin. Fonctionnalités CRM, estimation, DVF, urbanisme, IA, espaces vendeur/acquéreur présentes dans le code.
- **Backend SaaS** (`monty-saas/backend/`) : FastAPI + PostgreSQL 16 + RLS + Redis + ARQ. Migrations Alembic jusqu'à `0029_dvf_geospatial_cache`. Routes API sous `/api/v1/` (CRM, marketplace, billing/Stripe, AI, portfolio, notaires/RNIC, mobile releases, price index, calculators, etc.).
- **Frontend Web** (`monty-saas/frontend/`) : Next.js 15.5+ / React 19, i18n FR/PT/EN. Pages publiques (annonces, actualités, simulateurs, copropriétés, téléchargement APK) + espace Pro.
- **Firebase** : `firestore.rules` + tests `firestore.test.js`. Claims custom `staff`/`advisor`.
- **Déploiement** : `render.yaml` (backend), Vercel (frontend), Firebase.

**Statut global :** Code abondant et structuré, tests backend/frontend/Android présents dans CI, mais de nombreuses fonctionnalités restent **partiellement fonctionnelles ou non vérifiées end-to-end**. Isolation multi-agences renforcée dans plusieurs PRs draft. PR #4 Flutter (migration multiplateforme) reste **ouverte, en brouillon, non fusionnée** — à préserver.

## 2. Inventaire des fonctionnalités (statut vérifié sur main)

| Domaine              | Fonctionnalité                          | Statut                  | Preuves / Notes |
|----------------------|-----------------------------------------|-------------------------|-----------------|
| Auth                 | Firebase exchange + JWT SaaS            | Partiellement fonctionnelle | Code + tests existants, non E2E prod |
| Auth                 | Google Sign-In Android                  | Non vérifiée            | Dépend de google-services.json local |
| CRM                  | Contacts, acquéreurs, vendeurs          | Partiellement fonctionnelle | Routes + modèles + tests unitaires ; persistance PostgreSQL à confirmer en E2E |
| CRM                  | Kanban / pipeline commercial            | Non vérifiée            | Présent dans frontend components |
| Immobilier           | Estimation / DVF / Price Index          | Partiellement fonctionnelle | Services Android + backend calculators |
| Immobilier           | DPE / ADEME                             | Partiellement fonctionnelle | Intégration Open Data mentionnée |
| Immobilier           | Cadastre / Urbanisme                    | Non vérifiée            | Code Android présent |
| Billing              | Stripe Checkout + Webhooks              | Partiellement fonctionnelle | Code + rules Firestore bloquent PAID client-side |
| Multi-agences        | Isolation RLS + agency_id               | Partiellement fonctionnelle | Migrations 0001+, durcissements dans PRs #63/#64 |
| IA                   | Monty AI Core multi-moteurs             | Partiellement fonctionnelle | Router + cache sémantique documenté |
| Mobile               | Releases APK SHA-256                    | Non vérifiée            | Router présent |
| Android              | Room offline + Firestore sync           | Non vérifiée            | Code présent, CI compile uniquement |
| Flutter              | Migration multiplateforme               | Absente sur main        | PR #4 draft (squelette + CI) |
| Web                  | Espace Pro CRM                          | Partiellement fonctionnelle | PRs draft améliorent persistance |

**Légende :** Fonctionnelle et testée = preuves E2E + CI verte sur le parcours. Partiellement = code + tests unitaires/intégration partiels. Simulée = mock/fallback. Absente = pas de code. Défectueuse = bug connu. Non vérifiée = code existant sans exécution récente prouvée.

## 3. API et routes principales

Voir `monty-saas/backend/app/api/v1/router.py` et routers inclus :

- Auth : `/auth/register`, `/auth/login`, `/auth/firebase-exchange`, `/auth/me`, team invites
- CRM : (crm_router.py) contacts, critères, matching, notes, échanges, relances
- Marketplace, Portfolio, Billing (Stripe), Monty AI, Price Index, Calculators (HCSF, DVF, matching, sale-timeline), Notaries/RNIC, Mobile releases, News, Interconnect
- System : `/health`

## 4. Modèles de données & Migrations

- Alembic : 23 révisions Python (0001 à 0029), companions SQL.
- Thèmes : multi-tenant RLS, CRM v2, DVF cache, portfolio, notaries, AI, mobile releases, auth sessions, RLS force.
- Firestore : collections pour annonces, seller_dossiers, buyerOrders, etc. Rules testées via émulateur.

## 5. Interfaces & Workflows

- Android : Compose screens (Advisor, Buyer, Auth, Finance, etc.)
- Web : App Router Next.js (pro/, annonces/, simulateurs/, etc.)
- CI : `.github/workflows/monty-ci.yml` (backend tests + Postgres, Firestore rules, frontend typecheck/lint/build, Android compile + unit tests). Autres workflows sur branches d'intégration (Playwright, etc.).

## 6. Dépendances & Sécurité

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, Firebase Admin, etc.
- Frontend : Next.js 15, React 19.
- Sécurité documentée : RBAC PLATFORM_ADMIN, anti-SSRF, rate limiting Redis, claims Firebase, webhooks Stripe, RLS.
- Risques ouverts : isolation multi-agences à renforcer (PRs en cours), vulnérabilités npm à auditer, secrets non exposés dans le dépôt.

## 7. Branches & PR

- **main** : SHA `2b982ec` — CI Monty verte sur pushes (backend, frontend, Android, Firestore).
- **PR #4** : Flutter — **ouverte, draft, non fusionnée** (à conserver ainsi).
- Autres draft ouvertes : #79/#76 (progress docs), #78/#77 (identité UX), #75 (Coolify), #69/#64 (CRM completion + Playwright), #63 (sécurité isolation), #51/#27 (Flutter consolidations), etc.
- Issues P0 ouvertes autour de certification CI, protection main, Playwright, CRM persistance.

## 8. Tests & Résultats CI

- Backend : `python -m unittest discover` avec Postgres service — nombreux tests (phase1/2, security, CRM, AI, migrations, etc.). CI réussit sur main.
- Frontend : typecheck + lint + build.
- Android : compile + testDebugUnitTest (stub google-services.json).
- Firestore rules : émulateur.
- Manques : E2E Playwright complets sur main, tests Android release signés, tests de charge, tests multi-agences exhaustifs, restauration sauvegardes.

## 9. Bugs ouverts / Risques

- Isolation tenant : plusieurs correctifs en PR draft (filtres agency_id explicites).
- CI sur certaines branches d'intégration peut échouer (à re-vérifier).
- Flutter non intégré.
- Configuration production (secrets, restrictions clés Firebase, Stripe webhooks) non auditable sans accès externe.
- Pas de preuve de fonctionnement réel des parcours complets (estimation → mandat → paiement → visite).

## 10. Correctifs réalisés (ce cycle)

- Création de ce registre sur branche dédiée `docs/master-progress-audit-grok-2026-12-06`.
- Aucune modification métier, aucun merge, aucun déploiement.

## 11. Prochaines priorités (ordre strict)

1. Préserver l'existant (ne pas toucher PR #4, Kotlin, Firebase, Room).
2. Sécuriser : finaliser isolation multi-agences (audit RLS + tests cross-agency).
3. Stabiliser CI : vérifier/corriger échecs éventuels sur branches actives, ESLint strict (sans `|| true`).
4. Corriger : migrations PostgreSQL consistency, Stripe webhooks idempotence, persistance CRM.
5. Tester : étendre tests multi-agences, Android release, non-régression.
6. Documenter : maintenir ce registre à chaque cycle.
7. Améliorer produit (CRM Kanban, relances, estimation fiable) une fois base stable.

## 12. Historique des notes

- **2026-12-06** : Audit initial complet sur main `2b982ec`. Inventaire fonctionnalités, API, migrations (0029), CI, PR. Registre créé. Comparaison : premier audit Grok de ce cycle ; PRs docs précédentes (#76/#79) existent mais non mergées.
- Cycles précédents (via PRs draft) : mises à jour progressives sur issues P0, certification, Flutter.

**Comparaison à l'audit précédent :** Pas de registre sur main. Les PRs #76/#79 documentent des cycles antérieurs (déc. 3-4) avec focus certification et CI. Cet audit confirme la structure tri-plateforme et le statut draft de PR #4. Aucune régression détectée sur main (CI présumée verte d'après historique).

---

*Ce document est maintenu de manière autonome. Ne déclare jamais 100 % sans preuves E2E + CI + tests multi-agences.*  
*PR #4 Flutter reste ouverte, en brouillon, non fusionnée.*
