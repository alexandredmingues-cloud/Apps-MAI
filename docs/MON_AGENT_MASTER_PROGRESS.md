# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-18 10:06 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (dirty/conflicts), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS + Redis + Stripe + Monty AI Core + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée, mergeable_state: dirty — conflits avec main). Kotlin/Firebase/Room conservés. Contrainte absolue respectée.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933`. Nombreuses PRs draft ouvertes (ex. #114 auth fail-closed, #113 readiness 503, #90 cadastre IGN, etc.). Issues ouvertes dont #93 (plan fiabilisation site web P0-P3), #87 (all-hands agents), #74 (certification CI). CI workflows présents (monty-ci.yml couvre backend+Postgres, frontend, Firestore, Android unit/release-guard). Aucune fusion ni déploiement effectué.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration, Android Release signés manquantes. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase | Partiellement fonctionnel | Correctifs en cours (PR #114 fail-closed optional tenant). Isolation à confirmer. |
| CRM (contacts, acquéreurs, vendeurs, matching, Kanban) | Partiellement fonctionnel | Code + tests partiels. Persistance PostgreSQL démontrée sur branches. E2E navigateur incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. |
| Billing / Stripe | Partiellement fonctionnel / À auditer | Webhooks à sécuriser (signature, idempotence). |
| Monty AI Core | Partiellement fonctionnel | Multi-fournisseurs présent. Garde-fous à renforcer. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Services présents. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | PR #90 en cours (IGN). |
| Multi-agences isolation (RLS + Firebase) | Partiellement fonctionnel / En renforcement | Migrations RLS, règles Firestore. Tests isolation prioritaires. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (dirty). Parité non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts. Release dépend secrets. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur CI avec RLS. |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`, `/api/v1/crm/*`, `/api/v1/billing/*`, `/api/v1/marketplace/*`, `/api/v1/portfolio/*`, `/api/v1/monty-ai/*`, `/api/v1/notaries-rnic/*`, `/api/v1/price-index/*`, `/api/v1/geo/*` (cadastre), etc.

Statut : code présent, tests partiels. Isolation multi-agences à prouver.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations Alembic + RLS. CI prouve persistence et RLS avec rôle app.
- Firestore : règles + tests emulator.
- Room Android : entities locales.

## 5. Interfaces & Workflows

- Android Compose, Next.js, workflows `.github/workflows/monty-ci.yml` (backend tests Postgres, frontend lint/typecheck/build, Android, Firestore).
- CI main : à vérifier par runs récents (non inventés).

## 6. Dépendances

- Backend, Frontend, Android. Audit vulnérabilités (pip-audit, npm audit) prioritaire — non inventé.

## 7. Branches et PRs

- Nombreuses branches docs/all-hands-* et agent/* .
- **PR #4 Flutter** : ouverte, draft, non fusionnée, mergeable_state: dirty — **INTACTE**. 
- PRs notables ouvertes/draft : #114 (auth), #113 (readiness), #90 (cadastre), #118 etc. (docs cycles).
- Aucune fusion ni suppression.

## 8. Tests et résultats

- Backend : unittest + Postgres RLS en CI.
- Frontend : lint/typecheck/build.
- Firestore rules, Android unit.
- Manquants : E2E multi-agences complets, charge, restauration, Flutter parité, Android release signé systématique.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase + tenant).
2. Stripe webhooks.
3. Configuration production / secrets.
4. Échecs CI Android récurrents.
5. Dépendances vulnérables.
6. Protection données IA.
7. Conflits PR #4 (sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI.
4. Corriger bugs avec tests reproductibles (issues #93, #74, #87).
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre.

## 11. Historique des notes

- **2026-12-18 10:06 (ce cycle)** : Audit actualisé sur main `03c5933`. PR #4 vérifiée intacte (draft, dirty). PRs récentes #114/#113/#90 notées. Issues #93/#87/#74 ouvertes. Comparaison à 2026-12-11 : progression sur branches/docs, main avancée. Aucune modification métier. Document mis à jour.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. 42 PRs, CI verte, PR #4 CONFLICTING.
- Cycles antérieurs : progression continue, Flutter préservée.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
