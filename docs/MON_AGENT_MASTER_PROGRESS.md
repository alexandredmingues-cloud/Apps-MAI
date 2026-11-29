# MON-AGENT — Registre de Pilotage Centralisé

**Dernière mise à jour :** 2026-11-29 (audit initial automatisé)
**Commit de référence main :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd`
**Branche de ce document :** `docs/master-progress-register-2026-11-29-v6`

## 1. État réel du projet

Plateforme immobilière tri-plateforme (Android Kotlin/Jetpack Compose + Next.js + FastAPI/PostgreSQL).
- **main** : stable de base, CI tri-plateforme définie mais nombreuses PRs ouvertes avec échecs CI.
- Nombreuses branches d'audit, sécurité, Flutter, CRM, backend, QA ouvertes (draft).
- PR #4 Flutter (migration/flutter-multiplatform-2026-11) : **ouverte, draft, NON FUSIONNÉE** (obligation respectée).
- Authentifié en tant que propriétaire : alexandredmingues-cloud.

### Architecture actuelle (inventaire partiel)
- **Android (`app/`)** : Compose, Room, Firestore + App Check, Google Sign-In, services DVF, urbanisme, IA Firebase, CRM, vendeur/acquéreur, etc. Sources présentes.
- **Backend (`monty-saas/backend/`)** : FastAPI, PostgreSQL 16 + RLS (migrations 0001+), Redis, Stripe, S3/R2, AI Core multi-moteurs, ADEME DPE, etc.
- **Frontend (`monty-saas/frontend/`)** : Next.js 15.5+, React 19, i18n FR/PT/EN.
- **Firebase** : `firestore.rules` présentes (default-deny, isolation agences, claims staff/advisor).
- **CI** : `.github/workflows/monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit tests). Nombreux échecs récents sur PRs.

## 2. Fonctionnalités — statut (audit initial, non exhaustif, non vérifié par exécution locale)

| Domaine | Statut | Notes |
|---------|--------|-------|
| CRM (contacts, acquéreurs, vendeurs, Kanban) | Partiellement fonctionnelle / Non vérifiée | Code présent (Android + SaaS). PRs de durcissement ouvertes (#25). |
| Estimation / DVF / Marché | Partiellement fonctionnelle | Services Android + backend. Non testé de bout en bout ici. |
| DPE / Diagnostics | Partiellement fonctionnelle | ADEME Open Data côté backend. |
| Cadastre / Urbanisme | Partiellement fonctionnelle | Service Android présent. |
| Mandats / Visites / Offres | Partiellement fonctionnelle | Modèles et règles Firestore. |
| Espace vendeur / acquéreur | Partiellement fonctionnelle | Portails Android présents. |
| IA / Chatbot (Monty AI Core) | Partiel | Backend fonctionnel selon PR #36 ; mobile contourne ; Flutter absent sur main. |
| Stripe / Webhooks / Billing | Partiellement fonctionnelle / Non vérifiée | Code présent ; PRs de sécurisation. |
| Isolation multi-agences (RLS + Firestore) | Partiellement fonctionnelle | RLS migrations + règles ; nombreux audits/PRs de durcissement (#23, #11, etc.). |
| Flutter multiplateforme | En cours (draft) | PR #4 + #27 empilée. CI Flutter verte sur certaines runs. **Non fusionnée.** |
| Tests unitaires / intégration | Partiels | Backend unittest, Firestore rules, Android JVM. Nombreux échecs CI non résolus. |
| Sécurité (RBAC, JWT, SSRF, secrets) | En cours de durcissement | Plusieurs PRs ouvertes. |

**Aucune fonctionnalité n'est déclarée 100 % opérationnelle sans preuves d'exécution reproductibles.**

## 3. Bugs / Risques ouverts prioritaires

1. **CI en échec** sur de nombreuses PRs (Monty CI Tri-Platform).
2. Isolation multi-agences : risques de contournement RLS/Firestore (plusieurs PRs de correction).
3. Stripe webhooks et validation paiements.
4. Mobile IA contourne le backend AI Core (gouvernance, quotas, audit).
5. Flutter non intégré sur main (PR #4 draft obligatoire).
6. Dépendances vulnérables : Dependabot désactivé / pas d'accès.
7. Code scanning non activé.

## 4. Correctifs réalisés (dans ce cycle)

- Création de ce registre de pilotage initial.
- Inventaire branches / PRs / structure de base.
- Aucune modification fonctionnelle, aucune fusion, aucun déploiement.

## 5. Tests exécutés

Aucun test exécuté localement dans cet environnement (pas de runtime complet Android/PostgreSQL/Flutter). Référence aux runs CI GitHub Actions (nombreux échecs).

## 6. Résultats CI

- Workflow principal : `Monty CI — Tri-Platform Verification`.
- Runs récentes sur PRs : majoritairement failed (backend/frontend/android selon les cas).
- Flutter workflow séparé : certaines runs successful sur PR #4 / #27.

## 7. PR et branches

- ~22 PRs ouvertes (majoritairement draft).
- Branches actives nombreuses : agent/*, docs/*, fix/*, audit/*, migration/flutter-*.
- **PR #4** : draft, ouverte, base main, head migration/flutter-multiplatform-2026-11. **À CONSERVER OUVERTE ET DRAFT.**

## 8. Risques de sécurité

- Isolation multi-tenant (Firestore + PostgreSQL RLS) : audits en cours.
- Secrets : `.env.example` présent, google-services.json gitignored (bonne pratique).
- Paiements Stripe : validation serveur requise (déjà partiellement en règles).
- SSRF, rate limiting, App Check.

## 9. Prochaines priorités

1. Analyser les échecs CI exacts sur les PRs prioritaires (backend, frontend, android).
2. Auditer et renforcer l'isolation multi-agences (RLS + règles).
3. Vérifier Stripe webhooks et persistance CRM.
4. Mettre à jour ce registre après chaque correction.
5. Continuer la boucle AUDITER → PRIORISER → CORRIGER → TESTER → DOCUMENTER.
6. Rechercher projets open-source pertinents (CRM immo, carto, signatures, etc.) uniquement si bénéfice réel.

## 10. Historique des notes

- **2026-11-29** : Création initiale du registre. Audit de surface (branches, PRs, README, CI workflow, firestore.rules, structure app/). Aucune action destructive. PR #4 intacte.

---

*Document maintenu par l'agent technique autonome. Toute affirmation de « fonctionnel » doit être accompagnée de preuves (commandes, résultats, commits).*
