# Registre de Pilotage MON-AGENT

**Date de l'audit :** 2026-12-07 11:04 CET  
**SHA main audité :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Auditeur :** Agent autonome (Grok)  
**Contraintes respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter laissée ouverte/draft/non fusionnée, aucune modification de données réelles, aucune exposition de secrets.

## 1. État réel du projet

- **main** : stable au SHA ci-dessus. Migrations Alembic présentes jusqu'à `0029_dvf_geospatial_cache`.  
- **CI principale** (`.github/workflows/monty-ci.yml`) : déclenchée sur push/PR vers `main` et `develop`. Jobs : Backend FastAPI + PostgreSQL 16 tests, Firestore rules tests, Frontend Next.js typecheck/lint/build, Android Kotlin compile + unit tests.  
- **Documentation architecture** (`monty-saas/docs/DATABASE.md`) : obsolète (mentionne uniquement jusqu'à `0012`) ; à mettre à jour.  
- Nombreuses branches `agent/*`, `audit/*`, `docs/*`, `fix/*` et PRs draft ouvertes (inventaire ci-dessous).  
- PR #4 Flutter : ouverte, draft, base ancienne (`341a4816`), mergeable_state dirty (conflits). Non touchée.

## 2. Inventaire des fonctionnalités (statut vérifié sur main)

| Domaine | Élément | Statut | Notes |
|---------|---------|--------|-------|
| Android Kotlin | App Compose, Room, Firebase Auth/AI, SaaS client | Présente (code) | Non vérifiée runtime dans cet audit. Tests unitaires dans CI. |
| Backend FastAPI | API v1 (crm, billing, monty_ai, marketplace, portfolio, etc.) | Présente | Tests unitaires exécutés en CI avec Postgres. |
| Frontend Next.js | Espace pro, portail, i18n | Présente | typecheck/lint/build dans CI. |
| PostgreSQL + RLS | Migrations 0001-0029 (sauts visibles 0013-0014) | Présente | RLS multi-tenant via GUC / signed context (0023+). |
| Firestore | Règles sécurisées (agences, properties, seller_dossiers, CRM) | Présente | Tests émulateur dans CI. |
| Stripe | Checkout + webhooks | Présente (code) | Non vérifiée end-to-end. |
| IA multi-fournisseurs | Monty AI Core | Présente (code) | Mémoire, cache sémantique mentionnés. |
| Flutter | Migration multiplateforme | Absente sur main | Uniquement sur branche PR #4 (squelette). |
| CRM (contacts, acquéreurs, vendeurs, kanban, relances) | Code présent Android + backend + frontend | Partiellement fonctionnelle / Non vérifiée | Persistance PostgreSQL en branches avancées (ex. PR #64). |
| Estimation / DVF / DPE / Cadastre | Services Android + backend | Présente (code) | Non vérifiée. |
| Multi-agences isolation | RLS + règles Firestore | Présente | Audits de sécurité multiples en PRs. |

**Statuts :** Fonctionnelle et testée = preuves CI/runtime ; Partiellement fonctionnelle = code + tests partiels ; Simulée = mock ; Absente = pas de code ; Défectueuse = échecs connus ; Non vérifiée = code existant sans preuve récente.

## 3. API et routes principales (monty-saas/backend/app/api/v1/)

- `billing_router.py` : Stripe checkout / webhooks  
- `crm_router.py` : CRM  
- `interconnect_router.py`  
- `legal_agents_router.py`  
- `marketplace_router.py`  
- `mobile_releases_router.py` : APK  
- `monty_ai_router.py` : IA  
- `news_router.py`  
- `notaries_rnic_router.py`  
- `portfolio_router.py`  
- `price_index_router.py`  
- `router.py` : agrégation  

## 4. Modèles de données & Migrations

Migrations Alembic (versions/) : 0001 à 0012, 0015, 0020 à 0029.  
Tables clés : agences, utilisateurs, CRM, marketplace, AI conversations/memories, price index, seller packs, DVF cache géospatial, etc. + RLS.  
Firestore : properties, seller_dossiers, agencies/members, crm contacts, etc. (voir `firestore.rules`).

## 5. Interfaces & Workflows

- Android : Compose screens (advisor, buyer, auth, etc.)  
- Web : Next.js `src/`  
- Workflows : `monty-ci.yml` (principal). Autres possibles sur branches.  
- Tests : backend unittest, firestore.test.js, Android unit tests, frontend lint/typecheck/build.

## 6. Dépendances & Branches / PR

- Backend : FastAPI, PostgreSQL 16, Redis/ARQ, Stripe, etc. (requirements.txt).  
- Frontend : Next.js 15.5+, React 19.  
- Android : Kotlin, Jetpack, Firebase, Room.  
- Branches ouvertes : nombreuses `agent/*` (android-beta, backend-api, crm, flutter, security, etc.).  
- PRs ouvertes (extrait) : #4 (Flutter, draft, conflits), #80/#79/#76 (docs progress), #75 (Coolify), #64 (CRM completion), #56 (hardening), et dizaines d'autres drafts d'audit/sécurité.

## 7. Tests et résultats

- CI Monty CI sur main : structure en place ; résultats récents non re-exécutés dans cet audit (à vérifier via Actions).  
- Aucun test E2E Playwright sur main (présent sur branches CRM avancées).  
- Tests Android Release : non finalisés (priorité mentionnée).

## 8. Risques de sécurité

- Isolation multi-agences : multiple correctifs en PRs (RLS signed context, GUC spoofing).  
- Firebase rules : présentes et testées, mais à auditer régulièrement.  
- Stripe webhooks : à vérifier signature et idempotence.  
- Secrets : `.gitignore` exclut google-services.json ; stub CI utilisé.  
- Vulnérabilités dépendances : à scanner (npm audit, etc.).

## 9. Bugs ouverts / Manques

- Documentation DATABASE.md obsolète.  
- PR #4 conflits.  
- Lint frontend historique (|| true dans anciennes versions).  
- Parité Flutter absente.  
- Preuves runtime multi-agences / Stripe / CRM persistance limitées sur main.

## 10. Correctifs réalisés (ce cycle)

- Création de ce registre sur branche dédiée (aucune modification métier).

## 11. Prochaines priorités (ordre : préserver > sécuriser > stabiliser > corriger > tester > améliorer)

1. Mettre à jour DATABASE.md et ARCHITECTURE.md pour refléter migrations 0020-0029.  
2. Vérifier statut CI actuel sur main (Actions).  
3. Auditer rules Firebase et isolation RLS.  
4. Scanner dépendances vulnérables.  
5. Documenter blocages nécessitant secrets/accès (Supabase prod, Stripe live, etc.).  
6. Continuer amélioration CRM / IA uniquement après stabilisation.

## 12. Historique des notes

- 2026-12-07 : Premier registre sur main-based branch. Comparaison aux PRs docs précédentes (#80 etc.) : état main inchangé, migrations confirmées jusqu'à 0029.  
- Audits antérieurs (branches/PRs) indiquent CI verte sur SHA proche et travail sur isolation tenant.

**Comparaison systématique :** Pas de registre sur main auparavant ; ce document devient la référence vivante. Aucun progrès métier sur main depuis les derniers audits documentés en PRs.

---
*Document vivant. À mettre à jour après chaque cycle AUDITER → PRIORISER → CORRIGER → TESTER.*
