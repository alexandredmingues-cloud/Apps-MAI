# MON-AGENT — Registre de Pilotage Centralisé

**Date de création / dernier audit** : 2026-11-29 (mise à jour post-issue #29)  
**Commit de référence (main)** : `341a4816e8fde1bc9e481758b6adf59f0b288ddd`  
**Branche de travail** : `docs/master-progress-update-2026-11-29-v2`  
**Statut global** : En cours de stabilisation — Non prêt pour production  
**Règle absolue** : PR #4 Flutter reste ouverte, en brouillon, non fusionnée. Kotlin / Firebase / Firestore / Room conservés jusqu'à preuve de remplacement fonctionnel.

---

## 1. État réel du projet

### Architecture actuelle (tri-plateforme + migration Flutter)
- **Android Kotlin / Jetpack Compose** (`app/`) : Application principale existante. Room local, Firestore, Firebase AI Logic, Google Sign-In, services DVF, urbanisme, CRM conseiller/vendeur/acquéreur. **État : Fonctionnel en développement ; CI unit tests présents ; release Android non finalisé de bout en bout.**
- **Backend SaaS FastAPI** (`monty-saas/backend/`) : PostgreSQL 16 + RLS multi-tenant, Alembic (migrations 0001–0012 sur main, plus récentes dans branches), Redis/ARQ, Stripe, stockage objet. **État : Partiellement fonctionnel — isolation RLS et auth Firebase en cours de durcissement via plusieurs PRs draft. Échecs CI backend sur plusieurs branches.**
- **Frontend Next.js** (`monty-saas/frontend/`) : React 19 / Next 15.5+, i18n FR/PT/EN. **État : Typecheck + build OK ; lint non strict en CI (`|| true`).**
- **Flutter multiplateforme** (PR #4 + PR #27 empilée) : Client en construction. **État : Non fusionné, brouillon. Tests Flutter reportés OK sur #27. Ne pas fusionner.**

### Déploiement
- Mentions Render + Vercel. Aucun déploiement production effectué. Seuls déploiements récents sur `main`.

---

## 2. Fonctionnalités vérifiées / inventaire (basé sur code + PRs + docs + issue #29)

| Domaine | Fonctionnalité | Statut | Preuve / Note |
|---------|------------------|--------|---------------|
| CRM | Contacts, acquéreurs, vendeurs, Kanban, matching, visites, offres, historique, relances | Partiellement fonctionnelle | Code Android + backend ; PR #25 (CRM) améliore matching et isolation multi-agence. Pas de preuve E2E live. CI échec sur la branche. |
| Immobilier | Estimation DVF, DPE ADEME, cadastre, urbanisme, mandats, pré-état daté | Fonctionnelle (Android) / Partielle (backend) | Services Kotlin présents ; migrations SQL ; pas de test E2E confirmé. |
| IA | Chatbot, mémoire, multi-fournisseurs, cache sémantique | Partielle | Firebase AI Logic mobile ; orchestration documentée. |
| Paiements | Stripe Checkout + Webhooks (abonnements, Pack Vendeur, Pass RNIC) | Partielle / Non vérifiée | Webhooks et règles Firestore bloquent écriture directe ; tests d'intégration incomplets. |
| Multi-agences | RLS PostgreSQL, RBAC, isolation Firestore, claims Firebase | En cours de durcissement | PRs #23 (security), #24 (backend), #11/#16 etc. Tests d'isolation présents mais CI rouge. Spoofing agency_id partiellement documenté. |
| Mobile | Android Kotlin | Fonctionnel (dev) | CI unit tests ; échecs sur plusieurs branches agents. |
| Mobile | Flutter Android/iOS/Web | Absente sur main / En cours sur branches | PR #4 draft (ne pas fusionner) ; PR #27 reports tests OK (clean). |
| Web | Next.js | Partiellement fonctionnelle | Typecheck + build OK ; lint non bloquant. |

**Aucune fonctionnalité n'est déclarée 100 % opérationnelle sans preuve d'exécution de tests reproductibles en environnement contrôlé.**

---

## 3. Fonctionnalités manquantes ou défectueuses

- Tests Android Release finalisés et signés.
- Lint ESLint strict en CI (actuellement `|| true` dans monty-ci.yml).
- Isolation multi-agences complète et prouvée sous rôle runtime (corrections en branches, CI rouge).
- Webhooks Stripe robustes avec tests d'intégration complets.
- Persistance CRM vérifiée multi-tenant de bout en bout.
- Parité métier Flutter (intentionnellement non fusionnée).
- Configuration de production durcie et gestion des secrets.
- Tests de restauration de sauvegardes.
- Couverture de tests de charge et E2E.
- Chaîne Alembic linéarisée (multiples têtes dans branches).
- Correction `ADMIN_STAFF` (HTTP 500) sur certaines branches.

---

## 4. Bugs ouverts / Risques prioritaires

1. **CI Android** : Échecs sur PR #22, #23, #24, #25 (issue #29).
2. **CI Backend** : Échecs sur PR #22, #23, #25, #26.
3. **Auth Firebase / RLS** : Escalade de rôle et spoofing d'agency_id documentés (vigilance issue #29). `ADMIN_STAFF` corrigé sur certaines branches.
4. **Lint frontend** : Non bloquant (`npm run lint || true`).
5. **Migrations** : Chaîne 0001-0012 sur main ; renumérotation nécessaire pour intégration des branches.
6. **Secrets** : `.env.example` et `google-services.json` gitignorés ; restriction clés Firebase à faire manuellement.

---

## 5. Correctifs réalisés (par cet audit et précédents)

- Création et mise à jour de ce registre de pilotage centralisé.
- Inventaire initial des branches, PRs (dont #4, #22-#27), workflows, structure tri-plateforme.
- Intégration des résultats de l'issue #29 (vérification quotidienne agents).

**Aucune modification de code métier dans cette étape.**

---

## 6. Tests exécutés

| Date | Commande / Workflow | Commit | Résultat | Notes |
|------|---------------------|--------|----------|-------|
| 2026-11-29 | Rapports PRs agents + issue #29 | divers | Varié | CI rouge sur 5/6 PRs agents. #27 Flutter clean. Aucun test inventé ici. |

---

## 7. Résultats CI

- Workflow principal : `Monty CI — Tri-Platform Verification` (backend Python, frontend Next.js, Android Kotlin).
- État au 2026-11-29 (issue #29) : CI rouge sur PRs #22-#26 (Android et/ou Backend). #27 clean. Main inchangé.

---

## 8. PR et branches

### PR critiques (ouvertes, majoritairement draft)
- **PR #4** : Flutter multiplateforme — **DRAFT, NE PAS FUSIONNER**.
- PR #27 : Flutter consolidé (empilé sur branche de #4) — draft, CI clean.
- PR #23 : security isolation multi-agence — draft, CI rouge.
- PR #24 : backend migrations/RLS/stockage — draft, CI rouge Android.
- PR #25 : CRM matching et isolation — draft, CI rouge.
- PR #26 : QA tests/perf/CI — draft, CI rouge Backend.
- PR #22 : docs intégration — draft, CI rouge.

### Branches actives (extrait)
- `main`
- Nombreuses branches `agent/*`, `fix/*`, `security/*`, `audit/*`, `docs/*`, `migration/flutter-multiplatform-2026-11`.

---

## 9. Risques de sécurité

- Isolation multi-tenant PostgreSQL (RLS) et Firestore en cours de finalisation (CI rouge sur branches).
- Claims Firebase (`staff`, `advisor`) et règles Firestore.
- Webhooks Stripe non encore pleinement validés en production-like.
- Clés API Firebase publiques par nature (restriction nécessaire dans Google Cloud Console).
- Spoofing agency_id documenté (issue #29).
- Pas de déploiement production effectué.

---

## 10. Prochaines priorités (ordre)

1. Stabiliser CI Android et Backend (corriger échecs sur branches agents sans fusion).
2. Finaliser et prouver l'isolation RLS multi-agences et auth Firebase (intégrer corrections des PRs agents sans fusion automatique).
3. Corriger ESLint strict (retirer `|| true`).
4. Auditer et tester Stripe webhooks de bout en bout.
5. Vérifier persistance CRM et tests multi-agences.
6. Maintenir PR #4 en brouillon.
7. Documenter toute correction avec tests reproductibles.
8. Linéariser chaîne Alembic avant toute intégration.
9. Ajouter tests négatifs spoofing agency_id et escalade rôles.

---

## 11. Historique des notes

- **2026-11-29** : Premier audit autonome. Inventaire structure, PRs, CI, migrations. Création du registre. Aucune fusion, aucun déploiement, aucune suppression. PR #4 préservée.
- **2026-11-29 (v2)** : Mise à jour avec résultats issue #29 (CI rouge sur agents, vigilances sécurité, rapports présents). Aucune modification de code. Comparaison : main inchangé, PR #4 intacte.

---

*Ce document est mis à jour à chaque cycle AUDITER → PRIORISER → PLANIFIER → CORRIGER → TESTER → CONTRÔLER → DOCUMENTER.*
