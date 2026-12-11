# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-11 14:00 UTC  
**SHA main de référence :** `44a1286d020ec2e699366ec5687126d5311b35b8`  
**Agent :** Grok (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (mergeable_state: dirty / conflits), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0029 sur main ; branches avancées jusqu’à 0039) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING (dirty).

**Évolution depuis audit précédent (2026-12-10 12:10 CET / PR #83) :**
- Main reste sur `44a1286`. Monty CI sur main : dernier run success (run 835, 2026-12-07).
- PR #82 (fix/public-lead-routing-security) : migration 0039 (neutral public leads, platform-admin assignment), feedback API véridique, rate limiting, tests backend + Playwright ; CI web-crm-validation success récente.
- PR #81 (validation bêta web) : preuves 496+ tests backend, Playwright 12/12, migrations + backup/restore cités ; décision documentée NO-GO production / GO bêta contrôlée.
- Run web-crm-validation 2026-12-11 : success sur branche d’intégration (mention 506 tests backend, migrations 0001→0039, E2E, sauvegarde/restauration).
- Nombreuses PRs draft ouvertes (~30+). Issue #74 (certification CI PostgreSQL/RLS/ARQ/Firebase) toujours ouverte.
- PR #4 Flutter intacte, non fusionnée.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences exhaustives, tests de charge, Android Release signés et restauration production-like non complètes sur main. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit. Non vérifié E2E multi-agences complet sur main. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches (#64, #81, #82). Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles sur main. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées + tests emulator. Migrations RLS jusqu’à 0029 sur main ; 0039 sur branches (public leads neutral queue). PRs sécurité ouvertes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts sur CI. Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes (PR #64, #81, #82). |
| Public lead routing / feedback véridique | Partiellement fonctionnel (branches) | PR #82 : fail-closed, neutral queue admin-only, feedback API réel (pas de faux succès). |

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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer sur main.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL jusqu’à 0029 sur main. Branches (ex. #82) contiennent jusqu’à 0039 (public leads platform-admin assignment, neutral queue).
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé sur certaines PRs. Non toutes validées sur base vierge + production-like sur main. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows GitHub actifs :
  - `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit, Firestore rules) — success sur main.
  - `web-crm-validation.yml` — success récent (2026-12-11) sur branches d’intégration.
  - android-instrumented, flutter-multiplatform, monty-audit, android-beta-apk, grok-code-audit.
- Statut CI main : Monty CI verte. Android instrumented souvent rouge. Vercel quota limité.

## 6. Dépendances

- Backend (requirements.txt) : FastAPI 0.115.6, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, pytest 8.3.4, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer régulièrement : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée dans ce cycle.

## 7. Branches et PRs

- Nombreuses PRs ouvertes, majoritairement draft (~30+ visibles).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state: dirty (conflits avec main).
- Actives notables récentes :
  - #83 (docs master progress 2026-12-10)
  - #82 (public lead routing security + migration 0039 + feedback véridique)
  - #81 (validation bêta web, Playwright, 496+ tests)
  - #75 (Coolify prep)
  - #64 (CRM web)
  - #63 (isolation tenant interconnexions)
  - #60 (Supabase RLS secrets)
  - #58, #56, #54 (sécurité / intégration)
- Branches docs/master-progress-* multiples pour audits continus.
- Aucune fusion ni suppression effectuée dans ce cycle.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main et branches récentes ; 496–506 tests cités sur branches de stabilisation/intégration).
- Frontend : typecheck + lint + build verts (Monty CI).
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : à surveiller / souvent défectueux.
- Playwright E2E : verts sur branches CRM (jusqu’à 12–21 tests selon PR).
- Manquants / partiels sur main : tests de charge, sécurité multi-agences complets exhaustifs, restauration backups production-like, Flutter, non-régression exhaustive, Android release signé, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (PR #82 fail-closed public leads).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents et sur branches d’intégration.
5. Absence de preuves complètes de non-régression et restauration sur main.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter (à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l’existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe (poursuivre audits #82 et webhooks).
3. Stabiliser CI (surtout Android instrumented et branches d’intégration).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-11 14:00 UTC (ce cycle)** : Audit actualisé. Confirmation main `44a1286`, Monty CI verte. Avancées branches : PR #82 (migration 0039, public leads neutral queue, feedback véridique), PR #81 (bêta web, Playwright, 496+ tests), run web-crm-validation 2026-12-11 (506 tests, migrations →0039, E2E, backup/restore cités). PR #4 vérifiée intacte (dirty). Comparaison à audit 2026-12-10. Document mis à jour. Aucune modification métier destructive.
- **2026-12-10 12:10** : Audit sur SHA `44a1286`. PRs #82/#81. Issue #74 ouverte.
- **2026-12-06 17:07** : Audit complet. Migrations jusqu’à 0029 sur main. CI main verte.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé.
- Comparaison : Progression continue sur branches (sécurité public leads, validation bêta, migrations avancées), main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l’audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
