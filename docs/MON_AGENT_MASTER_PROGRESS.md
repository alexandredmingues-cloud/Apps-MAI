# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-20 12:07 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL + RLS (migrations jusqu'à 0039 sur main) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Dernière mise à jour PR #4 : 2026-11-29.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933` (inclut correctifs Sentry B-008, upgrades deps). Migrations à 0039. CI Monty CI sur main en échec (Android Firebase config inject). Nombreuses PRs draft ouvertes (sécurité RLS, auth, docs all-hands, progress). PR #4 Flutter intacte. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». CI rouge sur main. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation sous audit continu (PRs ouvertes). |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés, matching amélioré. Tests sur branches. Relances/Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | RLS en place. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture présente. Garde-fous à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents (PR #90 ouverte). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code présent. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS jusqu'à 0039. PRs sécurité actives (#119-#124 etc.). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft intacte. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux | Unit tests. CI Android rouge sur main (Firebase inject). Instrumented récurrents échecs. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur CI backend. |
| Public leads / Neutral queue | Partiellement fonctionnel | Migrations 0038/0039 présentes. |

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

Statut : code présent, tests partiels, isolation multi-agences en cours d'audit.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à 0039 (neutral public lead assignment) sur main. Nombreux fichiers .py/.sql.
- Firestore : règles complexes + tests emulator verts en CI.
- Room Android : entities locales.
- Statut : migrations présentes. CI backend verte. Certification complète (issue #74) toujours en cours.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend (pro + public).
- Workflows : monty-ci.yml (backend, frontend, Android unit, Firestore), android-instrumented.yml, flutter-multiplatform.yml, web-crm-validation.yml, etc.
- **Statut CI main (dernier run 2026-12-17)** : failure. Jobs : Firestore success, Frontend success, Backend success, Android Release guard success (skipped secrets), **Android Unit Tests failure** (step Inject real google-services.json).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, sentry-sdk (pinned récemment).
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités. Aucune inventée.

## 7. Branches et PRs

- Nombreuses PRs ouvertes (draft majorité), incluant sécurité RLS (#119-124), auth fixes (#114), API readiness (#113), docs all-hands (#86, #106-118), progress docs (#99, #104, #111, #121, #122).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Title: feat(mobile): préparer la migration Flutter multiplateforme MON-AGENT. Updated: 2026-11-29.
- PR #27 empilée. Aucune fusion effectuée.

## 8. Tests et résultats

- Backend : unit/integration + persistence RLS verts en CI (dernier run success).
- Frontend : lint/typecheck/build verts.
- Firestore rules : verts.
- Android unit : échec CI sur main (Firebase secrets/config).
- Instrumented : échecs récurrents récents.
- Manquants : charge, sécurité multi-agences exhaustive, restauration backups, Flutter, non-régression complète, Android release signé réel.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase) — renforcement actif.
2. Stripe webhooks.
3. Secrets / config production / Firebase inject en CI.
4. Échecs CI Android récurrents.
5. Absence preuves non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA.
8. Conflits potentiels sur PR #4 (non fusionnée).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (Android Firebase config, instrumented).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-20 12:07 (ce cycle)** : Audit actualisé. SHA main `03c5933`. CI Monty CI rouge sur main (Android Unit Tests failure sur inject Firebase). Migrations à 0039. Nombreuses PRs draft sécurité/docs. PR #4 Flutter vérifiée intacte (draft, non fusionnée, last update Nov 29). Comparaison à cycle 2026-12-11 : main avancée, CI passée de verte à rouge, renforcement RLS actif. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. CI verte. 42 PRs. PR #4 intacte.
- Cycles antérieurs : progression sur branches, main stable à l'époque.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
