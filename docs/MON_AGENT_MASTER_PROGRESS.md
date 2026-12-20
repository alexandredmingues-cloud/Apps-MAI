# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-20 17:07 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING avec main), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Kotlin / Firebase / Firestore / Room conservés.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à **0039** sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. PR #27 empilée dessus. Parité métier non démontrée.

**Évolution depuis audit précédent (2026-12-11 sur main, cycles docs ultérieurs) :** Main avancée à `03c5933` (fix Sentry non bloquant au démarrage). Migrations à 0039 (neutral public lead assignment). Nombreuses PRs draft ouvertes (sécurité RLS #119–#124, auth #114, docs all-hands #86, etc.). CI Android unit/instrumented en échec récurrent sur main (mismatch secrets Firebase `GOOGLE_SERVICES_JSON_BASE64` / expected project ID / SHA1). Issue #74 (certification) et #93 (plan fiabilisation site) toujours ouvertes. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés non démontrés de manière reproductible sur le SHA main actuel. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests. PR #114 durcit `get_optional_tenant` (plus de downgrade silencieux en anonyme). Isolation tenant sous audit continu. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés (migrations 0030+). Matching et persistance démontrés sur branches. Relances auto / Kanban E2E navigateur incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents (PR #90 ouverte sur branches). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS jusqu'à 0039. PRs #119–#124 renforcent inventaire et détection de policies permissives (sonde PostgreSQL réelle). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unit tests échouent sur injection google-services (secrets). Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel | Migrations 0038/0039. Durcissement sur branches. |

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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences renforcée sur branches.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à **0039_neutral_public_lead_assignment** sur main (0001 → 0039).
- Firestore : règles complexes + tests (firestore.test.js).
- Room Android : entities locales.
- Statut : migrations présentes. Issue #74 cible certification complète (vierge + upgrade + RLS).

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, urbanisme, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit + release-guard, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : Android unit/instrumented en échec récurrent (secrets Firebase). Backend/frontend verts sur derniers runs connus. Vercel quota limité.

## 6. Dépendances

- Backend : FastAPI 0.168.0, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, sentry-sdk 2.78.0, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- Nombreuses PRs ouvertes (majoritairement draft, >50).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés. Branch: migration/flutter-multiplatform-2026-11. PR #27 empilée.
- Actives notables récentes : #124/#123/#120/#119 (détection RLS permissive + inventaire exhaustif), #114 (auth fail-closed), #86 (all-hands config), #90 (cadastre IGN), etc.
- Branches docs/master-progress-* multiples pour audits continus.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest (verts sur branches récentes, 560+ tests).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : échecs sur injection google-services (secrets). Instrumented : à surveiller.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets sur main, restauration backups, Flutter parité, non-régression exhaustive, Android release signé, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement actif (PRs #119–#124).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase CI (mismatch project ID/SHA1).
4. Échecs CI Android récurrents (bloque la vérification release).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels (corrigés partiellement dans init_db_roles.sql sur branches).
9. Conflits sur PR #4 Flutter ( à résoudre sans fusion).
10. Main non protégée (protected: false) — risque de fusion accidentelle.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android secrets Firebase et instrumented).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification, #93 pour site).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-20 17:07 (ce cycle)** : Audit complet actualisé sur main `03c5933`. Migrations à 0039. CI Android rouge confirmée (secrets Firebase). PRs sécurité RLS #119–#124 actives (sonde PostgreSQL pour policies permissives). PR #4 vérifiée intacte (draft, CONFLICTING). Comparaison à cycle 2026-12-11 : progression migrations et renforcement RLS sur branches, main stable avec correctif Sentry. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent (SHA `44a1286`). 42 PRs, CI verte alors, migrations main à 0029.
- **2026-12-06 17:07** : Audit complet. CI main verte. Issue #74 ouverte.
- Comparaison : Progression continue sur branches (RLS, leads, auth), main avancée. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
