# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-28 14:15 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (2026-12-17, figé depuis ~11 jours)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (mergeable_state: dirty, conflits avec main), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Travail sur branche dédiée `docs/master-progress-cycle-2026-12-28-grok47-audit2`.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient. CI instrumented rouge permanente (B-003 : mismatch project_id secret Firebase vs google-services.json injecté).
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à **0039** sur main : `0039_neutral_public_lead_assignment`) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet. Tests backend souvent verts (500–690 tests selon branches).
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + APK. **Vérification locale ce cycle :** `npm run typecheck` et `npm run lint` (**--max-warnings 0**) passent sans erreur sur main cloné.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : `mergeable_state: dirty` (conflits avec main actuel).

**Évolution depuis cycle précédent (PR #144 / branche docs/master-progress-cycle-2026-12-28-grok47, 2026-12-28 13:10) :** Main toujours figé à `03c5933`. Production API (`https://monty-saas-api.onrender.com`) en repli mémoire sans PostgreSQL/RLS (B-001 confirmé). Protection `main` absente (B-002). ~80+ PRs ouvertes / majoritairement brouillons / nombreuses branches docs et security. Stack RLS active : #128 (A-33+A-35, 0040/0041), #129 (A-28, 0042), #132 (A-37, 0043), #133 (A-43, 0044 adhésion ACTIVE), #142 (A-44, 0045 plafond IA BUYER/SELLER, dépend de #133). All Hands (issue #87) très actif. Issue #74 (certification) et #93 (site web) ouvertes. Aucune fusion ni déploiement production.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes, Android Release signés et parité Flutter non démontrées. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus + STATUS All Hands + vérifs locales)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Isolation tenant sous audit intensif (PRs RLS empilées). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL (0030), matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent avec `verify_stripe_webhook_signature`, sanitization URLs via InputSanitizer, metadata agency_id. Signature, idempotence, isolation multi-agences à confirmer par tests reproductibles complets. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Isolation user (0042), portes rôle (0043), adhésion ACTIVE (0044), plafond quotidien BUYER/SELLER (0045 en PR #142). Mémoire contrôlée, protection données, gestion coûts à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | En renforcement | Migrations main à 0039. Branches jusqu'à 0045. Règles Firestore complexes (993 lignes, default-deny). Sondes et tests en PRs. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented et config Firebase (B-003) en échec permanent. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. Production en fallback mémoire (B-001). |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (opt-in, file neutre, rate limit, attribution). |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`
- `/api/v1/crm/*`
- `/api/v1/billing/*` (checkout, webhooks, plans, subscription)
- `/api/v1/marketplace/*`
- `/api/v1/portfolio/*`
- `/api/v1/monty-ai/*`
- `/api/v1/notaries-rnic/*`
- `/api/v1/news/*`
- `/api/v1/price-index/*`
- `/api/v1/mobile-releases/*`
- `/api/v1/interconnect/*`
- `/api/v1/legal-agents/*`
- `/api/v1/health` (200 même en fallback), `/api/v1/health/ready` (absent en prod actuelle)

Statut : code présent sur main, tests unitaires/API partiels, isolation multi-agences à confirmer. Production sert un sous-ensemble ancien en mémoire.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL jusqu'à 0039 sur main (0001 initial multi-tenant RLS → 0039 neutral public lead assignment). ~45+ fichiers de versions.
- Sur branches : jusqu'à 0045 (A-44 daily budget).
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js). Default-deny, fonctions de validation étendues.
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé sur certaines PRs. Non toutes validées sur base vierge + production-like. Issue #74 cible certification. Production sans base.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests PostgreSQL, frontend typecheck/lint/build, Android unit + release guard, Firestore rules), `android-instrumented.yml` (B-003), `web-crm-validation.yml`.
- Statut CI main : échecs récurrents Android (B-003). Branches sécurité/docs souvent vertes sur backend/frontend/Firestore. All Hands STATUS confirme tests backend 556–690 OK.

## 6. Dépendances

- Backend : FastAPI (récent), SQLAlchemy 2.0, Alembic, Redis, Stripe, OpenAI, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint. Lint et typecheck locaux verts.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée. Pas d'audit complet exécuté ce cycle.

## 7. Branches et PRs

- ~80+ PRs ouvertes, majoritairement draft. 0 APPROVED récentes.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state: dirty (conflits). Head sur `migration/flutter-multiplatform-2026-11`.
- Actives notables sécurité : #128 (révocation RLS A-33+A-35), #129 (A-28 0042), #132 (A-37 0043), #133 (A-43 0044), #142 (A-44 0045).
- Docs All Hands : #86 (config équipe), nombreuses PRs empilées pour cycles documentaires (#134–#144).
- Branches : nombreuses (~460+). Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main et branches récentes, ex. 556 tests OK skipped=11, jusqu'à 690 sur #142).
- Frontend : typecheck + lint + build verts (confirmé localement ce cycle).
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : échec permanent B-003 (pas de couverture instrumentée réelle).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets en prod, restauration backups, Flutter parité, non-régression exhaustive, Android release, ARQ restart réel complet en CI.

## 9. Risques de sécurité prioritaires

1. Production API en repli mémoire sans base/RLS (B-001) — écart majeur, données non persistées.
2. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours via PRs empilées non fusionnées.
3. Protection `main` absente (B-002) — fusions possibles sans revue vérifiable.
4. Stripe webhooks (signature présente, idempotence et isolation à valider exhaustivement).
5. Secrets / configuration production / Firebase (B-003 : FIREBASE_EXPECTED_PROJECT_ID vide ou mismatch).
6. Échecs CI Android instrumented récurrents.
7. Absence de preuves complètes de non-régression et restauration.
8. Dépendances vulnérables potentielles.
9. Protection données IA / mémoire / coûts (A-44 en cours).
10. Conflits sur PR #4 Flutter ( à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser : résoudre B-001 (config Render/logs humains requis), continuer RLS (revues indépendantes sur #133/#142), B-002 protection main.
3. Stabiliser CI (aligner secrets Firebase B-003 — action humaine).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents) une fois stabilisé.
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active (ex. projets Flutter real-estate avec Firebase pour inspiration, mais pas d'intégration sans évaluation sécurité).
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-28 14:15 (ce cycle)** : Audit complet actualisé indépendant avec vérifications locales. SHA main `03c5933` confirmé. Frontend typecheck/lint verts localement. Billing router inspecté (signature webhook + sanitization). Firestore rules 993 lignes default-deny. Production en fallback mémoire (B-001). Stack RLS jusqu'à #142. PR #4 intacte mais dirty. CI backend/frontend verts, Android rouge permanent. Comparaison à cycle 13:10 : ajout vérifs locales et notes Stripe/Firestore. Document mis à jour. Aucune modification métier destructive.
- **2026-12-28 13:10** : Audit complet actualisé. SHA main `03c5933`. Production en fallback. ~80 PRs. Stack RLS #133/#142. All Hands actif.
- Cycles précédents : progression sur branches sécurité, main stable depuis 12-17. Flutter préservée.
- Comparaison : Progression continue sur branches (RLS hardening), main figée, production dégradée. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
