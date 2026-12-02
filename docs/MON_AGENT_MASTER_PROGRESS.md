# MON-AGENT — Registre de Pilotage Centralisé

**Date de création / dernière mise à jour** : 2026-12-02 (audit initial par Grok)
**Branche** : `docs/mon-agent-master-progress-init`
**Commit de référence main** : `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`
**Statut global** : Audit initial en cours — plateforme existante (Android Kotlin + Next.js + FastAPI/PostgreSQL) avec nombreuses PR d'audit/sécurité ouvertes. Aucune déclaration de 100 % sans preuves.

> **Règles absolues respectées** : PR #4 Flutter reste ouverte, en brouillon, non fusionnée. Aucune fusion, déploiement, suppression de branche/données, exposition de secrets. Kotlin/Firebase/Firestore/Room conservés.

## 1. État réel du projet (main @ 2b982ec)

### Architecture tri-plateforme
- **Android (`app/`)** : Jetpack Compose, Room, Firestore + App Check, Google Sign-In, Firebase AI Logic, client SaaS. Code métier présent (modèles, dépôts CRM, DVF, cartographie, IA, espaces vendeur/acquéreur).
- **Backend SaaS (`monty-saas/backend/`)** : FastAPI, PostgreSQL 16 + RLS (migrations 0001–0012 sur main), Redis, AI Core multi-moteurs, ADEME DPE, Stripe, stockage objet.
- **Frontend Web (`monty-saas/frontend/`)** : Next.js 15.5+ / React 19, i18n FR/PT/EN, espace pro + portail public.
- **Flutter** : Absente de `main`. Squelette et CI présents uniquement sur la branche de la PR #4 (draft, ouverte).

### Workflows CI
- `.github/workflows/monty-ci.yml` : Jobs backend (Python + Postgres), Firestore rules (npm test), frontend (typecheck/lint/build), Android (Gradle unit tests).
- Autres workflows mentionnés dans les runs (Web CRM Validation, Android Instrumented, etc.).

### Migrations PostgreSQL (main)
0001_initial_multi_tenant_rls → 0012_v3_orchestrator_and_seller_orders (et .sql associés). Des migrations supplémentaires (0020+) existent sur des branches d'intégration/sécurité.

## 2. Inventaire des fonctionnalités (statut initial — non vérifié exhaustivement)

| Domaine | Fonctionnalité | Statut | Notes |
|---------|-----------------|--------|-------|
| CRM | Contacts, acquéreurs, vendeurs | Partiellement fonctionnelle / Non vérifiée | Code présent Android + backend ; PR #64 en cours pour complétion web + persistance. |
| CRM | Kanban commercial | Non vérifiée | Présente dans les objectifs d'amélioration. |
| Immobilier | Estimation, DVF, DPE, Cadastre | Partiellement fonctionnelle | Services Android (DvfValuationService, UrbanismCadastreService) et backend présents. |
| IA | Chatbot, multi-fournisseurs | Partiellement fonctionnelle / Non vérifiée | MontyAiService, AI Core ; PR #36 audit chatbot. |
| Paiements | Stripe Checkout & Webhooks | Partiellement fonctionnelle | Documenté ; règles Firestore bloquent écritures client PAID. |
| Multi-agences | Isolation RLS / tenant | Partiellement fonctionnelle / Risques ouverts | Nombreuses PR de durcissement (#11, #23, #48, #54, #56, #63). |
| Apps | Android Kotlin | Fonctionnelle (code existant) / Tests partiels | CI unit tests ; instrumented en échec sur certaines branches. |
| Apps | Flutter multiplateforme | Absente (main) / Simulée (squelette PR #4) | Doit rester draft, non fusionnée. |
| Web | Next.js espace pro / public | Partiellement fonctionnelle | Lint/typecheck dans CI ; PR #54/#64 sur isolation et CRM. |

**Légende statut** : Fonctionnelle et testée | Partiellement fonctionnelle | Simulée | Absente | Défectueuse | Non vérifiée.

## 3. PR et branches ouvertes (extrait 2026-12-02)

- **#4** (draft, ouverte) : feat(mobile): migration Flutter multiplateforme — **NE PAS TOUCHER / FUSIONNER**.
- #64 (draft) : Compléter le CRM web…
- #63 (draft) : Sécurité web — isolation tenant…
- #56, #54, #58, #50, #48, #23, #11, etc. : Audits sécurité, RLS, lint, migrations.
- Nombreuses branches d'audit/docs (docs/mon-agent-*, fix/site-completion-*, integration/*).

**Total open PRs** : ~35 (majoritairement drafts).

## 4. Risques de sécurité identifiés

- Isolation multi-agences / RLS : multiples PR ouvertes indiquent des gaps (GUC forgeables, policies, tenant web).
- Firebase rules / claims (staff, advisor) : documentés mais à revalider.
- Stripe webhooks et écritures PAID : bloquées côté client, à auditer côté serveur.
- Secrets : google-services.json gitignored ; clés stub en CI.
- Dépendances : à scanner (pas d'alertes code-scanning actives trouvées).

## 5. Tests et CI

- CI principale : backend unittest + Postgres, Firestore emulator, frontend typecheck/lint/build, Android unit tests.
- Rapports agents existants dans `docs/agent-reports/` (BACKEND, SECURITY, etc.).
- Tests Android instrumented : échecs observés sur certaines PR.
- Stratégie complète (unit, intégration, E2E, multi-agences, charge, Flutter) : à construire.

## 6. Prochaines priorités (ordre : préserver → sécuriser → stabiliser → corriger → tester → améliorer)

1. Finaliser l'inventaire exhaustif (API routes, modèles, interfaces, tests réels).
2. Auditer et prioriser les échecs CI / ESLint / TypeScript / migrations PostgreSQL.
3. Auditer règles Firebase et isolation multi-agences (sans fusionner les PR existantes).
4. Documenter blocages (secrets, accès externes).
5. Créer branches dédiées pour corrections cohérentes réversibles + tests reproductibles.
6. Maintenir ce registre à chaque cycle AUDITER → … → DOCUMENTER.

## 7. Historique des notes

- **2026-12-02** : Initialisation du registre. Audit structurel de main, inventaire partiel des fonctionnalités, liste des PR, risques sécurité. PR #4 intacte. Aucune modification fonctionnelle. Prochaine étape : approfondir backend routes et états CI.

---

*Ce document est la source de vérité pour le pilotage. Comparer systématiquement aux audits précédents. Ne jamais déclarer une fonctionnalité opérationnelle sans preuve d'exécution de tests.*
