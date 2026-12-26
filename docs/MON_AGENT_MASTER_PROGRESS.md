# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-26 ~22:00 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante (Kotlin/Firebase/Room conservés), aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL (RLS, migrations main jusqu'à ~0039) + Redis + Stripe + Monty AI Core multi-moteurs + DPE/DVF/Cadastre.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés.

**Évolution depuis audit précédent (2026-12-11 et cycles docs 2026-12-26 matin) :** Main stable à SHA `03c5933`. Nombreuses PRs draft ouvertes (~69), empilées sur sécurité RLS (#128 → #129 → #132 migrations 0040-0043). CI : Monty CI et Web CRM Validation souvent vertes sur branches sécurité, Android instrumented/Firebase secrets récurrents échecs. PR #4 Flutter intacte. Aucune fusion ni déploiement effectué.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées » (preuves E2E multi-agences, charge, restauration, Android Release manquantes). Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant renforcée sur branches RLS. Non vérifié E2E complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères PostgreSQL, matching. Tests unitaires/API/Playwright partiels. Relances/Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture présente. Mémoire/coûts/à durcir (RLS sur logs). |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Services + cache. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services + PR #90 (IGN). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations main ~0039. Branches 0040-0043 pour role gates, persisted role, user scope. Tests RLS réels. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft. Parité non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts. Instrumented/Firebase config échecs. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci sur branches. |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`, `/crm/*`, `/billing/*`, `/marketplace/*`, `/portfolio/*`, `/monty-ai/*`, `/notaries-rnic/*`, `/price-index/*`, `/geo/*` (cadastre), etc.

Statut : code + tests partiels, isolation multi-agences en cours de durcissement via RLS.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations main jusqu'à ~0039_neutral_lead_assign. Branches empilées : 0040/0041 (démotion/persisted role #128), 0042 (Monty AI user scope #129), 0043 (role gates A-37 #132).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : fail-closed renforcé, tests RLS sous rôle monty_app. Certification complète (issue #74) en cours.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map...).
- Next.js frontend (pro + public).
- Workflows : monty-ci.yml (backend, frontend, Android unit, Firestore), web-crm-validation.yml, android-instrumented.yml.
- Statut CI : verts sur branches sécurité pour Web CRM ; Android Firebase secrets et instrumented récurrents échecs. Vercel quotas.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI/etc.
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
- À auditer : pip-audit/npm audit/Dependabot. Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~69 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Branch migration/flutter-multiplatform-2026-11.
- Prioritaires sécurité : #132 (0043 role gates), #129 (0042 AI scope), #128 (0040/0041 demotion).
- Docs multiples pour ce registre.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest (600+ tests sur branches récentes, OK avec skips).
- Frontend : typecheck/lint/build verts.
- Firestore rules : tests emulator.
- Android unit : verts. Instrumented : à finaliser.
- Playwright E2E : verts sur branches.
- Manquants : charge, sécurité multi-agences exhaustive, restauration backups, Flutter, non-régression complète, Android release signé.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL role gates + persisted membership + Firebase rules) — renforcement actif sur PRs #128-132.
2. Stripe webhooks (signature, idempotence).
3. Secrets / config production / Firebase CI.
4. Échecs CI Android instrumented récurrents.
5. Absence preuves non-régression/restauration complètes.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts (logs agent).
8. Grants CI excessifs potentiels.
9. Conflits potentiels PR #4 (non fusionnée).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (finaliser/valider stack RLS 0040-0043 sans fusion).
3. Stabiliser CI (Android instrumented, Firebase secrets).
4. Corriger bugs ouverts avec tests reproductibles (issue #74 certification).
5. Compléter stratégie tests (unit, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source si bénéfice réel + licence OK.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-26 ~22:00 (ce cycle)** : Audit actualisé. SHA main `03c5933`. Stack RLS #128/#129/#132 en cours (role gates, user scope, demotion). ~69 PRs open draft. PR #4 vérifiée intacte. CI partielle. Comparaison à cycles précédents : progression sécurité sur branches, main stable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-26 12:06** : Audit intermédiaire. SHA `03c5933`. Migrations main 0039. CI Android B-003. PRs #128-132 notées.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. 42 PRs.
- Cycles antérieurs : progression continue branches, Flutter #4 préservée. Aucun 100 % déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
