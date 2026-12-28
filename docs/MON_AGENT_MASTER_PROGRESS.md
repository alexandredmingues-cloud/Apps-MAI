# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-28 11:04 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (2026-12-17)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (mergeable_state=dirty), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL (RLS, migrations 0001 à **0039** sur main) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : dirty / conflits avec main. Branches empilées (ex. PR #27, #51).

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933`. Migrations sur main jusqu'à 0039 (neutral public lead assignment). Nombreuses branches et PRs d'audit All-Hands (cycles 00-xxx jusqu'à 00-120). Travaux de sécurité IA (A-43, A-44) sur branches empilées non fusionnées (plafond budget quotidien opposable, etc.). ~79 PRs ouvertes (majoritairement drafts). Issues ouvertes notables : #93 (plan fiabilisation site web P0-P3), #87 (configuration All-Hands). Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés ne sont pas démontrés de manière reproductible sur le SHA main. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant renforcée sur branches. Non vérifié E2E multi-agences complet sur main. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés, matching amélioré. Tests unitaires + API + Playwright sur branches. Relances auto / Kanban E2E navigateur incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. A-44 (plafond quotidien opposable BUYER/SELLER) implémenté et testé sur branche (migration 0045, 17 tests, suite 690 OK), non fusionné. Mémoire contrôlée, protection données à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS jusqu'à 0039 sur main. Travaux All-Hands (A-43 etc.) sur branches. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (dirty). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts (stub google-services). Instrumented / Release signé à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (opt-in, file neutre) sur main (migrations 0038/0039). |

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
- `/api/v1/legal-agents/*` (incl. agents autonomes avec budget)

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer sur main.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à **0039** sur main (0001 initial multi-tenant RLS → 0039 neutral public lead assignment). Nombreux fichiers SQL + wrappers Alembic.
- Sur branches empilées : jusqu'à 0045 (agent daily spend RPC pour A-44).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes et testées en CI (PostgreSQL 16). Non toutes validées sur base vierge production-like en continu. Issue #74 et #93 ciblent certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests PostgreSQL, frontend lint/typecheck/build, Android unit + release-guard, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : à re-vérifier sur SHA exact `03c5933`. Branches docs et All-Hands ont CI partielle (souvent Vercel Preview). Android instrumented récurrent à surveiller.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~79 PRs ouvertes, majoritairement draft (All-Hands cycles, audits, correctifs empilés).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state=dirty. Branch: migration/flutter-multiplatform-2026-11. Base ancienne.
- PRs notables récentes : #142 (A-44 budget IA, draft, base #133), #143 (docs cycle 00-120), nombreuses docs/all-hands-cycle-*.
- Branches docs/master-progress-* et agent/* multiples.
- Aucune fusion ni suppression effectuée par ce cycle.

## 8. Tests et résultats

- Backend : unittest sur CI (verts sur main et branches récentes ; ex. 690 tests OK sur branche A-44 avec PostgreSQL 17).
- Frontend : typecheck + lint + build verts sur branches validées.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented / Release : à surveiller (secrets requis pour Release).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences exhaustifs sur main, restauration backups, Flutter parité, non-régression exhaustive, ARQ restart réel.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours sur branches.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration sur main.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts (A-44 adresse le plafond portail).
8. Grants excessifs potentiels dans workflows CI.
9. Conflits sur PR #4 Flutter ( à résoudre sans fusion).
10. Branches empilées non revues (revues 08/09 demandées pour A-43/A-44).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented et Release).
4. Corriger bugs ouverts avec tests reproductibles (priorité issues #93, #74, #87).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.
10. Revue indépendante des correctifs A-43/A-44 avant toute fusion.

## 11. Historique des notes

- **2026-12-28 11:04 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. Migrations head 0039 sur main. ~79 PRs open (drafts majoritaires). PR #4 vérifiée intacte (dirty). All-Hands actif avec A-44 (plafond IA) testé mais non fusionné. Comparaison à cycle 2026-12-11 : progression sur branches empilées, main stable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA main `44a1286`. Migrations à 0029. 42 PRs.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
