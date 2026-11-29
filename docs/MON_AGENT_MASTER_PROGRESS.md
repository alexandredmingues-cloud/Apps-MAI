# MON-AGENT MASTER PROGRESS REGISTER

**Dernière mise à jour :** 2026-11-29 15:32 CET  
**Commit de base (main) :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd`  
**Statut global :** Plan d'intégration final documenté. **Aucune fusion, aucun déploiement.** Produit non déclarable « final » tant que les phases ci-dessous ne sont pas fusionnées avec preuves.

> Source d'autorité pour l'ordre de fusion : `docs/agents/INTEGRATION_STATUS.md` (PR #22).  
> PR #4 Flutter : **ouverte, brouillon, intouchable**.

---

## 1. État réel du projet (main)

| Couche | État sur main | Notes |
|--------|---------------|-------|
| Android Kotlin/Compose | Présent | Room, Firestore, Firebase AI Logic, client SaaS |
| Backend FastAPI + PG + RLS | Migrations 0001–0012 | P1 auth et RLS durci uniquement dans PRs |
| Frontend Next.js | Présent | typecheck + build OK ; lint masqué par `\|\| true` |
| Flutter | **Absent de main** | Uniquement PR #4 / #27 |
| Multi-agences | Partiel | Durcissement dans #24 / #23 |

**CI** (`.github/workflows/monty-ci.yml`) : backend tests, frontend typecheck/build, Android unit tests. Lint frontend : `npm run lint || true` (interdit).

---

## 2. Plan d'intégration final (ordre unique)

Validé par répétition locale non poussée (PR #22) :

```
Phase 0  #22  docs intégration / template
Phase 1  #24  BACKEND (auth P1 + migrations 0015+ / RLS fondation)
Phase 2  #23  SECURITY (Firestore, RBAC, JWT, SSRF) — après #24
Phase 3  #26  QA/CI — **rebase obligatoire** sur #24+#23 ; retirer test auth obsolète
Phase 4  #25  CRM — propre après #24/#23
Phase 5  #4   Flutter (décision humaine) → rebase #27 sur tête #4 → #27
Phase 6  Famille B (#20/#21) renumérotée 0016/0017 si apports uniques
Phase 7  Famille A (#11→#17) renumérotée 0018–0026
Phase 8  Legacy (#1/#2/#5/#6/#19) après rebase
```

**Ordre court code :** `#22 → #24 → #23 → #26 → #25 → #4 → #27`

### Décisions bloquantes (humaines)
1. Valider #24 comme fondation migrations + auth.
2. Corriger/rebaser #26 (test `advisor→DIRECTOR` obsolète).
3. Sort de #21 (superseded par #24 ; extraire rate limiting si utile).
4. Propriétaire du rebase #27 sur #4 (`aed6a55`).
5. Généraliser stub CI `google-services.json` (#26) ou secret CI.
6. APK production versionné ou conserver APK synthétique #26.

---

## 3. Matrice des conflits (preuves)

### Conflits réels (répétition merge)

| Paire | Fichiers | Résolution |
|-------|----------|------------|
| #24 ↔ #26 | `test_mobile_releases_and_apk.py` | Version **#26** (APK synthétique) |
| #24 ↔ #26 | `test_v3_orchestrator_ademe_storage_redis.py` | Version **#24** ; retirer test QA auth obsolète |
| BACKEND + FLUTTER | `router.py`, tests APK/auth | #24 prioritaire sur auth ; Flutter après #4 |
| Template | `RAPPORT_PREUVES_TEMPLATE.md` | Blob aligné `fdbe363…` — plus de conflit add/add |

### Répétition séquentielle (locale, non poussée)
- #22 → #24 → #23 → #25 : **propres**
- #26 : **2 conflits** → résolus temporairement → **219 tests OK**, 1 skip, 1 xfail
- #27 : **non fusionnable** avant #4 + rebase

### Migrations — 3 familles post-0012
- **C (#24)** : `0012_v3_seller_orders` → `0015_harden_functions` (+ suite jusqu'à 0024 sur tip actuel)
- **B (#20/#21)** : `0013_rls_hardening…` → `0014_mobile_release…` → renuméroter 0016/0017
- **A (#11–#17)** : chaîne signed RLS → renuméroter 0018–0026

Sans renumérotation : `alembic heads` multi-têtes.

---

## 4. Fonctionnalités (statut)

| Domaine | Statut | Preuve / PR |
|---------|--------|-------------|
| CRM matching | Partiel → corrigé hors main | #25 |
| Estimation / DVF | Partiel | code main + engines |
| IA / Chatbot | Partiel | #36 : backend+Web Pro OK ; mobile hors gouvernance ; B2C absent |
| Multi-agences RLS | Partiel → PASS hors main | #24/#23 re-audit SECURITY PASS |
| Stripe webhooks | Non vérifié exhaustivement | mentions + correctifs stockage/webhook dans #24 |
| Flutter multiplateforme | Absent main | #4 draft + #27 empilée |
| CI stricte (lint) | Défectueuse | `\|\| true` |

---

## 5. Bugs / risques ouverts

| ID | Description | Correction |
|----|-------------|------------|
| CI-LINT | `npm run lint \|\| true` | À corriger sur branche dédiée (jamais masquer) |
| P1-AUTH | `ADMIN_STAFF` → 500 | **Corrigé dans #24**, pas dans main |
| CI-ANDROID | `default_web_client_id` | Stub dans #26 uniquement |
| APK-TEST | Artefact non versionné | skip (#24) ou synthétique (#26) |
| MOBILE-AI | Gemini direct hors Monty AI Core | Plan #36 P0 |
| ALEMBIC | Multi-têtes si fusion hors ordre | Fondation #24 puis renumérotation |
| #27-DIVERGE | 6 commits derrière/devant #4 | Rebase obligatoire |

---

## 6. Correctifs livrés (PRs non fusionnées)

| PR | Rôle | Preuves clés |
|----|------|--------------|
| #24 | BACKEND fondation | 288 OK / 2 skips ; Alembic head OK ; P1 PASS |
| #23 | SECURITY | Firestore 13/13 ; re-audit P1+RLS PASS |
| #26 | QA/CI | vitest 38/38 ; Android 15/15 ; Firestore 10/10 ; CI stub |
| #25 | CRM | matching + isolation multi-agence 7/7 |
| #22 | INTEGRATION | carte + répétition merge |
| #36 | Chatbot audit | 6 tests IA OK |
| #27 | Flutter | analyze 0 ; tests 112 OK ; builds Web/APK debug OK |
| #4 | Flutter socle | **brouillon, non fusionnée** |

---

## 7. Chemin vers une « version finale » commercialisable

Une version finale **n'existe pas** tant que :

1. Les phases 0–4 sont fusionnées dans l'ordre avec CI verte **sans** `\|\| true`.
2. Baseline tests sur main = suite backend verte (APK géré), Firestore, Android, frontend lint+typecheck+build.
3. Migrations : une seule tête Alembic ; upgrade head prouvé sur PostgreSQL réel.
4. Isolation multi-agences prouvée (tests #24/#23/#25) sur main.
5. Décision explicite sur Flutter (#4) : fusion progressive ou report.
6. Secrets / `google-services` / Stripe production documentés, non commités.
7. Aucune déclaration 100 % sans commandes + résultats + commit datés.

**Interdit par la mission :** fusion automatique, déploiement prod, suppression de branches, modification de PR #4, neutralisation de tests.

---

## 8. Actions autonomes possibles (sans fusion)

1. Maintenir ce registre et `docs/FINAL_INTEGRATION_PLAN.md`.
2. PR draft pour correction CI lint (suppression `\|\| true` + config ESLint non interactive).
3. Documenter résolution fichier-par-fichier pour rebase #26.
4. Issues / checklist Manus pour décisions 1–6 §2.

---

## 9. Historique

- 2026-11-29 : Création registre initial.
- 2026-11-29 : Analyse conflits (merge-tree + répétition #22).
- 2026-11-29 : **Mise à jour plan final** — ordre, conflits, migrations, chemin version stable ; PR #4 intouchable.

**Règle :** pas de 100 % sans preuves. Activité ≠ progrès.
