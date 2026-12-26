# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-26 17:10 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à **0039** sur main : neutral public lead assignment) + Redis + Stripe + Monty AI Core + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public + APK.
- **Flutter** : PR #4 ouverte, draft, non fusionnée (contrainte absolue). Squelette + CI partielle. Kotlin/Firebase/Room conservés.

**Évolution depuis cycle précédent (PR #131 / 2026-12-25 21:10) :** Main stable à `03c5933`. CI Monty CI sur main en échec récurrent (Android Firebase config mismatch, instrumented). Nombreuses PRs draft empilées pour RLS : #128 (A-33/A-35), #129 (A-28 isolation user Monty AI via 0042), **#132 (A-37 portes de rôle sur policies tenant via 0043, empilée)**. ~69 PRs ouvertes (majoritairement draft). Issue #74 (certification CI/RLS/Firebase/ARQ) ouverte. Aucune fusion ni déploiement.

**Statuts globaux :** Fonctionnalités majoritairement partiellement fonctionnelles ou non vérifiées. Preuves E2E multi-agences, charge, restauration, Android Release signés incomplets. Aucune déclaration 100 %.

## 2. Inventaire des fonctionnalités (statut par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase | Partiellement fonctionnel | Isolation tenant sous audit intensif (PRs RLS). |
| CRM (contacts, matching, etc.) | Partiellement fonctionnel | Persistance PostgreSQL démontrée sur branches. Kanban/relances E2E incomplets. |
| Portefeuille / Visites / Offres | Partiellement fonctionnel | Code présent. |
| Marketplace / Feeds | Partiellement fonctionnel | RLS + feeds. |
| Billing / Stripe | Partiellement fonctionnel / À auditer | Webhooks à confirmer signature/idempotence/isolation. |
| Monty AI Core | Partiellement fonctionnel | Multi-fournisseurs. Isolation user renforcée en PR #129/#132. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Fiabilité à valider. |
| DPE / Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC | Partiellement fonctionnel | Isolation en cours. |
| Documents / Espaces vendeur-acquéreur | Partiellement fonctionnel | Android + backend. |
| Multi-agences isolation (RLS) | En renforcement | Migrations à 0039 main, 0043 sur branches. Sondes et tests en PRs. |
| Flutter | En préparation | PR #4 draft intacte. Parité non démontrée. |
| Tests Android | Partiellement / Défectueux | Unit OK ; instrumented et config Firebase récurrents échecs. |
| Public leads | Partiellement fonctionnel | Durci (opt-in, neutre, rate limit). |

## 3. API et routes principales

FastAPI v1 : auth, crm, billing, marketplace, portfolio, monty-ai, notaries-rnic, news, price-index, mobile-releases, interconnect, legal-agents.

## 4. Modèles & Migrations

- PostgreSQL Alembic : 0001 à 0039 sur main (neutral lead assign). Branches jusqu'à 0043 (role gates A-37).
- Firestore rules complexes + tests emulator.
- Room Android local.

## 5. Interfaces & Workflows

- Android Compose, Next.js pro/public.
- Workflows : monty-ci.yml (backend PG tests + RLS, frontend lint/typecheck/build, Android unit + release guard, Firestore).
- CI main : échecs récents (Firebase project_id mismatch, instrumented). Branches sécurité souvent vertes sur tests backend.

## 6. Dépendances

Backend requirements.txt (FastAPI 0.168.0, SQLAlchemy, Alembic, Redis, Stripe, OpenAI...). Frontend Next/React. Android Compose/Room/Firebase. Audit vulnérabilités à poursuivre (pip-audit, npm audit).

## 7. Branches et PRs

- ~69 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**.
- Prioritaires sécurité : #128 (révocation RLS), #129 (A-28 Monty AI 0042), #132 (A-37 0043).
- Autres : docs progress (#131, #130), CI fixes, CRM, etc.
- Aucune fusion effectuée.

## 8. Tests et résultats

- Backend : unittest + tests RLS réels (verts sur branches sécurité, ex. 600+ tests sur #132).
- Frontend : lint/typecheck/build verts sur main récents.
- Firestore : emulator tests verts.
- Android : unit verts ; instrumented/config Firebase échecs récurrents.
- Manquants : charge, restauration backups, E2E multi-agences complets, Flutter parité, ARQ restart complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences RLS (renforcement actif via PRs empilées #128/#129/#132).
2. Stripe webhooks.
3. Config production / secrets / Firebase.
4. Échecs CI Android récurrents.
5. Preuves non-régression / restauration incomplètes.
6. Dépendances.
7. Protection IA / coûts / données.

## 10. Prochaines priorités

1. Préserver existant + PR #4 intacte.
2. Poursuivre sécurisation RLS (revues sur #128/#129/#132).
3. Stabiliser CI (Firebase secrets, instrumented).
4. Certification issue #74.
5. Compléter tests (sécurité multi-agences, E2E, Android).
6. Améliorer CRM / immobilier / IA progressivement.
7. Maintenir registre.

## 11. Historique des notes

- **2026-12-26 17:10 (ce cycle)** : Audit actualisé. SHA main 03c5933 confirmé. Migrations main à 0039. CI main en échec (Android Firebase). ~69 PRs open. PRs #128/#129/#132 prioritaires pour RLS (jusqu'à 0043). PR #4 intacte. Comparaison à cycle 21:10 : prise en compte de #132 A-37, mise à jour inventaire. Aucune modification destructive.
- Cycles précédents (12-25, 12-11, etc.) : progression sur branches sécurité, main stable. Flutter préservée.

---

*Document vivant. Comparaison systématique aux audits précédents. Preuves requises. Aucune fusion, déploiement, suppression ou exposition de secrets.*
