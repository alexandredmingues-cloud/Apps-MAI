# MON-AGENT — Registre de Pilotage Master Progress

**Date de création / dernière mise à jour :** 2026-12-02 17:10 CET (audit continu par Grok)
**Branche de référence pour cet audit :** main (SHA 2b982ecc70a1844a4eb93dfc57726e9de31bc4ea)
**État global :** Plateforme en développement actif intense, multi-composants (Android Kotlin/Compose + Room/Firebase, Backend FastAPI/PostgreSQL+RLS + Redis/ARQ, Frontend Next.js 15.5+/React 19, Flutter en migration progressive via PR #4 draft). Nombreux audits, correctifs de sécurité, tests CRM/E2E et durcissements en cours sur branches dédiées et PRs draft (OpenHands, etc.). CI définie et active sur branches de travail. **Ne jamais déclarer 100 % sans preuves.**

## 1. Inventaire des fonctionnalités (statut réel — basé sur code + CI/tests observés, à confirmer par exécution locale/production)

| Domaine | Fonctionnalité | Statut | Notes |
|---------|----------------|--------|-------|
| Android (app/) | Auth Google Sign-In + Firebase Auth + App Check | Non vérifiée end-to-end | CredentialManager, AppCheckInit présents ; google-services.json gitignored |
| Android | Room offline + Firestore sync (Acquéreurs, etc.) | Partiellement fonctionnelle (code + DAOs) | MontyLocalDatabase, entities, repositories |
| Android | CRM Acquéreurs/Vendeurs, Dashboard, Map, AI, Urbanisme | Code présent, non testé E2E | Nombreux écrans Compose (Advisor*, Buyer*) |
| Android | DVF, Urbanisme/Cadastre, DPE, AI Service | Services présents | DvfValuationService, UrbanismCadastreService, MontyAiService |
| Backend SaaS | Multi-tenant PostgreSQL 16 + RLS | Code + migrations 0001-0012+ (plus sur branches) | RLS, current_agency_id injecté ; isolation à valider en profondeur |
| Backend | FastAPI routes (auth/firebase-exchange, CRM, billing/Stripe, AI, notaries, price-index, mobile releases) | Code présent ; tests unitaires nombreux sur branches | main.py + router v1 ; CI backend unittest |
| Backend | Stripe Checkout + Webhooks (abonnements, Pack Vendeur, Pass RNIC) | Code présent | Validation serveur, blocage écriture client PAID dans Firestore |
| Backend | Monty AI Core multi-moteurs + cache sémantique | Code présent | À auditer coûts, protection données, réponses vérifiables |
| Frontend Next.js | Espace pro SaaS + portail public + i18n (fr/pt/en) | Code présent ; typecheck/lint/build CI | Next.js 15.5+, React 19 |
| Flutter | Migration multiplateforme (Android/iOS/Web) | En cours (PR #4 draft, open, non fusionnée) | Squelette + CI ; Kotlin/Firebase/Room conservés |
| CRM Web | Critères acquéreur/vendeur, persistance PostgreSQL, Kanban, relances | En cours (PR #64 et dérivées) | Isolation tenant prioritaire ; tests E2E Playwright récents (PR #73) |
| Sécurité | Isolation multi-agences, Firebase rules, RLS signé, Stripe | En cours intensif (PRs #63, #56, #54, #58...) | Rules Firestore détaillées (isAgencyMember, claims staff/advisor) ; tests rules CI |
| Tests | Unit backend (400+), Firestore rules, Android unit, Playwright CRM E2E, ARQ restart | Partiellement fonctionnels (CI verte sur branches récentes) | Preuves dans agent-reports et runs Actions |

**Légende statut :** Fonctionnelle et testée | Partiellement fonctionnelle | Simulée | Absente | Défectueuse | Non vérifiée

## 2. Branches et PR (extrait open au 2026-12-02)

- **PR #4** (draft, open, **à conserver ouverte et non fusionnée**) : feat(mobile): migration Flutter multiplateforme.
- PR #64 (draft) : Compléter le CRM web — critères, persistance, audit site.
- PR #73 (draft) : tests E2E Playwright CRM + isolation multi-agences (2 tests passed).
- PR #72 (draft) : tests ARQ restart pendant import CSV (idempotence prouvée).
- PR #71, #63, #60, #59, #58, #56, #54 etc. : durcissements sécurité, RLS, tenant isolation, migrations Supabase, audits.
- Branches actives nombreuses : docs/master-progress-*, fix/site-completion-*, agent/*, integration/pr54-pr56-*, migration/flutter-*.
- Default : main.

## 3. CI / Workflows

- `.github/workflows/monty-ci.yml` : Jobs backend-python (unittest + postgres:16), firestore-rules (npm test émulateur), frontend-nextjs (typecheck/lint/build), android-kotlin (gradle testDebugUnitTest + stub google-services).
- Workflows additionnels sur branches (web-crm-validation, Android instrumented, etc.).
- Runs récents : plusieurs success sur CRM/backend/frontend ; échecs isolés (ex. Android emulator sur certaines PRs).
- À prioriser : résolution échecs CI restants, tests Android Release.

## 4. Migrations PostgreSQL

- alembic/versions/ sur main : 0001_initial_multi_tenant_rls à 0012_v3_orchestrator_and_seller_orders (py + sql).
- Branches avancées : jusqu'à 0031+ (RLS signé, résiduels, etc.).
- RLS multi-tenant central ; isolation à auditer régulièrement.

## 5. Dépendances & Sécurité

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, Sentry, etc. (requirements.txt à scanner vulnérabilités).
- Frontend : Next.js 15.5+, React 19.
- Android : Jetpack Compose, Firebase, Room, Gradle 9.x.
- Secrets : .env.example, google-services.json gitignored. Ne jamais exposer. Restriction clé Firebase recommandée.
- Firestore rules : default-deny, validations strictes (tailles, types, claims, isAgencyMember dual-check), blocage écritures PAID client.

## 6. Prochaines priorités (ordre absolu)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 draft non fusionnée).
2. Sécuriser : isolation multi-agences (PostgreSQL RLS + Firebase), Firebase rules, Stripe webhooks, multi-tenant.
3. Stabiliser / Corriger CI failures, ESLint/TS, migrations, tests Android Release, vulnérabilités dépendances.
4. Tester : unit, integration, multi-agences, non-régression, E2E, charge, restauration sauvegardes.
5. Documenter preuves (commandes, commits, dates, résultats, erreurs, corrections).
6. Améliorer CRM (Kanban, relances auto, visites/offres), immobilier (DVF fiable, DPE, cadastre, mandats), IA (multi-fournisseurs, chatbot contextuel, protection data, coûts), apps (Flutter parité, accessibilité, perf).
7. Recherche OS pertinente (CRM immo, carto, signatures, IA) uniquement si bénéfice réel et licence/sécurité OK.

## 7. Historique des notes

- 2026-12-02 (audit initial) : Création registre. Structure inventoriée. Aucune fonctionnalité déclarée opérationnelle sans tests.
- 2026-12-02 (audit continu v3) : Mise à jour avec PRs récentes (E2E CRM #73, ARQ #72, CRM #64), rules Firestore détaillées, CI observée, migrations à 0012+. Isolation multi-agences et sécurité restent prioritaires. Prochaine étape : approfondir routes API, scanner dépendances, vérifier échecs CI restants, proposer correctifs isolés réversibles sur branches dédiées.

**Règle :** Comparer systématiquement chaque audit au précédent. Boucle AUDITER → PRIORISER → PLANIFIER → CORRIGER → TESTER → CONTRÔLER → DOCUMENTER → RECOMMENCER.

**Blocages potentiels :** Secrets externes (Stripe, Firebase prod, Supabase), déploiements, fusions (interdits), tests production/réels utilisateurs (interdits). Poursuivre tâches indépendantes.
