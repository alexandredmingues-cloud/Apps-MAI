# MON-AGENT MASTER PROGRESS

**Document centralisé de pilotage — Audit, corrections et amélioration continue**

- **Dépôt** : `alexandredmingues-cloud/Apps-MAI`
- **Branche de référence** : `main` @ `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea` (Merge PR #40: Firebase/RLS convergence hardening)
- **Date de cet audit** : 2026-12-01
- **Agent** : Grok (xAI) — mission autonome permanente
- **PR #4 Flutter** : ouverte, en brouillon, non fusionnée (confirmé). Branche `migration/flutter-multiplatform-2026-11`.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active, Portugal prêt) :

- **Android** (`app/`) : Jetpack Compose, Room, Firebase Auth/Firestore/App Check/AI Logic, Google Sign-In, client SaaS.
- **Backend SaaS** (`monty-saas/backend/`) : FastAPI, PostgreSQL + RLS (migrations 0001 à 0027+), Redis, Stripe, stockage objet, AI multi-fournisseurs, DVF, DPE ADEME, Price Index, etc.
- **Frontend Web** (`monty-saas/frontend/`) : Next.js 15 / React 19, i18n, espace pro + portail public.
- **Flutter** : migration progressive en cours uniquement dans PR #4 (et PR empilées #27/#51), non présente sur `main`. Kotlin/Firebase/Room conservés.

De nombreux audits et correctifs précédents (branches `agent/*`, `fix/*`, `docs/*`, PRs ouvertes) ont déjà traité des sujets P0/P1 (RLS, persistance, fail-fast production, lint, Firebase stub, etc.).

## 2. Inventaire des fonctionnalités (statut vérifié sur main)

| Domaine | Fonctionnalité | Statut | Notes / Preuves |
|---------|----------------|--------|-----------------|
| Auth & Multi-tenant | Auth Firebase exchange, JWT, RLS multi-agences | Partiellement fonctionnelle / Sécurisée | Migrations RLS avancées (0020–0027), tests présents, isolation documentée. Secrets et Firebase réel non vérifiés ici. |
| CRM | Contacts, acquéreurs, vendeurs, Kanban, historique | Partiellement fonctionnelle | Code présent (crm_router, domain/crm_service, Android local Room + SaaS). Tests backend existent. Persistance multi-agences à confirmer en conditions réelles. |
| Immobilier | Estimations DVF, DPE, cadastre/urbanisme, mandats | Partiellement fonctionnelle | Services DVF, ADEME, UrbanismCadastreService présents. Données réelles dépendent d'APIs externes. |
| Marketplace & Annonces | Listings, feeds autorisés, matching | Présente | marketplace_router, authorized_feeds. |
| Portfolio & Transactions | Visites, offres, pipeline | Présente | portfolio_router. |
| Billing & Stripe | Checkout, webhooks, abonnements, packs | Partiellement fonctionnelle | Code présent, webhooks documentés. Non testé en production ici. |
| AI | Monty AI Core multi-moteurs, chatbot | Partiellement fonctionnelle | monty_ai_router, domain/monty_ai_core. Coûts et mémoire à surveiller. |
| Documents & Copropriété | Vault documents, RNIC, notaires | Présente | notaries_rnic_router, SellerDocumentVault. |
| Mobile Android | Parcours complets Compose | Fonctionnelle (code) | Large codebase UI (advisor, buyer, seller, auth). Tests unitaires CI. |
| Web Next.js | Portail + espace pro | Fonctionnelle (build) | Typecheck + lint + build dans CI. |
| Flutter | Migration multiplateforme | Absente sur main / En cours dans PR #4 | Squelette + premiers tests. Parité métier non atteinte. PR reste draft. |
| Observabilité & Ops | Health, rate limiting, backups | Partielle | Health endpoint, Redis rate limiter, docs OPS_BACKUP_ROLLBACK. |

**Légende** : Ne pas considérer une fonctionnalité opérationnelle uniquement parce que le code existe. Les statuts "Fonctionnelle et testée" nécessitent preuves d'exécution reproductibles (local/CI/recette).

## 3. API et routes principales

Préfixe `/api/v1`. Routers inclus :
- news, crm, marketplace, billing, legal_agents, portfolio, notaries_rnic, interconnect, monty_ai, mobile_releases, price_index.
- Plus routes dans `router.py` (auth, health, etc.).

## 4. Modèles de données & Migrations

- Alembic : nombreuses révisions (0001 initial multi-tenant RLS → 0027+ auth session, mobile object key, etc.).
- Tables multi-tenant avec politiques RLS `tenant_isolation_*`, FORCE RLS sur certaines.
- Dual audience, multi-country, DVF cache, portfolio, AI, etc.
- Firestore : collections users, agencies, contacts, properties, etc. (règles dans `firestore.rules`).

## 5. Interfaces & Workflows

- Android : Compose screens (Auth, AdvisorDashboard, BuyerPortal, Seller, Map/Urbanism, etc.).
- Web : App router Next.js (annonces, pro, mon-compte, simulateurs, etc.).
- CI : `.github/workflows/monty-ci.yml` — backend (Postgres 16 + unittest), Firestore rules, frontend (typecheck/lint/build), Android unit tests.
- Aucun `|| true` masquant d'erreurs dans le workflow actuel.

## 6. Dépendances

- Backend : FastAPI 0.115.6, SQLAlchemy 2.0.36, Alembic 1.14.0, Stripe, OpenAI, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, ESLint 8, Tailwind.
- Android : Gradle, Firebase plugins (google-services.json non versionné).

## 7. Branches & PR

- `main` à jour avec merge récent.
- Nombreuses branches d'audit/fix/docs (agent/*, fix/*, docs/master-progress-*).
- PRs ouvertes notables :
  - #4 (Flutter, draft, obligatoire rester ouverte).
  - #58, #56, #59, #60 (intégration, hardening, migration Supabase, RLS secret — toutes draft ou en cours).
- Ne jamais fusionner sans validation indépendante.

## 8. Tests & Résultats CI

- Backend : large suite unittest (centaines de tests selon rapports précédents : 370+ OK sur certaines branches).
- Frontend : typecheck + lint + production build.
- Android : unit tests JVM + instrumented (selon PRs).
- Firestore rules tests.
- Résultats récents (d'après Actions) : succès sur certaines PRs, échecs Android liés à mismatch Firebase project_id / secrets dans d'autres.
- **Non inventés** : les chiffres précis de runs CI doivent être re-vérifiés à chaque itération.

## 9. Modules Flutter & Kotlin

- Kotlin : référence fonctionnelle complète (CRM, DVF, IA, espaces vendeur/acquéreur, sécurité, etc.).
- Flutter : uniquement dans PR #4 / branches associées. Pas de remplacement tant que parité non démontrée.

## 10. Bugs ouverts / Risques prioritaires

1. **Secrets & Config production** : Firebase project_id mismatch dans CI Android de certaines PRs ; secrets Supabase/DB non disponibles pour tests réels.
2. **Isolation multi-agences** : RLS avancé mais à re-prouver après chaque changement (tests dédiés existent).
3. **Stripe webhooks** : logique présente, à auditer pour idempotence et effets métier.
4. **Persistance CRM** : Room + Postgres ; tests de reconnexion existent sur branches.
5. **Vulnérabilités dépendances** : à scanner (npm audit, pip-audit).
6. **Migration Flutter** : rester draft ; ne pas perdre parité.
7. **CI Android** : échecs de configuration Firebase sur certaines branches d'intégration.

## 11. Correctifs réalisés (historiques)

Voir branches `fix/*` et PRs #56/#58 etc. : fail-fast production storage/DB, RLS hardening, lint bloquant, suppression données fictives, etc. Détails dans `docs/agent-reports/`.

## 12. Tests exécutés dans cette session

- Clone réussi de `main`.
- Inspection structure, migrations, routers, workflows.
- Aucun test d'exécution complet lancé encore (environnement sandbox limité ; Postgres non démarré ici).
- Commande type future : `cd monty-saas/backend && python -m unittest discover -s tests -v` (nécessite Postgres).

## 13. Prochaines priorités (ordre)

1. Résoudre échecs CI restants (surtout Android Firebase config — nécessite intervention humaine sur secrets).
2. Corriger/auditer ESLint/TS si régressions.
3. Auditer migrations PostgreSQL restantes et RLS.
4. Sécuriser isolation multi-agences (tests).
5. Auditer Stripe + webhooks.
6. Vérifier persistance CRM.
7. Finaliser tests Android Release.
8. Scanner dépendances vulnérables.
9. Config production (docs).
10. Améliorer CRM (Kanban, relances, etc.) de façon isolée et testée.

## 14. Historique des notes

- 2026-12-01 : Audit initial complet sur clone de main. Création de ce registre. Confirmation PR #4 draft. Inventaire basé sur structure réelle + rapports agents précédents. Aucune modification destructive. Aucune fusion.

**Règle** : Ne jamais déclarer 100 %. Comparer chaque audit au précédent. Travailler sur branches dédiées + PRs auditables. Préserver l'existant. Sécuriser > Stabiliser > Corriger > Tester > Améliorer.

---

*Document vivant. Mis à jour après chaque cycle AUDITER → PRIORISER → CORRIGER → TESTER.*
