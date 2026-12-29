# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-29 17:08 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (figé depuis ~17 décembre)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001+ sur main ; chaîne avancée 0040-0045 sur branches draft pour A-33/A-35/A-43/A-44) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11 sur main, cycles drafts ultérieurs) :** Main figée à SHA `03c5933`. ~83 PRs ouvertes (majoritairement drafts, empilées pour sécurité RLS, budgets IA, isolation). Activité intense d'agents (OpenHands, etc.) sur branches pour A-43 (identité AI membership), A-44 (budget quotidien IA opposable BUYER/SELLER via 0045), A-49 (CI path), etc. CI Monty CI souvent en échec sur main (Android instrumented rouge récurrent, B-003 secret Firebase). Web CRM Validation verte sur branches récentes. Issue #74 (certification CI PostgreSQL/RLS) et #93 (plan fiabilisation site web) ouvertes. PR #4 Flutter intacte. Aucune fusion ni déploiement effectué. Production API potentiellement en repli mémoire (B-001 signalé dans cycles précédents).

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit (PRs sécurité). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel / En renforcement | Architecture multi-moteurs présente. Budget quotidien (A-44) en cours de fermeture sur branches (0045). Mémoire contrôlée, protection données à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0029+ sur main, 0040-0045 sur drafts (révocation démotion, rôle persisté, membership AI). Anomalies A-33/A-35/A-37 traitées en drafts. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented rouge récurrent (B-003). |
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
- `/api/v1/legal-agents/*` (agents/run, catalog — budgets IA)

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer sur main (renforcements en drafts).

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL sur main jusqu'aux versions ~0029 (0001 initial multi-tenant RLS → ...). Chaîne avancée sur branches : 0040 (demotion rank), 0041 (persisted role tenant), 0044 (AI identity membership), 0045 (agent daily spend RPC).
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé sur certaines PRs. Non toutes validées sur base vierge + production-like. Issue #74 cible certification. Tête unique à maintenir sur branches empilées.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit, Firestore rules), `web-crm-validation.yml`, `android-instrumented.yml`.
- Statut CI main : échecs récurrents Monty CI / Android instrumented (B-003). Branches web souvent vertes (backend PostgreSQL, frontend, Playwright). Vercel quota limité.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~83 PRs ouvertes, majoritairement draft et empilées.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés. Branch: migration/flutter-multiplatform-2026-11. PR #27 empilée.
- Actives notables : #147 (A-49 CI path), #145/#142 (A-44 budget IA + contrat coût portail), #133 (A-43 membership), #128 (A-33/A-35 révocation RLS), docs/all-hands cycles, master-progress drafts.
- Branches docs/master-progress-* et fix/a*-* multiples pour audits et correctifs continus.
- Aucune fusion ni suppression effectuée par ce cycle.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur branches web récentes, ex. 690+ tests, skipped limités). Tests A-43/A-44 intégration PostgreSQL réels (rôle monty_app NOSUPERUSER/NOBYPASSRLS).
- Frontend : typecheck + lint + build verts sur branches.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : échecs récurrents (B-003).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets sur main, restauration backups, Flutter, non-régression exhaustive, Android release, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcements en drafts (A-33, A-35, A-43, A-37 réserves) non fusionnés.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning / repli mémoire production (B-001).
4. Échecs CI Android instrumented récurrents (B-003) et sur branches d'intégration.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts (A-44 en cours).
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter ( à résoudre sans fusion).
10. Empilement de drafts : risque de divergence si non convergés.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (converger drafts RLS A-33/A-35/A-43/A-44 après revues) et Stripe.
3. Stabiliser CI (surtout Android instrumented B-003 et branches d'intégration ; A-49 pour path tests).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification, #93 site web).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-29 17:08 (ce cycle)** : Audit complet actualisé. SHA main `03c5933` figé. ~83 PRs open (drafts empilés). Stack RLS 0040-0045 active en drafts (#128/#133/#142/#145/#147). CI main échecs récurrents Android. Branches web vertes. PR #4 vérifiée intacte (CONFLICTING). Issues #74/#93 ouvertes. Comparaison aux cycles 2026-12-28/11 : main stable, progression sécurité sur branches, aucun merge. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte. Comparaison à cycle 2026-12-10 / 2026-12-06 : progression sur branches, main stable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte. Comparaison à audits précédents (notamment 15:10 CET). Document mis à jour. Aucune modification métier destructive. PR #4 vérifiée intacte (conflits notés). Open issues et PRs listées.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- **2026-12-04 20:05** : Cycles précédents ont mis à jour le registre (non encore fusionné sur main).
- Comparaison : Progression continue sur branches (sécurité RLS/IA), main figée. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
