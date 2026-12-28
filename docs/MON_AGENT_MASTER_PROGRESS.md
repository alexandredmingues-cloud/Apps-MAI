# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-28 22:05 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (dirty), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16/17 + RLS (migrations jusqu'à 0039 sur main, branches jusqu'à 0045) + Redis + Stripe + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée, dirty/conflits). Squelette + CI partielle. Kotlin/Firebase/Room conservés.

**Évolution depuis audit précédent (PR #144 / cycle 13:10 CET) :** Main stable à SHA `03c5933` (11+ jours). ~81 PRs ouvertes (majoritairement drafts). All Hands actif (cycles 00-120+), stack RLS/AI jusqu'à #142 (0045). CI sur main : échecs récurrents Android instrumented (B-003). Production API en repli mémoire (B-001 noté). Aucune fusion ni déploiement.

**Statuts globaux :** Fonctionnalités partiellement fonctionnelles ou non vérifiées. Aucune déclaration de 100 % sans preuves E2E multi-agences, charge, restauration, Android Release.

## 2. Inventaire des fonctionnalités (statut vérifié)

| Domaine | Statut | Notes |
|---------|--------|-------|
| Auth multi-agences / JWT / Firebase | Partiellement fonctionnel | Isolation tenant renforcée sur branches. |
| CRM (contacts, acquéreurs, vendeurs, Kanban, relances) | Partiellement fonctionnel | Persistance PostgreSQL démontrée sur branches. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. |
| Billing / Stripe | Partiellement fonctionnel / À auditer | Webhooks à confirmer. |
| Monty AI Core | Partiellement fonctionnel | Budget quotidien renforcé (A-44 sur branches). |
| DVF / Estimation / DPE / Cadastre | Partiellement fonctionnel | Services présents. |
| Multi-agences isolation (RLS) | Partiellement fonctionnel / En renforcement | Migrations jusqu'à 0045 sur branches. |
| Flutter | Absente / En préparation | PR #4 draft dirty. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unit verts, instrumented rouges (B-003). |
| Persistance CRM | Partiellement fonctionnel | Démontrée. |

## 3. API et routes principales

Code présent sous `/api/v1/*` (auth, crm, billing, marketplace, portfolio, monty-ai, etc.). Tests partiels.

## 4. Modèles & Migrations

PostgreSQL : jusqu'à 0039 main, 0045 branches. Firestore rules + tests. Room Android.

## 5. Interfaces & Workflows

Android Compose, Next.js, workflows monty-ci.yml (backend, frontend, Android unit, Firestore), android-instrumented.yml (souvent failure).

## 6. Dépendances

À auditer vulnérabilités (pip-audit, npm audit).

## 7. Branches et PRs

~81 PRs open, drafts. PR #4 intacte (dirty). All Hands stack active. Aucune fusion.

## 8. Tests et résultats

Backend ~690 tests OK sur branches récentes. Frontend OK. Android unit OK, instrumented failure. Playwright E2E OK sur branches.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase).
2. Stripe webhooks.
3. CI Android instrumented (B-003).
4. Production fallback mémoire (B-001).
5. Secrets / config prod.
6. Dépendances.
7. IA coûts / protection.

## 10. Prochaines priorités

1. Préserver existant (Kotlin, Firebase, Room, PR #4).
2. Sécuriser isolation et Stripe.
3. Stabiliser CI Android.
4. Corriger bugs avec tests.
5. Compléter tests (E2E, charge, restauration).
6. Améliorer CRM et immobilier.
7. Maintenir registre.

## 11. Historique des notes

- **2026-12-28 22:05 (ce cycle)** : Audit actualisé. SHA main 03c5933. ~81 PRs. All Hands actif. PR #4 dirty intacte. CI Android rouge. Comparaison à cycle 13:10 : progression documentaire et branches RLS/AI. Aucune modif métier.
- **2026-12-28 13:10 (PR #144)** : Audit similaire, production fallback noté.
- **2026-12-11** : Audit précédent sur main.

---

*Document vivant. Preuves requises. Aucune fusion, déploiement, suppression ou exposition de secrets.*
