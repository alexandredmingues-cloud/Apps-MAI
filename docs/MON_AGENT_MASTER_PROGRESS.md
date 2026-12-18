# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-18 14:10 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés, mergeable_state: dirty), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : CONFLICTING / dirty. Aucun code Flutter sur main.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933`. Nombre de PRs ouvertes : ~55 (majoritairement draft, nombreuses cycles all-hands documentaires). PRs notables récentes (18/12) : #114 (fix auth: Bearer invalide ne retombe plus en anonyme, fail-closed sur get_optional_tenant, 7 routes), #113 (health/ready renvoie 503 en production non prête), multiples docs all-hands cycles 00-38. CI Android instrumented toujours rouge (B-003). Production health indique database_configured=false / in_memory_fallback (B-001). Aucune fusion ni déploiement effectué. PR #4 intacte.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes, Android Release signés et CI verte intégrale ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel / En renforcement | Correctif fail-closed en PR #114 (draft). Isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS. PRs sécurité ouvertes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented rouge (B-003). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans PRs antérieures. |
| Health / Readiness probes | Partiellement fonctionnel / Correctif en PR | PR #113 force 503 en prod non prête. Production actuelle degraded / in-memory. |

## 3. API et routes principales (FastAPI v1)

Présentes sur main (monty-saas/backend/app/api/v1/) :
- billing_router.py, crm_router.py, interconnect_router.py, legal_agents_router.py, marketplace_router.py, mobile_releases_router.py, monty_ai_router.py, news_router.py, notaries_rnic_router.py, portfolio_router.py, price_index_router.py, router.py, deps.py

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer. Correctifs auth en PR draft.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL sur main (RLS, signed context, etc.).
- Firestore : règles complexes + tests (firestore.test.js).
- Room Android : entities locales.
- Statut : migrations présentes. Non toutes validées sur base vierge + production-like. Issue #74 cible certification. Production actuelle sans DB configurée (B-001).

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : monty-ci.yml, android-instrumented.yml, web-crm-validation.yml.
- Statut CI main : Android instrumented rouge récurrent. Autres checks variables selon branches. Vercel preview actif.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit). Aucune vulnérabilité inventée. sentry-sdk mis à jour sur main (B-008).

## 7. Branches et PRs

- ~55 PRs ouvertes, majoritairement draft (cycles all-hands documentaires + fixes sécurité).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main (mergeable_state: dirty). Branch: migration/flutter-multiplatform-2026-11. Base ancienne.
- Actives notables récentes : #114 (auth fail-closed), #113 (readiness 503), #116-118 (docs all-hands 00-38 corrections).
- Branches docs/master-progress-* et all-hands multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest (ex. 566 tests OK skipped=164 sur têtes de PR récentes).
- Frontend : typecheck + lint + build.
- Firestore rules : tests emulator.
- Android unit : verts. Instrumented : rouges (B-003).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter, non-régression exhaustive, Android release, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (PR #114).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning (B-001 : prod sans DB).
4. Échecs CI Android instrumented récurrents (B-003).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter ( à résoudre sans fusion).
10. Downgrade silencieux auth (corrigé en PR #114 draft).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe. Auditer/merger (sans fusion auto) les correctifs P0 comme #114.
3. Stabiliser CI (surtout Android instrumented B-003 et branches d'intégration).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification, B-001 config prod).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-18 14:10 (ce cycle)** : Audit actualisé. SHA main `03c5933`. ~55 PRs open (drafts, nombreux all-hands). PR #114 (auth fail-closed) et #113 (readiness) en draft. Android CI rouge (B-003). Prod degraded (B-001). PR #4 vérifiée intacte (dirty). Comparaison à cycle 2026-12-11 : progression sur branches sécurité/docs, main avancée, problèmes CI/prod persistants. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- Comparaison : Progression continue sur branches (sécurité auth, docs), main stable mais CI Android et config prod à traiter. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
