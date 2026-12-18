# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-18 23:05 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL (RLS, migrations jusqu'à ~0039 sur branches, tête actuelle selon AGENTS.md `0039_neutral_lead_assign`) + Redis + Stripe + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés.

**Évolution depuis audit précédent (2026-12-11, SHA 44a1286) :** Main avancée à `03c5933`. Nombreuses PRs ouvertes (50+), majoritairement drafts docs/all-hands et correctifs récents (#114 auth fail-closed, #113 readiness 503). CI : Monty CI et Web CRM Validation souvent verts sur branches récentes, Android instrumented récurrents échecs (B-003). Production sur Render ancienne (dernier déploiement ~2026-11-27), health montre `database_configured:false`, `storage_mode:in_memory_fallback`, readiness 404. Tests backend ~560+ OK (skipped ~164) sur branches. Aucune fusion ni déploiement effectué.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration, Android Release manquantes. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange / optional tenant | Partiellement fonctionnel / En renforcement | Correctif #114 (fail-closed sur Bearer invalide, plus de downgrade anonyme silencieux) en PR draft. Tests unitaires + HTTP. Isolation tenant sous audit. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching. Tests unitaires + API + Playwright OK sur branches. Relances auto / Kanban E2E navigateur incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Garde-fous, mémoire contrôlée, coûts à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS. PRs sécurité ouvertes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (non fusionnée). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented échecs (B-003). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches. Production actuelle fallback in-memory. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans PRs récentes. |
| Health / Readiness probes | Partiellement fonctionnel | #113 propose 503 sur readiness en prod non prête. Liveness déjà 503 sans DB. |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`
- `/api/v1/crm/*`
- `/api/v1/billing/*`
- `/api/v1/marketplace/*`
- `/api/v1/portfolio/*`
- `/api/v1/monty-ai/*`
- `/api/v1/notaries-rnic/*` / rnic
- `/api/v1/news/*`
- `/api/v1/price-index/*`
- `/api/v1/mobile-releases/*`
- `/api/v1/interconnect/*`
- `/api/v1/legal-agents/*`
- `/api/v1/health` (liveness), `/api/v1/health/ready`

Statut : code présent (~133 routes sur main), tests unitaires/API partiels, isolation multi-agences à confirmer. Production déployée a moins de routes (125).

## 4. Modèles de données & Migrations

- PostgreSQL : migrations Alembic nombreuses (0001 initial multi-tenant RLS → 0012+ , branches jusqu'à 0039). Fichiers .py + .sql.
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes. Certification (issue #74) en cours. Production non à jour.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit, Firestore), `web-crm-validation.yml` (Playwright), `android-instrumented.yml`.
- Statut CI main : à vérifier précisément ; branches récentes ont échecs Android. Vercel/Supabase previews.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI/Sentry (B-008 correctif version), etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot).

## 7. Branches et PRs

- ~51 PRs ouvertes, majoritairement draft (docs/all-hands cycles 00-xx, correctifs).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Branch: migration/flutter-multiplatform-2026-11.
- Actives notables : #114 (auth optional tenant fail-closed), #113 (readiness HTTP 503), #86 (docs team), etc.
- Branches docs/master-progress-* et all-hands multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts ~560+ tests, skipped ~164 sur branches récentes comme #114).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : échecs récurrents (B-003, project_id etc.).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter, non-régression exhaustive, Android release, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (#114 etc.).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning. Production actuelle non persistante.
4. Échecs CI Android instrumented récurrents (B-003).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Production déployée dégradée (in-memory, readiness 404, build ancien).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification, B-001 production, B-003 Android).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Auditer et documenter blocages production (config Render, secrets).

## 11. Historique des notes

- **2026-12-18 23:05 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. Nombreuses PRs drafts (all-hands + #114/#113). CI partielle (Android rouge). Production dégradée confirmée via health. Comparaison à cycle 2026-12-11 : progression sur branches/correctifs, main avancée, production non mise à jour. Document mis à jour. Aucune modification métier destructive. PR #4 intacte.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. 42 PRs. CI verte. Migrations main 0029.
- **2026-12-06** : Cycles précédents. Main stable, issue #74 ouverte.
- Comparaison : Progression continue sur branches et correctifs sécurité, production en retard. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
