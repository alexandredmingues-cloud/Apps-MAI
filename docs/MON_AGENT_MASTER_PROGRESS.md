# MON-AGENT — Registre de Pilotage Master Progress

**Date de création :** 2026-11-29  
**Commit de base (main) :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd`  
**Agent :** Grok (xAI) — Audit initial autonome

> Ce document est le registre centralisé de pilotage. Il est mis à jour à chaque cycle AUDITER → PRIORISER → CORRIGER → TESTER.  
> Ne jamais déclarer 100 % sans preuves reproductibles.

---

## 1. État réel du projet (2026-11-29)

| Composant | Statut | Notes |
|-----------|--------|-------|
| Android Kotlin (Jetpack Compose + Room + Firestore) | Partiellement fonctionnel | Code présent sur `main`. Tests unitaires JVM OK en CI. Release/Android instrumentés non vérifiés ici. `google-services.json` gitignoré. |
| Backend FastAPI + PostgreSQL + Alembic + RLS | Partiellement fonctionnel | Migrations 0001–0012 sur main. Durcissement RLS avancé dans PR #24 (0020–0024). Tests unitaires présents. |
| Frontend Next.js 15 / React 19 | Partiellement fonctionnel | Typecheck + build OK en CI. Lint avec `|| true`. |
| Flutter multiplateforme | En cours (PR #4 + #27) | Branche `migration/flutter-multiplatform-2026-11`. PR #4 reste ouverte, brouillon, non fusionnée. PR #27 empilée. |
| CRM / Matching acquéreurs | Améliorations dans PR #25 | Matching corrigé, isolation multi-agence testée dans la branche. |
| IA / Chatbot (Monty AI Core) | Partiel | Backend + Web Pro OK. Mobile contourne le core. Audit dans PR #36. |
| Stripe + Webhooks | Présent | Mentions dans README et docs. Audit détaillé requis. |
| Firebase / Firestore rules | Présent | Tests firestore.test.js mentionnés. App Check. |
| CI GitHub Actions | Active | `.github/workflows/monty-ci.yml` : backend, frontend, android. |

**Branches ouvertes notables :** nombreuses branches `agent/*`, `fix/*`, `docs/*`, `audit/*`.

**PR ouvertes (extrait) :**
- #4 : Flutter (brouillon, à conserver ouverte)
- #23 : security isolation
- #24 : backend migrations / RLS (draft)
- #25 : CRM matching (draft)
- #26 : QA / performance / CI (draft)
- #27 : Flutter consolidation (empilée sur #4, draft)
- #30 : roadmap docs
- #36 : audit chatbot (draft)

---

## 2. Inventaire des fonctionnalités (statut initial — non vérifié exhaustivement)

### Android (Kotlin)
- Authentification (Google Sign-In, CredentialManager) — Partiellement fonctionnelle
- CRM acquéreurs / vendeurs / visites — Code présent, non vérifié end-to-end
- Estimation DVF / urbanisme / cadastre — Services présents
- IA locale (MontyAiService via Firebase AI Logic) — Partielle (contourne backend)
- Room offline — Présent
- Sync SaaS — Client présent

### Backend (FastAPI)
- Auth Firebase exchange — Présent (P1 connu sur main, corrigé dans #24)
- CRM contacts, matching, marketplace — Présent + corrections #25
- AI Orchestrator multi-fournisseurs — Présent
- Billing Stripe — Présent
- RLS multi-agences — Présent, durci dans #24
- Migrations Alembic — 0001–0012 sur main

### Frontend Web
- Espace pro SaaS — Présent
- Portail public / particulier — Partiel
- Chat IA — Présent pour pro

### Flutter
- Client multiplateforme — En développement sur branche dédiée (non sur main)

**Légende statut :** Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

---

## 3. Bugs / risques ouverts connus

- CI frontend : `npm run lint || true` masque les erreurs ESLint.
- Android : `google-services.json` absent du dépôt → IA mobile ne démarre pas sur checkout propre.
- Auth : `MontyRole.ADMIN_STAFF` manquant sur main → 500 sur firebase-exchange (corrigé dans #24).
- Mobile IA hors gouvernance backend (quotas, RBAC, anti-injection).
- Migrations : tête actuelle sur main < durcissements RLS des branches agent.
- Pas de tests E2E complets, pas de tests de charge, tests Android Release non finalisés.
- Isolation multi-agences : à re-vérifier après fusion des PR de sécurité.

---

## 4. Correctifs réalisés (ce cycle)

- Création de ce registre de pilotage.
- Aucune modification de code métier dans ce commit (audit initial uniquement).

---

## 5. Tests exécutés

| Commande | Commit / Branche | Date | Résultat | Notes |
|----------|------------------|------|----------|-------|
| (CI workflow monty-ci.yml) | main `341a481` | 2026-11-29 | À confirmer via GitHub Actions | Backend unittest, frontend typecheck+build, android unit tests |

**Non exécutés localement dans cet environnement :** gradle Android (pas de SDK), alembic upgrade réel, tests Flutter, tests de charge.

---

## 6. Prochaines priorités (ordre)

1. **Préserver l’existant** — Ne pas toucher PR #4, ne pas fusionner sans validation.
2. **Sécuriser** — Auditer et prioriser fusion sécurisée des PR #23/#24 (RLS, auth, isolation).
3. **Stabiliser CI** — Supprimer `|| true` sur lint, corriger ESLint/TS si échecs, vérifier workflows.
4. **Corriger** — P1 auth sur main ou via PR #24, isolation multi-agences, Stripe webhooks.
5. **Tester** — Stratégie tests unitaires / intégration / sécurité / multi-agences / non-régression.
6. **Documenter** — Mettre à jour ce registre après chaque correction.
7. **Améliorer** — CRM Kanban, estimation fiable, IA multi-fournisseurs gouvernée, parité Flutter.

---

## 7. Historique des notes

- **2026-11-29** : Création initiale du registre. Audit de structure, branches, PR ouvertes, CI et README. Aucune fusion, aucun déploiement, aucune modification de `main` ou de PR #4. Branche dédiée `docs/master-progress-initial-2026-11-29`.

---

*Prochaine mise à jour : après vérification CI réelle et audit approfondi des migrations / règles Firebase / Stripe.*
