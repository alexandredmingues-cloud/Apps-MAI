# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-26 09:10 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (dirty/conflicts), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL + RLS (migrations 0001 à **0039** sur main : neutral public lead assignment) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: **dirty** (conflits avec main).

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933`. Migrations sur main jusqu'à 0039. Nombreuses PRs draft de sécurité RLS empilées (#128 A-33/A-35 migrations 0040/0041, #129 A-28 isolation Monty AI 0042, #132 A-37 role gates 0043). PR #4 Flutter intacte (ouverte, draft, non fusionnée, dirty). Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Isolation multi-agences renforcée sur branches de sécurité mais non fusionnée. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant renforcée sur PRs #128+. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés (0030). Tests sur branches. Relances / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture présente. Isolation utilisateur en cours (PR #129). Coûts / mémoire à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations main à 0039. PRs #128/#129/#132 resserrent policies (0040-0043). Firestore rules complexes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (dirty). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Dépend de secrets | Unit tests. Release guard présent mais secrets manquants bloquent souvent. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches. |
| Public leads / Neutral queue | Partiellement fonctionnel | Migrations 0038/0039 sur main. |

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

Statut : code présent, tests partiels, isolation multi-agences renforcée sur branches non fusionnées.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à **0039** sur main (0001 → 0039 neutral public lead assignment). Nombreux fichiers SQL + Python.
- Sur branches de sécurité : 0040/0041 (PR #128), 0042 (PR #129), 0043 (PR #132).
- Firestore : règles détaillées + tests emulator (firestore.test.js).
- Room Android : entities locales.
- Statut : migrations présentes et testées sur branches. Fail-closed RLS renforcé.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests + PostgreSQL RLS proof, frontend typecheck/lint/build, Android unit + release guard, Firestore rules). Autres workflows (android-instrumented, web-crm-validation).
- Statut CI main : à surveiller (Android Firebase config / secrets souvent source d'échecs). Release Android dépend de secrets.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit). Aucune inventée.

## 7. Branches et PRs

- Nombreuses PRs ouvertes, majoritairement draft (sécurité RLS, docs).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state: dirty. Branch: migration/flutter-multiplatform-2026-11.
- Prioritaires sécurité : #132 (A-37 role gates 0043, empilée sur #129), #129 (A-28 Monty AI user scope 0042), #128 (A-33/A-35).
- Branches docs/master-progress-* pour audits continus.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + tests PostgreSQL réels avec rôle monty_app (NOSUPERUSER/NOBYPASSRLS) sur CI et branches (ex. 600+ tests sur PRs récentes).
- Frontend : typecheck + lint + build.
- Firestore rules : tests emulator.
- Android unit : verts. Release/Instrumented : dépend de secrets et émulateur.
- Playwright E2E : sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets fusionnés, restauration backups, Flutter parité, Android release signé systématique.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcements sur PRs #128/#129/#132 non fusionnés.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase google-services.json.
4. Échecs CI Android récurrents liés aux secrets Firebase/signing.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts (A-44 etc.).
8. Conflits sur PR #4 Flutter (dirty, à résoudre sans fusion).
9. Policies résiduelles agence-large résolues sur branches mais non sur main.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (réviser et préparer fusion humaine des PRs RLS).
3. Stabiliser CI (surtout Android secrets / instrumented).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-26 09:10 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. Migrations main à 0039. PRs RLS empilées #128/#129/#132 détaillées (policies role gates, user scope Monty AI). PR #4 vérifiée intacte (ouverte, draft, dirty). Comparaison à cycle 2026-12-11 : progression significative sur isolation multi-agences via branches de sécurité. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA main `44a1286`. Migrations main à 0029. 42 PRs open.
- **2026-12-06 17:07** : Audit précédent. CI verte notée. Issue #74 ouverte.
- Comparaison : Progression continue sur branches de sécurité. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
