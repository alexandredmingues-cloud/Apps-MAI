# MON-AGENT — Registre de pilotage central

**Date de mise à jour :** 2026-12-03 14:10 CET  
**Branche de référence analysée :** `main` (SHA `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`) + branches actives (fix/site-completion-2026-12-02, infra/coolify-migration-2026-12-03, etc.)  
**Auteur :** Audit autonome continu (Grok 4.7)  
**Statut :** Audit actualisé — aucune fonctionnalité déclarée 100 % sans preuve d’exécution. Comparaison systématique aux audits précédents (branches docs/master-progress-*).

## 1. État réel du projet

Plateforme immobilière multi-pays (FR active, PT isolé) tri-plateforme :
- Android Kotlin / Jetpack Compose + Room + Firebase (Firestore + Auth + App Check + AI Logic)
- Backend FastAPI + PostgreSQL 16 + RLS + Redis + Stripe + Monty AI Core multi-moteurs
- Frontend Next.js 15.5+ / React 19 + i18n
- Migration Flutter préparée (PR #4 draft, non fusionnée — contrainte respectée)

Kotlin, Firebase, Firestore, Room et fonctionnalités existantes conservés. Aucune fusion, aucun déploiement production effectué.

**Évolution depuis audit précédent (matin 2026-12-03) :** Activité continue sur branches fix/ et infra/. CI web-crm-validation verte sur branches récentes. Monty CI sur main stable. Nombreuses PRs draft ouvertes (~35+). PR #4 Flutter inchangée (draft, non fusionnée). Pas de fusion ni déploiement.

## 2. Inventaire des fonctionnalités

| Domaine | Statut | Notes |
|---------|--------|-------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation sous audit actif (PRs sécurité ouvertes) |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances) | Partiellement fonctionnel | Critères persistés, matching amélioré sur fix/site-completion (PR #64). Tests unitaires + E2E API + Playwright OK sur branches. Persistance PostgreSQL démontrée. |
| Portefeuille / Visites / Offres | Partiellement fonctionnel | Code présent ; non vérifié E2E navigateur complet |
| Marketplace / Annonces | Partiellement fonctionnel | Feeds autorisés + RLS |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Webhooks et seller packs présents ; sécurité signature et idempotence à confirmer avec preuves |
| Monty AI Core (multi-fournisseurs) | Partiellement fonctionnel | Architecture présente ; mémoire / coûts / protection à durcir |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Services Android + backend |
| DPE / Diagnostics / Cadastre / Urbanisme | Partiellement fonctionnel | Connecteurs présents |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Migrations 0009+ ; isolation tenant en cours (PR #63) |
| Android Kotlin (Room, Firebase, Compose) | Partiellement fonctionnel | Unit tests OK en CI ; instrumented souvent en échec |
| Next.js frontend | Partiellement fonctionnel | typecheck/lint/build dans CI (web-crm-validation) |
| Flutter multiplateforme | Absente / En préparation | PR #4 draft uniquement (conservée ouverte, non fusionnée) |
| Tests E2E / charge / sécurité multi-agences | En cours | Playwright CRM + isolation, ARQ restart, unitaires backend élevés sur branches actives |

## 3. API et routes principales (`/api/v1`)

- Auth : `/auth/register`, `/auth/login`, `/auth/register-client`, `/team/invites*`, Firebase exchange, rate-limiting
- CRM (critères, matching, followups), Portfolio, Marketplace, Billing (Stripe), News, Monty AI, Notaires/RNIC, Interconnexions, Legal agents, Mobile releases, Price index
- `/health` avec probes DB/Redis

## 4. Modèles et migrations

Sur `main` : Alembic `0001` → `0012` (multi-tenant RLS, CRM, marketplace, RNIC, AI, price index, seller packs).

Sur branches actives (ex. fix/site-completion, certification) : extensions jusqu'à ~0031 (signed RLS, etc.). Voir `monty-saas/docs/DATABASE.md` et PRs sécurité.

Règles Firebase (firestore.rules) : default-deny, isolation agences via memberUids + status ACTIVE, claims staff/advisor, validation forte des données CRM/properties.

## 5. Workflows GitHub

- `.github/workflows/monty-ci.yml` : backend tests + Postgres, Firestore rules, Next.js, Android unit tests (sur main/develop) — stable sur main
- `web-crm-validation.yml` : backend PostgreSQL + Redis + frontend + Playwright (sur branches fix/) — verte récemment
- Autres : android-instrumented, flutter-multiplatform, monty-audit, grok-code-audit
- Échecs fréquents sur Android instrumented ; backend/frontend souvent verts sur branches récentes

## 6. Branches et PRs

- Nombreuses branches `docs/`, `fix/`, `audit/`, `test/`, `infra/`, `migration/`
- ~35+ PRs ouvertes, majoritairement draft (non fusionnées)
- PR #4 Flutter obligatoire ouverte/draft/non fusionnée
- PR #64 (CRM web) active avec CI verte ; Vercel rouge (quota)
- PR #63 (isolation tenant interconnexions), #60 (Supabase RLS secrets), #75 (Coolify migration prep), etc.
- Aucune fusion effectuée depuis le dernier audit

## 7. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL, Firebase rules, tenant context) — en cours de renforcement (PRs ouvertes)
2. Échecs CI Android instrumented récurrents
3. Stripe webhooks et persistance CRM (améliorée mais à confirmer avec tests de charge/sécurité)
4. Configuration production / secrets / Supabase RLS provisioning (PR #60)
5. Absence de preuves complètes de non-régression et de restauration sur toutes plateformes
6. Dépendances vulnérables à vérifier (pip-audit / npm audit)

## 8. Prochaines priorités

1. Consolider isolation tenant (suite PR #63 et sécurité)
2. Finaliser et documenter tests E2E Playwright + ARQ
3. Résoudre échecs CI Android instrumented
4. Auditer Firebase rules + Stripe webhooks avec preuves reproductibles
5. Stratégie de tests complète (unitaires, intégration, sécurité, E2E, Android, Flutter, restauration)
6. Maintien de ce registre à chaque cycle
7. Recherche open-source pertinente (CRM, carto, docs, IA) uniquement si bénéfice réel

## 9. Historique

- **2026-12-03 14:10** : Mise à jour continue PM. Confirmation structure stable, activité sur branches, PR #4 intacte. Comparaison aux audits matin/précédents. Aucune correction de code métier poussée sur main. Document sur branche dédiée.
- **2026-12-03 matin** : Mise à jour continue. Confirmation CI main verte, activité intense sur branches CRM/sécurité.
- **2026-12-02** : Créations et mises à jour initiales du registre.

---
*Ce document est mis à jour de manière continue. Comparaison systématique aux audits précédents. Aucune déclaration de 100 % sans preuves. PR #4 Flutter reste ouverte, en brouillon et non fusionnée.*
