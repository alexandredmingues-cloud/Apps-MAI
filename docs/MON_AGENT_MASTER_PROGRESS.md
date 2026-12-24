# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-24 16:11 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations nombreuses, au moins jusqu'à 0027+, ~65 fichiers de versions) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11 sur main) :** Main avancée à SHA `03c5933` (inclut correctifs Sentry B-008, upgrades dépendances). CI Monty CI **rouge** sur main (dernier run #904 failure) : job Android Kotlin échoue sur vérification Firebase (`project_id` injecté != secret attendu). Backend tests, Frontend typecheck/lint/build, Firestore rules verts. Job Android Release skipped (secrets manquants). Android Instrumented Tests rouge. Nombreuses PR draft ouvertes (sécurité RLS #128/#127/etc., docs cycles, fixes auth/API). Issue #74 (certification) toujours ouverte. PR #4 Flutter intacte. Aucune fusion ni déploiement effectué par cet agent.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit (PRs sécurité ouvertes). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré sur branches. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider (issue #46). |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents (PR #90 ouverte). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS multiples. PRs sécurité ouvertes (#128 et précédentes). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (ouverte). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests échouent sur CI à cause de config Firebase. Instrumented rouge. Release skipped. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches et tests CI backend. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans PRs antérieures. |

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

- PostgreSQL : migrations SQL nombreuses (fichiers jusqu'à au moins 0027_mobile_object_key, ~65 versions). Évolutions continues sur branches.
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js) verts sur CI.
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`, Flutter, audit, etc.
- Statut CI main : **rouge** pour Monty CI (Android Firebase mismatch). Backend/Frontend/Firestore verts. Instrumented rouge. Release skipped.

## 6. Dépendances

- Backend : FastAPI==0.168.0, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, sentry-sdk[fastapi]==2.78.0, starlette==1.10.0, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- Nombreuses PR ouvertes (~50+), majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Branch: migration/flutter-multiplatform-2026-11. PR #27 empilée.
- Actives notables récentes : #128 (fix RLS demotion), #127/#126 (tests RLS), #125 (RNIC retry), #114 (auth Bearer), #113 (readiness 503), #96 (Sentry), #90 (cadastre), docs cycles multiples.
- Branches docs/master-progress-* multiples pour audits continus.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest sur CI (verts sur main dernier run).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : échoue sur CI (Firebase config project_id mismatch).
- Android Instrumented : rouge.
- Playwright E2E : verts sur branches CRM antérieures.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter, non-régression exhaustive, Android release, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (PRs #128+).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase project_id mismatch en CI.
4. Échecs CI Android unit (Firebase) et instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits potentiels sur PR #4 Flutter (préservée).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (corriger mismatch Firebase secrets/project_id pour Android unit ; instrumented).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-24 16:11 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. CI Monty rouge confirmée (Android Firebase project_id mismatch ; backend/frontend/Firestore verts). Instrumented rouge. ~50+ PR open (drafts, sécurité RLS actives). PR #4 vérifiée intacte. Migrations avancées. Comparaison à cycle 2026-12-11 : main avancée, CI passée de verte à rouge sur Android, progression sur branches sécurité. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent sur SHA `44a1286`. CI verte à l'époque.
- Cycles antérieurs : progression continue sur branches, main stable puis correctifs. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
