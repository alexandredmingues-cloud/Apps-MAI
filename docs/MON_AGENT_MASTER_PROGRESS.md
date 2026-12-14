# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-14 15:10 CET  
**SHA main de référence :** `f623fbc492695126d31f04723c5c4bef33f515d2`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (mergeable_state: dirty / conflits), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à ~0039 sur branches récentes, 0001-0029+ sur main) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : dirty (conflits). PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11) :** Main à SHA `f623fbc49` (intégration #88). CI Monty CI sur main : Backend FastAPI/PostgreSQL verts (tests + RLS app role), Frontend typecheck/lint/build verts, Firestore rules verts, Android Release guard verts (secrets manquants → skip build). **Échec** : job Android Kotlin Unit Tests & Firebase Config Check — exit 4 sur `verify_firebase_config.py` (project_id injecté 'gen-lang-client-0330245181' != secret FIREBASE_EXPECTED_PROJECT_ID). Même cause (B-003) sur de nombreuses PRs récentes. Android Instrumented souvent en échec. ~48 PRs ouvertes (majoritairement draft). PRs sécurité récentes actives (#103 RNIC revalidation, #101 session fail-closed, #100 Firebase role cap, #98 CI diagnostics, #97 docs Firebase mismatch, #89 deps upgrade, etc.). PR #4 Flutter intacte. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » tant que preuves E2E multi-agences complètes, tests de charge, restauration sauvegardes et Android Release signés reproductibles ne sont pas démontrés. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit (PRs #63, #56, #100, #101, #103). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. PR #91 fiabilisation données officielles. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. PR #90 IGN cadastre/urbanisme réel. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant renforcée (PR #103). |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS. PRs sécurité ouvertes (#100, #101, #103). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests bloqués par config Firebase secrets. Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches et CI main (RLS app role). |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci dans intégration #88 / #82. |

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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL (Alembic) sur main jusqu'aux versions post-0029 ; branches récentes jusqu'à 0039 (neutral lead assign).
- Firestore : règles complexes + tests (firestore.test.js) verts en CI.
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (tri-platform), `android-instrumented.yml`, `web-crm-validation.yml`, Flutter, audit, etc.
- Statut CI main (run 49042818734) : Backend success, Frontend success, Firestore success, Android Release guard success (skip), Android Kotlin **failure** (Firebase project_id mismatch, exit 4). Instrumented failure.

## 6. Dépendances

- Backend : FastAPI 0.115.6, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, sentry-sdk 2.19.2, etc. (requirements.txt). PR #89 propose upgrades + retrait pytest du runtime.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~48 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state: dirty. Branch: migration/flutter-multiplatform-2026-11. PR #27 empilée.
- Actives notables récentes : #103 (RNIC revalidation), #101 (session fail-closed), #100 (Firebase role cap), #98 (CI diagnostics), #97 (docs Firebase mismatch), #91 (DVF), #90 (cadastre), #89 (deps), #92 (backup restore tests), etc.
- Branches docs/master-progress-* multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI verts (main et branches ; ex. 533-544 tests OK reportés).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : bloqués par injection/vérification Firebase secrets (exit 4 project_id). Instrumented : échecs récurrents.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups (PR #92), Flutter, non-régression exhaustive, Android release signé, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (PRs #100/#101/#103).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase project_id mismatch en CI (bloque Android tests).
4. Échecs CI Android instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter (à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI : documenter/résoudre mismatch Firebase secrets (intervention humaine requise pour aligner FIREBASE_EXPECTED_PROJECT_ID avec le google-services.json injecté) ; Android instrumented.
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active (ex. etalab/DVF-app pour inspiration DVF, Atomic CRM pour patterns CRM).
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-14 15:10 (ce cycle)** : Audit complet actualisé. SHA main `f623fbc49`. CI main : Backend/Frontend/Firestore/Release-guard verts ; Android Kotlin failure (Firebase project_id 'gen-lang-client-0330245181' != secret attendu, exit 4 — B-003). ~48 PRs open (drafts). PR #4 vérifiée intacte (dirty). Nouvelles PRs sécurité (#103/#101/#100). Comparaison à cycle 2026-12-11 : progression sécurité sur branches, main stable sauf CI Android secrets. Document mis à jour. Aucune modification métier destructive. Blocage secrets documenté (intervention humaine pour aligner secrets Firebase).
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- Comparaison : Progression continue sur branches (sécurité, DVF, cadastre), main stable. Flutter #4 préservée. CI Android bloquée par config secrets. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
