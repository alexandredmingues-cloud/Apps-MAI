# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-22 20:05 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (INTACTE), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à au moins 0039 sur branches) + Redis + Stripe + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public + APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI. Kotlin/Firebase/Room conservés. PR #27 empilée.

**Comparaison au cycle précédent (2026-12-11 / docs sur main et PRs #121/#122) :** Main avancée à `03c5933`. Nombreuses PRs draft ouvertes (61+), notamment sécurité RLS ( #126 sonde user_id, #124, #123), Flutter, docs all-hands. CI Monty CI active ; échecs récents notés sur Android instrumented et certaines branches. Issue #74 (certification) et #93 (plan fiabilisation) toujours prioritaires. Aucune fusion ni déploiement.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées » sans preuves E2E multi-agences complètes, tests de charge, restauration backups, Android Release signés et parité Flutter. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation sous audit continu (sondes RLS). |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés, matching amélioré. Tests API + Playwright partiels. Kanban/relances E2E non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture présente. Garde-fous à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers + isolation en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Sondes RLS étendues (agency + user_id) dans PRs récentes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft intacte. Parité non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts. Instrumented souvent rouge. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches. |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`, `/api/v1/crm/*`, `/api/v1/billing/*`, `/api/v1/marketplace/*`, `/api/v1/portfolio/*`, `/api/v1/monty-ai/*`, `/api/v1/notaries-rnic/*`, `/api/v1/news/*`, `/api/v1/price-index/*`, etc.

Statut : code + tests partiels, isolation à confirmer par preuves reproductibles.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à 0039+ sur branches (tête notée 0039_neutral_lead_assign). Main alignée ou antérieure.
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.

## 5. Interfaces & Workflows

- Android Compose, Next.js, workflows `monty-ci.yml` (backend PG, frontend, Android unit/release, Firestore), `android-instrumented.yml`, `web-crm-validation.yml`.
- CI main : à surveiller (Android instrumented rouge récurrent).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19.
- À auditer régulièrement : npm audit, pip-audit.

## 7. Branches et PRs

- ~61 PRs ouvertes, majoritairement draft (agents OpenHands, Grok, Codex).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits possibles avec main.
- PRs notables récentes : #126 (sonde RLS user_id), #125 (RNIC 401 retry), #121/#122 (progress), #86 (all-hands).
- Aucune fusion ni suppression.

## 8. Tests et résultats

- Backend : unittest/pytest verts sur CI (500+ tests sur branches récentes).
- Frontend : typecheck/lint/build.
- Firestore rules : verts.
- Android unit : verts. Instrumented : à finaliser.
- Playwright E2E : verts sur branches.
- Manquants : charge, sécurité multi-agences exhaustive, restauration, Flutter parité, Android release signé.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase) — sondes en cours mais angles morts restants.
2. Stripe webhooks.
3. Secrets / config production.
4. Échecs CI Android instrumented.
5. Absence preuves non-régression / restauration.
6. Dépendances.
7. Protection données IA.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (Android instrumented).
4. Corriger bugs ouverts avec tests reproductibles (#74, #93).
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche OS uniquement si bénéfice réel.
8. Maintenir ce registre.

## 11. Historique des notes

- **2026-12-22 20:05 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. PRs draft sécurité RLS actives (#126). PR #4 vérifiée intacte. Comparaison à 2026-12-11/19 : progression sur branches sécurité, main stable. Document mis à jour. Aucune modification métier destructive.
- Cycles précédents (2026-12-19, 2026-12-11, etc.) : voir historique dans versions antérieures du document.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
