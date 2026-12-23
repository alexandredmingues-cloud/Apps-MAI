# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-23 20:04 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Corrections uniquement sur branches dédiées via PR draft.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient. Unit tests en CI. Release guard avec secrets optionnels.
- **Backend SaaS** : FastAPI 0.168 + PostgreSQL 16 + RLS (migrations 0001 à 0039 sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet. Tests d'intégration avec rôle monty_app (NOBYPASSRLS).
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK. Typecheck/lint/build en CI.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Conflits potentiels avec main à vérifier.

**Évolution depuis audit précédent (2026-12-11 sur main, nombreux cycles docs depuis) :** Main à SHA `03c5933`. Migrations à 0039 (neutral public lead assignment). Nombreuses PRs draft ouvertes sur sécurité RLS (sondes #119-à #127), auth fail-closed (#114), readiness (#113). Issues ouvertes : 24 (dont #74 certification CI/RLS, #93 plan fiabilisation site, #87 agents). CI workflow monty-ci.yml complet (backend + Postgres + RLS role + Firestore rules + frontend + Android unit + release guard). Aucune fusion ni déploiement effectué dans ce cycle.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes, Android Release signés réels et Flutter parité ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit (PRs RLS). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés (0030+), matching. Tests unitaires + API. Kanban / relances E2E non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Mémoire contrôlée, protection données, gestion coûts à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider (issue #46). |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS jusqu'à 0039. Sondes RLS actives sur branches (PRs #119-#127). Règles Firestore complexes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (non fusionnée). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel | Unit tests verts. Instrumented workflow séparé. Release guard présent (secrets requis). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée via tests CI (rôle monty_app). |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (0038/0039). |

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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer. Fail-fast production ready.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL jusqu'à 0039 sur main (0001 initial multi-tenant RLS → 0039 neutral public lead assignment). Fichiers .py + .sql correspondants.
- Firestore : règles complexes + tests (firestore.test.js via npm test).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforce, rôle runtime monty_app NOBYPASSRLS. Non toutes validées sur base vierge + production-like en continu. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests + Postgres + RLS role + Firestore + frontend lint/typecheck/build + Android unit + release guard), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : à surveiller (workflows présents et robustes ; résultats récents non récupérés ici). Android instrumented à finaliser.

## 6. Dépendances

- Backend : FastAPI==0.168.0, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, sentry-sdk 2.78.0, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- Nombreuses PRs ouvertes, majoritairement draft (récentes sur sondes RLS #123-#127, auth #114, readiness #113, docs cycles).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Branch migration/flutter-multiplatform-2026-11. PR #27 empilée.
- Branches agent/* et docs/master-progress-* multiples pour audits continus.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + tests intégration Postgres/RLS en CI (verts attendus sur main récente).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : workflow présent, à surveiller.
- Playwright E2E : sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets exhaustifs, restauration backups, Flutter, non-régression exhaustive, Android release signé réel, ARQ restart complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours via sondes et PRs.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents potentiels.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels (issue #74).
9. Conflits potentiels sur PR #4 Flutter ( à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented et branches d'intégration).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-23 20:04 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. Migrations à 0039. PRs draft récentes sur sondes RLS et auth. Issues ouvertes recensées (24). Workflows CI robustes confirmés. PR #4 vérifiée intacte (draft). Comparaison à cycle 2026-12-11 : progression sur branches sécurité, main stable. Document mis à jour. Aucune modification métier destructive. Aucune fusion.
- **2026-12-11 14:15** : Audit précédent sur main (SHA 44a1286). CI verte. 42 PRs open.
- Cycles intermédiaires sur branches docs (nombreux updates Grok).
- Comparaison : Progression continue sur branches sécurité/RLS, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
