# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-15 18:07 CET  
**SHA main de référence :** `898090c4970c2296a18ea937ad25c4f985e2c40b`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL + RLS (migrations jusqu'à 0039_neutral_lead_assign sur main) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Conflits avec main notés.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `898090c`. Fusions récentes de correctifs sécurité (#100, #101, #103, #105) sur élévation de privilèges Firebase, revalidation session, RNIC, suppression résolveur mort. CI Monty CI sur main : Backend FastAPI & PostgreSQL Tests ✅, Frontend Next.js ✅, Firestore Security Rules ✅, Android Release guard ✅ ; échec uniquement sur Android Kotlin Unit Tests & Firebase Config Check (mismatch project_id `gen-lang-client-0330245181` vs secret FIREBASE_EXPECTED_PROJECT_ID — action humaine requise sur secrets GitHub). Migrations tête confirmée 0039. Nombreuses PRs draft ouvertes (~44). PR #4 Flutter intacte.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel / Renforcé | Correctifs récents plafonnement rôle par membership PostgreSQL (#100), fail-closed session (#101), revalidation RNIC (#103). Tests unitaires OK. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents (Android + PR #90 web IGN en draft). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel / Renforcé | Isolation tenant revalidée (#103). |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039. Correctifs sécurité récents fusionnés. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests bloqués par config Firebase secrets. Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur main et branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (opt-in agences, file neutre, rate limit). |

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
- `/api/v1/geo/*` (cadastre/urbanisme en cours)

Statut : code présent, tests unitaires/API partiels, isolation multi-agences renforcée sur chemins critiques.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à **0039_neutral_lead_assign** sur main.
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js) verts en CI.
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like de manière exhaustive.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, urbanisme, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`, etc.
- Statut CI main (run 49571066018) : Backend ✅, Frontend ✅, Firestore ✅, Android Release guard ✅ ; Android Kotlin Unit ❌ (Firebase project_id mismatch — secrets à aligner).

## 6. Dépendances

- Backend : FastAPI (upgradé récemment), Starlette, python-multipart, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc. (requirements.txt + requirements-dev.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~44 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés.
- Fusions récentes : #100 (cap Firebase role), #101 (fail-closed session), #103 (RNIC revalidation), #105 (remove dead resolver).
- Actives notables : docs (#104, #99, #102), feat geo (#90), fix CI (#98), etc.
- Branches docs/master-progress-* multiples pour audits continus.
- Aucune fusion ni suppression effectuée par cet agent.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI verts (PostgreSQL réel + RLS avec rôle app).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : échec config Firebase (secrets). Instrumented : à surveiller.
- Playwright E2E : verts sur branches CRM récentes.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter, non-régression exhaustive, Android release signé, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcements récents fusionnés, à continuer.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase project_id mismatch en CI (blocage humain).
4. Échecs CI Android récurrents liés aux secrets.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Conflits sur PR #4 Flutter (à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (alignement secrets Firebase pour Android unit — action humaine ; instrumented).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents, cadastre).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-15 18:07 (ce cycle)** : Audit actualisé. SHA main `898090c`. CI Monty CI partiellement verte (Backend/Frontend/Firestore/Release guard OK ; Android Unit échoue sur project_id Firebase mismatch — documenté comme blocage secrets). Fusions sécurité récentes (#100/#101/#103/#105). Migrations tête 0039. PR #4 intacte. Comparaison à cycle 2026-12-11 : progression sécurité et main avancée, CI Android toujours bloquée par secrets. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- Comparaison : Progression continue sur branches et main (sécurité), Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
