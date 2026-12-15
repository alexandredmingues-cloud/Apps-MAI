# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-15 12:06 CET  
**SHA main de référence :** `f623fbc492695126d31f04723c5c4bef33f515d2`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à **0039** sur main : neutral public lead assignment) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11 / cycle Grok) :** Main avancé à SHA `f623fbc` (intégrations #81/#82/#85/#88 fusionnées). Migrations tête `0039_neutral_lead_assign`. CI Monty CI **rouge** sur main : jobs Backend/Frontend/Firestore/Android Release stub **verts**, mais **Android Kotlin Unit Tests & Firebase Config Check échoue** (project_id mismatch : injecté `gen-lang-client-0330245181` ≠ secret `FIREBASE_EXPECTED_PROJECT_ID` — action humaine sur secrets GitHub requise). Nombreuses PRs draft sécurité récentes (#100 à #105). PR #4 Flutter intacte avec conflits. Aucune fusion ni déploiement effectué par cet agent.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit (PRs #63, #56, #100, #101, #103, #105). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. PR #91 ouverte. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. PR #90 ouverte (IGN réel). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours (PR #103). |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039. PRs sécurité ouvertes (#100-#105). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts (sauf job Firebase inject). Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes et main post-fusions. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci dans #82 (fusionnée) : opt-in agences, file neutre, rate limit, attribution admin. Migration 0039. |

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
- `/api/v1/geo/*` (cadastre/urbanisme)

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL jusqu'à **0039** sur main (0001 initial multi-tenant RLS → 0039 neutral public lead assignment). Fichiers .py/.sql présents.
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js) verts en CI.
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, urbanisme, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit + Firebase check, Firestore rules, Android Release stub). Autres : android-instrumented, flutter-multiplatform, web-crm-validation, monty-audit, etc.
- **Statut CI main (run 49042818734 sur f623fbc)** : **failure** global. Jobs verts : Backend FastAPI & PostgreSQL Tests, Frontend Next.js, Firestore Security Rules, Android Release stub. **Échec** : Android Kotlin Unit Tests & Firebase Config Check (injection google-services.json project_id mismatch).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc. (requirements.txt). PR #89 propose upgrades sécurité.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- Nombreuses PRs ouvertes (majoritairement draft, >40).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés. Branch: migration/flutter-multiplatform-2026-11. PR #27 empilée.
- Actives notables sécurité : #105 (remove dead role resolver), #104/#99 (docs progress), #103 (RNIC tenant revalidation), #101 (fail-closed session), #100 (Firebase role cap), #98 (CI Firebase diagnostics), #97 (docs Firebase CI), #96 (Sentry), #94 (travel time honesty), #92 (backup restore tests), #91 (DVF), #90 (cadastre IGN), #89 (deps security).
- Branches docs/master-progress-* et agent/* multiples.
- Aucune fusion ni suppression effectuée par cet agent.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main — job success, ~500+ tests selon rapports antérieurs).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : échec sur job Firebase inject (project_id). Instrumented : à surveiller (workflow séparé).
- Playwright E2E : verts sur branches CRM récentes.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups (PR #92), Flutter, non-régression exhaustive, Android release signé, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (PRs #100/#101/#103/#105).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning / **alignement secrets GitHub Firebase (project_id)**.
4. Échecs CI Android unit (Firebase) et instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles (PR #89).
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter ( à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android Firebase secrets alignment — humain + diagnostics #98 ; instrumented).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents, cadastre).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-15 12:06 (ce cycle)** : Audit complet actualisé. SHA main `f623fbc`. CI rouge (seul job Android Unit Firebase project_id mismatch ; autres verts). Migrations main à 0039. Nombreuses PRs draft sécurité (#100-#105). PR #4 vérifiée intacte (CONFLICTING). Comparaison à cycle 2026-12-11 : main avancé (fusions #81/#82/etc.), CI passée de verte à rouge sur Android Firebase. Document mis à jour. Aucune modification métier destructive. Blocage humain documenté pour secrets Firebase.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- Comparaison : Progression continue sur branches et main (fusions récentes), CI dégradée sur Firebase secrets. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
