# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-16 20:05 CET  
**SHA main de référence :** `898090c4970c2296a18ea937ad25c4f985e2c40b` (fix(security): upgrade backend runtime dependencies)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0039 sur main, ~33 fichiers .py + companions .sql) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING.

**Évolution depuis audit précédent (2026-12-11) :** Main avancé à SHA `898090c`. Mise à jour dépendances backend (FastAPI 0.168.0, Starlette 1.10.0, etc.). Migrations head confirmée 0039. CI main : échecs récurrents Android Kotlin Unit / Instrumented liés à injection Firebase (secrets manquants ou stub). Backend/Frontend/Firestore généralement verts sur branches récentes. ~50+ PRs ouvertes (majoritairement draft). Issue #74 (certification CI PostgreSQL/RLS/ARQ/Firebase) ouverte. B-008 (Sentry init bloque boot si SENTRY_DSN sans jinja2) documenté, correctif en PR #108 (draft). PR #4 Flutter intacte avec conflits. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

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
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039. PRs sécurité ouvertes. Issue #74 cible grants CI excessifs. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts sur certaines branches. Instrumented et Release souvent rouges (Firebase secrets). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci dans migrations 0038/0039. |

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

- PostgreSQL : migrations jusqu'à 0039 sur main (0001 initial multi-tenant RLS → 0039 neutral public lead assignment). ~33 fichiers Python + .sql.
- Firestore : règles complexes + tests (firestore.test.js).
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like de manière certifiée. Issue #74 cible certification. CI backend effectue `alembic upgrade head` puis grants larges à monty_app (risque de neutralisation RLS noté).

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend.
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit + release-guard, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : Android checks souvent en échec (Firebase config injection / secrets). Backend/Frontend/Firestore verts sur SHA récent. Vercel limité.

## 6. Dépendances

- Backend : FastAPI==0.168.0, Starlette==1.10.0, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, sentry-sdk[fastapi]==2.19.2, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit). Note : upgrade récente des pins runtime.

## 7. Branches et PRs

- Nombreuses branches (~300+) et ~50 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés.
- Actives notables récentes : #111 (docs master progress cycle 2026-12-16), #108 (fix Sentry init B-008), #110/#109 (docs all-hands), #96 (sentry upgrade, dirty), etc.
- Branches docs/master-progress-* et agent/* multiples pour audits continus.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main et branches récentes, ex. 555 tests OK avec skips).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts sur certaines configs, rouges sur main (Firebase). Instrumented : à surveiller.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets avec rôle monty_app, restauration backups, Flutter, non-régression exhaustive, Android release signé, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours. Grants larges dans CI (issue #74).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning. B-001 déploiement en échec (non vérifié).
4. Échecs CI Android instrumented / unit récurrents (B-003 secrets Firebase).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles (post-upgrade).
7. Protection données IA / mémoire / coûts.
8. B-008 : Sentry init peut empêcher le démarrage de l'API si SENTRY_DSN défini sans jinja2 (correctif fail-open en PR #108).
9. Conflits sur PR #4 Flutter (à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe. Résoudre grants CI excessifs (issue #74).
3. Stabiliser CI (surtout Android instrumented/unit et secrets Firebase).
4. Corriger bugs ouverts avec tests reproductibles (B-008 via PR #108, certification #74).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-16 20:05 (ce cycle)** : Audit complet actualisé. SHA main `898090c`. Migrations head 0039 confirmée. CI Android en échec sur main (Firebase). B-008 documenté + PR #108. Dépendances runtime upgradées. PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte. Comparaison à cycle 2026-12-11 : progression main (deps + migrations), CI Android toujours problématique. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte. Comparaison à cycle 2026-12-10 / 2026-12-06 : progression sur branches, main stable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte. Comparaison à audits précédents. Document mis à jour. Aucune modification métier destructive. PR #4 vérifiée intacte (conflits notés).
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- Comparaison : Progression continue sur branches et main (migrations/deps). Flutter #4 préservée. CI Android reste le principal point de friction. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
