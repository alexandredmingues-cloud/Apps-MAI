# MON-AGENT — Registre de Pilotage Centralisé

**Date de création / dernier audit** : 2026-11-30  
**Commit de référence (main)** : `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Branche de ce document** : `docs/mon-agent-initial-audit-2026-11-30`  
**Agent** : MON-AGENT (responsable technique senior)

> Ce document est le registre unique de pilotage. Chaque audit doit être comparé au précédent.  
> Aucune déclaration de « 100 % » sans preuves reproductibles.  
> PR #4 Flutter reste ouverte, en brouillon, non fusionnée.

---

## 1. État réel du projet (2026-11-30)

Plateforme immobilière multi-plateformes :

- **Android Kotlin** (`app/`) : Jetpack Compose, Room, Firebase/Firestore + App Check, Google Sign-In, services DVF, urbanisme, IA, CRM local, etc. **Code présent et fonctionnel localement** (tests unitaires passent en local selon rapports antérieurs), mais **CI main en échec** sur le job Android.
- **Backend SaaS FastAPI** (`monty-saas/backend/`) : PostgreSQL 16 + RLS (migrations 0001–0012 + renforcements), multi-agences, CRM, marketplace, billing Stripe, AI orchestrator, mobile releases, etc. Tests unitaires passent en CI.
- **Frontend Next.js 15** (`monty-saas/frontend/`) : React 19, typecheck + build passent en CI. Lint encore basé sur `next lint` (non bloquant ou interactif selon rapports). Données fictives corrigées dans PR ouvertes.
- **Flutter multiplateforme** : présent uniquement dans **PR #4 (brouillon, ouverte)**, PR #27 (empilée), PR #51. Pas sur `main`. Socle de migration, parité métier partielle.

**CI sur main (run 46496759052, commit 2b982ecc)** :
- Backend FastAPI : **success**
- Frontend Next.js : **success**
- Firestore rules : **success**
- Android Kotlin : **failure** (job « Compile Android & run JVM unit tests »)

**PRs ouvertes majeures (brouillons)** :
- #4 : Flutter multiplateforme (doit rester ouverte/non fusionnée)
- #27, #51 : consolidations Flutter empilées
- #54 : Audit web — isolation tenant PostgreSQL, lint bloquant, suppression données fictives
- #56 : Durcissement P0/P1 PostgreSQL/Supabase fail-fast, garde Firebase, tests Android instrumentés

---

## 2. Inventaire des fonctionnalités (statut réel)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth email/password + sessions JWT | Partiellement fonctionnelle | Backend OK, isolation tenant renforcée dans PR #54. Dev-auth restreint. |
| Auth Firebase / Google Sign-In | Partiellement fonctionnelle | Code Android + exchange backend. Tests instrumentés skipped sans secrets réels. Release garde fail-closed. |
| CRM (contacts, acquéreurs, vendeurs, Kanban) | Partiellement fonctionnelle | Code backend + Android + Web. Isolation multi-agences corrigée dans PR #54 (prédicat agency_id + RLS). Données fictives supprimées. Persistance PostgreSQL. |
| Multi-agences / RLS | Partiellement fonctionnelle | RLS présente (migrations 0001+). Risque si rôle superuser/BYPASSRLS. Health expose `rls_enforced`. Preuves dans PR #54 et #56. |
| DVF / Estimation / Price Index | Partiellement fonctionnelle | Services Android + backend. Cache geospatial. |
| DPE / Diagnostics / Urbanisme / Cadastre | Partiellement fonctionnelle | Services Android (UrbanismCadastreService, etc.). |
| Stripe billing / webhooks / Packs | Partiellement fonctionnelle | Routes présentes. À auditer en profondeur (signatures, idempotence). |
| IA multi-fournisseurs / Chatbot | Partiellement fonctionnelle | Monty AI Core. Protection données / coûts à renforcer. |
| Flutter Android/iOS/Web | Absente sur main / Simulée (socle) | Uniquement dans PR #4 (brouillon). Parité métier non atteinte. |
| Tests Android instrumentés / Release | Partiellement | Workflows ajoutés dans PR #56. CI main échoue sur unit tests. Secrets manquants pour release. |
| Documents / Copropriété / Mandats | Non vérifiée | Modules présents partiellement. |

**Légende** : Fonctionnelle et testée | Partiellement fonctionnelle | Simulée | Absente | Défectueuse | Non vérifiée

---

## 3. Bugs / Risques ouverts prioritaires

1. **CI Android en échec sur main** (run 46496759052) — bloquant pour stabilité.
2. Isolation multi-agences : corrigée dans PR #54, non fusionnée. Vérifier application sur rôle non-superuser.
3. Migrations Alembic version_num trop court (corrigé dans PR #54/#56).
4. Données fictives présentées comme réelles (corrigé dans PR #54).
5. Secrets manquants pour Firebase réel, keystore release, connexion Supabase prod, Stripe webhooks.
6. Lint frontend non strictement bloquant sur main.
7. Flutter non intégré (volontairement, PR #4 reste ouverte).
8. Risque RLS bypass si rôle DB superuser.

---

## 4. Correctifs réalisés (dans PR ouvertes, non fusionnées)

- PR #54 : isolation tenant explicite, lint ESLint 9 bloquant, suppression seeds démo, health `rls_enforced`.
- PR #56 : fail-fast production DB, garde Firebase/release, tests instrumentés Android, élargissement alembic_version, suppression publication APK debug silencieuse.
- Divers docs de sécurité / signing / Firebase.

---

## 5. Tests exécutés (preuves)

- CI main 2026-11-30 : backend/frontend/firestore OK, Android KO.
- Rapports PR #54/#56 : tests PostgreSQL RLS réels (isolation A/B), unit tests Android 13/13 en local, instrumentés 2 pass + 3 skipped, etc.
- Commandes et résultats détaillés dans les descriptions de PR.

---

## 6. Prochaines priorités (ordre)

1. Diagnostiquer et corriger l'échec CI Android sur main (branche dédiée).
2. Auditer en profondeur Stripe webhooks et idempotence.
3. Renforcer tests multi-agences end-to-end.
4. Documenter blocages secrets (Firebase, keystore, Supabase).
5. Maintenir parité Flutter sans fusionner PR #4.
6. Recherche open-source ciblée (CRM immo, cartographie, signatures) avec évaluation licence/maintenance/sécurité.

---

## 7. Historique des notes

- **2026-11-30** : Création du registre. Audit initial basé sur arbre du dépôt, PRs ouvertes (#4, #27, #51, #54, #56), CI runs récents, README et structure monty-saas. Comparaison aux audits antérieurs dans docs/agent-reports/.

**Prochaine action autonome** : investigation de l'échec Android CI + création d'une branche de correctif si reproductible.
