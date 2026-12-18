# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-18 12:06 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS + Redis + Stripe + Monty AI Core + DPE ADEME + DVF + stockage objet. Dépendances récentes : FastAPI==0.168.0, sentry-sdk[fastapi]==2.78.0 (requirements.txt sur main).
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Kotlin/Firebase/Room conservés.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933`. Nombreuses PRs draft OpenHands pour cycles documentaires (ex. #116, #117, #118 sur auth optionnelle fail-closed, vérifications indépendantes). Issues ouvertes notables : #93 (plan fiabilisation site web P0-P3), #87 (configuration All Hands / agents). CI Monty CI structurée (backend + PG + Firestore + frontend + Android unit + release-guard). Aucune fusion ni déploiement effectué par cet agent.

**Statuts globaux :** Fonctionnalités majoritairement partiellement fonctionnelles ou non vérifiées sans preuves E2E multi-agences complètes, tests de charge, restauration, Android Release signés reproductibles. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Renforcements récents sur branches (fail-closed optional tenant). Tests unitaires présents. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Persistance PostgreSQL démontrée sur branches antérieures. E2E navigateur partiels. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core | Partiellement fonctionnel | Multi-fournisseurs présent. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | |
| Cadastre / Urbanisme | Partiellement fonctionnel | PR #90 draft pour IGN réel. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | |
| Documents / Copropriété / Espaces | Partiellement fonctionnel | |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore complexes + tests. RLS PostgreSQL. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft intacte. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / À finaliser | Unit verts. Release-guard dans CI. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée. |
| Public leads / Neutral queue | Partiellement fonctionnel | |

## 3. API et routes principales (FastAPI v1)

Code présent pour auth, crm, billing, marketplace, portfolio, monty-ai, notaries-rnic, price-index, interconnect, etc. Isolation multi-agences à confirmer par tests reproductibles.

## 4. Modèles de données & Migrations

- PostgreSQL Alembic : tête actuelle autour de 0039 sur branches récentes (neutral lead assign). Main avancée.
- Firestore : règles + firestore.test.js.
- Room Android : entities locales.

## 5. Interfaces & Workflows

- Android Compose, Next.js.
- Workflows : monty-ci.yml (backend PG tests, Firestore, frontend lint/typecheck/build, Android unit + release-guard), android-instrumented.yml, web-crm-validation.yml.
- Statut CI : structuré, Android instrumented récurrent à surveiller (B-003 mentionné dans cycles récents).

## 6. Dépendances

- Backend : FastAPI 0.168.0, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, sentry-sdk 2.78.0, etc.
- Frontend : Next 15.5+, React 19.
- À auditer : vulnérabilités via pip-audit / npm audit (non exécuté dans ce cycle).

## 7. Branches et PRs

- Nombreuses PRs ouvertes (draft majoritaire, dont cycles docs OpenHands #116+).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**.
- Issues : #93 (backlog site web), #87 (All Hands).
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend unittest sur CI avec PG réel + RLS proof.
- Frontend typecheck/lint/build.
- Firestore emulator.
- Android unit.
- Manquants : charge, sécurité multi-agences exhaustifs, restauration, Flutter, non-régression complète.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase + tenant).
2. Stripe webhooks.
3. Configuration production / secrets.
4. Échecs CI Android récurrents.
5. Preuves de restauration / non-régression.
6. Dépendances.
7. IA data protection.
8. Conflits potentiels PR #4 (sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (Android instrumented).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre.
9. Auditer vulnérabilités et Firebase rules en détail.

## 11. Historique des notes

- **2026-12-18 12:06 (ce cycle)** : Audit actualisé sur main `03c5933`. Dépendances backend à jour (FastAPI 0.168, sentry 2.78). Nombreux cycles docs OpenHands récents (auth fail-closed). PR #4 intacte. Issues #93/#87 ouvertes. Comparaison à 2026-12-11 : progression main + agents docs. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent (SHA `44a1286`).
- Cycles antérieurs : 2026-12-06, etc.
- Comparaison : Progression continue sur branches et main. Flutter #4 préservée. Aucun 100 % déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
