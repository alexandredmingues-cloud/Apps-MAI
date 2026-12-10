# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-10 16:08 CET  
**SHA main de référence :** `44a1286d020ec2e699366ec5687126d5311b35b8`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés, mergeable_state: dirty), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Kotlin/Firebase/Firestore/Room conservés.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient. Unit tests verts en CI.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0029 sur main ; 45 fichiers de versions) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet. Tests backend unitaires verts sur main.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK. Typecheck/lint/build verts en CI.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : open/draft/dirty (conflits avec main).

**Évolution depuis audit précédent (2026-12-06 17:07 CET sur main) :** Main avancée à SHA 44a1286d... Nombreuses branches docs/ et agent/ créées. PR #82 (routage prospects publics fail-closed + rate limit + migration 0038, draft) et #81 (stabilisation bêta web, 496 tests backend, Playwright 12/12, draft) ouvertes. PR #75 Coolify prep draft. Issue #74 (certification CI PostgreSQL/RLS/ARQ/Firebase) toujours ouverte. PR #4 Flutter intacte avec conflits. Aucune fusion ni déploiement effectué. Code scanning alerts : aucun (pas d'analyse trouvée).

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré sur branches. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0029 sur main. PRs sécurité ouvertes (#82, #81). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main, dirty). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Routage prospects publics | En cours de durcissement | PR #82 : fail-closed, rate limit 5/10min/IP, migration 0038, tests négatifs. Draft. |

## 3. API et routes principales (FastAPI v1)

Routers présents dans monty-saas/backend/app/api/v1/ :
- billing_router.py
- crm_router.py
- interconnect_router.py
- legal_agents_router.py
- marketplace_router.py
- mobile_releases_router.py
- monty_ai_router.py
- news_router.py
- notaries_rnic_router.py
- portfolio_router.py
- price_index_router.py
- router.py (agrégateur)

Routes principales : /api/v1/auth/*, /crm/*, /billing/*, /marketplace/*, /portfolio/*, /monty-ai/*, /notaries-rnic/*, /news/*, /price-index/*, /mobile-releases/*, /interconnect/*, /legal-agents/*.

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer. Aucun secret exposé.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL jusqu'à 0029 sur main (0001 initial multi-tenant RLS → 0029 DVF geospatial, signed context, role hardening, etc.). 45 fichiers de versions (py + sql). Branches ont 0037/0038 (public client tenant, public leads).
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js). CI verte.
- Room Android : entities locales (AcquereurEntity, etc.).
- Statut : migrations présentes, fail-fast renforcé sur certaines PRs. Non toutes validées sur base vierge + production-like en CI main. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests avec Postgres 16, frontend typecheck/lint/build, Android unit + stub google-services, Firestore rules). Autres workflows présents pour web-crm, android-instrumented, flutter, etc.
- Statut CI main : verte pour Monty CI. Android instrumented souvent rouge. Vercel quota limité. PR #4 a CI partielle historique.

## 6. Dépendances

- Backend (requirements.txt) : fastapi==0.115.6, uvicorn[standard]==0.34.0, pydantic==2.10.4, sqlalchemy[asyncio]==2.0.36, alembic==1.14.0, redis==5.2.1, arq==0.26.1, stripe==11.4.1, openai==1.59.6, httpx==0.28.1, pytest==8.3.4, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée. Code scanning : aucun alert ouvert.

## 7. Branches et PRs

- Nombreuses branches : agent/*, docs/master-progress-*, fix/*, infra/*, brand/*, etc. (100+ listées).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state: dirty (conflits). Head: migration/flutter-multiplatform-2026-11. Base: main (ancien SHA). 
- Actives notables (open/draft) : #83 (docs progress 2026-12-10), #82 (public lead routing + 0038), #81 (stabilisation bêta, 496 tests), #75 (Coolify), #78 (CI brand), #77 (UX identité), #69 (revue PR #64), #64 (CRM web), #2 (identité MON-AGENT).
- Issues ouvertes prioritaires : #74 (P0 certification CI/RLS/ARQ), #67 (revue PR #64), #66 (protection main), #65 (Playwright + ARQ), #61 (terminer site web).
- Aucune fusion ni suppression effectuée dans ce cycle.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main). Sur branches : jusqu'à 503 tests, 0 échec (PR #82).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : à surveiller.
- Playwright E2E : verts sur branches (12-18 tests).
- Manquants / partiels : tests de charge, sécurité multi-agences complets en prod-like, restauration backups, Flutter parité, non-régression exhaustive, Android release signé, ARQ restart réel complet en CI main.
- Aucun résultat inventé.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (PR #81/#82).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents et sur branches d'intégration.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter ( à résoudre sans fusion).
10. Routage public leads (en cours de durcissement fail-closed).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented et branches d'intégration).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-10 16:08 (ce cycle)** : Audit complet actualisé. SHA main 44a1286d... Structure API (11 routers), dépendances exactes, PR #4 dirty confirmée, évolutions #81/#82 intégrées, code scanning aucun alert. Comparaison à audit 2026-12-06. Document mis à jour. Aucune modification métier destructive. PR #4 vérifiée intacte (conflits notés).
- **2026-12-06 17:07** : Audit précédent. Migrations 0029, CI verte. Issue #74 ouverte.
- Cycles antérieurs : progression sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
