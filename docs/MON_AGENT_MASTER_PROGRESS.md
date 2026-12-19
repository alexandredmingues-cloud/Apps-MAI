# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-19 21:15 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (fix(backend): la télémétrie Sentry ne peut plus empêcher le démarrage de l API (B-008))  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING avec main), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0039 sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING. Aucune modification apportée.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933`. Migrations à 0039 (neutral public lead assignment). Nombreuses PRs draft ouvertes (57+), principalement générées par agents (OpenHands etc.). Issues ouvertes prioritaires : #93 (plan fiabilisation site), #87 (all hands agents), #74 (certification CI/RLS/Firebase/ARQ). CI main récente en échec sur Android unit (injection google-services) et instrumented. Backend/Frontend/Firestore verts sur dernier run analysé. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés non démontrés de manière reproductible exhaustive. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit continu (PRs récentes #119/#120 RLS). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching. Tests unitaires + API + Playwright sur branches. Relances auto / Kanban E2E navigateur incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py. Signature, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider (issue #46). |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore (993+ lignes). Migrations RLS à 0039. PRs #119/#120 pour inventaire exhaustif et détection policies permissives. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts (sauf injection secrets). Instrumented souvent rouge. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches. |
| Public leads / Neutral queue | Partiellement fonctionnel | Migrations 0038/0039. |

## 3. API et routes principales (FastAPI v1)

Routers : auth, crm, billing, marketplace, portfolio, monty-ai, notaries-rnic, news, price-index, mobile-releases, interconnect, legal-agents.

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer exhaustivement.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à 0039 sur main (33 fichiers versions). RLS force + policies, signed context, role hardening, public leads, etc.
- Firestore : règles complexes + tests (firestore.test.js).
- Room Android : entities locales.
- Statut : migrations présentes. Issue #74 cible certification CI/PostgreSQL/RLS/Firebase/ARQ. PRs récentes renforcent inventaire.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend (pro + public).
- Workflows GitHub : monty-ci.yml (backend, frontend, Android unit, Firestore), web-crm-validation.yml, android-instrumented.yml.
- Statut CI main : échecs récents sur Android unit (google-services injection) et instrumented. Backend/Frontend/Firestore OK.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc. (requirements.txt). pip-audit local sans output de vulns critiques noté.
- Frontend : Next 15.5+, React 19. npm audit --omit=dev : 0 vulnérabilités.
- Android : Compose, Room, Firebase.
- À surveiller en continu.

## 7. Branches et PRs

- Nombreuses PRs ouvertes (57+), majoritairement draft (agents OpenHands).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main (CONFLICTING). Branch: migration/flutter-multiplatform-2026-11.
- Récentes notables : #120 (fix test RLS permissive), #119 (inventaire exhaustif RLS + fix init_db_roles.sql), docs cycles all-hands.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest (566 tests sur branches récentes, skips pour DB/Redis locaux). CI verts.
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts sauf job injection secrets. Instrumented : rouge récurrent.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets exhaustifs, restauration backups, Flutter, non-régression exhaustive, Android release signé, ARQ restart réel.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (PRs #119/#120).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning / google-services CI.
4. Échecs CI Android instrumented et unit (secrets) récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles (surveillance continue).
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels (corrigé partiellement dans #119).
9. Conflits sur PR #4 Flutter (à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (continuer inventaire RLS, policies) et Stripe.
3. Stabiliser CI (résoudre échecs Android unit/instrumented, secrets management).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification, #93 site).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-19 21:15 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. Migrations à 0039. CI main récente en échec Android. 57+ PRs open (drafts agents). PR #4 vérifiée intacte (CONFLICTING). Issues #93/#87/#74 ouvertes. Comparaison à cycle 2026-12-11 : progression migrations et PRs sécurité RLS. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. Migrations à 0029. 42 PRs.
- Cycles antérieurs documentés.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
