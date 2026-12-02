# MON-AGENT — Registre de Pilotage Centralisé

**Date de création / dernière mise à jour :** 2026-12-02 18:15 CET  
**Branche de référence pour cet audit initial :** `main` (SHA `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`)  
**Responsable technique :** Agent autonome (Grok / xAI)

## 1. État réel du projet (snapshot 2026-12-02)

Plateforme immobilière multi-plateformes **MONTY IMMOBILIER / MON-AGENT** :
- **Android** (`app/`) : Jetpack Compose + Room + Firebase/Firestore + App Check (Kotlin existant conservé).
- **Backend SaaS** (`monty-saas/backend/`) : FastAPI + PostgreSQL 16 + RLS + Redis/ARQ + Stripe.
- **Frontend Web** (`monty-saas/frontend/`) : Next.js 15 + React 19 + i18n.
- **Migration Flutter** : PR #4 ouverte en draft (`migration/flutter-multiplatform-2026-11`) — **doit rester ouverte, non fusionnée**.

### Branches et PR actives (non exhaustif, top recent)
- PR #4 : Flutter multiplateforme (draft, ouverte).
- PR #64 : Compléter le CRM web (critères acquéreur/vendeur, persistance PostgreSQL) — draft, CI verte (423 tests backend + Playwright E2E).
- PR #73 : Tests Playwright CRM E2E + isolation multi-agences — draft.
- PR #72 : Tests reprise ARQ worker — draft.
- PR #71 : Test HTTP 403 sur complétion de relance — draft.
- PR #58, #63, #60, #59, #54 : sécurité, isolation tenant, migration Supabase, audits — drafts.

**Règle absolue respectée :** aucune fusion, aucun déploiement production, PR #4 intacte.

## 2. Fonctionnalités — inventaire initial (statut non définitif, basé sur code + PR récentes)

| Domaine | Fonctionnalité | Statut | Notes |
|---------|----------------|--------|-------|
| CRM Web | Critères acquéreur/vendeur + persistance PostgreSQL | Partiellement fonctionnelle / en cours de certification | Couvert par PR #64 + tests Playwright. |
| CRM Web | Isolation multi-agences (RLS + filtres agency_id) | En cours de durcissement | PR #63, #64, tests 403. |
| Backend | Reprise jobs ARQ après restart | Testée (preuve locale + CI) | PR #72. |
| Backend | Webhooks Stripe / billing | Présente (code) | À auditer en profondeur. |
| Android | App Kotlin Compose + Room + Firestore | Présente et conservée | Parité à maintenir pendant migration Flutter. |
| Flutter | Squelette + CI | Présente (PR #4) | Draft, non fusionnée. |
| IA | Monty AI Core multi-moteurs | Présente | À sécuriser / coûts / mémoire. |
| Documents / DPE / DVF / Cadastre | Services présents (Android + backend) | Non vérifiée end-to-end | À tester. |

**Aucun statut "fonctionnelle et testée" à 100 % sans preuve reproductible récente.**

## 3. Bugs / risques ouverts prioritaires

- Isolation multi-agences : encore des corrections en cours (HTTP 403 vs 400, filtres explicites).
- Tests Android Release : à finaliser.
- Dépendances vulnérables : à scanner (non fait dans ce snapshot).
- Configuration production / secrets Supabase / Vercel : non touchée (conforme aux règles).
- PR #4 Flutter : doit rester draft ouverte.

## 4. Correctifs réalisés (par d'autres agents, non fusionnés)

- Nombreux drafts sur CRM, isolation, tests E2E Playwright, reprise ARQ, contrat HTTP.
- CI web-crm-validation souvent verte sur les branches de test.

## 5. Tests exécutés (référencés dans les PR)

- Backend : jusqu'à 423 tests OK (PostgreSQL 16 réel, rôle monty_app).
- Playwright E2E : 7 tests OK (CRM + isolation).
- Lint / typecheck / build Next.js : OK.

## 6. Prochaines priorités (ordre strict)

1. **Préserver l'existant** (Kotlin, Firebase, PR #4 intacte).
2. **Sécuriser** : finaliser isolation multi-agences, audit règles Firebase, Stripe webhooks.
3. **Stabiliser** : CI, ESLint/TS, migrations PostgreSQL.
4. **Corriger** et **tester** avec preuves reproductibles.
5. Mettre à jour ce registre après chaque correction.

## 7. Historique des notes

- **2026-12-02** : Initialisation du registre par audit autonome. Snapshot basé sur `main` + PR ouvertes récentes. Aucune modification de code métier. Aucune fusion.

---

*Ce document est la source de vérité du pilotage. Toute affirmation de progression doit être accompagnée de preuves (commandes, SHAs, résultats de tests).*
