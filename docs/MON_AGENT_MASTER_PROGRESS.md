# MON-AGENT — Registre de Pilotage Master Progress

**Date de création / dernière mise à jour :** 2026-11-30  
**Commit de référence (main) :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd`  
**Agent responsable :** MON-AGENT (session Grok / autonome)

## 1. État réel du projet (synthèse)

Plateforme immobilière tri-plateforme (Android Kotlin/Compose + Web Next.js 15 + Backend FastAPI/PostgreSQL 16 + RLS).

- **main** : stable de base, CI partiellement verte (backend + frontend typecheck/build OK, Android unit tests OK ; lint frontend masqué par `|| true`).
- Nombreuses PR ouvertes en **brouillon** générées par agents IA (OpenHands, Codex) le 30/11/2026 : audits sécurité, CRM, Flutter, backend, QA.
- **PR #4** (Flutter migration) : ouverte, brouillon, non fusionnée — **doit le rester**.
- Isolation multi-agences : présente (RLS + filtres applicatifs récents dans PR), mais risques documentés si rôle superuser/BYPASSRLS.
- Firebase : règles strictes, google-services.json gitignored, App Check, claims advisor/staff.
- Stripe : webhooks + vérification serveur pour Pack Vendeur ; écriture client PAID bloquée.
- IA : Monty AI Core multi-moteurs, cache sémantique, garde-fous RGPD.
- Tests : unitaires présents (backend unittest, Android JVM, Flutter dans branches dédiées) ; E2E/instrumented limités (secrets manquants).

**Ne déclare jamais 100 % sans preuves.**

## 2. Inventaire des fonctionnalités (statut à date)

| Domaine | Fonctionnalité | Statut | Notes / Preuves |
|---------|----------------|--------|-----------------|
| Auth | Register / Login / Firebase exchange | Fonctionnelle (code + tests unitaires) | Non vérifiée E2E production |
| Multi-agences | RLS + tenant context | Partiellement fonctionnelle | Correctifs récents dans PR ; risque superuser |
| CRM | Contacts, acquéreurs, vendeurs, Kanban | Partiellement fonctionnelle | Code présent ; persistance PostgreSQL + Firestore |
| Immobilier | DVF, DPE ADEME, Price Index, mandats | Fonctionnelle (moteurs déterministes) | Données externes (ADEME, etc.) |
| Billing | Stripe Checkout + Webhooks | Fonctionnelle (code) | Non vérifiée avec clés réelles |
| IA | Chatbot, mémoire, multi-fournisseurs | Partiellement fonctionnelle | Audit récent : statut Partiel |
| Android | App Compose + Room + Firebase | Fonctionnelle (unit tests) | Release signing secrets manquants |
| Flutter | Migration multiplateforme | En cours (PR #4 + #27 + #51) | Squelette + CRM de base ; parité partielle |
| Web | Next.js espace pro + public | Fonctionnelle (build OK) | Lint non bloquant |
| Sécurité | Firebase rules, anti-SSRF, rate limit Redis | Fonctionnelle (règles + code) | Audit défensif en PR |

Statuts possibles : Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

## 3. API et routes principales (`/api/v1`)

- Auth : `/auth/register`, `/auth/login`, `/auth/firebase-exchange`, `/auth/dev-session` (dev only), `/team/invites`
- CRM : via `crm_router`
- Portfolio / Marketplace / News / Billing / Notaries-RNIC / Monty-AI / Price-Index / Mobile-releases / Legal-agents / Interconnect
- Health : `/health` (DB + Redis reachability)

## 4. Modèles de données & migrations

- PostgreSQL Alembic : 0001 → 0012 (agences, CRM, AI, seller packs, RLS)
- Firestore : properties, clients, seller_dossiers, agencies, crm_contacts, etc. (règles strictes)
- Room Android : local offline

## 5. Workflows GitHub

- `.github/workflows/monty-ci.yml` : backend tests, frontend typecheck+build, Android unit tests
- Autres (Flutter, Android instrumented) dans branches/PRs

## 6. Dépendances (aperçu)

- Backend : FastAPI 0.115.6, SQLAlchemy 2.0.36, asyncpg, Alembic, Redis, Stripe, OpenAI, Sentry
- Frontend : Next.js ^15.5.29, React 19, Tailwind
- Android : Compose, Room, Firebase BOM, Retrofit, etc. (libs.versions.toml à auditer)

## 7. Branches & PR ouvertes (extrait 30/11/2026)

- PR #4 : Flutter migration (draft, open)
- PR #27, #51 : consolidations Flutter
- PR #48, #49, #50, #52, #54, #56 : audits/correctifs backend, sécurité, CRM, QA, P0/P1
- Nombreuses branches `agent/*-2026-11-30`

## 8. Tests & résultats CI

- Backend : unit tests passent (discover -s tests)
- Frontend : typecheck + build OK ; lint `|| true`
- Android : `:app:testDebugUnitTest` OK
- Instrumented / Release : échecs attendus sans secrets (google-services, keystore)

## 9. Bugs ouverts / Risques sécurité

- Fuite inter-agence possible si rôle DB superuser (corrigée en défense en profondeur dans PRs)
- Lint frontend non bloquant
- Secrets manquants pour Firebase réel, Stripe, Supabase, signing release
- Tables sans RLS potentielles (audits en cours)
- PR #4 doit rester non fusionnée

## 10. Correctifs réalisés (cette session)

- Création de ce registre.

## 11. Prochaines priorités

1. Rendre le lint ESLint bloquant et corriger les erreurs.
2. Vérifier et renforcer l'isolation multi-agences (tests multi-tenant reproductibles).
3. Audit complet des règles Firebase + tests emulator.
4. Finaliser tests Android instrumented (documenter secrets requis).
5. Audit dépendances (pip-audit / npm audit).
6. Consolidation progressive des PRs d'audit sans fusion automatique.
7. Améliorations CRM / Kanban / relances.

## 12. Historique des notes

- 2026-11-30 : Initialisation du registre par MON-AGENT. Audit basé sur main + PRs ouvertes. Aucune modification destructive. PR #4 préservée.

---

*Document vivant. Comparer systématiquement chaque audit au précédent. Boucle : AUDITER → PRIORISER → PLANIFIER → CORRIGER → TESTER → CONTRÔLER → DOCUMENTER → RECOMMENCER.*
