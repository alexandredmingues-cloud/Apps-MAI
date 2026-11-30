# MON-AGENT — Registre de Pilotage Central

**Date de création / dernière mise à jour :** 2026-11-30 (Grok 4.7 autonomous audit)
**Branche de référence analysée :** `main` (SHA `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`)
**Statut global :** En audit initial — **non commercialisable**, nombreuses PRs d'audit ouvertes en draft, CI partiellement verte selon branches.

> Ce document est le registre unique de pilotage. Chaque audit doit être comparé au précédent. Ne déclarer une fonctionnalité opérationnelle que sur preuve de tests reproductibles.

## 1. État réel du projet (synthèse)

| Couche | Technologie | État estimé | Preuve / remarque |
|--------|-------------|---------------|-------------------|
| Android Kotlin/Compose | Jetpack Compose, Room, Firebase Auth/Firestore/AI Logic, App Check | **Partiellement fonctionnel** (code riche, tests unitaires JVM existent, instrumented non finalisés) | `app/` présent, CI `android-kotlin` dans `monty-ci.yml` |
| Flutter multiplateforme | Flutter (squelette + CI) | **Simulé / en cours** — PR #4 **ouverte, draft, à ne pas fusionner** | Branche `migration/flutter-multiplatform-2026-11` |
| Backend SaaS | FastAPI + PostgreSQL 16 + RLS + Alembic + Redis | **Partiellement fonctionnel** — migrations nombreuses (jusqu'à 0029), routers présents, isolation multi-tenant en cours de durcissement | `monty-saas/backend/` |
| Frontend Web | Next.js 15 + React 19 + TypeScript | **Partiellement fonctionnel** — typecheck/lint/build dans CI | `monty-saas/frontend/` |
| Firebase / Firestore | Rules + tests émulateur | **Partiellement fonctionnel** — rules évolutives, tests `firestore.test.js` | `firestore.rules` |
| Stripe | Checkout + Webhooks | **Non vérifié / partiel** — code présent, webhooks à auditer | `billing_router.py` |
| IA | Multi-fournisseurs (Firebase AI + backend) | **Partiel** — orchestration en cours | Routers AI, docs |

**Priorité absolue :** Préserver l'existant Kotlin/Firebase/Room. Remplacement uniquement après preuve fonctionnelle équivalente.

## 2. Inventaire des fonctionnalités (statut à valider par tests)

### Android (Kotlin)
- Authentification Google Sign-In + Firebase : **Partiellement fonctionnelle** (code + rules)
- CRM (contacts, acquéreurs, vendeurs, tâches, relances) : **Partiellement fonctionnelle** (Room + Firestore)
- Estimation DVF + Délai de vente + Matching déterministe : **Partiellement fonctionnelle** (services présents, règle d'honnêteté documentée)
- Cartographie / Urbanisme / Cadastre / BAN : **Partiellement fonctionnelle**
- Espace vendeur / ALUR / Marketplace : **Partiellement fonctionnelle**
- IA copilote (Firebase AI Logic) : **Partiellement fonctionnelle**
- Offline Room : **Partiellement fonctionnelle**

### Backend FastAPI
- Multi-tenant RLS PostgreSQL : **Partiellement fonctionnelle** (migrations 0001–0029, durcissements en PRs)
- API CRM : **Partiellement fonctionnelle** (`crm_router.py`)
- Billing / Stripe : **Non vérifié**
- Marketplace, Portfolio, Notaires/RNIC, News, Mobile releases, Price index : **Partiellement fonctionnelle** (routers présents)
- AI Orchestrator : **Partiel**

### Frontend Next.js
- Espace pro + portail public + i18n : **Partiellement fonctionnelle**

### Flutter
- Squelette + CI : **Simulé / en développement** — conserver PR #4 draft

**Légende statut :** Fonctionnelle et testée | Partiellement fonctionnelle | Simulée | Absente | Défectueuse | Non vérifiée

## 3. API et routes principales (inventaire initial)

Routers identifiés dans `monty-saas/backend/app/api/v1/` :
- `billing_router.py` (Stripe)
- `crm_router.py`
- `interconnect_router.py`
- `legal_agents_router.py`
- `marketplace_router.py`
- `mobile_releases_router.py`
- `monty_ai_router.py`
- `news_router.py`
- `notaries_rnic_router.py`
- `portfolio_router.py`
- `price_index_router.py`
(+ autres à lister exhaustivement lors des audits suivants)

## 4. Modèles de données & migrations

- **PostgreSQL :** Migrations Alembic `0001` à `0029` (RLS multi-tenant, CRM, marketplace, AI, mobile releases, price index, signed context, etc.). Voir `monty-saas/docs/DATABASE.md` et `alembic/versions/`.
- **Firestore :** Rules détaillées dans `firestore.rules` (agencies, members, properties, seller_dossiers, CRM contacts/tasks, etc.). Isolation par `agencyId` + claims.
- **Room (Android) :** `AcquereurEntity`, etc.

## 5. Interfaces & workflows GitHub

Workflows actifs :
- `monty-ci.yml` : Backend Python tests + Firestore rules + Frontend typecheck/lint/build + Android unit tests
- `flutter-multiplatform.yml`
- `android-beta-apk.yml`, `android-instrumented.yml`
- `monty-audit.yml`, `grok-code-audit.yml`

**CI :** Nombreuses runs en échec sur PRs d'audit (voir Actions). À prioriser.

## 6. Branches et PRs ouvertes (extrait 2026-11-30)

**PR critique à conserver ouverte et draft :**
- **#4** : `feat(mobile): préparer la migration Flutter multiplateforme MON-AGENT` (draft, base main, head `migration/flutter-multiplatform-2026-11`)

Nombreuses autres PRs draft d'audit/sécurité/CI (ex. #48 security, #49 CRM, #50 backend, #51 Flutter, #52 QA, #54 web, #56 hardening). **Aucune fusion autorisée par cette mission.**

Branches nombreuses (agent/*, fix/*, docs/master-progress-*, etc.).

## 7. Dépendances & sécurité

- Dependabot : non accessible (alerts désactivées ou permissions).
- Risques connus (depuis PHASE_0_AUDIT et PRs) : isolation multi-agence, RLS signed context, Stripe webhooks, Firebase claims, secrets non versionnés (`google-services.json` gitignore).

## 8. Tests et résultats

- Tests unitaires backend (unittest), Firestore rules (npm test), Android unit (Gradle), frontend typecheck/lint/build : configurés dans CI.
- **Résultats non inventés** : de nombreuses runs CI en échec sur branches d'audit récentes. À rejouer et documenter précisément.

## 9. Bugs ouverts / risques prioritaires

1. Échecs CI récurrents sur PRs d'audit.
2. Isolation multi-agences (RLS + Firebase) — plusieurs PRs de durcissement.
3. Migrations PostgreSQL sur base vierge (PR #50).
4. Tests Android Release / instrumented à finaliser.
5. Vérification webhooks Stripe et persistance CRM.
6. Dépendances vulnérables à scanner.
7. Configuration production (secrets, fail-fast).

## 10. Correctifs réalisés (historique initial)

- Aucun correctif appliqué par cet audit initial. Document de référence créé.

## 11. Prochaines priorités (ordre)

1. Résoudre échecs CI sur main et branches critiques (sans masquer erreurs).
2. Auditer et tester isolation multi-agences (RLS + Firebase rules) avec preuves.
3. Vérifier migrations PostgreSQL from scratch.
4. Auditer Stripe webhooks (signature, idempotence).
5. Finaliser tests Android.
6. Scanner dépendances.
7. Mettre à jour ce registre après chaque correction testée.

## 12. Historique des notes

- **2026-11-30** : Création du registre. Audit initial basé sur arborescence main, PHASE_0_AUDIT.md, DATABASE.md, workflows, liste branches/PRs, firestore.rules (extrait). Comparaison future requise. PR #4 Flutter conservée ouverte draft.

---

**Règles respectées :** Aucune fusion, aucun déploiement, aucun secret exposé, aucune suppression de fonctionnalité, pas de simulation de réussite.
