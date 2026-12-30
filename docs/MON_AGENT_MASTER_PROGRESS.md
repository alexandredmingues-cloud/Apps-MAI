# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-30 23:05 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à ~0039 sur main ; branches jusqu'à 0045+) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING. Dernière mise à jour PR #4 : 2026-11-29.

**Évolution depuis audit précédent (2026-12-30 22:05 et 2026-12-11) :** Main stable à SHA `03c5933` (aucun mouvement récent sur main). CI Monty CI et Android Instrumented en échec récurrent sur main (secrets Firebase B-003, etc.). ~80+ PRs ouvertes (majoritairement draft), activité intense All Hands / agents sur sécurité RLS (A-33/A-35/A-43/A-44/A-49), budgets IA quotidiens, kill-switch, isolation multi-agences, CI gates. PR #4 Flutter intacte.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 %. CI rouge sur main. Production API potentiellement en repli (B-001 historique).

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation sous audit continu (nombreuses PRs RLS). |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Persistance PostgreSQL démontrée sur branches. E2E navigateur partiels. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Plafonds quotidiens et kill-switch en renforcement (PRs A-44, #142/#145/#148). |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Services présents. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS actives sur branches (jusqu'à 0045). PRs sécurité nombreuses (#128, #133, etc.). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING, intacte). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unit tests possibles. Instrumented et Release en échec CI (B-003). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches. |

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
- `/api/v1/legal-agents/*` (agents IA avec budgets/kill-switch)

Statut : code présent, tests partiels, isolation multi-agences en cours de durcissement.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL sur main jusqu'à ~0039 (0001 initial multi-tenant RLS → ...). Branches : 0040+ (demotion revocation, daily spend RPC, identity membership, etc.).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes. Certification (issue #74) en cours.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : échecs sur Monty CI et Android Instrumented (secrets Firebase B-003, etc.). Certains runs verts sur branches récentes.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot).

## 7. Branches et PRs

- ~80+ PRs ouvertes, majoritairement draft (sécurité RLS A-33/A-35/A-43/A-44/A-49, budgets IA, CI fixes, docs cycles All Hands).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main. Dernière activité 2026-11-29.
- Branches docs/master-progress-* et fix/* multiples.
- Aucune fusion ni suppression effectuée dans ce cycle.

## 8. Tests et résultats

- Backend : unittest sur CI (verts sur certaines branches, échecs sur main).
- Frontend : typecheck + lint + build souvent verts.
- Firestore rules : tests emulator.
- Android unit : possibles. Instrumented : rouges.
- Manquants : tests de charge, sécurité multi-agences complets, restauration backups, Flutter E2E, Android release signé.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules) — renforcement actif.
2. Stripe webhooks.
3. Secrets / configuration production.
4. Échecs CI Android récurrents (B-003 secrets).
5. Protection données IA / mémoire / coûts (PRs en cours).
6. Dépendances vulnérables potentielles.
7. Déploiement production en échec historique (B-001).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (Android instrumented, secrets, backend).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre à chaque cycle.

## 11. Historique des notes

- **2026-12-30 23:05 (ce cycle)** : Audit actualisé. SHA main `03c5933`. CI rouge sur main (Monty CI + Android Instrumented). Nombreuses PRs draft sécurité (A-44 budgets IA, RLS, kill-switch, A-49 CI). PR #4 intacte (dernière maj 2026-11-29). Comparaison à 22:05 CET et 2026-12-11 : activité All Hands intense sur branches, main stable mais CI dégradée. Document mis à jour. Aucune modification métier destructive.
- **2026-12-30 22:05** : Cycle précédent sur branche docs/master-progress-2026-12-30-2205-cet-grok47.
- **2026-12-11 14:15** : Audit précédent (SHA `44a1286`).

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
