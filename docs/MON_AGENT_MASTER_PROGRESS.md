# MON-AGENT — Registre de Pilotage Central

**Date de création :** 2026-12-01  
**Dernière mise à jour :** 2026-12-02 15:13 CET (audit autonome continu)  
**Commit de référence (main) :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Auditeur :** Agent autonome permanent (Grok / MON-AGENT)  
**Branche de travail :** `docs/master-progress-continuous-grok-2026-12-02-v2`

## 1. État réel du projet

Plateforme immobilière multi-plateformes **MONTY IMMOBILIER / MON-AGENT** :

- **Android (Kotlin / Jetpack Compose)** : `app/` — CRM, portefeuille, estimation DVF, IA, Room hors-ligne, Firestore, Firebase Auth/App Check, Google Sign-In. **Fonctionnel (code présent), tests unitaires partiels, instrumented en cours.**
- **Backend SaaS (FastAPI + PostgreSQL 16 + RLS)** : `monty-saas/backend/` — multi-tenant, migrations Alembic 0001–0029, Stripe, AI Core multi-fournisseurs, RNIC, notaires, price index, stockage objet (S3/R2/Supabase), Redis + ARQ. **Partiellement fonctionnel et testé (unit + intégration Postgres).**
- **Frontend Web (Next.js 15 / React 19)** : `monty-saas/frontend/` — espace pro SaaS + portail public + i18n (fr-FR, pt-PT, en-GB). **Typecheck/lint/build OK sur branches récentes.**
- **Flutter** : migration progressive en cours. **PR #4 (feat(mobile): préparer la migration Flutter multiplateforme MON-AGENT) doit rester ouverte, en brouillon et non fusionnée.** Kotlin, Firebase, Firestore, Room et fonctionnalités existantes conservés. Pas de code Flutter sur `main`.

**Branche main** : dernière CI (run ~46496759052) échec Android dû à rate-limit Maven 429 (transient, pas défaut code). Backend/Frontend/Firestore success.

**PR ouvertes prioritaires (2026-12-02 15:13 CET)** :
- #4 : Flutter multiplateforme (draft, à conserver ouverte). Confirmée draft, non fusionnée.
- #64 : Compléter le CRM web : critères acquéreur/vendeur, persistance PostgreSQL et audit du site (draft, empilée sur integration/pr54-pr56-2026-12-01). Tests backend ~406-418 OK selon mises à jour, typecheck/lint/build OK, E2E HTTP réel. Vercel en quota.
- #69 : revue finale indépendante de la PR #64 (draft).
- #63 : [WIP] Sécurité web — isolation tenant des interconnexions, documents et KPIs (draft, empilée sur #58).
- #58 : Candidat d’intégration #54 + #56 — garde-fous stockage/RLS + corrections tenant/lint (draft).
- #56 : Durcissement P0/P1 PostgreSQL/Supabase fail-fast, garde Firebase et tests Android (draft).
- #54 : Audit web isolation tenant + lint bloquant + suppression données fictives (draft).
- #59 : Migration Firebase vers Supabase (draft, plan uniquement).
- #60 : Fix Supabase RLS secret provisioning (draft).
- Nombreuses autres drafts d'audit (security, CRM, QA, etc.).

**CI** : Workflow principal `Monty CI — Tri-Platform Verification`. Échecs Android récents souvent liés à secrets Firebase ou rate-limits, pas à des neutralisations. Aucune neutralisation de tests.

## 2. Inventaire des fonctionnalités (statut — code existant, runtime non entièrement vérifié dans cette session)

| Domaine | Fonctionnalité | Statut | Notes |
|---------|------------------|--------|-------|
| CRM | Contacts, acquéreurs, vendeurs, Kanban | Partiellement fonctionnelle | Code Android + backend présent ; #64 renforce persistance web PostgreSQL + critères + isolation |
| Estimation | DVF, Price Index, DPE | Partiellement fonctionnelle | Services Android + backend, DVF géospatial en #58 |
| IA | Monty AI Core multi-fournisseurs, chatbot | Partiellement fonctionnelle | Architecture présente, tests unitaires |
| Auth | Firebase + JWT SaaS | Partiellement fonctionnelle | Échange présent, garde-fous en cours |
| Multi-agences | RLS PostgreSQL, Firestore rules | En cours de durcissement | P0 prioritaires dans #56/#58/#60/#63/#64 |
| Paiements | Stripe Checkout + Webhooks | Non vérifiée | Code présent, audit requis |
| Documents | Vault vendeur/acquéreur | Partiellement fonctionnelle | Code présent |
| Cartographie / Urbanisme | Map, cadastre, PLU | Partiellement fonctionnelle | Services Android |
| Flutter | Client multiplateforme | Absente sur main / Simulée en PR | PR #4 draft, socle uniquement |

Statuts possibles : Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

## 3. API et routes principales

- `/api/v1/crm/*`, `/marketplace/*`, `/billing/*`, `/monty-ai/*`, `/price-index/*`, `/notaries/*`, `/interconnect/*`, `/mobile-releases/*`, `/news/*`, `/portfolio/*`.
- Auth : Firebase exchange, JWT, RLS context signé.

## 4. Modèles et migrations

- Alembic : 0001_initial_multi_tenant_rls à 0029_dvf_geospatial_cache (~45 fichiers .py/.sql).
- Modèles Room Android + entités SQLAlchemy.
- Firestore collections (listings, seller_dossiers, etc.).

## 5. Interfaces et workflows

- Android Compose screens (advisor, buyer, seller, auth).
- Next.js app router (pro, annonces, mon-compte, etc.).
- GitHub Actions : monty-ci.yml (backend, frontend, firestore, android), android-instrumented.

## 6. Dépendances

- Backend : FastAPI 0.115.6, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis, Stripe 11.4.1, etc. (requirements.txt).
- Frontend : Next ^15.5.29, React ^19.0.0, ESLint ^8.57.1, Tailwind 3.4.
- Android : Compose, Room, Firebase, etc. (build.gradle.kts).
- À auditer pour vulnérabilités (npm audit, pip-audit, etc.).

## 7. Tests

- Backend : unittest (nombreux, ~380+ sur branches intégration avec Postgres réel ; #64 revendique 406-418 OK).
- Firestore : emulator tests.
- Android : unit + instrumented (en durcissement).
- Frontend : typecheck + lint + build.
- Manquants : E2E complets, charge, restauration sauvegardes, multi-agences exhaustifs, Release signing complet, Flutter runtime.

## 8. Bugs ouverts / priorités P0-P1

1. Isolation multi-agences (Postgres + Firestore) — en cours (#58, #60, #63, #64).
2. CI échecs Android (secrets Firebase mismatch ou rate-limits) — humain requis pour secrets.
3. Migrations sur base vierge (corrigées en branches).
4. Firebase config réelle vs stub, signing Android Release.
5. Stripe webhooks et persistance CRM.
6. Dépendances vulnérables.
7. Configuration production fail-fast (en place dans #58).

## 9. Correctifs réalisés (dans branches/PR drafts)

- Fail-fast stockage/DB production, isolation tenant, lint bloquant, suppression seeds, tests instrumented shell unique, signed RLS, DVF geospatial, isolation interconnexions (#63), critères CRM web + persistance PostgreSQL (#64), etc. (#50, #54, #56, #58, #60, #63, #64, #69).

## 10. Résultats CI récents

- Main : Backend/Frontend/Firestore success ; Android failure (Maven 429 transient ou secrets).
- #58 : Backend/Frontend/Firestore/Release guard success ; Android unit/instrumented failure (project_id mismatch).
- #64 : tests locaux backend 406-418 OK + frontend OK ; Vercel quota limité.

## 11. Risques de sécurité

- Isolation tenant (superuser/BYPASSRLS — mitigé en cours, #63 renforce les filtres applicatifs).
- Secrets Firebase (mismatch actuel).
- Stripe webhooks.
- Stockage (fail-fast en place).
- Claims elevation.

## 12. Prochaines priorités

1. Préserver l’existant.
2. Sécuriser isolation multi-agences (continuer hardening, valider #63/#64).
3. Stabiliser CI (corriger secrets Firebase humainement ; pas de neutralisation).
4. Finaliser tests Android Release + instrumented avec secrets réels.
5. Audit Stripe + webhooks.
6. Maintenir ce registre (comparer aux audits précédents).
7. Améliorations CRM / estimation / IA une fois stabilisé.
8. Recherche open source pertinente (uniquement si bénéfice réel).

## 13. Historique des notes

- **2026-12-02 15:13 CET (continu v2)** : Mise à jour sur docs/master-progress-continuous-grok-2026-12-02-v2. Ajout PR #69 (revue #64). Confirmation PR #4 draft ouverte. Inventaire confirmé via tree, PRs, workflows, branches. Aucune fusion, aucun déploiement, aucun secret exposé, PR #4 intacte.
- **2026-12-02 10:05 CET (continu)** : Mise à jour sur docs/master-progress-continuous-grok-2026-12-02. Ajout PR #64 (CRM web critères + persistance PostgreSQL + E2E). Confirmation PR #4 draft ouverte. Inventaire confirmé via tree, PRs, workflows. Aucune fusion, aucun déploiement, aucun secret exposé, PR #4 intacte.
- **2026-12-02 09:15 CET (continu)** : Mise à jour sur docs/master-progress-continuous-grok-2026-12-02. Ajout PR #63 (isolation tenant interconnexions). Confirmation PR #4 draft ouverte. Inventaire confirmé via tree, PRs, workflows. Aucune fusion, aucun déploiement, aucun secret exposé, PR #4 intacte.
- **2026-12-01 21:06 CET (continu v3)** : Mise à jour sur docs/master-progress-continuous-grok-2026-12-01-v3. Confirmation PR #4 draft ouverte. Inventaire confirmé via tree, PRs, workflows. Aucune fusion, aucun déploiement, aucun secret exposé, PR #4 intacte.
- **2026-12-01 16:09 UTC (continu)** : Mise à jour sur docs/master-progress-continuous-grok-2026-12-01. Confirmation PR #4 draft ouverte. Inventaire confirmé via tree, PRs, workflows. Aucune fusion, aucun déploiement, aucun secret exposé, PR #4 intacte.
- **2026-12-01 (initial continu)** : Création sur docs/master-progress-continuous-grok-2026-12-01. Audit basé sur main + PR #58/#56/#54. Aucune fusion, aucun déploiement, aucun secret exposé, PR #4 intacte.

**Contraintes respectées** : Pas de fusion, pas de déploiement, pas de suppression destructive, PR #4 non modifiée, pas de simulation de réussite, pas de neutralisation de tests.

---
*Document vivant. Boucle : AUDITER → PRIORISER → PLANIFIER → CORRIGER → TESTER → CONTRÔLER → DOCUMENTER → RECOMMENCER.*
