# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-25 10:06 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (fix Sentry B-008, 2026-12-17)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING/dirty), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient. Unit tests verts ; instrumented/release bloqués par secrets Firebase (B-003).
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à **0039** sur main : neutral public lead assignment) + Redis + Stripe + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet. Tests backend robustes (~556+ sur branches récentes, RLS prouvé avec rôle `monty_app` NOSUPERUSER/NOBYPASSRLS).
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK. Typecheck/lint/build/Playwright verts sur branches validées.
- **Flutter** : Migration préparée sur **PR #4** (ouverte, **draft**, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: **dirty** (conflits avec main). Aucun portage métier complet.

**Évolution depuis audit précédent (2026-12-11, SHA 44a1286) :** Main avancé à 03c5933 (Sentry telemetry ne bloque plus le démarrage). Migrations head 0039. Nombreuses PRs draft empilées sur sécurité RLS (isolation utilisateur Monty AI A-28, révocation partage après rétrogradation A-33/A-35, sondes RLS, etc.). CI Monty CI sur main échoue principalement sur jobs Android (secrets manquants B-003) ; backend/frontend stables. ~129+ PRs ouvertes (quasi toutes draft). Issue #74 (certification CI) toujours pertinente. PR #4 intacte avec conflits. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes, Android Release signés et parité Flutter ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant renforcée en branches. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés (0030+), matching, persistance démontrée. Relances / Kanban E2E navigateur incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel / En renforcement | Architecture multi-moteurs. Isolation utilisateur A-28 en PR #129 (migration 0042). Mémoire contrôlée, coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / **En renforcement actif** | Règles Firestore détaillées. Migrations RLS jusqu'à 0039 + branches 0042+. Nombreuses PRs sécurité (A-15, A-26, A-28, A-33...). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (dirty). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents (B-003) | Unit tests verts. Instrumented/release bloqués par secrets Firebase (intervention humaine requise). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée + tests RLS avec rôle applicatif. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (opt-in, file neutre, rate limit — migrations 0038/0039). |

## 3. API et routes principales (FastAPI v1)

Présentes et testées partiellement : `/api/v1/auth/*`, `/api/v1/crm/*`, `/api/v1/billing/*`, `/api/v1/marketplace/*`, `/api/v1/portfolio/*`, `/api/v1/monty-ai/*`, `/api/v1/notaries-rnic/*`, `/api/v1/news/*`, `/api/v1/price-index/*`, `/api/v1/mobile-releases/*`, `/api/v1/interconnect/*`, `/api/v1/legal-agents/*`.

Statut : code + tests unitaires/API/RLS partiels. Isolation multi-agences renforcée en branches.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à **0039** sur main (neutral public lead assignment). Branches jusqu'à 0042+ (A-28).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. Certification complète (issue #74) non close.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, finance, saas...).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, simulateurs...).
- Workflows GitHub : `monty-ci.yml` (backend tests PostgreSQL/RLS, frontend, Android unit, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`, Flutter, audit, etc.
- Statut CI main : échecs récurrents Android (B-003 secrets). Backend/frontend verts sur branches validées. Nombreuses runs sur PRs draft.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI/Sentry (épinglé), etc. Upgrades sécurité récents.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À surveiller : vulnérabilités (audits en cours sur branches).

## 7. Branches et PRs

- **~129+ PRs ouvertes**, majoritairement **draft** (sécurité RLS empilées, docs all-hands, correctifs auth, etc.).
- **PR #4 Flutter** : ouverte, **draft**, non fusionnée — **INTACTE**. Conflits (dirty) avec main. Branch: migration/flutter-multiplatform-2026-11.
- Actives notables récentes : #129 (A-28 isolation Monty AI user-scope, migration 0042), #128 (révocation RLS après rétrogradation), sondes RLS #123-#127, #114 (auth Bearer invalide), etc.
- Branches docs/master-progress-* et agent/* multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main historique et branches ; 556+ tests, RLS prouvé avec `monty_app`).
- Frontend : typecheck + lint + build + Playwright verts sur branches.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented/release : rouges récurrents (B-003).
- Manquants / partiels : tests de charge, sécurité multi-agences exhaustifs, restauration backups, Flutter parité, non-régression complète, Android release signé, E2E navigateur multi-agences complets.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — **renforcement actif** via PRs empilées.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase (B-003 bloque Android CI).
4. Échecs CI Android instrumented/release récurrents.
5. Absence de preuves complètes de non-régression, charge et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts (A-28 en cours).
8. Conflits sur PR #4 Flutter (à résoudre sans fusion).
9. Stack de PRs draft : risque de conflits et complexité de revue.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte draft).
2. Sécuriser isolation multi-agences et Stripe (poursuivre/revuer PRs RLS).
3. Stabiliser CI (documenter B-003 ; intervention humaine pour secrets Android ; ne pas inventer).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle (comparaison systématique).
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-25 10:06 (ce cycle)** : Audit complet actualisé. SHA main `03c5933` (B-008 Sentry). Migrations main 0039. ~129+ PRs draft ouvertes (focus RLS A-xx, #129 A-28). CI main échoue Android B-003. PR #4 vérifiée intacte (draft, dirty). Comparaison à cycle 2026-12-11 : progression main + branches sécurité, CI Android stablement rouge (secrets). Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. 42 PRs. Migrations 0029. PR #4 CONFLICTING.
- **2026-12-06** : Cycles précédents.
- Comparaison : Progression continue sur branches sécurité et main. Flutter #4 préservée. Aucun progrès « 100 % » déclaré. Blocages secrets documentés.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
