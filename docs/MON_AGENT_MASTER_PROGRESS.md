# MON-AGENT — Registre de Pilotage Centralisé

**Dernière mise à jour :** 2026-11-29 23:07 CET (audit continu)
**Commit de référence main :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd`
**Branche de ce document :** `docs/master-progress-continuous-2026-11-29-v7`

## 1. État réel du projet

Plateforme immobilière tri-plateforme (Android Kotlin/Jetpack Compose + Next.js + FastAPI/PostgreSQL).
- **main** : stable de base (SHA 341a481). CI tri-plateforme définie.
- Nombreuses branches d'audit, sécurité, Flutter, CRM, backend, QA ouvertes (majoritairement draft).
- **PR #4 Flutter** (`migration/flutter-multiplatform-2026-11`) : **ouverte, draft, NON FUSIONNÉE** (obligation respectée).
- Authentifié en tant que propriétaire : alexandredmingues-cloud.

### Architecture actuelle (inventaire)
- **Android (`app/`)** : Compose, Room, Firestore + App Check, Google Sign-In, services DVF, urbanisme, IA Firebase, CRM, vendeur/acquéreur, etc. Sources présentes et volumineuses.
- **Backend (`monty-saas/backend/`)** : FastAPI, PostgreSQL 16 + RLS (migrations 0001+), Redis, Stripe, S3/R2, AI Core multi-moteurs, ADEME DPE, etc.
- **Frontend (`monty-saas/frontend/`)** : Next.js 15.5+, React 19, i18n FR/PT/EN.
- **Firebase** : `firestore.rules` présentes (default-deny, isolation agences, claims staff/advisor).
- **CI** : `.github/workflows/monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit tests). Nombreux échecs récents sur PRs (frontend souvent en échec).
- Workflows additionnels : Flutter Multiplatform, Grok Code Audit, Monty Audit RLS.

## 2. Fonctionnalités — statut (audit continu, non exhaustif, non vérifié par exécution locale complète)

| Domaine | Statut | Notes |
|---------|--------|-------|
| CRM (contacts, acquéreurs, vendeurs, Kanban) | Partiellement fonctionnelle / Non vérifiée | Code présent (Android + SaaS). PR #25 de durcissement (draft). |
| Estimation / DVF / Marché | Partiellement fonctionnelle | Services Android + backend. Non testé de bout en bout ici. |
| DPE / Diagnostics | Partiellement fonctionnelle | ADEME Open Data côté backend. |
| Cadastre / Urbanisme | Partiellement fonctionnelle | Service Android présent. |
| Mandats / Visites / Offres | Partiellement fonctionnelle | Modèles et règles Firestore. |
| Espace vendeur / acquéreur | Partiellement fonctionnelle | Portails Android présents. |
| IA / Chatbot (Monty AI Core) | Partiel | Backend fonctionnel selon PR #36 ; mobile contourne ; Flutter absent sur main. |
| Stripe / Webhooks / Billing | Partiellement fonctionnelle / Non vérifiée | Code présent ; PRs de sécurisation. |
| Isolation multi-agences (RLS + Firestore) | Partiellement fonctionnelle | RLS migrations + règles ; nombreux audits/PRs de durcissement (#23, #24, etc.). |
| Flutter multiplateforme | En cours (draft) | PR #4 + #27 empilée. CI Flutter verte sur certaines runs. **Non fusionnée.** |
| Tests unitaires / intégration | Partiels | Backend unittest, Firestore rules, Android JVM. Nombreux échecs CI non résolus. |
| Sécurité (RBAC, JWT, SSRF, secrets) | En cours de durcissement | Plusieurs PRs ouvertes (#23, #24). |

**Aucune fonctionnalité n'est déclarée 100 % opérationnelle sans preuves d'exécution reproductibles.**

## 3. Bugs / Risques ouverts prioritaires

1. **CI en échec** sur de nombreuses PRs (Monty CI Tri-Platform) — notamment frontend (lint/typecheck/build).
2. Isolation multi-agences : risques de contournement RLS/Firestore (plusieurs PRs de correction en cours).
3. Stripe webhooks et validation paiements.
4. Mobile IA contourne le backend AI Core (gouvernance, quotas, audit).
5. Flutter non intégré sur main (PR #4 draft obligatoire).
6. Dépendances vulnérables : Dependabot désactivé / pas d'accès.
7. Code scanning non activé.
8. P1 backend : `MontyRole.ADMIN_STAFF` inexistant (500 sur firebase-exchange) — corrigé dans #24.

## 4. Correctifs réalisés (dans ce cycle)

- Mise à jour de ce registre de pilotage avec état actuel des PRs et CI.
- Inventaire branches / PRs / structure de base (continuation).
- Aucune modification fonctionnelle, aucune fusion, aucun déploiement.

## 5. Tests exécutés

Aucun test exécuté localement dans cet environnement (pas de runtime complet Android/PostgreSQL/Flutter). Référence aux runs CI GitHub Actions (nombreux échecs, quelques succès backend/android sur certaines PRs).

## 6. Résultats CI

- Workflow principal : `Monty CI — Tri-Platform Verification`.
- Runs récentes sur PRs (ex. #24, #23) : failed (souvent frontend).
- Backend et Android parfois success sur branches agents.
- Flutter workflow séparé : certaines runs successful sur PR #4 / #27.

## 7. PR et branches

- Nombreuses PRs ouvertes (draft) : #36 (chatbot audit), #30 (roadmap), #27 (Flutter consolidé empilé), #26 (QA), #25 (CRM), #24 (backend RLS), #23 (security), etc.
- Branches actives nombreuses : agent/*, docs/*, fix/*, audit/*, migration/flutter-*.
- **PR #4** : draft, ouverte, base main, head migration/flutter-multiplatform-2026-11. **À CONSERVER OUVERTE ET DRAFT.**

## 8. Risques de sécurité

- Isolation multi-tenant (Firestore + PostgreSQL RLS) : audits et PRs en cours (#23, #24).
- Secrets : `.env.example` présent, google-services.json gitignored (bonne pratique).
- Paiements Stripe : validation serveur requise (déjà partiellement en règles).
- SSRF, rate limiting, App Check.

## 9. Prochaines priorités

1. Analyser les échecs CI exacts sur les PRs prioritaires (backend, frontend, android) — logs frontend prioritaires.
2. Auditer et renforcer l'isolation multi-agences (RLS + règles) — suivre #24/#23.
3. Vérifier Stripe webhooks et persistance CRM.
4. Mettre à jour ce registre après chaque correction.
5. Continuer la boucle AUDITER → PRIORISER → CORRIGER → TESTER → DOCUMENTER.
6. Rechercher projets open-source pertinents (CRM immo, carto, signatures, etc.) uniquement si bénéfice réel.

## 10. Historique des notes

- **2026-11-29 23:07** : Mise à jour continue. Confirmation PR #4 intacte. Inventaire PRs ouvertes (#23-#36). CI échecs récents confirmés. Aucune action destructive.
- **2026-11-29** : Création initiale du registre (versions précédentes sur branches docs/*). Audit de surface (branches, PRs, README, CI workflow, structure app/). 

---

*Document maintenu par l'agent technique autonome. Toute affirmation de « fonctionnel » doit être accompagnée de preuves (commandes, résultats, commits).*