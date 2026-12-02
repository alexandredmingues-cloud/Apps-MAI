# MON-AGENT — Registre de pilotage central

**Date de création :** 2026-12-02  
**Branche de référence analysée :** `main` (SHA `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`)  
**Auteur :** Audit autonome (Grok)  
**Statut :** Audit initial — aucune fonctionnalité déclarée 100 % sans preuve d’exécution

## 1. État réel du projet

Plateforme immobilière multi-pays (FR active, PT isolé) tri-plateforme :
- Android Kotlin / Jetpack Compose + Room + Firebase (Firestore + Auth + App Check)
- Backend FastAPI + PostgreSQL 16 + RLS + Redis + Stripe + Monty AI Core
- Frontend Next.js 15.5+ / React 19
- Migration Flutter préparée (PR #4 draft, non fusionnée — contrainte respectée)

Kotlin, Firebase, Firestore, Room et fonctionnalités existantes conservés.

## 2. Inventaire des fonctionnalités

| Domaine | Statut | Notes |
|---------|--------|-------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation sous audit actif |
| CRM (contacts, acquéreurs, vendeurs, matching) | Partiellement fonctionnel | Implémentations présentes ; critères et persistance en cours de correction (PRs ouvertes) |
| Portefeuille / Visites / Offres | Partiellement fonctionnel | Code présent ; non vérifié E2E |
| Marketplace / Annonces | Partiellement fonctionnel | Feeds autorisés + RLS |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Webhooks et seller packs présents ; sécurité à confirmer |
| Monty AI Core (multi-fournisseurs) | Partiellement fonctionnel | Architecture présente ; mémoire / coûts / protection à durcir |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Services Android + backend |
| DPE / Diagnostics / Cadastre / Urbanisme | Partiellement fonctionnel | Connecteurs présents |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Migrations 0009+ |
| Android Kotlin (Room, Firebase, Compose) | Partiellement fonctionnel | Unit tests OK en CI ; instrumented souvent en échec |
| Next.js frontend | Partiellement fonctionnel | typecheck/lint/build dans CI |
| Flutter multiplateforme | Absente / En préparation | PR #4 draft uniquement |
| Tests E2E / charge / sécurité multi-agences | Absente / Non vérifiée | Stratégie à construire |

## 3. API et routes principales (`/api/v1`)

- Auth : `/auth/register`, `/auth/login`, `/auth/register-client`, `/team/invites*`, Firebase exchange, `/auth/dev-session` (opt-in)
- CRM, Portfolio, Marketplace, Billing, News, Monty AI, Notaires/RNIC, Interconnexions, Legal agents, Mobile releases, Price index
- `/health` avec probes DB/Redis

## 4. Modèles et migrations

Migrations Alembic `0001` → `0012` (multi-tenant RLS, CRM, marketplace, RNIC, AI, price index, seller packs). Voir `monty-saas/docs/DATABASE.md`.

## 5. Workflows GitHub

- `.github/workflows/monty-ci.yml` : backend tests + Postgres, Firestore rules, Next.js, Android unit tests
- Échecs fréquents sur branches d’intégration (Android instrumented, lint)

## 6. Branches et PRs

- Nombreuses branches `docs/`, `agent/`, `fix/`, `audit/`
- ~33 PRs ouvertes, majoritairement draft (PR #4 Flutter obligatoire ouverte/draft/non fusionnée)
- Aucune fusion effectuée

## 7. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL, Firebase rules, tenant context)
2. Échecs CI récurrents
3. Stripe webhooks et persistance CRM
4. Configuration production / secrets
5. Absence de preuves de non-régression et de restauration

## 8. Prochaines priorités

1. Résoudre échecs CI (Android instrumented, ESLint/TS, migrations)
2. Auditer et renforcer isolation multi-agences
3. Auditer Firebase rules + Stripe webhooks
4. Stratégie de tests complète (unitaires, intégration, sécurité, E2E, Android, Flutter)
5. Maintien de ce registre à chaque cycle

## 9. Historique

- **2026-12-02** : Création du registre. Audit structurel initial terminé. Aucune correction de code métier poussée.

---
*Ce document est mis à jour de manière continue. Comparaison systématique aux audits précédents. Aucune déclaration de 100 % sans preuves.*
