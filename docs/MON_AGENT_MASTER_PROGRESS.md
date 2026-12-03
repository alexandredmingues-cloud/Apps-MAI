# MON-AGENT — Registre de pilotage central

**Document de pilotage autonome**  
Dépôt : `alexandredmingues-cloud/Apps-MAI`  
Date de création / dernière mise à jour : **2026-12-03**  
Auteur de l'audit : Agent autonome (Grok / session technique senior)  
Base auditée : `main` (SHA approx. `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`)

> **Règles absolues respectées** : aucune fusion, aucun déploiement production, aucune suppression de branche/données, PR #4 Flutter conservée ouverte en draft, aucun secret exposé, aucune modification de données réelles.

---

## 1. État réel du projet (2026-12-03)

Plateforme immobilière multi-pays (FR active, PT isolé) tri-plateforme :

| Composant | Technologie | Statut global | Commentaire |
|-----------|-------------|---------------|-------------|
| Android | Kotlin + Jetpack Compose + Room + Firebase | Partiellement fonctionnelle / Non vérifiée E2E | Sources métier présentes, CI unit tests OK, release/device non confirmée |
| Backend SaaS | FastAPI + PostgreSQL 16 + RLS + Redis + ARQ | Partiellement fonctionnelle | Migrations 0001–0029, tests CI, isolation multi-tenant en cours |
| Frontend Web | Next.js 15 / React 19 | Partiellement fonctionnelle | CI typecheck/lint/build, E2E Playwright sur branches |
| Flutter | Squelette + CI | Absente sur main | Uniquement branche `migration/flutter-multiplatform-2026-11` (PR #4 Draft) |
| IA | Monty AI Core multi-fournisseurs + Firebase AI Logic | Partiellement fonctionnelle | Backend gouverné, mobile contourne partiellement |

**Objectif final non atteint** : produit non encore commercialisable (preuves E2E multi-agences, Android release, Stripe live, charge, backups manquantes ou non vérifiées).

---

## 2. Inventaire des fonctionnalités

### Android (`app/`)
- Auth Google Sign-In + Firebase : **Partiellement fonctionnelle**
- CRM acquéreurs / vendeurs / Kanban : **Partiellement fonctionnelle** (code + Room)
- DVF / estimation / Price Index : **Partiellement fonctionnelle**
- Cartographie / urbanisme / cadastre : **Partiellement fonctionnelle**
- Portail vendeur / acquéreur + documents : **Partiellement fonctionnelle**
- IA (MontyAiService) : **Partiellement fonctionnelle** (Firebase AI Logic, hors gouvernance backend stricte)
- Offline Room : **Partiellement fonctionnelle**
- **Non vérifiée** : navigation complète, accessibilité, performance device, release signée

### Backend (`monty-saas/backend/`)
- Auth (register/login/dev-session/team invites) + RBAC : **Partiellement fonctionnelle**
- CRM (contacts, critères, matching, relances) : **Partiellement fonctionnelle** (améliorations en PR #64)
- Marketplace / listings : **Partiellement fonctionnelle**
- Billing Stripe (Checkout + Webhooks) : **Partiellement fonctionnelle** (code présent, non testé live)
- Monty AI Core : **Partiellement fonctionnelle**
- Notaires / RNIC / Interconnect : **Partiellement fonctionnelle**
- Portfolio / leads publics : **Partiellement fonctionnelle**
- Migrations Alembic + RLS : **Partiellement fonctionnelle** (hardening en cours)
- **Non vérifiée** : charge, restauration backups, isolation multi-agences exhaustive en prod

### Frontend Web (`monty-saas/frontend/`)
- Espace pro CRM + cockpit : **Partiellement fonctionnelle**
- Portail public : **Partiellement fonctionnelle**
- i18n (fr/pt/en) : **Partiellement fonctionnelle**
- **Non vérifiée** : E2E complets sur main, accessibilité, performance

### Transversal
- Multi-agences / RLS : **Partiellement fonctionnelle** (plusieurs PRs de hardening)
- Firebase rules + App Check : **Partiellement fonctionnelle**
- CI principale (`monty-ci.yml`) : **Fonctionnelle** (sur main)

---

## 3. API / Routes principales (`/api/v1`)

- `/health`
- `/auth/*` (register, login, dev-session, firebase-exchange, team)
- CRM router
- Marketplace
- Billing (Stripe)
- Monty AI
- Portfolio
- Notaries / RNIC
- Interconnect
- Legal agents
- Mobile releases
- Price index
- News

**Statut** : code présent, tests partiels en CI, non vérifié exhaustivement en isolation multi-tenant.

---

## 4. Modèles de données & migrations

- PostgreSQL : Alembic versions `0001` → `0029` (RLS multi-tenant, CRM, DVF, AI, auth hardening, etc.)
- Firestore : rules + modèles Android
- Room Android : entités CRM locales

**Statut** : présentes, non rejouées intégralement ici.

---

## 5. Workflows GitHub

- `main` : uniquement `.github/workflows/monty-ci.yml` (backend + Firestore + frontend + Android unit)
- Autres workflows (web-crm-validation, Flutter, etc.) : sur branches / PRs

---

## 6. Branches & PRs (snapshot 2026-12-03)

- **PR #4** : `feat(mobile): préparer la migration Flutter...` — **Draft, à conserver ouverte et non fusionnée**
- 37 PRs ouvertes (majorité Draft OpenHands)
- Branches actives notables : `fix/site-completion-2026-12-02`, `docs/master-progress-*`, `infra/coolify-migration-2026-12-03`, `migration/flutter-multiplatform-2026-11`

---

## 7. Tests & résultats connus

| Suite | Commande / Job | Résultat connu | Date | Note |
|-------|----------------|-----------------|------|------|
| Backend | `python -m unittest discover` (CI) | OK (sur main + certaines PRs) | 2026-12 | ~ centaines de tests |
| Frontend | typecheck + lint + build | OK (CI) | 2026-12 | |
| Android | `:app:testDebugUnitTest` | OK (CI) | 2026-12 | Stub google-services |
| Firestore rules | `npm test` | OK (CI) | 2026-12 | |
| Playwright E2E | sur PR #64 | 7 tests OK | 2026-12-02 | Non sur main |

**Non exécutés ici** : Android release, charge, restauration, E2E multi-agences complets, Flutter.

---

## 8. Bugs ouverts / risques sécurité

- Isolation multi-agences : en cours de renforcement (PRs #56/#58/#63/#64)
- Mobile IA hors gouvernance Monty AI Core stricte
- `google-services.json` absent du dépôt (attendu)
- Code scanning GitHub non configuré
- Stripe : non vérifié en live
- Flutter : pas de parité métier démontrée

---

## 9. Correctifs réalisés (cette session)

- Création de ce registre de pilotage (audit initial).
- Aucune modification fonctionnelle (préservation de l'existant).

---

## 10. Prochaines priorités (ordre)

1. **Préserver** : ne pas fusionner #4, ne pas déployer.
2. **Sécuriser** : finaliser isolation multi-agences + audit Stripe/webhooks + rules Firebase.
3. **Stabiliser** : CI verte sur toutes les branches prioritaires, migrations rejouables.
4. **Corriger** : échecs CI résiduels, ESLint/TS, PostgreSQL.
5. **Tester** : stratégie E2E multi-agences, Android release, non-régression.
6. **Améliorer** : CRM Kanban/relances, estimation DVF, IA multi-fournisseurs gouvernée.
7. **Innover** : open-source pertinent (après audit licence/sécurité).

---

## 11. Historique des notes

- **2026-12-03** : Audit initial autonome. Document créé. État global = partiellement fonctionnel. Nombreuses PRs ouvertes non fusionnées. Boucle AUDITER → PRIORISER → CORRIGER → TESTER à poursuivre de manière autonome sur branches dédiées.

---

*Comparaison au prochain audit : ce document sert de baseline. Toute évolution doit y être tracée avec preuves (commandes, commits, dates, résultats).*
