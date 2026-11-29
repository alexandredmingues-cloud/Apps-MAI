# MON-AGENT — Registre de Pilotage Central

**Date de création / dernière mise à jour :** 2026-11-29  
**Commit de référence (main) :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd`  
**Responsable technique :** Agent autonome (Grok / xAI)

Ce document est le registre unique de pilotage. Chaque audit doit être comparé au précédent.  
Aucune fonctionnalité n'est déclarée « opérationnelle » sans preuve de test reproductible.

---

## 1. État réel du projet (synthèse)

Plateforme immobilière multi-plateformes **MONTY / MON-AGENT** :

| Composant | Technologie | Statut actuel | Preuve |
|-----------|-------------|---------------|--------|
| Android (Kotlin) | Jetpack Compose + Room + Firebase + Firestore | Fonctionnel (code présent), tests unitaires partiels | CI `android-kotlin` dans `monty-ci.yml` |
| Backend SaaS | FastAPI + PostgreSQL 16 + RLS + Alembic + Redis + ARQ | Partiellement fonctionnel, migrations avancées (jusqu'à ~0024 sur branches), isolation multi-agences en cours de durcissement | Nombreux PRs ouverts, CI backend en échec sur branches agents |
| Frontend Web | Next.js 15 + React 19 | Partiellement fonctionnel (typecheck + build), lint parfois ignoré (`|| true`) | CI frontend |
| Flutter multiplateforme | Flutter (Android / iOS / Web) | En préparation (PR #4 ouverte, draft, non fusionnée) | PR #4 + PR #27 |
| IA Core | Multi-fournisseurs (Firebase AI Logic + backend Monty AI) | Partiel (audit chatbot en cours, PR #36) | Docs + tests d'intégration ajoutés |
| Stripe / Paiements | Checkout + Webhooks | Présent, webhooks en cours d'intégration | Branches `fix/stripe-*` |
| Firebase / Firestore | Rules + App Check + Claims | Présent, règles à auditer | `firestore.rules` + tests |

**CI principale (`Monty CI — Tri-Platform Verification`) :** active.  
Les dernières runs sur les branches `agent/*` (PRs #23, #24, etc.) sont en **failure**.  
Main semble stable mais non vérifié en profondeur dans cet audit initial.

---

## 2. Inventaire des fonctionnalités (statut à confirmer par tests)

### CRM & Commercial
- Contacts, acquéreurs, vendeurs : **Partiellement fonctionnel** (code Android + backend, PR #25 ouverte)
- Kanban commercial : **Non vérifié**
- Historique des échanges / Relances : **Partiellement / Non vérifié**
- Gestion des visites et offres : **Partiellement**

### Immobilier
- Estimation (DVF, Price Index) : **Partiellement fonctionnel** (services Android + backend)
- DPE / Diagnostics : **Partiellement**
- Cadastre / Urbanisme : **Partiellement**
- Mandats, Espace vendeur/acquéreur, Documents, Copropriété : **Partiellement à Absente** selon les surfaces

### IA
- Architecture multi-fournisseurs : **Partielle**
- Chatbot contextuel : **Partiel** (PR #36)
- Mémoire contrôlée / Protection des données / Gestion des coûts / Réponses vérifiables : **À auditer**

### Applications
- Parité métier Android ↔ SaaS : en cours de convergence
- Flutter : en migration (PR #4 **doit rester ouverte, draft, non fusionnée**)
- Accessibilité / Performance / UI moderne : **Non vérifié**

---

## 3. API, Routes, Modèles, Migrations

- Backend : FastAPI sous `monty-saas/backend/`
- Migrations Alembic : nombreuses (0001 → ~0024 selon branches). Isolation RLS en cours de durcissement (signed context, rôles, anti-spoofing).
- Firestore : rules présentes, claims `staff` / `advisor`.
- Stripe : endpoints checkout + webhook.

**À inventorier finement dans les prochains audits.**

---

## 4. Branches et Pull Requests (au 2026-11-29)

### PR critiques à surveiller
- **PR #4** : `feat(mobile): préparer la migration Flutter multiplateforme` — **OUVERTE, DRAFT, NE PAS FUSIONNER**
- PR #23 : security isolation multi-agence
- PR #24 : fix backend migrations / RLS / storage
- PR #25 : fix CRM
- PR #26 : QA / performance
- PR #27 : consolidation Flutter (empilée sur #4)
- PR #36 : audit chatbot

De nombreuses branches `fix/*`, `agent/*`, `audit/*`, `docs/*` existent.  
**Aucune fusion automatique.**

---

## 5. Tests et CI

- Workflow principal : `.github/workflows/monty-ci.yml` (backend tests, frontend typecheck/build, Android unit tests)
- Autres : Flutter multiplatform, Grok code audit, Monty Audit (RLS)
- Résultats récents : échecs sur branches agents (voir Actions)

**Priorité 1 :** résoudre les échecs CI sans neutraliser les tests (`|| true` interdit).

---

## 6. Risques de sécurité

- Isolation multi-agences (RLS PostgreSQL + Firestore) : en cours de durcissement, plusieurs P0 adressés mais CI en échec.
- Signed RLS context vs GUC spoofing : migrations 0021+
- Firebase claims et élévation de rôle
- Stripe webhooks
- Secrets : `.env.example` présent, `google-services.json` gitignoré (correct)

---

## 7. Prochaines priorités (ordre absolu)

1. **Préserver l'existant** (surtout PR #4 Flutter)
2. **Sécuriser** (RLS, multi-agences, Firebase rules, Stripe)
3. **Stabiliser CI** (corriger échecs sans masquer les erreurs)
4. **Corriger** bugs identifiés
5. **Tester** de façon reproductible
6. Améliorer produit (CRM, estimation, IA, Flutter)
7. Innover

---

## 8. Historique des notes

| Date | Action | Résultat |
|------|--------|----------|
| 2026-11-29 | Audit initial + création de ce registre | Inventaire de haut niveau réalisé. Branches et PRs listées. CI en échec sur agents. |

---

## 9. Instructions permanentes

- Ne jamais fusionner une PR sans validation humaine explicite.
- Ne jamais déployer en production.
- Ne jamais supprimer de branche ou de données.
- Ne jamais exposer de secrets.
- Travailler sur des branches dédiées + PRs draft distinctes.
- Chaque correction doit être accompagnée d'un test reproductible.
- Mettre à jour ce registre après chaque cycle significatif.

**Mission continue tant qu'il existe des défauts ou améliorations prioritaires démontrables.**
