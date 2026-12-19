# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-19 23:10 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à **0039** sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet. Fail-fast production renforcé (Sentry non bloquant au démarrage).
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK. ESLint strict (`eslint . --max-warnings 0`).
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11) :** Main avancé à SHA `03c5933` (fix Sentry non bloquant). Migrations jusqu'à 0039 (neutral public lead assignment, public lead routing opt-in, etc.). CI **rouge** sur Monty CI et Android Instrumented Tests : échec récurrent sur injection `google-services.json` + `scripts/verify_firebase_config.py` (exit code 4, mismatch `FIREBASE_EXPECTED_PROJECT_ID` / SHA1 vs secret `GOOGLE_SERVICES_JSON_BASE64`). Cause documentée, nécessite intervention humaine sur secrets GitHub (aucune exposition ici). ~58+ PRs ouvertes (majoritairement draft agents). Issues prioritaires #93 (plan fiabilisation site), #87 (all-hands agents), #74. PR #4 Flutter intacte.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés non démontrés de manière reproductible sur main. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore (993 lignes). Migrations RLS jusqu'à 0039. Inventaire exhaustif et détection policies permissives améliorés sur PRs #119/#120. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts (quand stub/injection OK). Instrumented rouge sur Firebase config. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (opt-in, file neutre, rate limit). |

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

- PostgreSQL : migrations SQL jusqu'à **0039** sur main (32 fichiers .sql). Couvre RLS, public leads, Firebase identity, etc.
- Firestore : règles complexes (993 lignes) + tests (firestore.test.js).
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like en CI complète (bloquée par Firebase secrets).

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend lint/typecheck/build, Android unit + Firebase check, release guard), `android-instrumented.yml`, `web-crm-validation.yml`, Flutter, audit, etc.
- Statut CI main : **rouge** pour Monty CI et Android Instrumented (échec injection/verification Firebase config, exit 4). Backend tests et frontend verts quand non bloqués. Priorité : alignement secrets GitHub.

## 6. Dépendances

- Backend : FastAPI 0.168.0, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, Sentry 2.78.0, etc.
- Frontend : Next 15.5+, React 19, ESLint 9, Playwright.
- Android : Compose, Room, Firebase.
- À auditer régulièrement : pip-audit, npm audit. Aucune vulnérabilité inventée.

## 7. Branches et PRs

- Nombreuses PRs ouvertes (~58+), majoritairement draft (agents OpenHands, Grok, Codex).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main. Branch: migration/flutter-multiplatform-2026-11.
- Récentes notables : #119/#120 (inventaire RLS exhaustif + détection policies permissives), #122/#121 (mises à jour registre), #93 issue plan site.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : ~47 fichiers de tests unittest, verts sur branches/CI non bloquées.
- Frontend : lint + typecheck + build (ESLint strict).
- Firestore rules : tests emulator.
- Android unit : verts. Instrumented : rouge (Firebase).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets sur main, restauration backups, Flutter parité, Android release signé, non-régression exhaustive.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (PRs #119/#120).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase injection CI (mismatch documenté, blocage humain).
4. Échecs CI Android instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Protection données IA / mémoire / coûts.
7. Grants excessifs potentiels.
8. Conflits sur PR #4 Flutter (à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (résoudre mismatch secrets Firebase pour débloquer Monty CI + Instrumented ; intervention humaine requise).
4. Corriger bugs ouverts avec tests reproductibles (priorité #93, #74).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-19 23:10 (ce cycle)** : Audit actualisé. SHA main `03c5933`. Migrations à 0039. CI rouge confirmée (Firebase config injection exit 4, mismatch secrets). PR #4 intacte (CONFLICTING). Nombreuses PRs agents. Comparaison à cycle 2026-12-11 : progression migrations et correctifs, mais CI bloquée par config secrets. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. Migrations à 0029. CI verte à l'époque.
- Cycles antérieurs documentés.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
