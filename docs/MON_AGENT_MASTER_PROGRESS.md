# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-25 18:07 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient. Conservé.
- **Backend SaaS** : FastAPI + PostgreSQL (RLS, migrations jusqu’à ~0039 sur main, branches jusqu’à 0042) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Workflow dédié existant. Parité métier non démontrée.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933` (correctif Sentry B-008). Nombreuses PR draft ouvertes focalisées sur le durcissement RLS multi-agences (sondes, politiques utilisateur-scopées Monty AI, révocation de rang après rétrogradation). CI : échecs récurrents Android Instrumented et certains runs Monty CI ; Web CRM Validation verte sur PR sécurité récentes. Aucune fusion ni déploiement effectués.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit actif (PRs RLS). |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests API + Playwright partiels. Relances / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture présente. Isolation utilisateur en cours de fermeture (PR #129 / 0042). |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services + PR #90 (IGN réel). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | PRs sécurité actives avec tests et mutations. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft. Parité non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts. Instrumented échecs récurrents. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches. |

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
- `/api/v1/geo/*` (parcel-context, etc.)

Statut : code présent, tests partiels, isolation multi-agences en cours de durcissement.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu’à ~0039 sur main ; branches jusqu’à 0042 (Monty AI user-scoped).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend (pro + public).
- Workflows : `monty-ci.yml`, `android-instrumented.yml`, `web-crm-validation.yml`, Flutter multiplatform, etc.
- Statut CI : échecs Android instrumented récurrents ; Monty CI variable ; Web CRM verte sur branches sécurité récentes.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI/Sentry, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot).

## 7. Branches et PRs

- Nombreuses PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**.
- Actives notables sécurité RLS : #129, #128, #127, #126, #124, #123, #120, #119.
- Autres : #90 (cadastre/urbanisme), docs/all-hands, CI, etc.
- Branches docs/master-progress-* multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest/pytest (verts sur branches sécurité récentes, 500+ tests).
- Frontend : typecheck + lint + build.
- Firestore rules : tests emulator.
- Android unit : verts. Instrumented : échecs récurrents.
- Playwright E2E : verts sur branches concernées.
- Manquants / partiels : tests de charge, sécurité multi-agences exhaustifs, restauration backups, Flutter, non-régression exhaustive, Android release, ARQ restart complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement actif en cours.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production.
4. Échecs CI Android instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Conflits éventuels sur PR #4 Flutter (sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l’existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.

## 11. Historique des notes

- **2026-12-25 18:07 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. CI : échecs Android instrumented et Monty CI variables ; Web CRM verte sur PR RLS récentes. Nombreuses PR draft sécurité RLS (0042 user-scoped Monty AI, révocation de rang, sondes). PR #4 vérifiée intacte. Comparaison à cycle 2026-12-11 : progression sécurité sur branches, main stable. Document mis à jour. Aucune modification métier.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. 42 PRs open. PR #4 intacte avec conflits.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l’audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
