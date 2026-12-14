# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-14 17:10 CET  
**SHA main de référence :** `f623fbc492695126d31f04723c5c4bef33f515d2`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à **0039_neutral_lead_assign** sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING.

**Évolution depuis audit précédent (2026-12-11) :** Main avancé à SHA `f623fbc`. Migrations tête 0039. CI Monty CI et Android Instrumented **en échec** sur main et branches récentes à cause d'un mismatch `project_id` dans `google-services.json` injecté vs secret `FIREBASE_EXPECTED_PROJECT_ID` (valeur observée `gen-lang-client-0330245181`). Backend, Frontend et Firestore rules restent verts. Nombreuses PRs draft ouvertes. Issue #74 (certification) toujours ouverte. PR #4 intacte avec conflits.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 %. CI rouge bloque la preuve de non-régression sur main.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents (API Carto IGN). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039. PRs sécurité ouvertes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts (quand stub). Instrumented + config réelle en échec. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci dans merges récents. |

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

- PostgreSQL : migrations SQL jusqu'à **0039** sur main (`0039_neutral_lead_assign`). Tête unique.
- Firestore : règles complexes + tests (firestore.test.js).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes. Certification complète (base vierge, RLS grants, ARQ) ciblée par issue #74 (ouverte).

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`, etc.
- **Statut CI (2026-12-14) :** Monty CI **failure** (Android Kotlin Unit Tests : mismatch project_id sur injection secret). Backend / Frontend / Firestore rules **success**. Android Instrumented **failure**. Android Release guard success (secrets manquants → skip propre). Vercel quota limité.

## 6. Dépendances

- Backend : FastAPI 0.115.6, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, sentry-sdk 2.19.2, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée. PRs de upgrade présentes (#89).

## 7. Branches et PRs

- Nombreuses PRs ouvertes (100+), majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés (mergeable_state: dirty).
- Actives notables récentes : #104 (progress), #103 (security revalidation), #102 (docs), #101 (fail closed), #100 (Firebase staff cap), #98 (CI diagnostics), #97 (Firebase docs), etc.
- Branches docs/master-progress-* et docs/open-source-* pour audits continus.
- Aucune fusion ni suppression effectuée dans ce cycle.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur jobs success).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts avec stub, **échec** avec config réelle (secret mismatch).
- Android instrumented : échecs récurrents.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups (PR #92 draft), Flutter, non-régression exhaustive, Android release, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (PRs #100, #101, #103).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase expected project_id mismatch (bloque CI).
4. Échecs CI Android instrumented récurrents et config Firebase.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter (à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. **Blocage humain : aligner secret `FIREBASE_EXPECTED_PROJECT_ID` sur `gen-lang-client-0330245181` (ou remplacer `GOOGLE_SERVICES_JSON_BASE64`) pour débloquer CI.** Documenté dans PRs #97/#98.
3. Sécuriser isolation multi-agences et Stripe.
4. Stabiliser CI (surtout Android instrumented après secret).
5. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
6. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
7. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
8. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active (voir `docs/OPEN_SOURCE_RESEARCH_2026-12-14.md`).
9. Maintenir ce registre à chaque cycle.
10. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-14 17:10 (ce cycle)** : Audit complet actualisé. SHA main `f623fbc`. CI Monty CI et Android Instrumented **rouge** (cause : mismatch `project_id`). Migrations tête 0039. PR #4 vérifiée intacte. Recherche open source réalisée (aucune intégration recommandée — voir document dédié). Comparaison à cycle 2026-12-11 : main avancé, CI bloquée par secret. Document mis à jour. Aucune modification métier destructive. Blocage documenté pour intervention humaine sur secrets GitHub.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. CI verte alors. 42 PRs.

**Blocages nécessitant intervention humaine :**
- Mise à jour des secrets GitHub Actions : `FIREBASE_EXPECTED_PROJECT_ID` doit correspondre au `project_id` du `google-services.json` encodé en `GOOGLE_SERVICES_JSON_BASE64`.
- Revue et fusion éventuelle des PRs draft de sécurité/CI (hors autonomie : aucune fusion).

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
