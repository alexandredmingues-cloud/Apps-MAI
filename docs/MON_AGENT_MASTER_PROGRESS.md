# MON-AGENT — Registre de Pilotage Master Progress

**Date de création / dernière mise à jour :** 2026-12-02 (audit initial par Grok)
**Branche de référence pour cet audit :** main (SHA 2b982ecc70a1844a4eb93dfc57726e9de31bc4ea)
**État global :** Plateforme en développement actif, multi-composants (Android Kotlin/Compose, Backend FastAPI/PostgreSQL+RLS, Frontend Next.js, Flutter en migration progressive via PR #4 draft). Nombreux audits et correctifs en cours sur branches dédiées. CI présente mais non vérifiée en temps réel ici. **Ne jamais déclarer 100 % sans preuves.**

## 1. Inventaire des fonctionnalités (statut réel — à vérifier par tests)

| Domaine | Fonctionnalité | Statut | Notes |
|---------|----------------|--------|-------|
| Android (app/) | Auth Google Sign-In + Firebase | Non vérifiée | CredentialManager, App Check présents |
| Android | Room offline + Firestore sync | Partiellement fonctionnelle (code présent) | DAOs, entities pour Acquereur etc. |
| Android | CRM Acquéreurs/Vendeurs, Dashboard, Map, AI | Code présent, non testé end-to-end | Nombreux écrans Compose |
| Android | DVF, Urbanisme, Cadastre, DPE | Services présents | DvfValuationService, UrbanismCadastreService |
| Backend SaaS | Multi-tenant PostgreSQL + RLS | Code + migrations 0001-0012+ | RLS activé, à auditer isolation |
| Backend | FastAPI routes (auth, billing, CRM, AI, notaries, etc.) | Non vérifiée | À inventorier routes exactes |
| Backend | Stripe Checkout + Webhooks | Code présent | Seller pack, abonnements |
| Backend | Monty AI Core multi-moteurs | Code présent | À sécuriser coûts/data |
| Frontend Next.js | Espace pro SaaS + portail public + i18n | Code présent | Typecheck/lint/build dans CI |
| Flutter | Migration multiplateforme | En cours (PR #4 draft) | Squelette + CI, Kotlin conservé |
| CRM Web | Critères acquéreur/vendeur, persistance | En cours (PR #64) | Isolation tenant prioritaire |
| Sécurité | Isolation multi-agences, Firebase rules, RLS signé | En cours (nombreuses PRs) | P0 à résoudre |

**Légende statut :** Fonctionnelle et testée | Partiellement fonctionnelle | Simulée | Absente | Défectueuse | Non vérifiée

## 2. Branches et PR (extrait open au 2026-12-02)

- **PR #4** (draft, open) : feat(mobile): migration Flutter multiplateforme — **à conserver ouverte, non fusionnée**.
- PR #64 (draft) : Compléter le CRM web — base integration/pr54-pr56-...
- PR #63 (draft) : Sécurité web isolation tenant
- PR #60, #59, #58, #56, #54 etc. : nombreux drafts de durcissement, audits, migrations Supabase.
- Branches actives : docs/mon-agent-*, fix/*, agent/*, integration/pr54-pr56-2026-12-01, etc.
- Default : main

## 3. CI / Workflows

- `.github/workflows/monty-ci.yml` : Jobs backend-python (unittest + postgres), firestore-rules (npm test), frontend-nextjs (typecheck/lint/build), android-kotlin (gradle testDebugUnitTest).
- À vérifier : résultats réels des runs, échecs CI prioritaires.

## 4. Migrations PostgreSQL

- alembic/versions/ : 0001_initial_multi_tenant_rls à au moins 0012_v3_orchestrator_and_seller_orders (et plus sur branches).
- SQL + Python. RLS multi-tenant central.

## 5. Dépendances & Sécurité

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, etc. (requirements.txt à auditer vulnérabilités).
- Frontend : Next.js 15.5+, React 19.
- Android : Jetpack Compose, Firebase, Room, Gradle.
- Secrets : .env.example présent, google-services.json gitignored. Ne jamais exposer.

## 6. Prochaines priorités (ordre absolu)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 draft).
2. Sécuriser : isolation multi-agences, RLS, Firebase rules, Stripe webhooks.
3. Stabiliser / Corriger CI failures, ESLint/TS, migrations, tests Android Release.
4. Tester : unit, integration, multi-agences, non-régression.
5. Documenter preuves (commandes, commits, dates, résultats).
6. Améliorer CRM, immobilier (DVF, DPE), IA, apps.

## 7. Historique des notes

- 2026-12-02 : Audit initial structurel. Création de ce registre. Aucune fonctionnalité déclarée opérationnelle sans tests. Nombreux travaux en cours sur branches/PRs draft. Prochaine étape : détailler API routes, lancer/vérifier tests locaux si possible, auditer rules Firebase et isolation.

**Règle :** Comparer systématiquement chaque audit au précédent. Boucle AUDITER → PRIORISER → PLANIFIER → CORRIGER → TESTER → CONTRÔLER → DOCUMENTER → RECOMMENCER.
