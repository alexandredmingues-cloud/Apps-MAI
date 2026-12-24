# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-24 13:15 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING noté), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Travail sur branche dédiée docs.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient. Conservé intégralement.
- **Backend SaaS** : FastAPI + PostgreSQL (RLS, migrations jusqu'à ~0039 sur branches, tête main ~0039 neutral lead) + Redis + Stripe + Monty AI Core multi-moteurs + DPE/DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. PR #27 empilée. Conflits avec main notés. Kotlin/Firebase/Room conservés.

**Évolution depuis audit précédent (registre sur main daté 2026-12-11, SHA 44a1286) :** Main avancée à `03c5933`. Nombreuses PRs draft ouvertes (~65 total, majorité draft) centrées sur durcissement sécurité RLS (ex. #128 révocation effective partage après rétrogradation, #127 sonde tables agence+user). CI : problèmes persistants sur injection Firebase config (B-003, secrets incohérents sur project_id). Aucune fusion ni déploiement effectué. PR #4 intacte.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration backups, Android Release signés et parité Flutter absentes ou partielles. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit (PRs sécurité). Non vérifié E2E complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Persistance PostgreSQL démontrée sur branches. Relances auto / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | RLS + feeds. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture présente. Protection données / coûts / réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Services présents. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | PRs #127/#128 et autres durcissent policies (persisted role, révocation). Tests d'intégration PostgreSQL verts sur branches. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING). Parité métier non démontrée. PR #27 empilée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts. Instrumented bloqués par config Firebase secrets (B-003). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans PRs antérieures. |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`
- `/api/v1/crm/*`
- `/api/v1/billing/*`
- `/api/v1/marketplace/*`
- `/api/v1/portfolio/*`
- `/api/v1/monty-ai/*`
- `/api/v1/notaries-rnic/*`
- `/api/v1/news/*`
- `/api/v1/price-index/*`
- `/api/v1/mobile-releases/*`
- `/api/v1/interconnect/*`
- `/api/v1/legal-agents/*`

Statut : code présent, tests partiels, isolation multi-agences en cours de durcissement via RLS.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à ~0039 sur main/branches (neutral lead assign). PRs sécurité ajoutent 0040/0041 (persisted role, demotion revocation) sur branches.
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes et testées en intégration sur PRs sécurité. Issue certification (#74) ouverte.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows : monty-ci.yml (backend, frontend, Android unit, Firestore), android-instrumented.yml, web-crm-validation.yml.
- Statut CI main : problèmes Android unit/instrumented dus à secrets Firebase (project_id incohérent, B-003 documenté dans PRs). Autres jobs souvent verts. Vercel quota limité.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune inventée.

## 7. Branches et PRs

- ~65 PRs ouvertes, majoritairement draft (agents OpenHands/Grok/etc.).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main. Branch: migration/flutter-multiplatform-2026-11. PR #27 empilée.
- Actives notables sécurité : #128 (révocation RLS post-rétrogradation, tests 585 OK + mutations), #127 (sonde RLS agence+user, 621 tests), autres sur isolation, CI Firebase.
- Branches docs/master-progress-* multiples pour audits continus.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest/pytest verts sur PRs sécurité (ex. 583-621 tests, skipped=19). Tests RLS spécifiques (PersistedRoleTenant, AgencyUserScope) avec mutations prouvant sensibilité.
- Frontend : typecheck/lint/build verts sur branches.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : bloqués par config secrets Firebase.
- Playwright E2E : verts sur branches antérieures.
- Manquants / partiels : tests de charge, sécurité multi-agences exhaustifs production-like, restauration backups, Flutter parité, Android release signé, non-régression complète.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement actif via PRs draft (#127, #128 et suite).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase project_id (B-003 bloque CI Android).
4. Échecs CI Android instrumented récurrents (dépendance secrets).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI.
9. Conflits sur PR #4 Flutter (à résoudre sans fusion).
10. Couverture RLS fine utilisateur-dans-agence (détectée dans #127, allowlist dettes A-28).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (finaliser/valider PRs RLS draft sans fusion auto) et Stripe.
3. Stabiliser CI (corriger secrets Firebase pour Android instrumented — intervention humaine requise sur secrets).
4. Corriger bugs ouverts avec tests reproductibles (priorité certification #74).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-24 13:15 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. ~65 PRs open (drafts majoritaires). Focus sécurité RLS : #128 (révocation persisted role, tests + mutations prouvées), #127 (sonde mixed tables). CI Android bloquée par B-003 (secrets Firebase project_id). Migrations avancées. PR #4 vérifiée intacte (draft, CONFLICTING). Comparaison à cycle 2026-12-11 : progression significative sur branches sécurité, main stable. Document mis à jour. Aucune modification métier destructive. Aucune fusion.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. 42 PRs. CI verte partielle. PR #82/#81 notables.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
