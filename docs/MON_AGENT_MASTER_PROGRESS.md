# MON-AGENT — Registre de Pilotage Central

**Date de création / dernière mise à jour :** 2026-12-03  
**SHA de référence (main) :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea` (Merge PR #40: Firebase/RLS convergence hardening)  
**Branche de travail :** `docs/master-progress-init-2026-12-03`  
**Agent :** Grok (xAI) — Mission Autonome Permanente

---

## 1. État réel du projet (baseline 2026-12-03)

### Architecture globale
- **Android (Kotlin / Jetpack Compose)** : Application mobile complète dans `app/`. Utilise Room (local), Cloud Firestore + App Check, Google Sign-In, Firebase AI Logic, et client SaaS (`MontySaasApiClient`). Fonctionnalités CRM, estimation DVF, cartographie, espace vendeur/acquéreur, IA, documents, etc. **Statut : présent et fonctionnel selon le code ; non re-vérifié bout-en-bout dans cet audit.**
- **Backend SaaS (FastAPI + PostgreSQL 16 + RLS)** : `monty-saas/backend/`. Multi-tenant (agences), RBAC, Stripe, ARQ/Redis, IA multi-fournisseurs, DVF, RNIC, notaires, marketplace, portfolio, etc. Migrations Alembic jusqu'à `0029_dvf_geospatial_cache` sur `main`.
- **Frontend Web (Next.js 15 + React 19)** : `monty-saas/frontend/`. Cockpit pro, portail particulier, annonces, simulateurs, copropriétés, mon-compte, etc. i18n fr/pt/en.
- **Firebase** : `firestore.rules` + tests `firestore.test.js`. Claims custom (staff, advisor). Convergence en cours vers Supabase (plusieurs PRs ouvertes).
- **Flutter** : PR #4 (`migration/flutter-multiplatform-2026-11`) ouverte en **brouillon**, non fusionnée. Squelette + CI. **Doit rester ouverte, brouillon, non fusionnée.** Kotlin/Firebase/Room conservés.

### CI sur `main`
Workflow principal : `.github/workflows/monty-ci.yml`
- Backend : compile + `unittest discover` avec PostgreSQL 16 service.
- Firestore rules : tests émulateur.
- Frontend : typecheck + lint + build production.
- Android : compile + unit tests (SDK setup).

**Statut réel :** Non re-exécuté dans cet audit. De nombreuses PRs ouvertes indiquent des échecs historiques ou des besoins de durcissement (PostgreSQL grants, migrations, isolation tenant, ARQ restart, etc.).

### Branches et PR ouvertes (extrait non exhaustif, 2026-12-03)
Nombreuses PR en brouillon, principalement des audits et correctifs de sécurité/CRM :
- #4 : Flutter multiplateforme (brouillon, base ancienne).
- #64 : Compléter le CRM web (critères acquéreur/vendeur, persistance PostgreSQL) — base `integration/pr54-pr56-2026-12-01`.
- #63, #60, #59, #58, #56, #54, #52, #51, #50, #49, #48, etc. : audits sécurité, RLS, backend, CRM, Flutter, QA.
- Issues ouvertes prioritaires : #74 (certification CI PostgreSQL/RLS/ARQ), #67 (revue PR #64), #66 (protection branche main), #65 (Playwright + ARQ), #61 (terminer site web).

**Règle absolue respectée :** Aucune fusion, aucun déploiement, PR #4 intacte.

---

## 2. Inventaire des fonctionnalités (statut initial — à raffiner)

| Domaine | Fonctionnalité | Statut | Notes |
|---------|-----------------|--------|-------|
| CRM | Contacts, acquéreurs, vendeurs, critères, Kanban, historique | Partiellement fonctionnelle / En cours (PR #64) | Persistance PostgreSQL en cours de certification |
| Immobilier | Estimation, DVF, DPE, Cadastre, Mandats, Documents, Copropriété | Présente (code Android + backend) | Non vérifiée E2E ; dépendances externes (ADEME, data.gouv) |
| IA | Chatbot, multi-fournisseurs, mémoire, coûts | Présente (MontyAiService, routers) | Protection données et vérifiabilité à auditer |
| Apps | Android Kotlin | Fonctionnelle (code) | CI compile + tests unitaires |
| Apps | Flutter | Squelette / Partiel | PR #4 brouillon |
| Apps | Web Next.js | Partiellement fonctionnelle | Lint/typecheck dans CI ; CRM en cours |
| Sécurité | Multi-agences / RLS / Isolation | En cours de durcissement | Nombreuses PRs et issues P0 |
| Paiements | Stripe Checkout + Webhooks | Présente | À auditer (isolation, idempotence) |
| Mobile | Firebase / Firestore / Room | Conservée | Convergence Supabase planifiée |

**Légende statut :** Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

---

## 3. Bugs / Risques ouverts prioritaires (P0)

1. **CI PostgreSQL / Grants / RLS** (Issue #74) : Grants globaux potentiellement excessifs après migrations ; besoin de preuves d'isolation réelle avec rôles `monty_app`, etc.
2. **Migrations** : Sur `main` jusqu'à 0029 ; branches plus avancées (0032+). Besoin de validation vierge + upgrade + rollback sécurisé.
3. **ARQ / Workers** : Reprise réelle après redémarrage non prouvée en CI (Issue #74, #65).
4. **Isolation multi-agences** : Audit continu requis (plusieurs PRs sécurité).
5. **Protection de `main`** : Non protégée (Issue #66) — nécessite intervention admin.
6. **Lint frontend** : Historiquement `|| true` ou interactif ; à confirmer sur CI actuelle.
7. **PR #4 Flutter** : Doit rester brouillon ; parité métier non atteinte.

---

## 4. Correctifs réalisés (cet audit)

- Création de ce registre de pilotage (baseline).
- Aucune modification de code métier, aucun secret exposé, aucune fusion.

---

## 5. Tests exécutés (cet audit)

- Aucun test runtime exécuté localement dans cet environnement (clone shallow + analyse statique).
- Analyse structurelle via GitHub API + clone local.
- **Prochaine étape :** Exécuter CI locale ou analyser runs GitHub Actions récents.

---

## 6. Prochaines priorités (ordre)

1. **Préserver l'existant** — Ne toucher à aucune fonctionnalité prouvée.
2. **Sécuriser** — Isolation multi-agences, RLS, Firebase rules, Stripe webhooks, protection `main`.
3. **Stabiliser CI** — Résoudre échecs PostgreSQL, grants, migrations, ARQ (issues #74, #61).
4. **CRM web** — Finaliser et certifier PR #64 (persistance, critères, tests Playwright).
5. **Tests** — Stratégie complète (unitaires, intégration, E2E, multi-agences, sécurité, charge).
6. **Flutter** — Continuer portage progressif **sans fusionner PR #4**.
7. **Documentation** — Mettre à jour ce registre après chaque correction.

---

## 7. Historique des notes

- **2026-12-03** : Initialisation du registre. Audit structurel complet de `main`. Identification des P0 ouverts. PR #4 confirmée brouillon. Aucune action destructive.

---

*Ce document est vivant. Chaque audit ultérieur doit le comparer au précédent et documenter les deltas.*
