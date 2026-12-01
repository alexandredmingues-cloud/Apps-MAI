# MON-AGENT — Registre de Pilotage Central

**Date de création :** 2026-12-01  
**Dernière mise à jour :** 2026-12-01 23:07 CET (audit autonome continu v4)  
**Commit de référence (main) :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Auditeur :** Agent autonome permanent (Grok / MON-AGENT)  
**Branche de travail :** `docs/master-progress-continuous-grok-2026-12-01-v4`

## 1. État réel du projet

Plateforme immobilière multi-plateformes **MONTY IMMOBILIER / MON-AGENT** :

- **Android (Kotlin / Jetpack Compose)** : `app/` — CRM, portefeuille, estimation DVF, IA, Room hors-ligne, Firestore, Firebase Auth/App Check, Google Sign-In. **Fonctionnel (code présent), tests unitaires partiels, instrumented en cours.**
- **Backend SaaS (FastAPI + PostgreSQL 16 + RLS)** : `monty-saas/backend/` — multi-tenant, migrations Alembic 0001–0029, Stripe, AI Core multi-fournisseurs, RNIC, notaires, price index, stockage objet (S3/R2/Supabase), Redis + ARQ. **Partiellement fonctionnel et testé (unit + intégration Postgres).**
- **Frontend Web (Next.js 15 / React 19)** : `monty-saas/frontend/` — espace pro SaaS + portail public + i18n (fr-FR, pt-PT, en-GB). **Typecheck/lint/build OK sur branches récentes.**
- **Flutter** : migration progressive en cours. **PR #4 (feat(mobile): préparer la migration Flutter multiplateforme MON-AGENT) doit rester ouverte, en brouillon et non fusionnée.** Kotlin, Firebase, Firestore, Room et fonctionnalités existantes conservés. Pas de code Flutter sur `main`.

**Branche main** : dernière fusion PR #40 (Firebase/RLS convergence). CI principale a eu des échecs Android récents (rate-limit Maven 429 ou config Firebase secrets — transient/config, pas neutralisation de tests).

**PR ouvertes prioritaires (2026-12-01 23:07 CET)** :
- #4 : Flutter multiplateforme (draft, à conserver ouverte). Confirmée draft.
- #58 : Candidat d’intégration #54 + #56 — garde-fous stockage/RLS + corrections tenant/lint (draft).
- #56 : Durcissement P0/P1 PostgreSQL/Supabase fail-fast, garde Firebase et tests Android (draft).
- #54 : Audit web isolation tenant + lint bloquant + suppression données fictives (draft).
- #59 : Migration Firebase vers Supabase (draft, plan uniquement).
- #60 : Fix Supabase RLS secret provisioning (draft).
- Nombreuses autres drafts d'audit (security, CRM, QA, etc.).

**CI** : Workflow principal `Monty CI — Tri-Platform Verification`. Échecs Android récents souvent liés à secrets Firebase ou rate-limits, pas à des neutralisations. Aucune neutralisation de tests.

## 2. Inventaire des fonctionnalités (statut vérifié sur main / structure)

| Domaine | Fonctionnalité | Statut | Notes |
|---------|----------------|--------|-------|
| CRM | Contacts, acquéreurs, vendeurs, Kanban | Partiellement fonctionnelle | Code Room + Postgres présent ; tests partiels |
| Immobilier | Estimation DVF, DPE ADEME, cadastre | Partiellement fonctionnelle | Services présents ; dépendances data live |
| IA | Multi-fournisseurs, chatbot | Partielle | Architecture présente ; coût/mémoire à contrôler |
| Sécurité | RLS multi-agence, Firebase rules | Fonctionnelle (code + tests) | Rules Firestore robustes + tests emulator ; RLS signed context |
| Paiements | Stripe Checkout + webhooks | Partiellement fonctionnelle | Signature vérifiée ; idempotence à re-auditer |
| Mobile | Kotlin Compose + Room | Fonctionnelle (présente) | Flutter PR #4 draft conservée |
| Web | Next.js pro + public | Fonctionnelle (build OK) | i18n présent |

Ne jamais considérer une fonctionnalité opérationnelle uniquement parce que le code existe.

## 3. API / Routes / Modèles / Migrations

- Migrations Alembic : 0001 à 0029 (dernière : 0029_dvf_geospatial_cache).
- Routes FastAPI : billing, notaires, RNIC, price index, AI, etc. (voir `app/api/v1/`).
- Firestore rules : default-deny, multi-agency RBAC, isolation, tests présents dans `firestore.test.js`.

## 4. Dépendances et vulnérabilités

- Frontend : `npm audit` détecte PostCSS high severity (XSS/path traversal via source maps) transitive via Next.js. Fix force casse Next ; risque documenté, à surveiller. Pas de secrets exposés.
- Backend : requirements.txt pinés (FastAPI 0.115.6, Stripe 11.4.1, etc.). À scanner avec pip-audit en CI.

## 5. Tests et CI

- Backend unit + Postgres services dans CI.
- Firestore rules tests avec emulator.
- Frontend typecheck + lint + build.
- Android compile + unit ; instrumented séparés (échecs fréquents sur secrets/rate-limit).

Commandes reproductibles :
- Backend : `cd monty-saas/backend && python -m unittest discover -s tests -v` (nécessite Postgres).
- Frontend : `cd monty-saas/frontend && npm run typecheck && npm run lint`.
- Rules : `npm test` (avec emulator).

## 6. Risques de sécurité prioritaires

1. Secrets & Config production (Firebase project_id mismatch, secrets Supabase/DB pour tests réels) — **blocage humain**.
2. Isolation multi-agences : à re-prouver après changements.
3. Stripe webhooks : vérifier idempotence et effets métier (signature présente).
4. Dépendances (PostCSS/Next.js).
5. Migration Flutter : rester draft ; parité non démontrée.

## 7. Correctifs réalisés (historiques + cette session)

- Historiques : RLS signed context, fail-fast storage/DB, lint bloquant, suppression données fictives (voir PRs #56/#58 etc.).
- Cette session (v4) : Clone complet, audit structure, npm audit, inspection rules/Stripe/migrations, mise à jour registre. Aucune modification destructive. Aucune fusion. PR #4 intacte.

## 8. Prochaines priorités (ordre strict)

1. Résoudre échecs CI restants (Android Firebase config — intervention humaine sur secrets).
2. Corriger/auditer ESLint/TS si régressions (actuellement OK).
3. Auditer migrations PostgreSQL restantes et RLS (continuité).
4. Sécuriser isolation multi-agences (tests dédiés).
5. Auditer Stripe + webhooks (idempotence).
6. Vérifier persistance CRM.
7. Finaliser tests Android Release.
8. Scanner dépendances vulnérables (pip-audit + monitoring Next.js).
9. Config production (docs).
10. Améliorer CRM (Kanban, relances) de façon isolée et testée.

## 9. Historique des notes

- 2026-12-01 (v1-v3) : Audits initiaux, inventaires, confirmation PR #4 draft.
- 2026-12-01 23:07 CET (v4) : Audit continu sur clone frais de main. Vulnérabilités PostCSS documentées. Inspection rules Firestore et billing Stripe. Branche dédiée créée. Aucune action destructive. Boucle AUDITER → PRIORISER → DOCUMENTER en cours.

**Règle** : Ne jamais déclarer 100 %. Comparer chaque audit au précédent. Travailler sur branches dédiées + PRs auditables. Préserver l'existant. Sécuriser > Stabiliser > Corriger > Tester > Améliorer.

---

*Document vivant. Mis à jour après chaque cycle AUDITER → PRIORISER → CORRIGER → TESTER.*
