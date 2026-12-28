# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-28 09:07 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (stable depuis ~2026-12-17)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING noté), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Travail sur branche dédiée.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16/17 + RLS (migrations sur main jusqu'à ~0029+, branches jusqu'à 0045) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11) :** Main stable à `03c5933`. Activité intensive All Hands (cycles documentaires 00-xxx jusqu'à 00-120). ~79 PR ouvertes (majoritairement draft), ~459 branches. Renforcements sécurité en cours sur branches : A-43 (identity/membership IA, migration 0044), A-44 (plafond quotidien IA opposable BUYER/SELLER, migration 0045 + 17 tests). CI backend souvent verte (ex. 690 tests OK). Problèmes Android récurrents (injection google-services / B-003). Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés ne sont pas démontrés de manière reproductible sur le SHA candidat. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit (PRs sécurité). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel / En renforcement | Architecture multi-moteurs présente. A-43/A-44 (identity + plafond quotidien opposable) testés sur branches (17+ tests PostgreSQL réels). Mémoire contrôlée, protection données, gestion coûts à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0029+ (branches 0045). PRs sécurité ouvertes. Tests d'isolation A/B requis. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented et injection google-services à finaliser (B-003). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer sur SHA candidat.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL sur main jusqu'à ~0029 (branches jusqu'à 0045 : A-43 identity gate, A-44 daily spend RPC SECURITY DEFINER, etc.).
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé sur certaines PRs. Non toutes validées sur base vierge + production-like. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit, Firestore rules), `web-crm-validation.yml`, `android-instrumented.yml`.
- Statut CI main : backend souvent verte. Android instrumented / google-services souvent rouge. Vercel quota limité.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~79 PRs ouvertes, majoritairement draft (All Hands + agents).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés. Branch: migration/flutter-multiplatform-2026-11.
- Actives notables : A-43 (#133 et empilées), A-44 (#142), nombreuses docs/all-hands-cycle-*, sécurité RLS, CRM, etc.
- Branches docs/master-progress-* et agent/* multiples pour audits continus.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main et branches récentes, ex. 556 à 690 tests).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : à surveiller (B-003).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets sur SHA main, restauration backups, Flutter, non-régression exhaustive, Android release, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (A-43/A-44).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents et sur branches d'intégration (B-003 google-services).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts (en cours via A-43/A-44).
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter (à résoudre sans fusion).
10. Main non protégée (B-002).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented et branches d'intégration).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification, A-43/A-44 revues 08/09).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-28 09:07 (ce cycle)** : Audit complet actualisé. SHA main `03c5933` (stable). ~79 PR open (drafts). Activité All Hands intensive (cycles 00-120). A-43/A-44 en cours sur branches avec tests PostgreSQL réels (690 tests OK sur certains SHA). PR #4 vérifiée intacte (CONFLICTING). Issue #74/#93/#87 ouvertes. Comparaison à cycle 2026-12-11 : progression sur branches sécurité/IA, main stable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
