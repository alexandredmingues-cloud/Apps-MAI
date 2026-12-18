# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-18 19:05 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL + RLS (migrations jusqu'à 0039) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés.

**Évolution depuis audit précédent (2026-12-18 16:07) :** Main à SHA `03c5933`. CI Monty CI sur main (run 49939970671) : Backend FastAPI/PostgreSQL SUCCESS, Frontend Typecheck/Build SUCCESS, Firestore Rules SUCCESS, Android Unit Tests FAILURE (step « Inject real google-services.json when available » — secrets manquants), Android Release SUCCESS (signed builds skipped). PR #4 intacte. Nombreuses PRs draft. Aucune fusion ni déploiement.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit. PR #114 corrige le downgrade anonyme. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. PR #91 ouverte. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. PR #90 ouverte pour IGN. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests échouent sur CI faute de secrets Firebase. Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches et CI backend SUCCESS. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci dans migrations 0038/0039. |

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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer. Backend tests CI SUCCESS.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à 0039 (neutral public lead assignment).
- Firestore : règles complexes + tests (firestore.test.js) SUCCESS en CI.
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend SUCCESS, frontend SUCCESS, Firestore SUCCESS, Android unit FAILURE), `android-instrumented.yml` (FAILURE récurrents), `web-crm-validation.yml` (SUCCESS sur certaines PRs), etc.
- Statut CI main : partielle (backend/frontend OK, Android secrets manquants).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, sentry-sdk épinglé, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot).

## 7. Branches et PRs

- Nombreuses PRs ouvertes, majoritairement draft (cycles docs continus, fixes auth, geo, etc.).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. 
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI SUCCESS (PostgreSQL réel + RLS).
- Frontend : typecheck + lint + build SUCCESS.
- Firestore rules : tests emulator SUCCESS.
- Android unit : FAILURE sur CI (secrets Firebase). Instrumented : à surveiller.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter, non-régression exhaustive, Android release signé.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase CI injection.
4. Échecs CI Android récurrents faute de secrets.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Conflits potentiels sur PR #4 Flutter (préserver sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android secrets / instrumented).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Documenter blocages secrets CI sans les exposer.

## 11. Historique des notes

- **2026-12-18 19:05 (ce cycle)** : Audit complet actualisé avec preuves CI (run 49939970671). Backend/Frontend/Firestore SUCCESS, Android unit FAILURE (secrets manquants). PR #4 intacte. Comparaison à cycle 16:07 : confirmation CI status précis. Document mis à jour. Aucune modification métier destructive.
- **2026-12-18 16:07** : Audit actualisé. SHA main `03c5933`. PR #4 vérifiée intacte. Correctifs auth (#114) et readiness (#113) en PR draft.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. CI verte alors. 42 PRs.
- Cycles antérieurs : progression continue, Flutter #4 préservée.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
