# MON-AGENT — Registre de Pilotage Central

**Date de création** : 2026-11-30  
**Dernier audit** : 2026-11-30 (Grok 4.7)  
**Branche de référence** : `main` @ `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Statut global** : En cours de stabilisation — multi-agents, plusieurs PRs ouvertes en brouillon.  
**PR #4 Flutter** : Ouverte, brouillon, non fusionnée, non modifiée.  

> Ce document est le registre unique de pilotage. Chaque audit doit être comparé au précédent.  
> Aucune déclaration de « 100 % » sans preuves reproductibles.

---

## 1. État réel du projet

### Architecture actuelle (main)

| Composant | Technologie | Emplacement | État |
|-----------|-------------|-------------|-------|
| App Android | Kotlin + Jetpack Compose + Room + Firebase | `app/` | Présente, tests unitaires JVM OK en CI, instrumentés partiels |
| Backend SaaS | FastAPI + PostgreSQL 16 + Alembic + RLS | `monty-saas/backend/` | Fonctionnel en CI (367+ tests selon PR #56), isolation multi-agences renforcée |
| Frontend Web | Next.js 15 + React 19 | `monty-saas/frontend/` | Typecheck + build OK, lint en cours de durcissement |
| Firestore | Rules + tests émulateur | `firestore.rules` + `firestore.test.js` | Rules détaillées, tests CI verts |
| Flutter | En préparation (socle) | Branches `agent/flutter-*` + PR #4 / #27 | Squelette + tests basiques, **pas encore sur main** |
| CI | GitHub Actions | `.github/workflows/monty-ci.yml` + autres | Jobs backend, frontend, Android, Firestore |

### Branches et PR notables (non exhaustif)

- **PR #4** : `feat(mobile): préparer la migration Flutter...` — **draft, open, à conserver intacte**.
- **PR #56** : Durcissement P0/P1 PostgreSQL/Firebase/Android — draft, CI verte rapportée.
- **PR #54** : Audit web isolation tenant + lint — draft.
- Nombreuses branches `agent/*`, `docs/*`, `audit/*` issues d'agents précédents (OpenHands, etc.).

---

## 2. Inventaire des fonctionnalités (statut à confirmer par tests)

### CRM / Contacts
- Contacts, acquéreurs, vendeurs : Code présent (Android + backend + frontend). Statut : **Partiellement fonctionnel** (isolation RLS renforcée récemment).
- Kanban commercial : Présent côté UI. Statut : **Non vérifié end-to-end**.
- Historique des échanges / Relances : Modèles et routes présents. Statut : **Partiellement**. 
- Visites et offres : Présents. Statut : **Non vérifié**.

### Immobilier
- Estimation / DVF / Price Index : Services et routes présents (Android + backend). Statut : **Partiellement** (améliorations géospatiales récentes).
- DPE / Diagnostics : Intégration ADEME mentionnée. Statut : **Non vérifié**.
- Cadastre / Urbanisme : Services présents. Statut : **Non vérifié**.
- Mandats / Espace vendeur-acquéreur / Documents : Présents (Android + backend). Statut : **Partiellement**.

### IA
- Monty AI multi-fournisseurs : Architecture présente. Statut : **Partiellement** (garde-fous, coûts à auditer).
- Chatbot contextuel : Présent. Statut : **Non vérifié**.

### Applications
- Android Kotlin : Fonctionnel pour compilation et tests unitaires. Instrumentés partiels (3 skipped sans secrets Firebase réels).
- Flutter : Socle uniquement sur branches dédiées. **Pas de parité métier prouvée**.
- Web Next.js : Build OK.

### Sécurité & Multi-agences
- RLS PostgreSQL + prédicats explicites `agency_id` : Renforcé (voir PR #54/#56). Statut : **Fonctionnel et testé** en local/CI selon rapports.
- Firebase rules : Détaillées, tests émulateur verts.
- Isolation multi-agences : Améliorée, tests de non-fuite ajoutés.
- Stripe / Webhooks : Code présent (`billing_router.py`). Statut : **Non vérifié** (secrets absents).

---

## 3. Bugs / Risques ouverts connus

| Priorité | Description | Preuve / Source | Statut |
|-----------|-------------|-----------------|--------|
| P0 | Secrets Firebase réels absents → 3 tests instrumentés skipped | PR #56 | Bloqué humain |
| P0 | Keystore Release production absente | PR #56 | Bloqué humain |
| P1 | Supabase distant pas au head des migrations (0012 vs 0029) | PR #56 | Bloqué (mot de passe + backup) |
| P1 | Session token en sessionStorage (XSS risk) | PR #54 | Ouvert |
| P2 | Lint frontend historiquement non bloquant (`|| true`) | CI + PR #54 | En cours de correction |
| - | PR #4 Flutter doit rester draft non fusionnée | Mission | Respecté |

---

## 4. Correctifs réalisés (récents, via agents)

- Isolation tenant PostgreSQL (prédicats explicites + health `rls_enforced`).
- Fail-fast production config (DATABASE_URL, JWT, no memory fallback).
- Garde Firebase stub pour builds Release.
- Tests de persistance + RLS inter-agences.
- Migrations Alembic élargies (version_num VARCHAR).
- Suppression de données fictives présentées comme réelles.

---

## 5. Tests exécutés (référencés)

| Suite | Commande / Lieu | Résultat | Commit / Run |
|-------|-----------------|---------|--------------|
| Backend unittest | `python -m unittest discover -s tests` | 367 OK (local), 367+2 skip (CI) | PR #56 |
| Persistance + RLS | Test dédié CI | 2 OK | Run 46507825259 |
| Frontend typecheck/build | `npm run typecheck && npm run build` | SUCCESS | CI |
| Firestore rules | `npm test` (emulator) | SUCCESS | CI |
| Android unit | `gradle :app:testDebugUnitTest` | SUCCESS | CI |
| Android instrumented | Emulator CI | 5 tests, 0 fail, 3 skip | Run 46507825259 |

---

## 6. Prochaines priorités (ordre)

1. **Préserver** : PR #4 Flutter intacte, Kotlin/Firebase/Room conservés.
2. **Sécuriser** : Auditer Stripe webhooks, vérifier dépendances vulnérables, config production.
3. **Stabiliser** : S'assurer que CI reste verte sans `|| true`, finaliser tests Android Release.
4. **Corriger** : Session storage → HttpOnly cookies (impact élevé, à planifier), migration Supabase (humain).
5. **Tester** : Stratégie E2E, multi-agences, charge, restauration backups.
6. **Améliorer** : CRM Kanban, estimation DVF, IA multi-provider costs, accessibilité.
7. **Innover** : Recherche open-source pertinente (cartographie, signatures, etc.) uniquement si bénéfice réel.

---

## 7. Historique des notes

- **2026-11-30** : Création du registre. Audit initial basé sur main + PRs ouvertes (#4, #54, #56). Aucune modification destructive. Boucle AUDITER → PRIORISER → PLANIFIER initiée.

---

**Règles respectées** : Aucun merge, aucun déploiement, aucun secret exposé, PR #4 non touchée, fonctionnalités existantes préservées.