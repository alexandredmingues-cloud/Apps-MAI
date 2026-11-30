# MON-AGENT — Registre de Pilotage Central

**Date de création / dernière mise à jour :** 2026-11-30  
**Commit de référence (main) :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd`  
**Branche de travail :** `docs/master-progress-init-grok-2026-11-30`  
**Auteur :** Agent autonome (Grok)

---

## 1. État réel du projet (synthèse)

Plateforme immobilière multi-agences, multi-pays (FR prioritaire, PT isolé), tri-plateforme :

| Couche | Technologie | Emplacement | Statut observé |
|--------|-------------|-------------|------------------|
| Mobile Android | Kotlin + Jetpack Compose + Room + Firestore + App Check + Firebase AI Logic | `app/` | Code riche et étendu (MainActivity ~32k, ViewModels, services DVF/urbanisme/CRM). Non vérifié end-to-end en runtime dans cet audit. |
| Backend SaaS | FastAPI + SQLAlchemy + Alembic + PostgreSQL 16 RLS + Redis/ARQ + Stripe | `monty-saas/backend/` | Architecture multi-tenant présente (migrations 0001–0012). Tests unitaires nombreux. Isolation RLS et webhooks non prouvés en production. |
| Frontend Web | Next.js 15 + React 19 + TypeScript + Tailwind | `monty-saas/frontend/` | Pages et composants présents (cockpit, annonces, copropriétés, mon-compte, simulateurs). Lint masqué en CI. |
| Firebase | Firestore Rules + tests émulateur | `firestore.rules`, `firestore.test.js` | Règles détaillées (multi-agence, claims staff/advisor, blocage PAID client). Tests présents. |
| CI | GitHub Actions | `.github/workflows/monty-ci.yml` | Backend unittest + Android unit tests + frontend typecheck/build. **Lint masqué (`|| true`).** |
| Flutter | Migration multiplateforme | Branches `migration/flutter-multiplatform-2026-11`, `agent/flutter-multiplatform` | **PR #4 ouverte, draft, non fusionnée** (conservée). |

**Principe appliqué :** présence de code ≠ fonctionnalité opérationnelle et testée.

---

## 2. Inventaire des branches et PR (extrait principal)

**Branches actives notables :**
- `main`
- `agent/*` (backend-api-storage, crm-real-estate, flutter-multiplatform, integration-orchestration, qa-performance, security-rls-auth)
- Nombreuses branches `fix/*`, `docs/*`, `audit/*`, `security/*`

**PR ouvertes importantes (draft sauf mention) :**
- **#4** — feat(mobile): migration Flutter multiplateforme — **draft, ouverte, à conserver ainsi**
- #1, #2, #5, #6, #11–#13, #15–#17, #19–#27, #30, #36, #39, #40 … (stabilisations CI, sécurité RLS, CRM, QA, gouvernance, etc.)

Aucune fusion effectuée. Aucune suppression de branche.

---

## 3. Migrations PostgreSQL

Présentes dans `monty-saas/backend/alembic/versions/` :
- 0001 initial multi-tenant RLS
- 0002 dual audience news hub
- 0003 multi-country jurisdiction
- 0004 CRM marketplace sync
- 0005 DVF cache
- 0006 authorized listing feeds
- 0007 dedup & kill switch
- 0008 portfolio pipeline & public leads
- 0009 notaries RNIC interconnections
- 0010 Monty AI & mobile releases
- 0011 Monty Price Index
- 0012 v3 orchestrator & seller orders

**Statut :** code et SQL présents. Application et tests d’isolation multi-agences non exécutés dans cet audit (nécessite DB de test).

---

## 4. API et routes principales (`/api/v1`)

Routers inclus : news, crm, marketplace, billing, legal_agents, portfolio, notaries_rnic, interconnect, monty_ai, mobile_releases, price_index + router principal (auth, health, team, firebase-exchange, etc.).

**Statut :** code présent et structuré (RBAC, rate limiting, JWT, Stripe signature, sanitizers). Non vérifié en runtime intégration.

---

## 5. Tests

- Backend : suite importante dans `monty-saas/backend/tests/` (phase1, CRM, DVF, AI, security, RNIC, etc.).
- Firestore : `firestore.test.js` + `npm test` (emulateur).
- Android : `gradle :app:testDebugUnitTest` dans CI.
- Frontend : typecheck + build ; lint masqué.

**Résultats CI réels non rejoués ici.** Aucun résultat inventé.

---

## 6. Risques et défauts prioritaires observés

1. **CI masque les erreurs ESLint** (`npm run lint || true`) — à corriger immédiatement.
2. Isolation multi-agences (RLS PostgreSQL + rules Firestore) — code présent, preuve d’isolation inter-agences non démontrée en test runtime dans cet audit.
3. Webhooks Stripe et flux paiement vendeur — code de vérification HMAC présent ; intégration live non vérifiée.
4. Convergence Android ↔ SaaS (firebase-exchange, claims) — code présent, fail-closed sur élévation de rôle.
5. PR #4 Flutter doit rester ouverte et draft.
6. Dépendances : à scanner (aucune advisory listée au moment de l’audit).
7. Configuration production (secrets, App Check, restriction clés Firebase) documentée mais non vérifiée en environnement réel.

---

## 7. Fonctionnalités (statut initial — non vérifié = non déclaré opérationnel)

| Domaine | Statut | Notes |
|---------|--------|-------|
| CRM contacts / tâches / relances | Code présent (Android + backend) | Non vérifié |
| Matching acquéreurs / biens | Code déterministe présent | Non vérifié |
| Estimation DVF / délai de vente | Code Android + domain Python | Non vérifié live |
| Urbanisme / cadastre / BAN | Services présents | Non vérifié |
| Stripe billing / webhooks | Code + signature HMAC | Non vérifié end-to-end |
| IA multi-fournisseurs / Monty AI Core | Code + tests | Non vérifié coûts / protection |
| Multi-agences isolation | RLS + rules + RBAC | Preuve runtime manquante |
| Flutter multiplateforme | Branche + PR #4 draft | Non fusionnée |
| Tests Android Release | Non observés | Priorité |

---

## 8. Prochaines priorités (ordre)

1. Corriger le masquage CI (`|| true` sur lint).
2. Documenter et tester l’isolation multi-agences (PostgreSQL RLS + Firestore).
3. Vérifier et durcir les webhooks Stripe.
4. Stabiliser et prouver les tests backend + Firestore.
5. Auditer les dépendances.
6. Conserver PR #4 draft ouverte.
7. Améliorer progressivement CRM, estimation, IA selon preuves.

---

## 9. Historique

- **2026-11-30** : Création du registre. Audit initial basé sur arborescence, README, workflows, migrations, routers et docs existants. Aucune modification destructive. Aucune fusion.

**Prochaine action autonome :** correction du workflow CI et mise à jour de ce registre.
