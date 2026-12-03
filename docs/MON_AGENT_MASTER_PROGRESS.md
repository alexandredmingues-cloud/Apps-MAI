# MON-AGENT — Registre de pilotage central

**Date de mise à jour :** 2026-12-03  
**Branche de référence analysée :** `main` (SHA `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`)  
**Auteur :** Audit autonome continu (Grok)  
**Statut :** Audit actualisé — aucune fonctionnalité déclarée 100 % sans preuve d’exécution. Comparaison aux audits précédents (branches docs/master-progress-*).

## 1. État réel du projet

Plateforme immobilière multi-pays (FR active, PT isolé) tri-plateforme :
- Android Kotlin / Jetpack Compose + Room + Firebase (Firestore + Auth + App Check)
- Backend FastAPI + PostgreSQL 16 + RLS + Redis + Stripe + Monty AI Core
- Frontend Next.js 15.5+ / React 19
- Migration Flutter préparée (PR #4 draft, non fusionnée — contrainte respectée)

Kotlin, Firebase, Firestore, Room et fonctionnalités existantes conservés.

**Évolution :** Activité intense sur branches fix/, test/ et docs/. Nombreuses PRs draft ouvertes (~35+). CI backend souvent verte (tests unitaires élevés). Frontend typecheck/lint/build OK sur branches récentes. Android instrumented souvent en échec. Vercel parfois bloqué (quota). Aucune fusion, aucun déploiement production.

## 2. Inventaire des fonctionnalités

| Domaine | Statut | Notes |
|---------|--------|-------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation sous audit actif (PRs sécurité ouvertes) |
| CRM (contacts, acquéreurs, vendeurs, matching, critères) | Partiellement fonctionnel | Critères persistés et matching améliorés sur branches fix/site-completion (PR #64 et suite). Tests unitaires + E2E API OK. Playwright E2E en cours. |
| Portefeuille / Visites / Offres | Partiellement fonctionnel | Code présent ; non vérifié E2E navigateur complet |
| Marketplace / Annonces | Partiellement fonctionnel | Feeds autorisés + RLS |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Webhooks et seller packs présents ; sécurité à confirmer (priorité) |
| Monty AI Core (multi-fournisseurs) | Partiellement fonctionnel | Architecture présente ; mémoire / coûts / protection à durcir |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Services Android + backend |
| DPE / Diagnostics / Cadastre / Urbanisme | Partiellement fonctionnel | Connecteurs présents |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Migrations 0009+ ; isolation tenant en cours |
| Android Kotlin (Room, Firebase, Compose) | Partiellement fonctionnel | Unit tests OK en CI ; instrumented souvent en échec |
| Next.js frontend | Partiellement fonctionnel | typecheck/lint/build dans CI |
| Flutter multiplateforme | Absente / En préparation | PR #4 draft uniquement (conservée ouverte, non fusionnée) |
| Tests E2E / charge / sécurité multi-agences | En cours | Playwright CRM + isolation, ARQ restart, unitaires backend élevés |

## 3. API et routes principales (`/api/v1`)

- Auth : `/auth/register`, `/auth/login`, `/auth/register-client`, `/team/invites*`, Firebase exchange, `/auth/dev-session` (opt-in)
- CRM (critères, matching, followups), Portfolio, Marketplace, Billing, News, Monty AI, Notaires/RNIC, Interconnexions, Legal agents, Mobile releases, Price index
- `/health` avec probes DB/Redis

## 4. Modèles et migrations

Sur `main` : Alembic `0001` → `0012` + extensions jusqu'à `0029` visibles (multi-tenant RLS, CRM, marketplace, RNIC, AI, price index, seller packs, durcissements RLS).

Branches actives étendent davantage (jusqu'à ~0031 selon preuves).

## 5. Workflows GitHub

- `.github/workflows/monty-ci.yml` : backend tests + Postgres, Firestore rules, Next.js, Android unit tests (sur main/develop)
- Workflows additionnels sur branches (ex. web-crm-validation.yml) pour E2E et validation CRM
- Échecs fréquents sur Android instrumented ; backend/frontend souvent verts sur branches récentes

## 6. Branches et PRs

- Nombreuses branches `docs/`, `agent/`, `fix/`, `audit/`, `test/`
- ~35+ PRs ouvertes, majoritairement draft
- PR #4 Flutter obligatoire ouverte/draft/non fusionnée
- PR #64 (CRM web) et suite actives avec CI verte sur backend/frontend
- PRs récentes sur isolation tenant, Playwright E2E, Coolify migration, etc.
- Aucune fusion effectuée

## 7. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL, Firebase rules, tenant context) — en cours de renforcement
2. Échecs CI Android instrumented récurrents
3. Stripe webhooks et persistance CRM (améliorée mais à confirmer)
4. Configuration production / secrets / Supabase RLS provisioning
5. Absence de preuves complètes de non-régression et de restauration sur toutes plateformes
6. Dependabot alerts désactivées sur le dépôt

## 8. Prochaines priorités

1. Consolider isolation tenant
2. Finaliser et documenter tests E2E Playwright + ARQ
3. Résoudre échecs CI Android instrumented
4. Auditer Firebase rules + Stripe webhooks avec preuves
5. Stratégie de tests complète (unitaires, intégration, sécurité, E2E, Android, Flutter)
6. Maintien de ce registre à chaque cycle
7. Recherche open source pertinente (CRM immobilier, cartographie, etc.) avec évaluation licence/activité/sécurité

## 9. Historique

- **2026-12-03** : Mise à jour continue. Audit structurel sur main + synthèse des branches/PRs actives. Aucune correction de code métier poussée. PR #4 Flutter intacte.
- **2026-12-02 (v3)** : Mise à jour continue. Intégration états PRs #64 et suite, CI backend/frontend.
- Audits antérieurs sur branches docs/master-progress-*.

---
*Ce document est mis à jour de manière continue. Comparaison systématique aux audits précédents. Aucune déclaration de 100 % sans preuves.*
