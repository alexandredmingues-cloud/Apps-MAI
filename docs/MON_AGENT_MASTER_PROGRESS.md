# MON-AGENT — Registre de Pilotage Master Progress

**Date de création / dernière mise à jour :** 2026-12-01  
**Commit de référence (main) :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Branche de travail :** `docs/master-progress-init-grok-2026-12-01-v3`  
**Responsable :** Agent technique senior (Grok)

## 1. État réel du projet

Plateforme immobilière tri-plateforme (Android Kotlin/Compose + Web Next.js + Backend FastAPI/PostgreSQL).

- **Android (`app/`)** : Code métier présent (CRM, DVF, AI, Seller/Buyer portals, Room, Firebase). Compilation CI présente. Tests unitaires JVM configurés. Instrumented tests échecs récents signalés.
- **Backend (`monty-saas/backend/`)** : FastAPI, migrations Alembic 0001–0029, RLS multi-tenant, Stripe, AI Core, Object Storage. CI backend avec Postgres service.
- **Frontend (`monty-saas/frontend/`)** : Next.js 15.5+, typecheck + lint + build en CI.
- **CI principale** : `.github/workflows/monty-ci.yml` — Backend, Firestore rules, Frontend, Android unit tests.
- **PR #4 (Flutter)** : Ouverte en **draft**, non fusionnée, à conserver ainsi. Branche `migration/flutter-multiplatform-2026-11`.

**Statut global :** En stabilisation. Nombreuses PRs draft d'audit/sécurité/correctifs. CI partiellement verte (plusieurs runs failed récents sur Android instrumented et Monty CI).

## 2. Fonctionnalités — inventaire initial (non exhaustif, statut basé sur code + CI, non sur runtime production)

| Domaine | Fonctionnalité | Statut | Notes |
|---------|----------------|--------|-------|
| Auth | Firebase Auth + Google Sign-In + Firebase exchange JWT | Partiellement fonctionnelle | Code présent, App Check, claims advisor/staff. À vérifier runtime. |
| CRM | Contacts, acquéreurs, vendeurs, Kanban | Partiellement fonctionnelle | Repositories + screens Compose. Matching en cours de durcissement (PR #25, #49). |
| Immobilier | DVF, estimation, DPE ADEME, cadastre/urbanisme | Partiellement fonctionnelle | Services Android + backend price-index. Connecteur DPE à réparer (PR #49). |
| Billing | Stripe Checkout + Webhooks (abonnements, Pack Vendeur, RNIC) | Partiellement fonctionnelle | Routers présents. Webhooks à auditer (PRs sécurité). |
| AI | Monty AI Core multi-moteurs + cache | Partiellement fonctionnelle | Routers + Android MontyAiService. Audit chatbot partiel (PR #36). |
| Multi-agences | RLS PostgreSQL + isolation Firestore | Partiellement fonctionnelle | Migrations 0020–0025+. Nombreux PRs de hardening RLS. Non vérifié en charge multi-tenant. |
| Mobile releases | APK SHA-256 + Object Storage | Partiellement fonctionnelle | Router mobile_releases. Chaîne storage (PR #20). |
| Flutter | Migration multiplateforme | Absente / Squelette | PR #4 draft. Kotlin conservé. |
| Tests | Unit (backend, Android JVM), Firestore rules | Partiellement fonctionnelle | CI configurée. Instrumented Android échecs récents. |

**Légende statut :** Fonctionnelle et testée | Partiellement fonctionnelle | Simulée | Absente | Défectueuse | Non vérifiée

## 3. Bugs / risques ouverts prioritaires (P0/P1)

1. **CI Android Instrumented Tests** : échecs récents (runs #24, #25).
2. **Migrations PostgreSQL** : déblocage base vierge (PR #50).
3. **Isolation multi-agences** : RLS signed context, residual policies (PRs #11, #12, #16, #48, #56).
4. **Firebase rules + role elevation** : claims, App Check, ownership (PRs #21, #23).
5. **Stripe webhooks** : validation paiement, idempotence (PRs #5, #11).
6. **ESLint / TypeScript frontend** : lint bloquant (PR #54).
7. **DPE ADEME connector** : réparation (PR #49).

## 4. Correctifs réalisés (cette session)

- Création de ce registre sur branche dédiée (non mergée).
- Inventaire initial basé sur tree, CI workflow, README, ARCHITECTURE.md, liste PRs/branches.

## 5. Tests exécutés

Aucun test runtime exécuté dans cette session (sandbox distant, pas de secrets, pas de modification de données réelles).  
CI observée via Actions : plusieurs failed sur branches récentes.

## 6. Résultats CI (snapshot 2026-12-01)

- Workflow `Monty CI — Tri-Platform Verification` : runs récents failed sur PRs #56 et #58.
- `Android Instrumented Tests — Emulator` : failed récents.

## 7. PR et branches

- **PR #4** : Draft, ouverte, à conserver non fusionnée. Flutter migration.
- Nombreuses PRs draft d'audit (security, CRM, QA, backend, Flutter).
- Branches actives : `fix/p0-p1-backend-firebase-android-hardening`, `integration/pr54-pr56-2026-12-01`, plusieurs `docs/master-progress-*`.

## 8. Risques de sécurité

- Isolation multi-tenant (RLS GUCs vs signed context).
- Firebase rules / custom claims elevation.
- Stripe webhook signature + idempotence.
- Secrets (google-services.json gitignored, stub CI only).
- Object storage APK integrity.

## 9. Prochaines priorités

1. Analyser les logs des derniers CI failed (Android instrumented + Monty CI).
2. Vérifier et documenter le statut exact des migrations 0001–0029 sur base vierge.
3. Audit des règles Firebase (firestore.rules + tests).
4. Renforcer tests d'isolation multi-agences (sans données réelles).
5. Finaliser/documenter la stratégie de tests reproductibles.
6. Maintenir ce document à jour après chaque correction.

## 10. Historique des notes

- **2026-12-01** : Initialisation du registre. Audit structurel complet du dépôt (tree, workflows, PRs, branches, docs clés). Aucune modification de code métier. PR #4 intacte.

---

**Règles respectées :** Aucune fusion, aucun déploiement, aucun secret exposé, aucune suppression de fonctionnalité, Kotlin/Firebase conservés.
