# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-17 21:05 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (base ancienne, conflits potentiels), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à 0039 sur main, ~65 versions) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Base sur SHA ancien `341a4816`. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933` (inclut correctifs B-008 Sentry, readiness, etc.). Nombreuses PRs draft ouvertes (~50). CI backend souvent verte (500+ tests), Android unit/instrumented fréquemment rouge (B-003 secrets Firebase). Issue #74 (certification) et #93 (site web) ouvertes. PR #4 intacte.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 %. Preuves E2E multi-agences complètes, tests de charge, restauration, Android Release signés manquantes.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit. Non vérifié E2E complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching. Tests unitaires + API + Playwright partiels. Relances/Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py. Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Durcissement mémoire/protection/coûts nécessaire. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Services présents. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services + PR #90 ouverte pour IGN. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS, règles Firestore. Tests isolation prioritaires (issue #74). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit parfois rouge (Firebase). Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches et CI. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci dans PRs récentes. |
| Health / Readiness probes | Partiellement fonctionnel | Correctifs en cours (PR #113 pour 503 readiness). |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/health` et `/health/ready`
- `/api/v1/auth/*` (register, login, firebase-exchange, dev-session)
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
- `/api/v1/geo/*` (cadastre etc. sur branches)

Statut : code présent, tests partiels, isolation multi-agences à confirmer systématiquement.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations Alembic jusqu'à 0039 (neutral lead assign) sur main. Nombreuses versions (~65 fichiers .py/.sql).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforce. Certification via issue #74 en cours.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests PostgreSQL, frontend lint/typecheck/build, Android unit + release-guard, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : backend souvent vert (500+ tests OK), Android rouge récurrent (injection Firebase config / secrets).

## 6. Dépendances

- Backend : FastAPI 0.168.0, Starlette 1.10.0, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, sentry-sdk 2.78.0, etc.
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit). 

## 7. Branches et PRs

- ~50 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Base ancienne. Branch: migration/flutter-multiplatform-2026-11.
- Actives notables : #113 (readiness 503), #112 (docs B-008), #90 (cadastre IGN), #89 etc.
- Nombreuses branches docs/all-hands, agent/*, docs/master-progress-*.
- Aucune fusion ni suppression effectuée par cet agent.

## 8. Tests et résultats

- Backend : unittest/pytest sur CI (verts récents, 550+ tests).
- Frontend : typecheck + lint + build verts sur main récent.
- Firestore rules : tests emulator verts.
- Android unit : échecs récurrents liés à Firebase config (B-003).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences exhaustifs, restauration backups, Flutter parité, non-régression exhaustive, Android release signé, ARQ restart complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement prioritaire (issue #74).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning (B-001 déploiement API).
4. Échecs CI Android récurrents (B-003).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI.
9. Production sur Render avec DB non configurée ou readiness non bloquante (correctif PR #113).
10. Conflits / base ancienne sur PR #4 Flutter.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android et readiness production).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification, #93 site web).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents, cadastre).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Auditer et renforcer readiness / health pour production (sans déployer).

## 11. Historique des notes

- **2026-12-17 21:05 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. Backend/frontend CI souvent verts, Android rouge récurrent. ~50 PRs draft. PR #4 vérifiée intacte (draft). Issues #74 et #93 ouvertes. Migrations à 0039. Comparaison à cycle 2026-12-11 : progression main (Sentry, readiness), CI Android toujours problématique. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. 42 PRs. CI verte partielle.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
