# MON-AGENT — Registre de Pilotage Central

**Date de création / dernière mise à jour :** 2026-11-30 (mise à jour Grok)  
**Commit de référence (main) :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd`  
**Branche de travail :** `docs/master-progress-update-grok-2026-11-30`  
**Auteur :** Agent autonome (Grok)

---

## 1. État réel du projet (synthèse)

Plateforme immobilière multi-agences, multi-pays (FR prioritaire, PT isolé), tri-plateforme :

| Couche | Technologie | Emplacement | Statut observé |
|--------|-------------|-------------|------------------|
| Mobile Android | Kotlin + Jetpack Compose + Room + Firestore + App Check + Firebase AI Logic | `app/` | Code riche et étendu (MainActivity ~32k, ViewModels, services DVF/urbanisme/CRM). CI Android structurellement rouge sur certaines branches (Unresolved reference 'default_web_client_id'). Non vérifié end-to-end en runtime. |
| Backend SaaS | FastAPI + SQLAlchemy + Alembic + PostgreSQL 16 RLS + Redis/ARQ + Stripe | `monty-saas/backend/` | Architecture multi-tenant présente (migrations 0001–0012). Problèmes de migrations sur base vierge (DSN, version_num length) identifiés et partiellement corrigés dans PRs. Tests unitaires nombreux mais certains non hermétiques (APK manquant). Isolation RLS non prouvée en CI main. |
| Frontend Web | Next.js 15 + React 19 + TypeScript + Tailwind | `monty-saas/frontend/` | Pages et composants présents. Typecheck/build OK. **Lint masqué (`|| true`) sur main ; branches fix existent.** |
| Firebase | Firestore Rules + tests émulateur | `firestore.rules`, `firestore.test.js` | Règles détaillées (multi-agence, claims staff/advisor, blocage PAID client, validation champs). Tests présents. |
| CI | GitHub Actions | `.github/workflows/monty-ci.yml` | Backend unittest + Android unit tests + frontend typecheck/build. Lint masqué sur main. Nombreux runs failed sur PRs. |
| Flutter | Migration multiplateforme | Branches `migration/flutter-multiplatform-2026-11`, `agent/flutter-multiplatform` | **PR #4 ouverte, draft, non fusionnée** (conservée). CI Flutter verte sur certaines runs. Parité partielle (auth/CRM de base ; biens, DVF, IA, Stripe absents). |

**Principe appliqué :** présence de code ≠ fonctionnalité opérationnelle et testée.

---

## 2. Inventaire des branches et PR (extrait principal)

**Branches actives notables (2026-11-30) :**
- `main`
- Nombreuses `agent/*`, `fix/*`, `docs/*`, `audit/*`, `security/*` (plus de 50 branches listées)
- Spécifiquement : `fix/ci-eslint-strict-no-mask-2026-11-30` (lint non masqué), `agent/backend-audit-2026-11-30`, `agent/flutter-audit-2026-11-30`, `agent/qa-performance-audit-2026-11-30`

**PR ouvertes importantes (draft sauf mention) :**
- **#4** — feat(mobile): migration Flutter multiplateforme — **draft, ouverte, à conserver ainsi**
- #23, #24, #25, #26, #27, #30, #36, #50, #51, #52 … (sécurité RLS, backend migrations, CRM, QA, Flutter consolidé, audits)

Aucune fusion effectuée. Aucune suppression de branche.

---

## 3. Migrations PostgreSQL

Présentes dans `monty-saas/backend/alembic/versions/` :
- 0001 initial multi-tenant RLS
- ... jusqu'à 0012 v3 orchestrator & seller orders

**Statut :** code et SQL présents. Sur base vierge, `alembic upgrade head` échouait (DSN non normalisé vers psycopg, version_num VARCHAR(32) trop court pour révisions longues). Correctifs dans PR #50 et #24. Isolation RLS sous rôle non-superuser démontrée dans certains audits.

---

## 4. API et routes principales (`/api/v1`)

Routers inclus : news, crm, marketplace, billing, legal_agents, portfolio, notaries_rnic, interconnect, monty_ai, mobile_releases, price_index + router principal (auth, health, team, firebase-exchange, etc.).

**Statut :** code présent et structuré (RBAC, rate limiting, JWT, Stripe signature, sanitizers). Problème P0 signalé : `POST /api/v1/auth/firebase-exchange` 500 pour certains rôles (MontyRole.ADMIN_STAFF manquant). Contrat advisor → AGENT vs DIRECTOR contradictoire entre PRs.

---

## 5. Tests

- Backend : suite importante dans `monty-saas/backend/tests/`. Certains tests non hermétiques (APK absent → échecs sur clone propre). Skip de tests sécurité avec message erroné.
- Firestore : `firestore.test.js` + `npm test` (émulateur).
- Android : `gradle :app:testDebugUnitTest` dans CI ; échecs structurels sur Google OAuth resource.
- Frontend : typecheck + build OK ; lint bloqué par assistant interactif Next.js + masqué.
- Flutter : analyze + tests + builds cibles verts sur branches dédiées.

**Résultats CI réels :** nombreux failed sur Monty CI (Tri-Platform) ; Flutter CI souvent verte.

---

## 6. Risques et défauts prioritaires observés

1. **CI masque les erreurs ESLint** (`npm run lint || true` sur main) — branches fix déjà présentes (ex. `fix/ci-eslint-strict-no-mask-2026-11-30`).
2. Isolation multi-agences (RLS PostgreSQL + rules Firestore) — code présent, preuve d’isolation inter-agences non systématiquement démontrée en CI main.
3. Webhooks Stripe et flux paiement vendeur — code de vérification HMAC présent ; défaut P1 de persistance entre événement et effet métier signalé et corrigé dans certaines PRs.
4. Convergence Android ↔ SaaS (firebase-exchange, claims) — code présent, fail-closed sur élévation de rôle ; contrat de rôle à clarifier.
5. PR #4 Flutter doit rester ouverte et draft.
6. Dépendances : à scanner (aucune advisory listée au moment de l’audit).
7. Configuration production (secrets, App Check, restriction clés Firebase) documentée mais non vérifiée en environnement réel.
8. Android CI : Unresolved reference 'default_web_client_id' (Google OAuth).
9. Backend : migrations bloquées sur base vierge ; tests non hermétiques.

---

## 7. Fonctionnalités (statut initial — non vérifié = non déclaré opérationnel)

| Domaine | Statut | Notes |
|---------|--------|-------|
| CRM contacts / tâches / relances | Code présent (Android + backend) | Non vérifié runtime |
| Matching acquéreurs / biens | Code déterministe présent | Non vérifié |
| Estimation DVF / délai de vente | Code Android + domain Python | Non vérifié live |
| Urbanisme / cadastre / BAN | Services présents | Non vérifié |
| Stripe billing / webhooks | Code + signature HMAC | Non vérifié end-to-end ; défauts signalés corrigés en PR |
| IA multi-fournisseurs / Monty AI Core | Code + tests | Non vérifié coûts / protection |
| Multi-agences isolation | RLS + rules + RBAC | Preuve runtime manquante en CI principale |
| Flutter multiplateforme | Branche + PR #4 draft | Non fusionnée ; parité partielle |
| Tests Android Release | Non observés | Priorité |

---

## 8. Prochaines priorités (ordre)

1. Adopter et vérifier le correctif CI lint non masqué (branches existantes).
2. Stabiliser les migrations Alembic (DSN + version_num) et prouver sur base vierge.
3. Corriger les échecs Android CI (Google OAuth resource).
4. Documenter et tester l’isolation multi-agences (PostgreSQL RLS + Firestore) de manière reproductible.
5. Clarifier et tester le contrat firebase-exchange (rôles).
6. Vérifier et durcir les webhooks Stripe.
7. Rendre les tests hermétiques (APK, etc.).
8. Conserver PR #4 draft ouverte.
9. Auditer les dépendances et configuration production.
10. Améliorer progressivement CRM, estimation, IA selon preuves.

---

## 9. Historique

- **2026-11-30** : Création du registre. Audit initial basé sur arborescence, README, workflows, migrations, routers et docs existants. Aucune modification destructive. Aucune fusion.
- **2026-11-30 (mise à jour)** : Enrichissement avec constats des PRs d’audit récentes (#50 backend, #51 Flutter, #52 QA) : migrations bloquées, CI Android rouge, tests non hermétiques, contrat rôles contradictoire, lint masqué. Branches de correctif déjà ouvertes. Aucune fusion, aucune action destructive.

**Prochaine action autonome :** revue des branches de correctif CI/Android/backend et consolidation des preuves. Aucune fusion.
