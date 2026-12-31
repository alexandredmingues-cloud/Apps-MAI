# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-31 18:06 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à ~0039+ sur branches, 65+ fichiers versions) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : CONFLICTING avec main.

**Évolution depuis audit précédent (2026-12-11) :** Main stable à SHA `03c5933` (dernier commit 17 Dec : fix Sentry). CI Monty CI sur main : **failure** (Android unit job échoue sur injection google-services.json — absence de secrets attendue). Backend tests verts (556 tests), Frontend typecheck/build verts, Firestore rules verts. Nombreuses PRs draft ouvertes (65+), principalement sécurité RLS (A-33 à A-48), CI harness, IA coûts, leads publics. Issue #74 (certification CI/RLS/Firebase/ARQ) ouverte. Activité continue sur branches (A-48 deadlock harness, A-44 killswitch, etc.).

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés non démontrés de manière reproductible sur main. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit (PRs RLS). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts (PRs A-44), réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS avancées sur branches (0040+). PRs sécurité ouvertes (A-33 à A-43 etc.). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts (quand secrets absents gérés). Instrumented à finaliser. CI rouge sur main pour Android. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans PRs précédentes : opt-in agences, file neutre, rate limit. |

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

- PostgreSQL : migrations SQL jusqu'à 0039+ sur main/branches (0001 initial multi-tenant RLS → 0039 neutral leads, et 0040+ sur PRs RLS). 65 fichiers de versions visibles.
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : **rouge** pour Monty CI et Android Instrumented (échec injection secrets Firebase). Backend/Frontend/Firestore verts.

## 6. Dépendances

- Backend : FastAPI 0.168.0, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, sentry-sdk 2.78.0, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée. Upgrades récents (security deps).

## 7. Branches et PRs

- Nombreuses PRs ouvertes (65+), majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés.
- Actives notables récentes : #149 (A-48 PostgreSQL harness deadlock), #148 (A-44 killswitch), #147 (A-49 CI path), #145/#142 (A-44 coûts IA), #128 (RLS demotion A-33/A-35), et multiples docs/all-hands cycles.
- Branches docs/master-progress-* multiples pour audits continus.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main et branches récentes, ex. 556 tests).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts en local/CI quand stub OK ; échec CI main sur secrets.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter, non-régression exhaustive, Android release, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (nombreuses PRs A-33 à A-48).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning / google-services.json.
4. Échecs CI Android instrumented récurrents et sur branches d'intégration.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts (PRs en cours).
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter (à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented et branches d'intégration ; gérer secrets proprement).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-31 18:06 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. CI main rouge (Android Firebase secrets). Backend/Frontend/Firestore verts. Nombreuses PRs draft RLS/IA/CI (A-33 à A-48). PR #4 vérifiée intacte. Issue #74 ouverte. Comparaison à cycle 2026-12-11 : progression continue sur branches sécurité, main stable mais CI Android rouge. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- Comparaison : Progression continue sur branches (RLS avancées), main stable. Flutter #4 préservée. CI Android rouge sur main. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
