# MON-AGENT — Registre de Pilotage Central

**Date de création :** 2026-12-02  
**Dernier audit :** 2026-12-02 (initial)  
**Branche de travail :** `docs/master-progress-audit-2026-12-02`  
**Base :** `main` @ `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`

> Document vivant. Chaque correction ou audit doit mettre à jour ce registre. Ne jamais déclarer une fonctionnalité opérationnelle sans preuve d'exécution de tests.

---

## 1. État réel du projet (synthèse)

| Composant | Statut | Notes |
|-----------|--------|-------|
| Backend FastAPI + PostgreSQL/RLS | Partiellement fonctionnel | Nombreux tests unitaires/intégration (400+), migrations Alembic jusqu'à 0029. Isolation multi-tenant en cours de durcissement. |
| Frontend Next.js | Partiellement fonctionnel | Typecheck/lint/build OK sur branches récentes. E2E Playwright ajoutés sur PR #64. |
| Android Kotlin (Compose + Room + Firebase) | Présent et compilable | CI compile et unit tests. google-services.json stubbé en CI. Fonctionnalités métier présentes mais non toutes vérifiées end-to-end. |
| Flutter multiplateforme | En migration (PR #4 ouverte, draft) | Squelette + CRM de base. Parité métier non atteinte. PR #4 doit rester ouverte et non fusionnée. |
| CI GitHub Actions | Active (7 workflows) | Monty CI, Web CRM Validation, Flutter, Android, Audit, etc. Échecs récents sur branche d'intégration. |
| Sécurité (RLS, Stripe, Firebase) | En durcissement | Plusieurs PRs de correctifs d'isolation tenant et RLS. Audit régulier requis. |
| Production | Non déployée par cet agent | Aucun merge ni déploiement autorisé. |

**Règles absolues respectées :** Aucune fusion, aucun déploiement, aucune suppression de fonctionnalité existante, PR #4 Flutter conservée ouverte en draft.

---

## 2. Inventaire des fonctionnalités

### Backend / SaaS (monty-saas/backend)
- Auth (register, login, invites, dev-session, Firebase exchange) : Partiellement fonctionnelle (tests présents)
- CRM (contacts, acquéreurs, vendeurs, matching, followups) : En cours d'amélioration (PR #64)
- Marketplace / Portfolio / Leads : Présent
- Billing Stripe (checkout, webhooks) : Présent, audit requis
- AI Orchestrator multi-fournisseurs : Présent
- DVF / Price Index / Valuation : Présent
- Interconnexions / Notaires / RNIC : Présent, isolation tenant en correction (PR #63)
- Mobile releases : Présent
- Health / RLS context : Présent

### Frontend Web (monty-saas/frontend)
- Site public, CRM cockpit, espaces pro/acheteur/vendeur : Partiellement fonctionnel
- i18n (fr/pt/en) : Présent
- E2E Playwright : Ajouté récemment

### Android Kotlin
- Compose UI (advisor, buyer, seller, auth, map, AI tabs) : Code présent
- Room local DB : Présent
- Firebase Auth / Firestore / App Check / AI Logic : Présent
- Services DVF, géo, urbanisme, documents : Présent

### Flutter
- Squelette + navigation + CRM basique + auth email : Présent sur branches PR #4/#27/#51
- Parité métier Kotlin : Absente / Non vérifiée

**Statuts :** Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

---

## 3. API et routes principales

Voir `monty-saas/backend/app/api/v1/router.py` et sous-routers :
- `/api/v1/health`
- `/api/v1/auth/*` (register, login, invites, firebase-exchange, dev-session)
- `/api/v1/crm/*`
- `/api/v1/billing/*`
- `/api/v1/marketplace/*`
- `/api/v1/portfolio/*`
- `/api/v1/monty-ai/*`
- `/api/v1/price-index/*`
- `/api/v1/interconnect/*`
- etc.

---

## 4. Modèles de données et migrations

- PostgreSQL via Alembic : versions 0001 à 0029 (RLS, multi-tenant, CRM, marketplace, AI, mobile, DVF geospatial, etc.)
- Firestore rules + tests présents
- Room (Android local)

---

## 5. Workflows GitHub Actions

1. Monty CI — Tri-Platform Verification
2. MON-AGENT Web CRM Validation (Playwright)
3. Android Beta APK
4. Android Instrumented Tests — Emulator
5. MON-AGENT Flutter Multiplatform
6. Grok Code Audit
7. Monty Audit — RLS, garde-fous et dépendances

---

## 6. Branches et PR ouvertes (extrait 2026-12-02)

- **PR #4** : Flutter multiplateforme — **draft, ouverte, non fusionnée** (obligatoire)
- PR #27, #51 : Flutter consolidations / audits
- PR #58 : Candidat intégration #54+#56
- PR #59 : Plan migration Firebase → Supabase
- PR #60 : Fix Supabase RLS secret provisioning
- PR #63 : Isolation tenant interconnexions
- PR #64 : Complétion CRM web + E2E
- PR #69 : Revue finale PR #64

---

## 7. Tests et résultats connus

- Backend : 400+ tests unitaires/intégration (PostgreSQL réel) sur branches récentes — succès signalés
- Frontend : typecheck / lint / build OK + Playwright E2E (7 tests) sur PR #64
- Android : compile + unit tests en CI
- Flutter : analyze + tests + builds debug/web/iOS sim sur branches Flutter
- Échecs CI récents sur branche d'intégration (Monty CI)

**À faire :** Exécuter et documenter les tests de manière reproductible sur chaque correctif.

---

## 8. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + filtres explicites) — PRs en cours
2. Secrets (Firebase, Stripe, DB, JWT) — ne jamais exposer
3. Webhooks Stripe
4. Firebase rules et App Check
5. Dépendances vulnérables (npm, pip, gradle)
6. Configuration production (fail-fast storage, proxy headers, etc.)

---

## 9. Bugs ouverts / Prochaines priorités

1. Résoudre échecs CI sur branches d'intégration
2. Finaliser et certifier isolation tenant (PR #63 et suivantes)
3. Audit et correction ESLint/TypeScript bloquants
4. Vérification migrations PostgreSQL / Supabase RLS (PR #60)
5. Audit Stripe webhooks
6. Persistance CRM end-to-end
7. Tests Android release
8. Audit dépendances vulnérables
9. Création progressive du registre de preuves de tests

---

## 10. Historique des notes

### 2026-12-02 — Audit initial
- Inventaire de la structure (Android Kotlin, monty-saas backend/frontend, workflows, migrations).
- Confirmation PR #4 Flutter ouverte en draft.
- Identification des PRs de sécurité et CRM en cours.
- Création de ce registre.
- Prochaine action : analyser les échecs CI récents et proposer/corriger sur branche dédiée.

---

*Document maintenu par l'agent technique autonome. Toute mise à jour doit inclure preuves (commandes, commits, résultats).*
