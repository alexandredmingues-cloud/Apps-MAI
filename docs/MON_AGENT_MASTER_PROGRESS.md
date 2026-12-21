# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-21 21:06 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING noté), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à **0039** sur main, **65 fichiers** de versions) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK. ESLint config flat + next/core-web-vitals.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING. PR #27 empilée dessus. Aucun code Flutter sur main.

**Évolution depuis audit précédent (2026-12-11 sur main, cycles docs ultérieurs non fusionnés) :** Main avancée à SHA `03c5933` (dernier commit: fix Sentry télémétrie non bloquante au démarrage). Migrations étendues jusqu'à 0039 (neutral public lead assignment, public lead routing opt-in, etc.). Nombreuses PRs draft ouvertes récentes sur sécurité RLS (détection policies permissives par évaluation PostgreSQL #120/#123/#124), auth fail-closed (get_optional_tenant #114), reprise RNIC publique sur 401 (#125). Issues prioritaires #93 (plan fiabilisation site web P0-P3), #87 (All Hands multi-agents). CI Android unit/instrumented/release souvent en échec sur injection/vérification google-services.json (mismatch secrets FIREBASE_EXPECTED_*). Aucune fusion ni déploiement effectué dans ce cycle.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés non démontrés de manière reproductible sur main. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus sur main)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires. PR #114 durcit get_optional_tenant (fail-closed, plus de downgrade anonyme silencieux). Isolation tenant sous audit continu. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés (migration 0030+). Matching et persistance démontrés sur branches. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | portfolio_router.py présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. PR #125 corrige reprise anonyme unique sur 401 pour endpoints publics RNIC. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039. PRs #120/#123/#124 améliorent détection de policies permissives (y compris conditionnées au rang). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests possibles avec stub. Instrumented et release bloqués par secrets Firebase (verify_firebase_config.py). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches et tests d'intégration CI. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (migrations 0038/0039) : opt-in agences, file neutre, rate limit. |

## 3. API et routes principales (FastAPI v1)

Routers présents sur main :
- billing_router.py
- crm_router.py
- interconnect_router.py
- legal_agents_router.py
- marketplace_router.py
- mobile_releases_router.py
- monty_ai_router.py
- news_router.py
- notaries_rnic_router.py
- portfolio_router.py
- price_index_router.py

Routes principales : `/api/v1/auth/*`, `/api/v1/crm/*`, `/api/v1/billing/*`, `/api/v1/marketplace/*`, `/api/v1/portfolio/*`, `/api/v1/monty-ai/*`, `/api/v1/notaries-rnic/*` (ou rnic), `/api/v1/news/*`, `/api/v1/price-index/*`, `/api/v1/mobile-releases/*`, `/api/v1/interconnect/*`, `/api/v1/legal-agents/*`.

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : **65 fichiers** de migrations (jusqu'à 0039_neutral_public_lead_assignment.sql). Couverture RLS, signed context, role rank, public leads, etc.
- Firestore : règles complexes (firestore.rules ~60k lignes) + tests (firestore.test.js).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes et appliquées en CI (alembic upgrade head). Validation base vierge + production-like en cours (issue #74 / #93).

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.). ESLint: `eslint . --max-warnings 0` avec config flat.
- Workflows GitHub : `monty-ci.yml` (backend tests + PostgreSQL RLS proof, frontend lint/typecheck/build, Android unit + release-guard, Firestore rules). `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : échecs récurrents sur jobs Android liés aux secrets `GOOGLE_SERVICES_JSON_BASE64` / `FIREBASE_EXPECTED_*` (exit dans verify_firebase_config.py). Backend et frontend souvent verts sur branches récentes. Vercel quota limité.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc. (requirements.txt).
- Frontend : Next ^15.5.29, React 19, Tailwind, ESLint 9, Playwright.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée ; audits propres notés sur cycles précédents.

## 7. Branches et PRs

- Nombreuses PRs ouvertes (50+ estimées, majoritairement draft).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés. Branch: migration/flutter-multiplatform-2026-11. PR #27 empilée.
- Actives notables récentes : #125 (RNIC public session retry on 401), #124/#123/#120 (RLS permissive policy detectors), #114 (auth optional tenant fail-closed), #122/#121 (docs progress), #86 (All Hands config).
- Branches docs/master-progress-* multiples pour audits continus.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest discover (500+ tests sur branches récentes, skipped variables). Tests PostgreSQL intégration + RLS dans monty-ci.yml.
- Frontend : lint + typecheck + build (script lint strict).
- Firestore rules : tests emulator.
- Android unit : verts avec stub. Instrumented/release : échecs secrets.
- Playwright E2E : verts sur branches CRM/RNIC (ex. 26 passed sur #125).
- Manquants / partiels : tests de charge, sécurité multi-agences complets exhaustifs, restauration backups, Flutter, non-régression exhaustive, Android release signé, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement actif (PRs détecteurs).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase CI (blocage Android) / Supabase RLS provisioning.
4. Échecs CI Android récurrents (instrumented + release).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI.
9. Conflits sur PR #4 Flutter (à résoudre sans fusion).
10. Downgrade auth silencieux corrigé en PR mais non fusionné (#114).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android secrets Firebase et branches d'intégration).
4. Corriger bugs ouverts avec tests reproductibles (priorité issues #93/#74 pour certification site web).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-21 21:06 (ce cycle)** : Audit complet actualisé sur main SHA `03c5933`. Migrations à 0039 (65 fichiers). PRs draft nombreuses sur RLS/auth/RNIC. PR #4 vérifiée intacte (CONFLICTING). CI Android bloquée par secrets Firebase. Comparaison à cycle 2026-12-11 : progression migrations et correctifs sécurité sur branches, main avancée. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA main `44a1286`. Migrations à 0029. 42 PRs open.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
