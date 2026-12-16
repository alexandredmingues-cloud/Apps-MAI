# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-16 ~19:00 CET  
**SHA main de référence :** `898090c4970c2296a18ea937ad25c4f985e2c40b`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING / dirty), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient. Unit tests verts ; instrumented et release dépendent de secrets Firebase (B-003).
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à 0039 sur branches récentes, ~65 fichiers versions py+sql) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet. Tests backend ~555 OK sur CI récentes (skipped variables).
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK. Typecheck/lint/build verts.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable_state: dirty (CONFLICTING). PR #27 et #51 empilées. Aucune parité métier démontrée.

**Évolution depuis audit précédent (2026-12-11, SHA 44a1286) :** Main avancé à `898090c4`. Nombreuses PRs draft docs/all-hands et correctifs (ex. #108 Sentry fail-open pour B-008, #111 registre). Issues #74 (certification CI PG/RLS/ARQ/Firebase), #87 (All Hands agents), #93 (fiabilisation site web) ouvertes. CI main : Android Kotlin Unit et Instrumented souvent rouges (injection Firebase config). Backend/Frontend verts. PR #4 intacte avec conflits. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes, Android Release signés et isolation tenant exhaustive ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents (IGN etc.). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039 sur branches. PRs sécurité ouvertes. Issue #74 cible certification. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts (stub). Instrumented/Release bloqués par secrets Firebase (B-003). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans PRs antérieures. |
| Observabilité Sentry | Défectueux / Correctif en PR | B-008 : init Sentry peut bloquer démarrage (jinja2 manquant). PR #108 (draft) encapsule try/except. |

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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations Alembic (py + sql pairs) jusqu'à ~0039 sur branches récentes (neutral lead assign etc.). Main a avancé depuis 0029. ~65 versions. Tête actuelle selon AGENTS.md : 0039_neutral_lead_assign.
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js via emulator).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like. Issue #74 cible certification (grants excessifs dans CI workflow).

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, urbanism, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests + PG role proof, frontend typecheck/lint/build, Android unit + stub Firebase, Firestore rules, Android release guard). `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : Backend/Frontend/Firestore verts récemment. Android unit/instrumented rouges (secrets Firebase). Vercel previews limités.

## 6. Dépendances

- Backend : FastAPI (0.168.0 sur certaines branches / 0.115.6 docs), SQLAlchemy, Alembic 1.14.0, Redis, Stripe, OpenAI/Sentry-sdk 2.19.2, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée. Pins critiques à vérifier (ex. Sentry + Starlette jinja2).

## 7. Branches et PRs

- Nombreuses branches (~300+ docs/master-progress-*, agent/*, audit/*, fix/*).
- ~40+ PRs ouvertes, majoritairement draft (docs, correctifs, all-hands cycles).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state: dirty (CONFLICTING). Branch: migration/flutter-multiplatform-2026-11. Base ancienne. Empilées #27, #51.
- Actives notables récentes : #108 (Sentry resilience B-008, draft), #111 (registre cycle), #110/#109/#107 (docs all-hands), #96 (sentry upgrade, dirty), etc.
- Issues ouvertes prioritaires : #74 (certification CI), #87 (All Hands), #93 (fiabilisation web).
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts ~555 tests, skipped ~11-164 selon env). Preuve RLS avec rôle monty_app (NOSUPERUSER NOBYPASSRLS).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts avec stub. Instrumented/Release : échecs récurrents (B-003 secrets).
- Playwright E2E : verts sur branches (ex. urbanisme, CRM).
- Manquants / partiels : tests de charge, sécurité multi-agences complets (isolation A/B), restauration backups, Flutter parité, non-régression exhaustive, ARQ restart réel complet, Android release signé.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours, grants CI potentiellement excessifs (#74).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase injection CI / Supabase RLS provisioning.
4. Échecs CI Android instrumented/release récurrents (B-003).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles + pins (Sentry/Starlette/jinja2 B-008).
7. Protection données IA / mémoire / coûts.
8. Conflits sur PR #4 Flutter (résoudre sans fusion).
9. Démarrage API bloqué par Sentry init si DSN set (B-008, correctif #108).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte, non fusionner).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented/release secrets, grants workflow).
4. Corriger bugs ouverts avec tests reproductibles (priorité #74 certification, B-008 Sentry).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité multi-agences, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Auditer et renforcer règles Firebase, webhooks Stripe, persistance CRM.

## 11. Historique des notes

- **2026-12-16 ~19:00 (ce cycle)** : Audit complet actualisé sur main `898090c4`. Structure tri-plateforme confirmée. Migrations ~0039 sur branches. CI : backend/frontend verts, Android secrets bloquants. PR #4 vérifiée intacte (draft, dirty). B-008 Sentry identifié (PR #108). Issues #74/#87/#93 ouvertes. Nombreuses branches docs. Comparaison à cycle 2026-12-11 : main avancé, plus de PRs draft correctifs/docs, problèmes CI Android et Sentry documentés. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- Comparaison : Progression continue sur branches et docs, main stable mais avancé. Flutter #4 préservée. Aucun progrès « 100 % » déclaré. Focus sur sécurité CI et isolation.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
