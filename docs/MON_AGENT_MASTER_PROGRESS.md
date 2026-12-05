# Registre de Pilotage MON-AGENT

**Date de mise à jour :** 2026-12-05 18:06 CET  
**SHA de référence (main) :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Branche de travail :** `docs/master-progress-cycle-2026-12-05-v8`  
**Cycle :** Audit complet initial + prioritisation continue  

## 1. État réel du projet

Plateforme immobilière multi-plateformes (Android Kotlin/Jetpack Compose + Room + Firebase/Firestore, Backend FastAPI + PostgreSQL 16 + RLS + Redis/ARQ, Frontend Next.js 15 + React 19). Flutter en cours de migration progressive uniquement sur branches/PR draft (non présent sur `main`).

**Multi-agences :** RLS PostgreSQL (migrations 0001 à ~0029 sur main, plus récentes sur branches), isolation tenant via `agency_id` + policies. Audits de sécurité multiples en cours via PRs.

**Production :** Non déployée via ce cycle. Config Render/Vercel documentée. Aucun secret exposé.

## 2. Inventaire des fonctionnalités (statut réel)

| Domaine | Fonctionnalité | Statut | Preuves / Notes |
|---------|---------------|--------|-----------------|
| Auth | Register/Login/Invite (FastAPI + PG) | Fonctionnelle et testée (unitaires + CI) | Tests backend passent sur main |
| Auth | Firebase exchange (Android) | Partiellement fonctionnelle | Code présent, App Check, mais clés non versionnées |
| CRM | Contacts, acquéreurs, vendeurs, Kanban | Partiellement fonctionnelle | Web avancé sur branches (PR #64+), Android Room + Firestore |
| Immobilier | DVF, estimation, DPE, cadastre | Partiellement fonctionnelle | Services Android + backend engines, tests unitaires |
| IA | Monty AI Core multi-moteurs | Partiellement fonctionnelle | Orchestrateur, cache, garde-fous documentés |
| Billing | Stripe Checkout + Webhooks | Partiellement fonctionnelle | Code + signatures vérifiées, tests d'idempotence à renforcer |
| Mobile | Android Kotlin complet | Fonctionnelle (compilation + unit tests CI) | CI android-kotlin verte |
| Mobile | Flutter Android/iOS/Web | Absente sur main / Simulée sur PR #4 | PR #4 draft, open, non mergée. Socle seulement |
| Web | Next.js espace pro + public | Partiellement fonctionnelle | Typecheck/build OK en CI, E2E Playwright sur branches |
| Multi-agences | Isolation RLS + filters | Fonctionnelle mais à durcir | Migrations RLS nombreuses, audits en cours |

**Légende statut :** Fonctionnelle et testée | Partiellement fonctionnelle | Simulée | Absente | Défectueuse | Non vérifiée

## 3. API et routes principales (FastAPI `/api/v1`)

- `/health`
- `/auth/*` (register, login, dev-session, firebase-exchange, invites)
- `/crm/*`
- `/billing/*` (checkout, webhook)
- `/marketplace/*`
- `/portfolio/*`
- `/monty-ai/*`
- `/notaries-rnic/*`
- `/interconnect/*`
- `/mobile-releases/*`
- `/price-index/*`

## 4. Modèles de données & Migrations

- PostgreSQL Alembic : 0001_initial_multi_tenant_rls à 0029_dvf_geospatial_cache (sur main). Branches plus récentes (jusqu'à 0036+).
- Firestore : règles + tests `firestore.test.js` (CI firestore-rules).
- Room (Android local) + entities Acquereur, etc.
- Modèles Kotlin : MontyModels.kt, SaasModels.kt, SellerModels.kt.

## 5. Workflows GitHub Actions

- `monty-ci.yml` : backend-python (PG 16 + unittest), firestore-rules, frontend-nextjs (typecheck/lint/build), android-kotlin.
- Autres : web-crm-validation.yml (Playwright E2E sur branches).

**Résultats CI récents (main & docs) :** Succès (ex. run 47404913255 sur PR #79). Échecs sur branches d'intégration/identity (non bloquants pour main).

## 6. Branches et PRs ouvertes (extrait)

- **PR #4** : Flutter multiplateforme — **ouverte, draft, non fusionnée** (obligatoire à conserver ainsi).
- PR #27, #51 : empilées sur Flutter.
- PR #64 : CRM web + E2E Playwright (draft, base integration).
- PR #75 : Coolify migration prep.
- PR #79 : docs progress précédent.
- Nombreuses autres draft PRs d'agents (sécurité, UX, etc.).

## 7. Tests

- Backend : unittest discover (CI verte, ~400+ tests selon branches).
- Frontend : typecheck, lint, build.
- Android : testDebugUnitTest.
- Firestore rules : npm test + emulator.
- E2E Playwright : sur branches CRM.
- Manquants / à renforcer : charge, restauration backups, Android release signé, Flutter E2E, multi-agences exhaustifs.

## 8. Risques de sécurité

- Isolation multi-agences : dépendance RLS ; audits montrent des requêtes à durcir avec `agency_id` explicite (PRs en cours).
- Secrets : `.env.example` uniquement, google-services.json gitignored + stub CI.
- Stripe webhooks : signature vérifiée, idempotence à confirmer.
- Firebase : clés restreintes recommandées, App Check présent.
- Dev-auth : opt-in, désactivé hors développement.

## 9. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, etc. (requirements.txt).
- Frontend : Next.js 15.5+, React 19.
- Android : Jetpack Compose, Room, Firebase.
- Flutter : uniquement sur branches (Flutter 3.x).

**Vulnérabilités :** Audit npm/pip à planifier (pas de résultat inventé).

## 10. Bugs ouverts / Issues

Nombreuses issues P0/P1 ouvertes (certification CI PG/RLS, CRM E2E, etc.). Voir GitHub Issues.

## 11. Correctifs réalisés (ce cycle)

- Création du registre de pilotage central.
- Audit initial documenté (pas de code métier modifié).

## 12. Prochaines priorités (ordre : préserver > sécuriser > stabiliser > corriger > tester > améliorer)

1. Conserver PR #4 draft/open/non-mergée.
2. Auditer et renforcer isolation multi-agences (agency_id explicite + tests).
3. Vérifier/corriger échecs CI sur branches d'intégration (sans neutraliser).
4. Finaliser tests Android release + signature.
5. Audit Stripe webhooks idempotence + RLS.
6. Stratégie tests E2E complète (Playwright + Flutter + Android).
7. Recherche OS pertinent (CRM immo, carto, signatures) uniquement si bénéfice réel + licence OK.
8. Mettre à jour ce registre à chaque cycle.

## 13. Historique des notes

- 2026-12-05 : Audit complet initial. Main SHA 2b982ec. CI docs/main verte. Flutter absente de main. Multiples PRs draft en parallèle. Aucune fusion effectuée.

**Règle :** Ne jamais déclarer 100 % sans preuves reproductibles. Comparer systématiquement aux audits précédents (PRs #76, #79, etc.).
