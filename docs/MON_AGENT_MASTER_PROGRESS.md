# MON-AGENT — Registre de Pilotage Central

**Date de création / dernière mise à jour :** 2026-11-30 (CET)  
**Commit de référence (main) :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd`  
**Branche de travail :** `docs/master-progress-audit-grok-2026-11-30`  
**Auteur :** Agent autonome senior (Grok)

---

## 1. État réel du projet (synthèse)

Plateforme immobilière multi-agences, multi-pays (FR prioritaire, PT isolé), tri-plateforme :

| Couche | Technologie | Emplacement | Statut observé |
|--------|-------------|-------------|------------------|
| Mobile Android | Kotlin + Jetpack Compose + Room + Firestore + App Check + Firebase AI Logic | `app/` | Code riche et étendu (MainActivity ~32k lignes, ViewModels, services DVF/urbanisme/CRM/seller/buyer). **Non vérifié end-to-end en runtime.** |
| Backend SaaS | FastAPI + SQLAlchemy + Alembic + PostgreSQL 16 RLS + Redis/ARQ + Stripe | `monty-saas/backend/` | Architecture multi-tenant (migrations 0001–0012). Tests unitaires nombreux. Isolation RLS et webhooks non prouvés en production. |
| Frontend Web | Next.js 15 + React 19 + TypeScript + Tailwind | `monty-saas/frontend/` | Pages et composants présents. **Lint masqué en CI (`|| true`).** |
| Firebase | Firestore Rules + tests émulateur | `firestore.rules`, `firestore.test.js` | Règles détaillées (multi-agence, claims staff/advisor). Tests présents. |
| CI | GitHub Actions | `.github/workflows/monty-ci.yml` | Backend unittest + Android unit tests + frontend typecheck/build. **Lint masqué. Job Android rouge (référence manquante). Aucun run sur le SHA main actuel.** |
| Flutter | Migration multiplateforme | Branches `migration/flutter-multiplatform-2026-11`, `agent/flutter-multiplatform` + PR #4 / #27 / #51 | **PR #4 ouverte, draft, non fusionnée** (conservée obligatoirement). Flutter absent de `main`. |

**Principe appliqué :** présence de code ≠ fonctionnalité opérationnelle et testée.

---

## 2. Inventaire des branches et PR (extrait principal)

**Branches actives notables (non exhaustif) :**
- `main`
- Nombreuses `agent/*`, `fix/*`, `docs/*`, `audit/*`, `security/*`, `hardening/*`

**PR ouvertes importantes (majoritairement draft) :**
- **#4** — feat(mobile): migration Flutter multiplateforme — **draft, ouverte, à conserver ainsi**
- #50 — fix backend migrations Alembic/DSN + audit
- #51 — audit Flutter + correctifs concurrence CRM
- #52 — audit QA-PERFORMANCE (P0 Firebase ADMIN_STAFF, CI, etc.)
- Nombreuses autres (#26, #40, etc.) sur sécurité, CI, RLS, CRM.

Aucune fusion effectuée. Aucune suppression de branche. Aucune modification de main.

---

## 3. Migrations PostgreSQL

Présentes dans `monty-saas/backend/alembic/versions/` :
- 0001 initial multi-tenant RLS
- ... jusqu'à 0012 v3 orchestrator & seller orders

**Statut :** code et SQL présents. Application et tests d’isolation multi-agences non exécutés dans cet audit (nécessite DB de test). Problèmes connus de longueur version_num et DSN (traités dans PR #50).

---

## 4. API et routes principales (`/api/v1`)

Routers inclus : news, crm, marketplace, billing, legal_agents, portfolio, notaries_rnic, interconnect, monty_ai, mobile_releases, price_index + router principal (auth, health, team, firebase-exchange, etc.).

**Statut :** code présent et structuré (RBAC, rate limiting, JWT, Stripe signature, sanitizers). Non vérifié en runtime intégration. P0 connu : firebase-exchange 500 sur certains rôles (ADMIN_STAFF manquant).

---

## 5. Tests

- Backend : suite importante dans `monty-saas/backend/tests/`.
- Firestore : `firestore.test.js` + `npm test` (émulateur).
- Android : `gradle :app:testDebugUnitTest` dans CI (actuellement rouge).
- Frontend : typecheck + build ; lint masqué.

**Résultats CI réels non rejoués ici.** Aucun résultat inventé. Aucun run CI sur le SHA main actuel.

---

## 6. Risques et défauts prioritaires observés (P0/P1)

1. **CI masque les erreurs ESLint** (`npm run lint || true` dans monty-ci.yml) — interdit par les règles. À corriger immédiatement.
2. **Job Android rouge** : Unresolved reference 'default_web_client_id'.
3. **Firebase exchange 500** pour certains rôles (MontyRole.ADMIN_STAFF manquant) — P0.
4. Isolation multi-agences (RLS PostgreSQL + rules Firestore) — code présent, preuve d’isolation inter-agences non démontrée en test runtime dans cet audit.
5. Webhooks Stripe et flux paiement vendeur — code de vérification HMAC présent ; intégration live non vérifiée.
6. Tests non hermétiques (APK manquant, etc.).
7. PR #4 Flutter doit rester ouverte et draft.
8. Dépendances : Dependabot alerts non accessibles (permissions). À scanner autrement.
9. Configuration production (secrets, App Check, restriction clés Firebase) documentée mais non vérifiée en environnement réel.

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

1. Corriger le masquage CI (`|| true` sur lint) et rendre la CI déclenchable/fonctionnelle sur main.
2. Corriger le job Android et les erreurs de compilation.
3. Corriger le P0 Firebase exchange (ADMIN_STAFF).
4. Documenter et tester l’isolation multi-agences (PostgreSQL RLS + Firestore).
5. Vérifier et durcir les webhooks Stripe.
6. Stabiliser et prouver les tests backend + Firestore.
7. Auditer les dépendances.
8. Conserver PR #4 draft ouverte.
9. Améliorer progressivement CRM, estimation, IA selon preuves.

---

## 9. Historique

- **2026-11-30** : Création/mise à jour du registre. Audit initial basé sur arborescence, README, workflows, migrations, routers, docs existants, branches et PR ouvertes (dont #50/#51/#52). Aucune modification destructive. Aucune fusion. Aucune simulation de succès.

**Prochaine action autonome :** correction du workflow CI (suppression du `|| true`) sur branche dédiée + tests, puis mise à jour de ce registre.
