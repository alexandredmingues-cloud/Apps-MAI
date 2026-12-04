# MON-AGENT — Registre de pilotage central

**Date de mise à jour :** 2026-12-04 18:10 CET  
**SHA main audité :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Auteur :** Agent Grok (audit autonome initial)

## 1. État réel du projet

Plateforme immobilière multi-pays (France active, Portugal préparé) :
- **Android** (`app/`) : Jetpack Compose, Room, Firestore + App Check, Google Sign-In, Firebase AI, client SaaS.
- **Backend** (`monty-saas/backend/`) : FastAPI, PostgreSQL 16 + RLS (migrations 0001+), Redis, ARQ, Stripe, stockage objet, AI multi-fournisseurs.
- **Frontend web** (`monty-saas/frontend/`) : Next.js 15 / React 19, i18n, espace pro + portail public.
- **Flutter** : migration préparée uniquement dans PR #4 (draft, ouverte, non fusionnée). Kotlin conservé.

**main** est non protégée (`protected: false`). Aucune fusion ni déploiement effectué par cet agent.

## 2. Fonctionnalités inventoriées (état non vérifié par exécution complète sur main)

| Domaine | Statut estimé | Notes |
|---------|---------------|-------|
| CRM contacts / acquéreurs / vendeurs | Partiellement fonctionnelle | Présente côté web (PR #64) et Android ; isolation multi-agences à certifier. |
| Persistance PostgreSQL + RLS | Partiellement fonctionnelle | Migrations nombreuses ; tests CI existants mais issues P0 ouvertes (#74). |
| Kanban / historique / relances | Non vérifiée | Code présent, E2E partiels dans branches. |
| Estimation / DVF / DPE / Cadastre | Non vérifiée | Services Android et backend. |
| Stripe webhooks / abonnements | Non vérifiée | Présent, audit requis. |
| Firebase rules | Testée en CI | Workflow monty-ci inclut tests règles. |
| AI multi-fournisseurs | Non vérifiée | Architecture documentée. |
| Flutter multiplateforme | Absente sur main | Uniquement PR #4 draft (squelette + CI). |
| Android Kotlin | Fonctionnelle (compilation CI) | Tests unitaires JVM OK en CI ; release non certifiée. |

**Ne pas considérer comme opérationnel uniquement parce que le code existe.**

## 3. Bugs / issues ouvertes prioritaires

- **#74** [P0] Certifiable : CI PostgreSQL grants, migrations 0032-0036, SECURITY DEFINER, ARQ restart réel.
- **#67** Revue finale PR #64.
- **#66** Protection de `main`.
- **#65** Playwright + ARQ.
- **#61** Terminer site web CRM.

## 4. PR et branches

- **PR #4** : Flutter — **ouverte, draft, non fusionnée** (obligation absolue).
- **PR #64** : Complétion CRM web — ouverte draft sur integration/.
- Nombreuses branches `docs/master-progress-*` et `agent/*` (audits précédents).
- Branches de travail actives : `fix/site-completion-2026-12-02`, `integration/pr54-pr56-2026-12-01`, etc.

## 5. Tests et CI

- Workflow principal : `.github/workflows/monty-ci.yml` (backend tests, Firestore rules, frontend typecheck/lint/build, Android unit tests).
- Autres workflows web-crm-validation présents sur branches.
- Résultats CI sur main : non re-exécutés dans cette session (pas de run déclenché).
- Preuves antérieures sur branches : backend 400+ tests OK, Playwright partiel.

## 6. Risques de sécurité

- Isolation multi-agences : filtres explicites + RLS requis ; audits en cours.
- Grants PostgreSQL trop larges signalés.
- Secrets : `.gitignore` correct pour google-services.json ; aucune exposition dans cette action.
- main non protégée.

## 7. Prochaines priorités (ordre)

1. Maintenir ce registre à jour après chaque cycle.
2. Adresser issues P0 (#74, protection main) sans fusion.
3. Auditer et renforcer isolation tenant / RLS.
4. Vérifier CI sur branches candidates.
5. Continuer portage Flutter uniquement dans PR #4 sans toucher à son état.
6. Tests reproductibles pour chaque correctif.

## 8. Historique des notes

- **2026-12-04** : Création initiale du registre sur branche dédiée `docs/master-progress-init-grok-2026-12-04`. Comparaison aux audits précédents (nombreuses branches docs/*) : file absent de main jusqu'à présent.
- Aucune modification métier, aucun secret exposé, PR #4 intacte.

---
*Ce document est la source de vérité pour le pilotage. Mettre à jour systématiquement.*
