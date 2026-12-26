# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-26 15:13 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés, mergeable_state dirty), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient. Conservé intégralement.
- **Backend SaaS** : FastAPI + PostgreSQL (RLS, migrations 0001 à **0039_neutral_public_lead_assignment** sur main) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : draft, mergeable_state dirty (conflits). Branche: migration/flutter-multiplatform-2026-11.

**Évolution depuis audit précédent (2026-12-26 14:00 / 2026-12-11) :** Main stable à `03c5933`. Migrations sur main jusqu'à 0039. PRs draft de sécurité RLS actives et en évolution (#132 A-37 migration 0043 avec corrections RETURNING et portes d'adhésion, #129 A-28, #128 A-33/A-35). Issues #93 (backlog site web Hands), #87 (All Hands multi-agents) et #74 (certification) toujours ouvertes. CI Monty CI souvent en échec (Android instrumented / Firebase secrets). Aucune fusion ni déploiement effectué. PR #4 intacte.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit (PRs sécurité). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL. Persistance démontrée sur branches. Relances / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Durcissement mémoire/coûts en cours (PRs #129/#132). |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents (PR #90). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS jusqu'à 0039 sur main. PRs #128/#129/#132 pour resserrement rôles/persisted membership + corrections RETURNING. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented souvent rouge (Firebase config). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (migrations 0038/0039). |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`
- `/api/v1/crm/*`
- `/api/v1/billing/*`
- `/api/v1/marketplace/*`
- `/api/v1/portfolio/*`
- `/api/v1/monty-ai/*`
- `/api/v1/notaries-rnic/*`
- `/api/v1/news/*`
- `/api/v1/price-index/*`
- `/api/v1/mobile-releases/*`
- `/api/v1/interconnect/*`
- `/api/v1/legal-agents/*`

Statut : code présent, tests partiels, isolation multi-agences en cours de durcissement via PRs RLS.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à **0039_neutral_public_lead_assignment** sur main.
- Sur branches draft : jusqu'à 0043 (role gates A-37) et précédentes (0040-0042).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes et testées sur branches. Issue #74 (certification CI) ouverte.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit + release guard, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : échecs récurrents notamment Android instrumented / Firebase secrets. Monty CI variable selon branches.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot).

## 7. Branches et PRs

- Nombreuses PRs ouvertes (majoritairement draft).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main (mergeable_state dirty). Branche: migration/flutter-multiplatform-2026-11.
- Actives notables sécurité : #132 (A-37 role gates 0043 + corrections RETURNING/adhésion), #129 (A-28 Monty AI isolation 0042), #128 (A-33/A-35 démotion), #90 (cadastre), #91 (DVF), etc.
- Branches docs/master-progress-* multiples pour audits continus.
- Issues clés : #93 (backlog site web), #87 (All Hands), #74 (certification).
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest (verts sur branches récentes, ex. 600+ tests).
- Frontend : typecheck + lint + build variables.
- Firestore rules : tests emulator.
- Android unit : verts. Instrumented : à surveiller / souvent rouge.
- Playwright E2E : sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets sur main, restauration backups, Flutter, non-régression exhaustive, Android release signé, ARQ restart réel.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement actif via PRs draft #128/#129/#132.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase CI.
4. Échecs CI Android instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Conflits sur PR #4 Flutter (préserver sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (suivre PRs RLS draft) et Stripe.
3. Stabiliser CI (surtout Android instrumented et Firebase secrets).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-26 15:13 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. Migrations main à 0039. PRs sécurité RLS draft actives et évolutives (#132 avec corrections RETURNING, #129, #128). PR #4 vérifiée intacte (draft, dirty). Issues #93/#87/#74 ouvertes. Comparaison à cycle 2026-12-26 14:00 : progression sur branches sécurité, main stable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-26 14:00** : Audit complet actualisé. SHA main `03c5933`. Migrations main à 0039. PRs sécurité RLS draft actives (#132, #129, #128). PR #4 vérifiée intacte (draft, dirty). Issues #93/#87/#74 ouvertes. Comparaison à cycle 2026-12-11 : progression migrations et PRs sécurité, CI toujours fragile. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte. Comparaison à cycle 2026-12-10 / 2026-12-06 : progression sur branches, main stable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte. Comparaison à audits précédents (notamment 15:10 CET). Document mis à jour. Aucune modification métier destructive. PR #4 vérifiée intacte (conflits notés). Open issues et PRs listées.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- **2026-12-04 20:05** : Cycles précédents ont mis à jour le registre (non encore fusionné sur main).
- Comparaison : Progression continue sur branches (sécurité RLS, migrations), main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
