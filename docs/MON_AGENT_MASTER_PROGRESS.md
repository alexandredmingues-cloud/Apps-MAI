# MON-AGENT — Registre de Pilotage Centralisé

**Date de création / dernière mise à jour :** 2026-12-01 (Grok 4.7 autonomous audit init)

**Branche de travail :** `docs/master-progress-init-grok-2026-12-01` (base `main`)

**Règles absolues respectées :** Aucune fusion, aucun déploiement production, aucune suppression de fonctionnalité ou de données, PR #4 Flutter reste ouverte en brouillon non fusionnée, secrets non exposés.

---

## 1. État réel du projet (synthèse)

Plateforme immobilière multi-plateformes **MONTY IMMOBILIER / MON-AGENT** :
- **Android** : Kotlin + Jetpack Compose + Room (offline) + Firebase (Firestore, App Check, Auth, AI Logic) dans `app/`.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS + Redis + Alembic dans `monty-saas/backend/`.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n dans `monty-saas/frontend/`.
- **Migration Flutter** : en cours (PR #4 draft sur `migration/flutter-multiplatform-2026-11`), parité métier à conserver, Kotlin/Firebase/Room préservés tant que remplacement non démontré.
- **Multi-agences / multi-pays** : France active, Portugal isolé.

**Statut global :** Partiellement fonctionnel avec nombreux audits et correctifs en PR draft (OpenHands agents). CI Monty CI a des échecs récents sur certaines PR. Pas de déclaration 100 %.

## 2. Inventaire des fonctionnalités (statut à vérifier par tests reproductibles)

| Domaine | Fonctionnalité | Statut | Notes / Preuves |
|---------|----------------|--------|-----------------|
| CRM | Contacts, acquéreurs, vendeurs, Kanban | Partiellement fonctionnelle / à auditer | PRs récentes sur isolation tenant, critères buyer/seller |
| Immobilier | Estimation, DVF, DPE ADEME, cadastre, mandats, documents | Partiellement / non vérifiée | Connecteurs présents, audits en cours |
| IA | Chatbot multi-fournisseurs, mémoire, garde-fous | Partielle | Audit chatbot PR existante |
| Apps | Android Compose, Flutter migration, Web Next.js | Android: code présent + tests CI partiels; Flutter: squelette + CI; Web: typecheck/build |
| Sécurité | RLS multi-agences, Firebase rules, Stripe webhooks, isolation | En cours de durcissement | Plusieurs PRs P0/P1 |
| Auth / Billing | Firebase exchange, Stripe Checkout/Webhooks | Code présent, tests partiels | |

**Légende statut :** Fonctionnelle et testée | Partiellement fonctionnelle | Simulée | Absente | Défectueuse | Non vérifiée.

## 3. API / Routes / Modèles / Migrations

- Backend : FastAPI routes sous `/api/v1/` (CRM, billing, AI, interconnect, price index, notaries, etc.).
- Migrations Alembic : 0001 à au moins 0012+ (problèmes de longueur revision_id résolus dans certaines branches, têtes multiples possibles).
- Modèles : PostgreSQL avec RLS, Firestore collections (seller_dossiers, etc.).
- Interfaces : Compose Android, Next.js, Flutter skeleton.

## 4. Workflows GitHub Actions

- `Monty CI — Tri-Platform Verification` (monty-ci.yml) : Backend Python tests + Postgres, Firestore rules, Frontend typecheck/lint/build, Android Kotlin unit tests.
- Autres : Flutter Multiplatform, Android instrumented, etc. (voir actions).
- **Observations CI récentes (2026-11-30) :** Plusieurs runs Monty CI failed sur PRs d'audit (ex. #52, #50, #49). Flutter CI successful sur PR #51.

## 5. Dépendances & Vulnérabilités

- Backend : FastAPI, SQLAlchemy, Alembic, psycopg, Stripe, Redis, etc.
- Frontend : Next.js 15, React 19.
- Android : Compose, Room, Firebase.
- **À faire :** Audit dependabot / npm audit / pip-audit régulier. Pas de résultats détaillés dans cet inventaire initial.

## 6. Branches et PRs ouvertes (extrait 2026-12-01)

- **PR #4** : Flutter multiplatform (draft, à conserver ouverte non fusionnée).
- Nombreuses PR draft d'agents OpenHands : audits backend, CRM, security, Flutter, QA, web, etc. (ex. #48 à #56+).
- Branches actives : `fix/p0-p1-backend-firebase-android-hardening`, `agent/mon-agent-web-audit-2026-11-30`, `docs/master-progress-*`, etc.

## 7. Tests et résultats

- Backend : unittest discover avec Postgres (résultats variables selon branches ; certains rapports mentionnent 100+ tests OK).
- Android : unit tests + instrumented (skips sur Firebase réel sans secrets).
- Frontend : typecheck + build (lint parfois avec || true à corriger).
- Firestore rules : tests emulator.
- **Manque :** Preuves end-to-end multi-agences complètes, tests de charge, restauration backups, non-régression systématique documentée.

## 8. Bugs ouverts / Risques sécurité prioritaires

- CI failures récurrents sur Monty CI (ESLint/TypeScript, migrations, etc.).
- Isolation multi-agences PostgreSQL (fuites corrigées dans certaines branches).
- Migrations Alembic longueur ID / têtes multiples.
- Firebase config réelle vs stub CI (guards en place).
- Stripe webhooks idempotence / ordre.
- Persistance CRM réelle.
- Secrets / keystores non versionnés (correct).
- Production config fail-fast (en cours).

## 9. Correctifs réalisés (dans branches/PR, non mergés)

- Durcissement production DB/storage, guards Firebase, tests Android instrumented (PR #56 et similaires).
- Corrections migrations, RLS, fonctions SECURITY DEFINER, storage path traversal, webhook Stripe order (rapports agent BACKEND).
- Isolation tenant, suppression data fictive (PR web audit).
- Nombreux rapports détaillés dans `docs/agent-reports/`.

## 10. Prochaines priorités (ordre : préserver > sécuriser > stabiliser > corriger > tester > améliorer)

1. Résoudre échecs CI Monty CI (ESLint bloquant, TypeScript, migrations PostgreSQL).
2. Auditer et renforcer RLS / isolation multi-agences + Firebase rules.
3. Vérifier Stripe webhooks et persistance CRM.
4. Finaliser tests Android Release + Flutter parité.
5. Audit dépendances vulnérables.
6. Maintenir ce registre à jour après chaque correction.
7. Recherche OS pertinente (CRM immo, carto, docs, IA) uniquement si bénéfice réel et licence OK.

## 11. Historique des notes

- **2026-12-01** : Initialisation par Grok 4.7. Inventaire basé sur arbre main, README, monty-ci.yml, PRs ouvertes, rapports agent-reports (BACKEND.md partiel). Aucun test exécuté dans cette session (environnement sandbox sans clone complet). PR draft à créer pour ce document. Comparaison aux audits précédents : nombreux travaux d'agents OpenHands du 29-30/11, CI mixed.

---

*Ce document doit être mis à jour après chaque correction/test. Ne jamais déclarer 100 % sans preuves reproductibles (commande, commit, date, résultat, erreurs).*
