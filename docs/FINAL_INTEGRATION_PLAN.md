# Plan d'intégration final MON-AGENT

**Date :** 2026-11-29  
**Base :** `main` @ `341a481`  
**Autorité technique :** synthèse de PR #22 (`INTEGRATION_STATUS.md`) + audits #23/#24/#25/#26  
**Contraintes :** aucune fusion automatique, aucun déploiement, PR #4 non modifiée.

---

## Objectif

Obtenir une **version stable sur `main`** (sécurisée, testée, multi-agences) avant toute commercialisation.  
Ce document est le **seul ordre de fusion** à suivre.

---

## Ordre de fusion (obligatoire)

| Phase | PR | Contenu | Prérequis | Résultat attendu |
|-------|-----|---------|-----------|------------------|
| 0 | **#22** | Docs intégration, template PR, script verify | — | Coordination unique |
| 1 | **#24** | Auth P1 Firebase, migrations Alembic linéarisées, RLS fondation, stockage, workers | #22 | Fondation backend ; plus de 500 `ADMIN_STAFF` |
| 2 | **#23** | Firestore, RBAC, JWT, SSRF, re-audit | #24 | SECURITY PASS sur P1 + RLS |
| 3 | **#26** | CI (Firestore job, stub google-services, JDK 21), vitest, APK synthétique | **Rebase** sur #24+#23 | CI Android verte ; lint à corriger séparément |
| 4 | **#25** | CRM matching, isolation multi-agence, E2E métier | #24+#23 | Matching fiable |
| 5 | **#4** puis **#27** | Flutter socle puis consolidation | Décision Manus ; **rebase #27** sur tête #4 | Flutter hors main jusqu'à décision |
| 6 | #20/#21 (B) | APK storage / restes | Renuméroter **0016/0017** après #24 | Optionnel |
| 7 | #11→#17 (A) | Chaîne signed RLS historique | Renuméroter **0018–0026** | Optionnel si absorbé par #24 |
| 8 | #1/#2/#5/#6/#19 | Legacy / audit / brand / CI Grok | Rebase | Hors chemin critique |

**Ordre court :** `#22 → #24 → #23 → #26 → #25 → #4 → #27`

---

## Résolution des conflits (fichier par fichier)

### #26 après #24 (conflits prouvés en répétition)

| Fichier | Gagner | Action |
|---------|--------|--------|
| `monty-saas/backend/tests/test_mobile_releases_and_apk.py` | **#26** | APK synthétique signé ; pas d'artefact binaire requis |
| `monty-saas/backend/tests/test_v3_orchestrator_ademe_storage_redis.py` | **#24** | Tests auth fail-closed ; **supprimer** `test_firebase_exchange_role_escalation_fail_closed` de #26 (attend `advisor→DIRECTOR`, interdit par #24) |
| `.github/workflows/monty-ci.yml` | **#26** comme base | Conserver jobs Firestore, stub google-services, Java 21, caches |

Après résolution (répétition) : **219 tests OK**, 1 skip, 1 xfail.

### #27 / #4

- #27 base = ancienne tête de #4 (`b808623`) ; #4 est à `aed6a55`.
- Divergence ≈ **6 commits** chaque sens.
- **Rebase** `#27` sur `migration/flutter-multiplatform-2026-11` à jour **avant** toute fusion de #27.
- Ne pas fusionner #27 vers `main` avant #4.

### Migrations

1. Fusionner **#24** en premier (identifiants ≤ 32 car., tête unique côté C).
2. Rebaser famille B → `0016` / `0017`.
3. Rebaser famille A → `0018`–`0026`.
4. Vérifier : `alembic heads` (une tête) puis `alembic upgrade head` sur PostgreSQL réel.

---

## Critères d'acceptation « version stable main »

- [ ] Phases 0–4 fusionnées dans l'ordre
- [ ] CI backend : suite unittest verte (APK géré par skip ou synthétique)
- [ ] CI frontend : **lint sans `|| true`**, typecheck, build
- [ ] CI Android : compile + unit tests (stub ou secret google-services)
- [ ] CI Firestore rules : verte
- [ ] Une seule tête Alembic ; upgrade head prouvé
- [ ] Tests isolation multi-agence présents et verts sur main
- [ ] Aucun secret dans le dépôt
- [ ] PR #4 traitée explicitement (fusion progressive ou report documenté)

---

## PR à ne pas fusionner en l'état

| PR | Raison |
|----|--------|
| **#4** | Brouillon ; décision Manus ; base Flutter |
| **#21** | Superseded par #24 sur auth ; extraire rate limiting si besoin |
| **#26** (sans rebase) | Test auth obsolète + conflits tests |
| **#27** (sans rebase) | Divergence avec #4 |
| #11–#17 | Bases non-main ; renumérotation requise |
| #2 / #5 | Bases obsolètes |

---

## Hygiène recommandée (post-fusion progressive)

- Fermer ou retarget les PR superseded.
- Un seul document `MON_AGENT_MASTER_PROGRESS.md` sur main (consolider les branches `docs/master-progress-*`).
- Désactiver previews Vercel sur branches agent (quota).
- Documenter secrets CI : `google-services`, Stripe, `RLS_CONTEXT_SECRET`, clés LLM serveur.

---

## Références

- PR #22 — `docs/agents/INTEGRATION_STATUS.md`
- PR #24 — `docs/agent-reports/BACKEND.md`
- PR #23 — `docs/agent-reports/SECURITY.md`
- PR #26 — `docs/agent-reports/QA-PERFORMANCE.md`
- Registre — `docs/MON_AGENT_MASTER_PROGRESS.md`
