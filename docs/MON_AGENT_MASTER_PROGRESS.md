# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-09 20:06 CET  
**SHA main de référence :** `44a1286d020ec2e699366ec5687126d5311b35b8`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés, mergeable_state: dirty), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0029 sur main, 0037 sur branches de stabilisation) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING (dirty).

**Évolution depuis audit précédent (2026-12-09 16:07 CET sur branche docs/master-progress-continuous-grok-2026-12-09-v4) :** Confirmation de l'état. Main stable avec CI Monty CI verte (run #835 sur SHA 44a1286). PR #81 draft avec preuves solides (496 tests backend, Playwright 12/12, migrations 0037, dump/restore, IA locale). ~38 PRs draft ouvertes. Issue #74 ouverte. PR #4 Flutter intacte avec conflits. Aucune fusion ni déploiement. Règles Firestore auditees : default-deny robuste, vérifications memberUids + status ACTIVE.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes en production-like, tests de charge, restauration de sauvegardes réels et Android Release signés ne sont pas démontrés de manière reproductible sur main. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit (PRs #63, #56, #81). E2E multi-agences renforcé sur #81. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés, matching corrigé. Playwright 12/12 sur #81. Relances/Kanban E2E encore partiels. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Parcours Playwright partiels sur #81. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer par tests reproductibles dédiés. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Preuve locale réelle sur #81. Mémoire/coûts à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Isolation tenant renforcée (PR #63). |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Persistance coffre documentaire vérifiée sur #81. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore robustes. Migrations RLS, tests isolation Playwright sur #81. Issue #74 ouverte. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur #64 et #81. |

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

Statut : code présent, tests renforcés sur branches de stabilisation. Isolation multi-agences confirmée partiellement par Playwright.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à 0029 sur main ; jusqu'à 0037_public_client_tenant sur branche de stabilisation (51 tables, preflight OK, dump/restore OK).
- Firestore : règles complexes et détaillées (default-deny, memberUids + status, validations strictes) + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes et testées sur base vierge pour les branches récentes. Issue #74 reste ouverte pour certification complète.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend, frontend, Android unit, Firestore). Autres : web-crm-validation (verts), android-instrumented, flutter-multiplatform.
- Statut CI main : verte pour Monty CI. Branches de stabilisation avec preuves étendues. Android instrumented à surveiller.

## 6. Dépendances

- Backend : FastAPI 0.115.6, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- Nombreuses PRs ouvertes, majoritairement draft (~38).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés (mergeable_state: dirty).
- **PR #81** (draft) : stabilisation web, tests RLS/E2E, preuves fortes (496 tests, Playwright 12/12, migrations 0037, dump/restore).
- Autres notables : #75 Coolify, #64 CRM, #63 isolation, #78/#77 UX/CI brand.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : jusqu'à 496 tests sur #81 (488 OK, 8 skipped APK).
- Frontend : lint/typecheck/build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : à finaliser.
- Playwright E2E : 12/12 sur #81 (parcours métier + isolation).
- Manquants / partiels : tests de charge, Android Release signé, Flutter, Supabase distant, restauration production-like.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase + tenant context) — renforcement démontré sur #81, certification #74 ouverte.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration production.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels (issue #74).
9. Conflits sur PR #4 Flutter (résoudre sans fusion).
10. Nombre élevé de PRs draft non intégrées (risque de divergence).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (Android instrumented, branches d'intégration).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.
10. Auditer et prioriser l'intégration des PRs sécurité/CRM (#81, #64, #63) après revue.

## 11. Historique des notes

- **2026-12-09 20:06 (ce cycle)** : Audit complet actualisé. Confirmation des preuves PR #81, règles Firestore robustes, CI main verte. Comparaison à l'audit 16:07 CET. PR #4 vérifiée intacte (conflits notés). Aucune modification métier destructive.
- **2026-12-09 16:07** : Audit précédent sur branche v4. Preuves #81 intégrées.
- **2026-12-06 17:07** : Audit sur main. Migrations 0029, CI main verte. Issue #74 ouverte.
- Comparaison : Progression mesurable sur branches de stabilisation web. Main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
