# MON-AGENT — Registre de pilotage central

**Date de mise à jour :** 2026-12-02 (v3 continue)  
**Branche de référence analysée :** `main` (SHA `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`) + branches actives (fix/site-completion-2026-12-02 SHA `4464688138a932aed2722ceadf3c61269a693d13`)  
**Auteur :** Audit autonome continu (Grok)  
**Statut :** Audit actualisé — aucune fonctionnalité déclarée 100 % sans preuve d’exécution. Comparaison systématique à l'audit précédent (docs/mon-agent-master-progress-audit-2026-12-02).

## 1. État réel du projet

Plateforme immobilière multi-pays (FR active, PT isolé) tri-plateforme :
- Android Kotlin / Jetpack Compose + Room + Firebase (Firestore + Auth + App Check)
- Backend FastAPI + PostgreSQL 16 + RLS + Redis + Stripe + Monty AI Core
- Frontend Next.js 15.5+ / React 19
- Migration Flutter préparée (PR #4 draft, non fusionnée — contrainte respectée)

Kotlin, Firebase, Firestore, Room et fonctionnalités existantes conservés.

**Évolution depuis audit précédent :** Activité intense sur branches fix/ et test/ liées à PR #64 (CRM web). CI backend verte (jusqu'à 419 tests OK sur certaines branches), frontend typecheck/lint/build OK. Android instrumented souvent en échec. Vercel bloqué par quota. Aucune fusion.

## 2. Inventaire des fonctionnalités

| Domaine | Statut | Notes |
|---------|--------|-------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation sous audit actif (PRs sécurité ouvertes) |
| CRM (contacts, acquéreurs, vendeurs, matching, critères) | Partiellement fonctionnel | Critères persistés et matching améliorés sur fix/site-completion (PR #64). Tests unitaires + E2E API OK. Playwright E2E en PR #73. |
| Portefeuille / Visites / Offres | Partiellement fonctionnel | Code présent ; non vérifié E2E navigateur complet |
| Marketplace / Annonces | Partiellement fonctionnel | Feeds autorisés + RLS |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Webhooks et seller packs présents ; sécurité à confirmer (priorité) |
| Monty AI Core (multi-fournisseurs) | Partiellement fonctionnel | Architecture présente ; mémoire / coûts / protection à durcir |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Services Android + backend |
| DPE / Diagnostics / Cadastre / Urbanisme | Partiellement fonctionnel | Connecteurs présents |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Migrations 0009+ ; isolation tenant en cours (PR #63) |
| Android Kotlin (Room, Firebase, Compose) | Partiellement fonctionnel | Unit tests OK en CI ; instrumented souvent en échec |
| Next.js frontend | Partiellement fonctionnel | typecheck/lint/build dans CI (web-crm-validation) |
| Flutter multiplateforme | Absente / En préparation | PR #4 draft uniquement (conservée) |
| Tests E2E / charge / sécurité multi-agences | En cours | Playwright CRM + isolation (PR #73), ARQ restart (PR #72), unitaires backend élevés |

## 3. API et routes principales (`/api/v1`)

- Auth : `/auth/register`, `/auth/login`, `/auth/register-client`, `/team/invites*`, Firebase exchange, `/auth/dev-session` (opt-in)
- CRM (critères, matching, followups), Portfolio, Marketplace, Billing, News, Monty AI, Notaires/RNIC, Interconnexions, Legal agents, Mobile releases, Price index
- `/health` avec probes DB/Redis

## 4. Modèles et migrations

Sur `main` : Alembic `0001` → `0012` (multi-tenant RLS, CRM, marketplace, RNIC, AI, price index, seller packs).

Sur branches actives (ex. fix/site-completion) : extensions jusqu'à `0031_signed_rls_policy_residuals` (selon preuves CI/PRs). Voir `monty-saas/docs/DATABASE.md`.

## 5. Workflows GitHub

- `.github/workflows/monty-ci.yml` : backend tests + Postgres, Firestore rules, Next.js, Android unit tests (sur main/develop)
- `web-crm-validation.yml` (sur branches fix/) : backend PostgreSQL + Redis + frontend + artefacts
- Échecs fréquents sur Android instrumented ; backend/frontend souvent verts sur branches récentes

## 6. Branches et PRs

- Nombreuses branches `docs/`, `agent/`, `fix/`, `audit/`, `test/`
- ~35+ PRs ouvertes, majoritairement draft
- PR #4 Flutter obligatoire ouverte/draft/non fusionnée
- PR #64 (CRM web) active avec CI backend/frontend verte ; Vercel rouge (quota)
- PRs récentes #71-#73 : tests HTTP 403, ARQ restart, Playwright E2E
- Aucune fusion effectuée

## 7. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL, Firebase rules, tenant context) — en cours de renforcement
2. Échecs CI Android instrumented récurrents
3. Stripe webhooks et persistance CRM (améliorée mais à confirmer)
4. Configuration production / secrets / Supabase RLS provisioning (PR #60)
5. Absence de preuves complètes de non-régression et de restauration sur toutes plateformes

## 8. Prochaines priorités

1. Consolider isolation tenant (suite PR #63 et sécurité)
2. Finaliser et documenter tests E2E Playwright + ARQ (PRs #72/#73)
3. Résoudre échecs CI Android instrumented
4. Auditer Firebase rules + Stripe webhooks avec preuves
5. Stratégie de tests complète (unitaires, intégration, sécurité, E2E, Android, Flutter)
6. Maintien de ce registre à chaque cycle

## 9. Historique

- **2026-12-02 (v3)** : Mise à jour continue. Intégration états PRs #64/#71-#73, CI backend jusqu'à 419 tests OK, frontend OK. Comparaison à audit précédent. Aucune correction de code métier poussée sur main.
- **2026-12-02 (initial)** : Création du registre. Audit structurel initial terminé.

---
*Ce document est mis à jour de manière continue. Comparaison systématique aux audits précédents. Aucune déclaration de 100 % sans preuves.*
