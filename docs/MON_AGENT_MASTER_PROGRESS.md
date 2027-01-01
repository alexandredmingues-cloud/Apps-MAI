# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2027-01-01 18:07 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (2026-12-17)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à au moins 0039 sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : ouverte depuis 2026-11-27, draft, non fusionnée.

**Évolution depuis audit précédent (2026-12-11 sur main) :** Main avancé à SHA `03c5933` (17 décembre 2026). Nombreuses PRs draft ouvertes (~90+), majoritairement des cycles de vérification documentaire OpenHands (all-hands). CI Monty CI sur main en échec sur les derniers runs (Android unit/instrumented, B-003 liés). PR #4 Flutter intacte. Issues prioritaires ouvertes : #93 (plan fiabilisation site web), #87 (configuration agents all-hands), #74 (certification CI). Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés non démontrés de manière reproductible exhaustive. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit continu. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés (0030+). Tests unitaires + API + Playwright sur branches. Relances/Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Mémoire contrôlée, protection données, coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS jusqu'à 0039+. PRs sécurité ouvertes (#128, etc.). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests variables. Instrumented souvent rouge. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches. |
| Public leads / Neutral queue | Partiellement fonctionnel | Migrations 0038/0039. |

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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à au moins 0039 sur main (0001 initial multi-tenant RLS → 0039 neutral public lead assignment, signed context, role hardening, etc.). Nombreuses versions .py/.sql.
- Firestore : règles complexes + tests (firestore.test.js).
- Room Android : entities locales.
- Statut : migrations présentes. Non toutes validées exhaustivement sur base vierge + production-like. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (tri-platform), `android-instrumented.yml`, `web-crm-validation.yml`, `flutter-multiplatform.yml`, `monty-audit.yml`, etc.
- Statut CI main : échecs récents sur Monty CI (Android, B-003). Vercel quota limité observé historiquement.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer régulièrement : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~90+ PRs ouvertes, majoritairement draft (cycles all-hands OpenHands de vérification documentaire).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Créée 2026-11-27, mise à jour 2026-11-29.
- Autres notables : sécurité RLS (#128 et suivantes), CRM, leads publics, etc.
- Branches docs/master-progress-* et verify/* nombreuses.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur certaines branches, échecs liés config sur main).
- Frontend : typecheck + lint + build variables.
- Firestore rules : tests emulator.
- Android unit/instrumented : souvent problématiques (google-services, etc.).
- Playwright E2E : présents sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences exhaustifs, restauration backups, Flutter parité, non-régression exhaustive, Android release signé, ARQ restart complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement continu (PRs ouvertes).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits potentiels sur PR #4 Flutter (à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented et branches d'intégration).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification, #93 pour site web).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2027-01-01 18:07 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. CI main en échec récent. ~90+ PRs open (drafts all-hands). PR #4 vérifiée intacte. Migrations main ≥0039. Issues #93/#87/#74 ouvertes. Comparaison à cycle 2026-12-11 : progression main + explosion de cycles documentaires. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent sur main (SHA `44a1286`). 42 PRs. CI verte alors. Migrations à 0029.
- **2026-12-06** : Cycles précédents.
- Comparaison : Progression continue sur branches et main, mais CI instable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
