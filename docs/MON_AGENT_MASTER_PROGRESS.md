# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-30 15:15 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (dirty/CONFLICTING), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Travail sur branche dédiée.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient. Unit tests verts ; instrumented / Release récurrents échecs CI (B-003).
- **Backend SaaS** : FastAPI + PostgreSQL (RLS, migrations main jusqu'à `0039_neutral_public_lead_assignment`) + Redis (rate limiting + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet. Tests backend élevés sur branches (700+).
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK. Typecheck/lint/build verts sur branches récentes.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : dirty / CONFLICTING avec main. Aucune parité métier démontrée.

**Évolution depuis audit précédent (2026-12-11 sur main, cycles docs ultérieurs) :** Main stable à `03c5933` (dernier push ~17/12, fix télémétrie Sentry B-008). CI main en échec permanent sur Android Instrumented et Monty CI (Android-related). Nombreuses PRs draft empilées (A-43 membership IA, A-44 budget quotidien + contrat coût portail, A-49 CI path, etc.) avec tests PostgreSQL réels (monty_app NOSUPERUSER/NOBYPASSRLS). ~80+ PRs ouvertes / majoritairement drafts. Issue #74 (certification CI/RLS/Firebase/ARQ) ouverte. All Hands actif (cycles 00-120+). Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes, Android Release signés et isolation production-like ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant renforcée sur branches (A-43). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés, matching amélioré. Tests API + Playwright OK sur branches. Persistance démontrée. Relances auto / Kanban E2E navigateur incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel / En renforcement | Architecture multi-moteurs. A-43/A-44 (membership, budget quotidien, confidentialité coût portail) en PRs draft avec tests Postgres réels. Mémoire contrôlée, protection données, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider (issue #46). |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039 sur main, 0045+ sur branches. PRs sécurité ouvertes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (dirty). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts. Instrumented échecs CI permanents (config Firebase / émulateur). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes avec rôle applicatif. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (opt-in, file neutre, rate limit). |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`
- `/api/v1/crm/*`
- `/api/v1/billing/*`
- `/api/v1/marketplace/*`
- `/api/v1/portfolio/*`
- `/api/v1/monty-ai/*` / agents
- `/api/v1/notaries-rnic/*`
- `/api/v1/news/*`
- `/api/v1/price-index/*`
- `/api/v1/mobile-releases/*`
- `/api/v1/interconnect/*`
- `/api/v1/legal-agents/*`

Statut : code présent, tests unitaires/API partiels, isolation multi-agences renforcée sur branches (A-43/A-44).

## 4. Modèles de données & Migrations

- PostgreSQL main : migrations jusqu'à `0039_neutral_public_lead_assignment` (0001 initial multi-tenant RLS → 0039).
- Branches : jusqu'à 0045 (agent daily spend RPC) et au-delà.
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows : `monty-ci.yml`, `web-crm-validation.yml` (Postgres 16 + Playwright), `android-instrumented.yml`, Flutter, audit, etc.
- Statut CI main : échec (Android instrumented + Monty CI). Branches web-crm-validation souvent vertes (700+ tests backend, Playwright OK).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI/Sentry, etc. (requirements.txt + pin Sentry récent).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- Nombreuses PRs ouvertes (~80+), majoritairement draft / empilées.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Dirty / CONFLICTING. Branch: `migration/flutter-multiplatform-2026-11`.
- Notables récentes : #148 (A-44 kill-switch leak + CI gate), #147/#146 (A-49 CI A-43 path), #145 (A-44 portal cost contract), #142 (A-44 daily budget), #133 (A-43 AI identity membership), etc. Toutes draft, non fusionnées.
- Branches docs/master-progress-* et agent/* multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur web-crm-validation, 700+ tests avec Postgres réel ; skipped limités).
- Frontend : typecheck + lint + build verts sur branches.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : échecs CI permanents.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences production-like complets, restauration backups, Flutter parité, non-régression exhaustive, Android release signé, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (A-43/A-44).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents (bloque Monty CI).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts (en cours via A-44).
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter ( à résoudre sans fusion).
10. Production API en repli mémoire sans base/RLS (noté dans cycles précédents B-001).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented pour débloquer Monty CI).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-30 15:15 (ce cycle)** : Audit complet actualisé indépendant. SHA main `03c5933` (stable depuis ~17/12). CI main rouge (Android + Monty CI). Migrations main à 0039. Stack PRs draft A-43/A-44/A-49 avec tests Postgres réels (700+). ~80+ PRs open. PR #4 vérifiée intacte (draft, dirty). Issue #74 ouverte. Comparaison à cycle 2026-12-11 / docs récents : progression forte sur branches sécurité IA/coûts, main stable mais CI bloquée par Android. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. CI verte à l'époque. Migrations notées à 0029 (actualisées depuis).
- Cycles antérieurs (2026-12-06 et avant) : registre créé, inventaires initiaux.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
