# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-15 15:10 CET  
**SHA main de référence :** `f623fbc492695126d31f04723c5c4bef33f515d2`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à 0039_neutral_lead_assign sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : CONFLICTING / DIRTY. Intact.

**Évolution depuis audit précédent (cycle 2026-12-11 / PR #99/#104) :** Main à SHA `f623fbc`. CI Monty CI et Android Instrumented **en échec** sur main et de nombreuses PR à cause d'un mismatch `project_id='gen-lang-client-0330245181'` vs secret `FIREBASE_EXPECTED_PROJECT_ID` (blocage humain B-003). Nombreuses PRs draft ouvertes (~50), dont correctifs sécurité récents (#100 role cap, #101 fail-closed revalidation, #103 RNIC tenant revalidation, #105 suppression dead role resolver). Migrations tête `0039`. PR #4 Flutter intacte. Aucune fusion ni déploiement.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés absentes. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel / En renforcement | Correctifs draft sur role capping (#100), session revalidation fail-closed (#101), dead resolver suppression (#105). Isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel / En renforcement | Routers présents. Correctif draft #103 pour revalidation session avant palier gratuit. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039. PRs sécurité ouvertes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. Intact. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unit tests verts (quand stub/secret OK). Instrumented et Firebase config check échouent sur mismatch project_id (B-003). Release guard présent. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches et CI (tests RLS avec rôle monty_app). |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci dans branches précédentes (opt-in, file neutre, rate limit). |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*` (firebase-exchange, etc.)
- `/api/v1/crm/*`
- `/api/v1/billing/*` (rnic-pass, seller-pack, webhook)
- `/api/v1/marketplace/*`
- `/api/v1/portfolio/*`
- `/api/v1/monty-ai/*`
- `/api/v1/notaries-rnic/*` / rnic
- `/api/v1/news/*`
- `/api/v1/price-index/*`
- `/api/v1/mobile-releases/*`
- `/api/v1/interconnect/*`
- `/api/v1/legal-agents/*`

Statut : code présent, tests unitaires/API partiels, isolation multi-agences et revalidation session en renforcement via PRs draft.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations Alembic jusqu'à `0039_neutral_lead_assign` sur main.
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js via emulator).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast et RLS testés en CI (rôle monty_app NOSUPERUSER/NOBYPASSRLS). Non toutes validées sur base vierge + production-like. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests + PostgreSQL RLS proof, frontend typecheck/lint/build, Android unit + Firebase check, Firestore rules, Android release guard). `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : **rouge** pour Android (Firebase project_id mismatch). Backend, Frontend, Firestore souvent verts. Vercel quota limité.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée. Code scanning non activé (404).

## 7. Branches et PRs

- ~50 PRs ouvertes, majoritairement draft (via agents OpenHands / Grok).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés. Branch: migration/flutter-multiplatform-2026-11.
- Actives notables sécurité : #105 (dead role resolver), #103 (RNIC tenant revalidation), #101 (fail-closed session), #100 (Firebase role cap), #98 (CI Firebase diagnostic).
- Branches docs/master-progress-* multiples pour audits continus.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main et branches récentes, ~370-540 tests selon environnement PostgreSQL). Preuve RLS avec rôle applicatif.
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented / Firebase config : **échec récurrent** (exit 4, project_id mismatch).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter, non-régression exhaustive, Android release signé, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context + session revalidation) — renforcement en cours via PRs draft.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase project_id alignment (blocage humain B-003).
4. Échecs CI Android récurrents (instrumented + config check).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter (à résoudre sans fusion).
10. Dead code / résolveurs de rôle multiples (en cours de nettoyage #105).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences, session revalidation et Stripe (reviewer les PRs #100/#101/#103/#105).
3. Stabiliser CI (alignement secrets Firebase — action humaine ; diagnostics dans #98).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-15 15:10 (ce cycle)** : Audit complet actualisé. SHA main `f623fbc`. CI rouge sur Android (mismatch project_id B-003). ~50 PRs draft, dont sécurité récentes (#100-105). Migrations tête 0039. PR #4 intacte (CONFLICTING). Comparaison à cycle 2026-12-11 / #104 : progression sur branches sécurité, main stable mais CI bloquée par secrets. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- Comparaison : Progression continue sur branches (sécurité, CRM), main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré. Blocage CI principal : secrets Firebase.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
