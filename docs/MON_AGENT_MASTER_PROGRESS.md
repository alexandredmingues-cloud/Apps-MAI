# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-22 23:07 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 → 0037+ sur main/branches) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Kotlin/Firebase/Room conservés. mergeable_state: dirty (conflits).

**Évolution depuis audit précédent (cycle 22:12 CET et 2026-12-11) :**
- Main stable à `03c5933` (17 déc. 2026) : fix B-008 Sentry.
- CI Monty CI sur main (run 49939970671, push 03c5933) : **failure**.
  - Backend FastAPI & PostgreSQL : success
  - Frontend Next.js : success
  - Firestore rules : success
  - Android Release guard : success (secrets manquants → skip build)
  - **Android Kotlin Unit Tests : failure** — étape "Inject real google-services.json when available" exit 4 : `project_id='gen-lang-client-0330245181' != attendu` (secret FIREBASE_EXPECTED_PROJECT_ID). Voir PRs #97/#98.
- Android Instrumented (run 49939970449) : failure.
- PRs ouvertes nombreuses (drafts), pile sécurité RLS active (#119–#126), issue #93 backlog Hands.
- Aucune fusion ni déploiement effectué.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 % sans preuves E2E multi-agences, charge, restauration, Android Release signé.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Isolation tenant renforcée (migrations 0033–0037). PR #125 session publique RNIC. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL. Relances/Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | portfolio_router.py présent. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core | Partiellement fonctionnel | Multi-moteurs. Mémoire/coûts/à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + geospatial. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC | Partiellement fonctionnel | Isolation + session en cours. |
| Documents / Copropriété / Espaces | Partiellement fonctionnel | Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase) | Partiellement fonctionnel / En renforcement | Migrations RLS, PR #126 sonde user_id. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft intacte, conflits. |
| Tests Android Release / Instrumented | Défectueux (secrets / config) | Unit bloqués par mismatch project_id. Instrumented rouge. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée en CI backend. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci sur branches. |

## 3. API et routes principales (FastAPI v1)

Routers sous `monty-saas/backend/app/api/v1/` : billing, crm, interconnect, legal_agents, marketplace, mobile_releases, monty_ai, news, notaries_rnic, portfolio, price_index + deps.

Statut : code + tests partiels, isolation en cours de durcissement.

## 4. Modèles de données & Migrations

- Alembic : 0001 → 0037+ (public client tenant, Firebase identity, etc.).
- Firestore rules + tests emulator.
- Room Android.
- Issue #74 certification ouverte.

## 5. Interfaces & Workflows

- Android Compose, Next.js, workflows monty-ci.yml / android-instrumented.yml / web-crm-validation.yml.
- **CI main actuelle : rouge** (Android Firebase config mismatch).

## 6. Dépendances

Backend, frontend, Android. Audit vulnérabilités à faire de façon reproductible (pas d’invention).

## 7. Branches et PRs

- Nombreuses PRs ouvertes (drafts).
- **PR #4 Flutter** : ouverte, draft, non fusionnée, dirty — **INTACTE**.
- Pile sécurité #119–#126, #125 RNIC, #114 auth, etc.
- Branches docs/master-progress-* continues.

## 8. Tests et résultats

- Backend CI : success (run 49939970671).
- Frontend : success.
- Firestore : success.
- Android unit : failure (project_id mismatch, exit 4).
- Instrumented : failure.
- Playwright / RLS sur branches : verts partiels.
- Manquants : charge, restauration, Flutter parité, Android release signé complet, ARQ restart exhaustif.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase + user-scoped).
2. Stripe webhooks.
3. Alignement secrets Firebase (GOOGLE_SERVICES_JSON_BASE64 vs FIREBASE_EXPECTED_PROJECT_ID) — bloque CI Android.
4. Échecs CI Android récurrents.
5. Certification #74.
6. Transparence données officielles.
7. IA mémoire/coûts.
8. Grants CI.
9. Conflits PR #4 (sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l’existant (Kotlin, Firebase, Room, PR #4).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI : aligner secrets Firebase (intervention humaine requise) + instrumented.
4. Corriger bugs avec tests reproductibles (#74, #93).
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-22 23:07 (ce cycle)** : Audit actualisé. SHA main `03c5933`. CI Monty CI run 49939970671 failure confirmée : Android Kotlin échoue sur project_id mismatch (gen-lang-client-0330245181 vs secret). Backend/frontend/Firestore OK. PR #4 intacte (dirty). Comparaison cycle 22:12 et 12-11 : progression branches, CI Android toujours bloquée par config secret. Document mis à jour. Aucune modification métier.
- **2026-12-22 22:12** : Cycle précédent (branche docs/master-progress-2026-12-22-cet-2212-grok).
- **2026-12-11 14:15** : SHA `44a1286`, 42 PRs, migrations 0029.
- Cycles antérieurs : registre initial et mises à jour continues.

---

*Document vivant. Chaque cycle compare à l’audit précédent. Preuves requises. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
