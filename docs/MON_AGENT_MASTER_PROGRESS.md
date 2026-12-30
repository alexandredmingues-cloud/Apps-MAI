# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-30 21:04 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (commit 2026-12-17 : fix Sentry télémétrie non bloquante au démarrage API)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (mergeable_state: dirty, conflits), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Travail sur branche dédiée `docs/master-progress-cycle-2026-12-30-2100-grok47`.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient. Unit tests verts en CI ; Release gardé par secrets.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0039 visibles dans alembic/versions sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet. Tests unitaires/intégration avec rôle applicatif `monty_app` NOSUPERUSER/NOBYPASSRLS.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK. Typecheck/lint/build en CI.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : draft, mergeable_state dirty (conflits avec main). Branch: migration/flutter-multiplatform-2026-11. Head SHA aed6a55, base main ancienne.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933` (17 déc., fix Sentry). Migrations jusqu'à 0039 (public leads, CRM criteria, RLS hardening, etc.). Nombreuses PRs draft ouvertes (~84 total, majoritairement agents OpenHands/All-Hands sur A-44 coûts IA portail, kill-switch, CI collecte tests, A-49 chemin applicatif). Issue #74 (certification CI PostgreSQL/RLS/ARQ/Firebase) toujours ouverte. PR #4 Flutter intacte (dirty). Aucune fusion ni déploiement effectué par ce cycle.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés ne sont pas démontrés de manière reproductible sur main. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus sur main)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit (PRs historiques). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés (migration 0030+), matching. Tests unitaires + API. Persistance démontrée sur branches. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Renforcement coûts/kill-switch/confidentialité portail en cours sur branches draft (A-44). |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039. PRs sécurité ouvertes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented à finaliser. Release dépend de secrets. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans migrations 0038/0039. |

## 3. API et routes principales (FastAPI v1)

Fichiers routers présents dans `monty-saas/backend/app/api/v1/` :
- billing_router.py, crm_router.py, interconnect_router.py, legal_agents_router.py, marketplace_router.py, mobile_releases_router.py, monty_ai_router.py, news_router.py, notaries_rnic_router.py, portfolio_router.py, price_index_router.py, router.py, deps.py

Routes principales : `/api/v1/auth/*`, `/api/v1/crm/*`, `/api/v1/billing/*`, `/api/v1/marketplace/*`, `/api/v1/portfolio/*`, `/api/v1/monty-ai/*`, `/api/v1/notaries-rnic/*`, `/api/v1/news/*`, `/api/v1/price-index/*`, `/api/v1/mobile-releases/*`, `/api/v1/interconnect/*`, `/api/v1/legal-agents/*` (agents IA avec coûts/kill-switch).

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer. CI monte `monty_app` pour tests RLS.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL jusqu'à 0039 sur main (0001 initial multi-tenant RLS → 0029 DVF geospatial → 0030 CRM criteria → 0038/0039 public leads, RLS hardening, signed context, etc.). Fichiers .py/.sql dans alembic/versions.
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js via npm test).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like. Issue #74 cible certification. CI provisionne rôle applicatif et teste persistence.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests avec Postgres 16 + rôle monty_app, frontend typecheck/lint/build, Android unit + release-guard, Firestore rules). Autres : android-instrumented.yml, web-crm-validation.yml.
- Statut CI main : structure solide (least-privilege role, no || true). Android instrumented à surveiller. Vercel quota limité. Nombreuses branches docs/ et agents.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI/Sentry, etc. (requirements.txt). Sentry épinglé.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée. Code scanning alerts non disponibles (404).

## 7. Branches et PRs

- ~84 PRs ouvertes, majoritairement draft (agents OpenHands sur A-44 coûts IA, kill-switch confidentialité, CI collecte tests A-43/A-44 ; #86 config multi-agents ; etc.).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state: dirty. Branch: migration/flutter-multiplatform-2026-11.
- Branches docs/master-progress-* multiples pour audits continus (y compris ce cycle).
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest discover + tests ciblés avec TEST_DATABASE_URL et rôle monty_app (verts sur main selon commits ; branches agents rapportent 700+ tests OK).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : à surveiller. Release : conditionnel secrets.
- Playwright E2E : verts sur branches CRM historiques.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter parité, non-régression exhaustive, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents et sur branches d'intégration.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts (renforcements A-44 en draft).
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter ( à résoudre sans fusion).
10. Nombreuses PRs draft agents non fusionnées — risque de divergence.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented et collecte tests applicatifs).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.
10. Auditer et prioriser fusion sélective des PRs agents (A-44 etc.) après revue.

## 11. Historique des notes

- **2026-12-30 21:04 (ce cycle)** : Audit complet actualisé sur main SHA `03c5933`. Migrations à 0039. PR #4 vérifiée intacte (draft, dirty). ~84 PRs open (drafts agents OpenHands A-44/A-49). Document mis à jour sur branche dédiée. Comparaison à cycle 2026-12-11 : main avancée, activité agents intense sur coûts IA, aucune fusion. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- Comparaison : Progression continue sur branches et main stable. Flutter #4 préservée. Activité multi-agents documentée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
