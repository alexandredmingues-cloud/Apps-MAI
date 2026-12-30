# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-30 19:05 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (2026-12-17T00:17:58Z, 13 jours sans mouvement)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (mergeable_state: dirty, conflits avec main), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Travail sur branche dédiée `docs/master-progress-2026-12-30-1905-cet-grok47`.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient. CI instrumented rouge permanente (B-003).
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à **0039** sur main : `0039_neutral_public_lead_assignment`) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet. Tests backend souvent verts (500–690+ tests selon branches).
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + APK. Lint/typecheck/build verts.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : `mergeable_state: dirty` (conflits avec main actuel). Head: `aed6a55`.

**Évolution depuis cycle précédent (PR #144 / branche docs/master-progress-cycle-2026-12-28-grok47, 2026-12-28) :** Main toujours figée à `03c5933`. Production API (`https://monty-saas-api.onrender.com`) en repli mémoire sans PostgreSQL/RLS (B-001 confirmé). Protection `main` absente (B-002). Android CI rouge sur toutes branches (B-003 : mismatch `project_id` secret Firebase). ~84 PRs ouvertes / majoritairement brouillons / nombreuses branches. Stack RLS active : PRs empilées jusqu'à #148 (A-44 kill-switch + CI gate), #147 (A-49 monty-ci A-43 path), #145/#142 (A-44 plafond IA). All Hands (issue #87, PR #86) actif (cycles 00-133+). Issues #74 (certification) et #93 (site web) ouvertes. Aucune fusion ni déploiement production.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes, Android Release signés et parité Flutter non démontrées. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus + STATUS All Hands)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Isolation tenant sous audit intensif (PRs RLS empilées). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL (0030), matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Isolation user (0042), portes rôle (0043), adhésion ACTIVE (0044), plafond quotidien BUYER/SELLER + kill-switch (0045 en PRs #142/#145/#148). Mémoire contrôlée, protection données, gestion coûts à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | En renforcement | Migrations main à 0039. Branches jusqu'à 0045. Règles Firestore complexes. Sondes et tests en PRs. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented et config Firebase (B-003) en échec permanent. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. Production en fallback mémoire (B-001). |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (opt-in, file neutre, rate limit, attribution). |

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
- `/api/v1/legal-agents/*` (A-44 kill-switch, coûts)
- `/api/v1/health` (200 même en fallback), `/api/v1/health/ready` (absent en prod actuelle)

Statut : code présent sur main, tests unitaires/API partiels, isolation multi-agences à confirmer. Production sert un sous-ensemble ancien en mémoire.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL jusqu'à 0039 sur main (0001 initial multi-tenant RLS → 0039 neutral public lead assignment). ~45+ fichiers de versions.
- Sur branches : jusqu'à 0045 (A-44 daily budget / kill-switch).
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé sur certaines PRs. Non toutes validées sur base vierge + production-like. Issue #74 cible certification. Production sans base.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests PostgreSQL, frontend typecheck/lint/build, Android unit + release guard, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : échecs récurrents Android (B-003). Branches sécurité/docs souvent vertes sur backend/frontend/Firestore. All Hands STATUS confirme tests backend 556–690+ OK (skipped ~9–11).

## 6. Dépendances

- Backend : FastAPI (récent), SQLAlchemy 2.0, Alembic, Redis, Stripe, OpenAI, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée. Pas d'audit complet exécuté ce cycle (pas de secret/accès externe requis).

## 7. Branches et PRs

- ~84 PRs ouvertes, majoritairement draft. 0 APPROVED.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state: dirty (conflits). Head: `aed6a55` (branche `migration/flutter-multiplatform-2026-11`). Base ancienne.
- Actives notables sécurité : #148 (A-44 kill-switch + CI), #147 (A-49 CI path), #145/#142 (A-44 coûts), #133 (A-43), etc.
- Docs All Hands : #86 (config équipe, base `docs/all-hands-mon-agent-team-2026-12-13`), nombreuses PRs empilées pour cycles documentaires.
- Autres : docs progress (#144 et antérieurs), CI fixes, CRM, etc.
- Branches : nombreuses (~460+). Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main et branches récentes, ex. 556 tests OK skipped=11, jusqu'à 709 sur branches A-44).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : échec permanent B-003 (pas de couverture instrumentée réelle).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets en prod, restauration backups, Flutter parité, non-régression exhaustive, Android release, ARQ restart réel complet en CI.

## 9. Risques de sécurité prioritaires

1. Production API en repli mémoire sans base/RLS (B-001) — écart majeur, données non persistées.
2. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours via PRs empilées non fusionnées.
3. Protection `main` absente (B-002) — fusions possibles sans revue vérifiable.
4. Stripe webhooks (signature, idempotence, isolation).
5. Secrets / configuration production / Firebase (B-003).
6. Échecs CI Android instrumented récurrents.
7. Absence de preuves complètes de non-régression et restauration.
8. Dépendances vulnérables potentielles.
9. Protection données IA / mémoire / coûts (A-44 en cours, kill-switch #148).
10. Conflits sur PR #4 Flutter (à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser : résoudre B-001 (config Render/logs humains requis), continuer RLS (revues indépendantes sur stack #133/#142/#145/#148), B-002 protection main.
3. Stabiliser CI (aligner secrets Firebase B-003 — action humaine).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents) une fois stabilisé.
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-30 19:05 (ce cycle)** : Audit complet actualisé indépendant. SHA main `03c5933` confirmé (13 jours). Production en fallback mémoire (B-001). ~84 PRs / majorité drafts. Stack RLS jusqu'à #148 (A-44). All Hands actif (cycles 00-133+). PR #4 intacte mais dirty. CI backend/frontend verts, Android rouge permanent. Comparaison à cycle 2026-12-28 (PR #144) : intégration des PRs #147/#148, confirmation B-001/B-002/B-003, nombre de PRs actualisé. Document mis à jour. Aucune modification métier destructive.
- **2026-12-28 13:10** : Audit actualisé. Migrations main à 0039. CI main en échec (Android Firebase). ~80 PRs. PRs #128/#129/#132/#133/#142 prioritaires.
- Cycles précédents (12-26, 12-25, 12-11, etc.) : progression sur branches sécurité, main stable depuis 12-17. Flutter préservée.
- Comparaison : Progression continue sur branches (RLS hardening A-43/A-44), main figée, production dégradée. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
