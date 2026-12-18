# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-18 11:10 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à ~0039) + Redis + Stripe + Monty AI Core + DPE ADEME + DVF + stockage.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue). PR #27 et #51 empilées. Kotlin/Firebase/Room conservés.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933`. Nombreuses PRs draft ouvertes (auth fail-closed #114, readiness #113, docs all-hands cycles). CI Monty CI souvent en échec sur Android (Firebase stub/config, instrumented). Issue #74 (certification) et #87 (All Hands) actives. PR #4 intacte.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 %. Preuves E2E multi-agences complètes, tests de charge, Android Release signés et restauration backups manquantes.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Correctif fail-closed en cours (PR #114). Isolation sous audit. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères) | Partiellement fonctionnel | Persistance PostgreSQL démontrée sur branches. Kanban/relances E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. |
| Marketplace / Annonces | Partiellement fonctionnel | RLS + feeds. |
| Billing / Stripe | Partiellement fonctionnel / À auditer | Webhooks à confirmer. |
| Monty AI Core | Partiellement fonctionnel | Multi-fournisseurs présent. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. |
| DPE / Diagnostics | Partiellement fonctionnel | ADEME connecteur. |
| Cadastre / Urbanisme | Partiellement fonctionnel | |
| Notaires / RNIC | Partiellement fonctionnel | Isolation en cours. |
| Documents / Copropriété | Partiellement fonctionnel | |
| Multi-agences isolation (RLS + Firebase) | Partiellement fonctionnel / En renforcement | Migrations RLS, règles Firestore. |
| Flutter | Absente / En préparation | PR #4 draft. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unit verts. Instrumented rouges (B-003). |
| Persistance CRM | Partiellement fonctionnel | |
| Public leads / Neutral queue | Partiellement fonctionnel | |

## 3. API et routes principales

Routes FastAPI v1 présentes : auth, crm, billing, marketplace, portfolio, monty-ai, notaries-rnic, price-index, interconnect, etc. Isolation multi-agences à confirmer par tests PostgreSQL réels.

## 4. Modèles de données & Migrations

PostgreSQL : chaîne Alembic jusqu'à 0039 sur branches récentes. Firestore règles + tests emulator. Room Android.

## 5. Interfaces & Workflows

Workflows : monty-ci.yml (backend, frontend, Android unit, Firestore), web-crm-validation.yml, android-instrumented.yml. CI main : échecs Android récurrents.

## 6. Dépendances

Backend requirements.txt, frontend package.json, Android Gradle. Audit vulnérabilités en cours (pas d'invention).

## 7. Branches et PRs

Nombreuses branches agent/* et docs/*. PRs ouvertes majoritairement draft : #114 (auth), #113 (readiness), #118/#117/#116 (docs cycles), #4 Flutter (intact, draft, non fusionnée). Aucune fusion.

## 8. Tests et résultats

Backend unittest OK sur CI quand non bloqué. Frontend typecheck/lint/build. Playwright sur branches. Android instrumented échecs. Manquants : charge, sécurité multi-agences complets, restauration, Flutter E2E.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + tenant context + Firebase).
2. Auth downgrade anonyme (adressé en PR #114).
3. Stripe webhooks.
4. Secrets / config production / readiness (PR #113).
5. Échecs CI Android (Firebase stub vs real).
6. Grants excessifs potentiels (issue #74).
7. Protection IA / données.

## 10. Prochaines priorités

1. Préserver l'existant + PR #4 intacte.
2. Sécuriser isolation multi-agences et auth (suivre #114).
3. Stabiliser CI Android (Firebase config, instrumented).
4. Certifier migrations/RLS (issue #74).
5. Auditer Stripe et production config.
6. Compléter tests E2E multi-agences et non-régression.
7. Améliorer CRM/immobilier progressivement.
8. Maintenir ce registre.

## 11. Historique des notes

- **2026-12-18 11:10 (ce cycle)** : Audit complet actualisé sur main `03c5933`. PRs récentes #114/#113/#118 etc. documentées. CI Android en échec. PR #4 vérifiée intacte. Comparaison à 2026-12-11 : progression sur branches sécurité/docs, main avancée, CI non pleinement verte. Document mis à jour. Aucune modification métier.
- **2026-12-11 14:15** : Audit précédent (SHA `44a1286`).
- Cycles antérieurs : progression continue sur branches, main stable relative. Aucun 100 % déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
