# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-15 22:10 CET  
**SHA main de référence :** `f623fbc492695126d31f04723c5c4bef33f515d2` (confirmé via bases de PRs ouvertes)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (dirty/conflicts, intacte), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Kotlin/Firebase/Room conservés.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16/17 + RLS (migrations 0001 à **0039_neutral_lead_assign** sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée, mergeable_state=dirty — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11 sur main, cycles 13/14 sur branches) :** Main avancé à SHA `f623fbc` avec migrations tête `0039`. AGENTS.md confirme validation tip main : 533 tests backend OK (PostgreSQL 17 + Redis), frontend typecheck/lint/build OK, 21/21 E2E Playwright. CI Monty CI verte sur jobs non-Android. **CI Android rouge préexistant** : mismatch `project_id='gen-lang-client-0330245181'` vs secret `FIREBASE_EXPECTED_PROJECT_ID` (longueur 45 chars — invalide pour ID projet GCP max 30). Cause humaine : aligner le secret. Nombreuses PRs draft ouvertes (features cadastre #90, DVF #91, backup #92, diagnostics Firebase #98, etc.). Issue #74 (certification) et #87 (All Hands) ouvertes. Aucune fusion ni déploiement.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration backups, Android Release signés non démontrés reproductibles de bout en bout. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK. Relances / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider (PR #91 ouverte). |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. PR #90 ajoute contexte parcelle IGN réel + page /urbanisme. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039. Rôle monty_app NOSUPERUSER/NOBYPASSRLS. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (dirty). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts (quand secrets OK). Instrumented rouge à cause secret Firebase. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée. Tests intégration avec rôle app. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (opt-in, file neutre, rate limit). Migration 0039. |
| Backup / Restore PostgreSQL | En cours | PR #92 : round-trip + script guarded. |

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
- `/api/v1/geo/parcel-context` (ajouté sur PR #90)

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL jusqu'à **0039_neutral_lead_assign** sur main.
- Firestore : règles complexes + tests (firestore.test.js).
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. Validées partiellement (AGENTS.md). Issue #74 cible certification complète (vierge + upgrade + RLS).

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, urbanisme, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit + release guard, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : verte pour backend/frontend/Firestore. Rouge pour Android à cause secret Firebase (B-003 préexistant, humain).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée. PR #96 pour Sentry/Starlette compat.

## 7. Branches et PRs

- Nombreuses PRs ouvertes, majoritairement draft (features, docs, fixes).
- **PR #4 Flutter** : ouverte, draft=true, non fusionnée, mergeable_state=dirty — **INTACTE**. Branch: migration/flutter-multiplatform-2026-11.
- Actives notables : #90 (cadastre IGN), #91 (DVF fiabilité), #92 (backup restore), #98 (diagnostic Firebase CI), #96 (Sentry), #86 (All Hands config), etc.
- Branches docs/master-progress-* multiples pour audits continus.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts, ~533 tests sur tip main selon AGENTS.md).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts si secrets alignés. Instrumented : rouge (secret).
- Playwright E2E : verts sur branches (21/21 sur tip selon AGENTS.md).
- Manquants / partiels : tests de charge, sécurité multi-agences complets exhaustifs, restauration backups (en cours #92), Flutter, non-régression exhaustive, Android release signé, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android récurrents dus au secret FIREBASE_EXPECTED_PROJECT_ID (humain, longueur invalide).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter (dirty, à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (secret Firebase humain ; Android instrumented).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents, cadastre).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-15 22:10 (ce cycle)** : Audit complet actualisé. SHA main `f623fbc`. Migrations tête 0039. CI Android rouge préexistant (secret Firebase invalide, humain). PR #4 vérifiée intacte (draft, dirty). AGENTS.md confirme 533 tests backend + 21 E2E. Comparaison à cycle 2026-12-11 : progression main (migrations, validations), blocage secret documenté. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent sur main (SHA 44a1286, migrations ~0029). CI verte alors. 
- Cycles intermédiaires sur branches (13/14) documentent diagnostics Firebase.
- Comparaison : Progression continue sur main et branches. Flutter #4 préservée. Aucun progrès « 100 % » déclaré. Blocage humain sur secret Android.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
