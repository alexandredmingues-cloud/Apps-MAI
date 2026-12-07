# MON-AGENT MASTER PROGRESS

**Date de l'audit :** 2026-12-07 22:05 CET  
**SHA main :** 2b982ecc70a1844a4eb93dfc57726e9de31bc4ea  
**Branche de travail :** docs/master-progress-continuous-grok-2026-12-07-v1 (à créer)

## État réel du projet

MON-AGENT (Monty Immobilier) est une plateforme immobilière tri-plateforme (Android Kotlin/Compose + Web Next.js + Backend FastAPI/PostgreSQL) multi-agences, multi-pays (FR prioritaire, PT prêt). 

- **Main stable** : CI Monty CI verte sur le SHA actuel (backend tests, frontend typecheck/lint/build, Android compile, Firestore rules).
- **PR #4 Flutter** : ouverte, draft, non fusionnée (branche `migration/flutter-multiplatform-2026-11`). Contrainte absolue respectée — aucune modification.
- Nombreux travaux d'audit et de docs sur branches dédiées (PRs draft ouvertes).
- Migrations PostgreSQL jusqu'à 0029 (45 versions Alembic).
- Isolation multi-tenant via RLS PostgreSQL + claims Firebase.

**Comparaison à l'audit précédent (cycle 2026-12-06)** : pas de changement majeur sur main depuis le dernier cycle documenté. Les priorités restent la sécurisation, la stabilisation et la certification des fonctionnalités CRM/web.

## Inventaire des fonctionnalités

| Domaine | Fonctionnalité | Statut | Notes |
|---------|----------------|--------|-------|
| CRM | Contacts, acquéreurs, vendeurs | Partiellement fonctionnelle | Persistance PostgreSQL en cours de certification (PR #64 et dérivées). Critères persistés. |
| CRM | Kanban commercial | Non vérifiée | Code présent, tests E2E partiels. |
| CRM | Historique échanges, relances | Partiellement fonctionnelle | Filtres agency_id + RLS. Tests ARQ recovery ajoutés. |
| Immobilier | Estimation, DVF, Price Index | Partiellement fonctionnelle | ADEME DPE, Monty Price Index 6 paliers. Cache géospatial 0029. |
| Immobilier | DPE, diagnostics, cadastre, urbanisme | Non vérifiée | Services présents (UrbanismCadastreService, etc.). |
| Immobilier | Mandats, espace vendeur/acquéreur | Partiellement fonctionnelle | Pack Vendeur via Stripe. |
| IA | Monty AI Core multi-fournisseurs | Partiellement fonctionnelle | Cache sémantique, garde-fous. Admin fail-closed. |
| IA | Chatbot contextuel | Non vérifiée | Architecture documentée. |
| Apps | Android Kotlin/Compose | Fonctionnelle (compilation) | Room, Firestore, Firebase AI, MontySaasApiClient. Tests unitaires en CI. |
| Apps | Flutter multiplateforme | Absente / en préparation | PR #4 draft uniquement. |
| Apps | Web Next.js (public + Pro) | Partiellement fonctionnelle | Typecheck/lint/build OK. CRM en cours. |
| Sécurité | RLS multi-agences | Fonctionnelle (code) | Policies sur tables clés. Tests d'isolation dans E2E récents. |
| Sécurité | Stripe webhooks | Non vérifiée | Endpoints présents, règles Firestore bloquent écriture client PAID. |
| Auth | Firebase + JWT SaaS | Partiellement fonctionnelle | Exchange Firebase ID Token. |

**Légende** : Fonctionnelle et testée = preuves CI/E2E ; Partiellement = code + tests partiels ; Non vérifiée = code existant sans preuve runtime récente ; Absente = pas de code sur main.

## API et routes

Principales sous `/api/v1/` :
- auth, billing (Stripe), crm, marketplace, monty-ai, price-index, portfolio, mobile/releases, news, notaries/rnic, interconnect, legal-agents.

## Modèles de données & Migrations

- PostgreSQL 16 + RLS : 0001 initial multi-tenant → 0029 dvf geospatial cache (45 versions).
- Firestore : properties, seller_dossiers, etc. avec rules strictes (claims advisor/staff, pas d'écriture client PAID).
- Room (Android local).

## Interfaces & Workflows

- Android : AdvisorWorkspace, BuyerPortal, Seller, Auth, Map/Urbanism, etc.
- Web : pages publiques (annonces, actualités, simulateurs, copropriétés), espace Pro, mon-compte.
- Workflows GitHub : monty-ci.yml (backend, frontend, android, firestore), web-crm-validation.yml (sur branches d'intégration).

## Dépendances

- Backend : FastAPI 0.115, SQLAlchemy 2, Alembic, Redis/ARQ, Stripe, OpenAI, etc.
- Frontend : Next.js 15.5, React 19, Tailwind, TypeScript.
- Android : Jetpack Compose, Room, Firebase.
- Pas de vulnérabilités critiques identifiées dans cet audit rapide (à approfondir avec `pip-audit` / `npm audit`).

## Branches et PR ouvertes (sélection)

- #4 : Flutter migration (draft, DO NOT MERGE)
- #64 et dérivées : CRM web completion + certification
- #75 : Coolify migration prep
- Nombreuses docs/master-progress-* et agent/* branches

## Tests et résultats

- Backend : unittest discover (centaines de tests, CI verte sur main).
- Frontend : typecheck + lint + build.
- Firestore rules : npm test avec emulator.
- Android : compile + unit tests.
- E2E Playwright ajoutés sur branches CRM (non encore sur main).
- Aucun test de charge, restauration backup, ou Android release complet vérifié récemment.

## Risques de sécurité prioritaires

1. Isolation multi-agences : vérifier toutes les requêtes ont filtres explicites + RLS forcée.
2. Stripe webhooks : signature, idempotence, pas de bypass.
3. Firebase rules : audit complet (déjà des tests).
4. Secrets : aucun exposé, mais vérification config production.
5. Rate limiting Redis vs local fallback.

## Prochaines priorités (ordre)

1. Préserver l'existant (ne pas toucher PR #4, main).
2. Sécuriser : audit RLS complet, Stripe, Firebase.
3. Stabiliser CI sur toutes branches d'intégration.
4. Corriger échecs éventuels (actuellement main verte).
5. Tester : étendre E2E, multi-agences, ARQ recovery.
6. Améliorer CRM (Kanban, relances auto).
7. Documenter preuves de certification.

## Historique des notes

- 2026-12-07 22:05 CET : Audit initial de ce cycle. Inventaire basé sur structure du repo cloné, docs existantes, CI et PRs. Document créé sur branche dédiée. Aucune modification métier.
- Cycles précédents (2026-12-06 et antérieurs) : mises à jour similaires sur branches docs/*, main restée stable.

**Blocages** : aucun pour la documentation. Pour tests runtime avancés ou déploiement, secrets/accès externes requis (non utilisés).
