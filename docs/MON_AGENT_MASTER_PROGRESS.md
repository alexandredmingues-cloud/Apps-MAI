# MON-AGENT — Registre de Pilotage Centralisé

**Date de création / dernier audit** : 2026-11-29  
**Commit de référence (main)** : `341a4816e8fde1bc9e481758b6adf59f0b288ddd`  
**Branche de travail** : `docs/master-progress-initial-audit-2026-11-29`  
**Statut global** : En cours de stabilisation — Non prêt pour production  
**Règle absolue** : PR #4 Flutter reste ouverte, en brouillon, non fusionnée. Kotlin / Firebase / Firestore / Room conservés.

---

## 1. État réel du projet

### Architecture actuelle (tri-plateforme)
- **Android Kotlin / Jetpack Compose** (`app/`) : Application principale existante. Room local, Firestore, Firebase AI Logic, Google Sign-In. Fonctionnalités CRM, estimation DVF, cartographie urbanisme, espaces conseiller / vendeur / acquéreur. **État : Fonctionnel sur appareil (non vérifié de bout en bout en CI release).**
- **Backend SaaS FastAPI** (`monty-saas/backend/`) : PostgreSQL 16 + RLS multi-tenant, Alembic (migrations 0001–0012 sur main), Redis/ARQ, Stripe, stockage objet. **État : Partiellement fonctionnel — isolation RLS en cours de durcissement (plusieurs PRs ouvertes).**
- **Frontend Next.js** (`monty-saas/frontend/`) : React 19 / Next 15.5+, i18n. **État : Build possible, lint non strict en CI (`|| true`).**
- **Flutter multiplateforme** (PR #4 + PR #27) : Squelette de migration. **État : Non fonctionnel métier. Brouillon. Ne pas fusionner.**

### Déploiement
- Site public mentionné : https://monty-site.onrender.com
- Render + Vercel documentés. Pas de déploiement production effectué par cet agent.

---

## 2. Fonctionnalités vérifiées / inventaire

| Domaine | Fonctionnalité | Statut | Preuve / Note |
|---------|------------------|--------|---------------|
| CRM | Contacts, acquéreurs, vendeurs, Kanban, relances, historique | Partiellement fonctionnelle (Android + backend) | Code présent ; tests d'isolation multi-agence en cours (PRs sécurité) |
| Immobilier | Estimation DVF, DPE, cadastre, urbanisme, mandats | Fonctionnelle (Android) / Partielle (backend) | Services Kotlin + migrations SQL ; pas de test E2E live confirmé |
| IA | Chatbot, mémoire, multi-fournisseurs | Partielle | Firebase AI Logic côté mobile ; orchestration backend documentée |
| Paiements | Stripe Checkout + Webhooks | Partielle | Webhooks et isolation en cours de sécurisation (PRs) |
| Multi-agences | RLS PostgreSQL, RBAC, isolation Firestore | En cours de durcissement | Plusieurs PRs P0 (signed RLS context, GUC spoofing documenté) |
| Mobile | Android Kotlin | Fonctionnel (dev) | CI unit tests ; release Android non finalisé |
| Mobile | Flutter Android/iOS/Web | Absente / Squelette | PR #4 draft |
| Web | Next.js | Partiellement fonctionnelle | Typecheck + build OK ; lint non bloquant |

**Aucune fonctionnalité n'est déclarée 100 % opérationnelle sans preuve d'exécution de tests reproductibles.**

---

## 3. Fonctionnalités manquantes ou défectueuses

- Tests Android Release finalisés.
- Lint ESLint strict en CI (actuellement `|| true`).
- Isolation multi-agences complète et prouvée sous rôle runtime.
- Webhooks Stripe robustes et tests d'intégration.
- Persistance CRM vérifiée multi-tenant.
- Parité métier Flutter (intentionnellement non fusionnée).
- Configuration de production durcie et secrets gérés.
- Tests de restauration de sauvegardes.
- Couverture de tests de charge et E2E.

---

## 4. Bugs ouverts / Risques prioritaires

1. **CI Android** : Échecs récents sur branche `agent/qa-performance` (SDK tools, Java version, Robolectric).
2. **RLS / GUC spoofing** : Documenté (PR #10 mergée) ; corrections en cours (signed context, etc.).
3. **Lint frontend** : Non bloquant.
4. **Migrations** : Chaîne jusqu'à 0012 sur main ; migrations plus récentes dans branches de sécurité.
5. **Secrets** : `.env.example` présent ; aucun secret exposé dans le dépôt (vérifié à haut niveau).

---

## 5. Correctifs réalisés (par cet audit)

- Création de ce registre de pilotage.
- Inventaire initial des branches, PRs, workflows, migrations (0001-0012), structure tri-plateforme.

**Aucune modification de code métier dans cette étape.**

---

## 6. Tests exécutés

| Date | Commande / Workflow | Commit | Résultat | Notes |
|------|---------------------|--------|----------|-------|
| 2026-11-29 | Monty CI (PR #26) | 3daefc34 | Failure | Android SDK / Java |
| 2026-11-29 | Monty Audit (PR #16) | 7e38ae1f | Success | RLS runtime proof |
| 2026-11-29 | Monty CI (PR #11) | 98427b82 | Success | Signed RLS |

*Les résultats ci-dessus sont extraits des runs GitHub Actions visibles. Aucun test inventé.*

---

## 7. Résultats CI

- Workflow principal : `Monty CI — Tri-Platform Verification` (backend Python, frontend Next.js, Android Kotlin).
- Workflows additionnels : Flutter Multiplatform, Grok Code Audit, Monty Audit (RLS/dépendances).
- État récent : Mélange de successes (branches sécurité) et failures (QA Android).

---

## 8. PR et branches

### PR critiques (ouvertes, majoritairement draft)
- **PR #4** : Flutter multiplateforme — **DRAFT, NE PAS FUSIONNER**.
- PR #27 : Flutter consolidé (empilé sur #4).
- PR #11, #12, #15, #16, #17 : Sécurité RLS / signed context / runtime role proof.
- PR #23, #24, #25, #26 : Agents (security, backend, CRM, QA).
- Autres PRs de fix CI, Stripe, Firebase, etc.

### Branches actives (extrait)
- `main`
- Nombreuses branches `agent/*`, `fix/*`, `security/*`, `audit/*`, `docs/*`.

---

## 9. Risques de sécurité

- Isolation multi-tenant PostgreSQL (RLS) en cours de finalisation.
- Claims Firebase (`staff`, `advisor`) et règles Firestore.
- Webhooks Stripe non encore pleinement validés en production-like.
- Clés API Firebase publiques par nature (restriction nécessaire dans Google Cloud Console).
- Pas de déploiement production effectué.

---

## 10. Prochaines priorités (ordre)

1. Stabiliser CI Android (SDK, Java 21, Robolectric) sur les branches concernées.
2. Finaliser et prouver l'isolation RLS multi-agences (signed context, runtime role).
3. Corriger ESLint strict (retirer `|| true`).
4. Auditer et tester Stripe webhooks de bout en bout.
5. Vérifier persistance CRM et tests multi-agences.
6. Maintenir PR #4 en brouillon.
7. Documenter toute correction avec tests reproductibles.

---

## 11. Historique des notes

- **2026-11-29** : Premier audit autonome. Inventaire structure, PRs, CI, migrations. Création du registre. Aucune fusion, aucun déploiement, aucune suppression. PR #4 préservée.

---

*Ce document est mis à jour à chaque cycle AUDITER → PRIORISER → PLANIFIER → CORRIGER → TESTER → CONTRÔLER → DOCUMENTER.*
