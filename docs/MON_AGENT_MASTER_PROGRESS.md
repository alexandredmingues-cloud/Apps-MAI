# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-08 21:05 CET  
**SHA main de référence :** `44a1286d020ec2e699366ec5687126d5311b35b8`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0029 sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING (base main divergée).

**Évolution depuis audit précédent (2026-12-06 17:07 CET) :** Main avancée à `44a1286d` via fusion PR #80 (docs uniquement, 2026-12-07). Nouvelle PR draft #81 ouverte (validation bêta web : tests RLS, E2E Playwright 12/12 revendiqués, empilée sur infra/coolify-migration). Issue #29 (vérification quotidienne agents) mise à jour le 2026-12-08 notant dérive continue de main (+55 commits vs référence verrouillée). PR #4 intacte. Nombreuses PRs draft ouvertes (~25+). Aucune fusion métier ni déploiement production effectué dans ce cycle.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences, tests de charge, restauration sauvegardes et Android Release signés toujours manquantes. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit (PRs #63, #56, #81). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré (PR #64/#81). Tests unitaires + API + Playwright revendiqués OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent (confirmé dans /api/v1). Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente (monty_ai_router). Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents (Android + backend). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours (PR #63/#81). |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0029. PRs sécurité ouvertes (#63, #81). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts (monty-ci.yml). Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes (PR #64/#81). |

## 3. API et routes principales (FastAPI v1)

Confirmées par listing répertoire monty-saas/backend/app/api/v1/ :

- `/api/v1/auth/*` (via router)
- `/api/v1/crm/*` (crm_router.py)
- `/api/v1/billing/*` (billing_router.py)
- `/api/v1/marketplace/*` (marketplace_router.py)
- `/api/v1/portfolio/*` (portfolio_router.py)
- `/api/v1/monty-ai/*` (monty_ai_router.py)
- `/api/v1/notaries-rnic/*` (notaries_rnic_router.py)
- `/api/v1/news/*` (news_router.py)
- `/api/v1/price-index/*` (price_index_router.py)
- `/api/v1/mobile-releases/*` (mobile_releases_router.py)
- `/api/v1/interconnect/*` (interconnect_router.py)
- `/api/v1/legal-agents/*` (legal_agents_router.py)

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL jusqu'à 0029 sur main (0001 initial multi-tenant RLS → 0029 DVF geospatial, signed context, role hardening, etc.). 45 fichiers de versions.
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js). Workflow monty-ci.yml exécute npm test.
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé sur certaines PRs. Non toutes validées sur base vierge + production-like. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests avec Postgres 16, frontend typecheck/lint/build, Android unit JVM, Firestore rules). Autres workflows présents (web-crm-validation, android-instrumented, flutter-multiplatform, etc.).
- Statut CI main : verte pour Monty CI sur tip récent. Android instrumented souvent rouge. Vercel quota limité.

## 6. Dépendances

- Backend : FastAPI 0.115.6, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- Nombreuses PRs ouvertes, majoritairement draft (~25+ listées).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Tête `aed6a5501b63` sur `migration/flutter-multiplatform-2026-11`. Conflits avec main notés (mergeable_state dirty).
- Actives notables : #81 (validation bêta web RLS/E2E, draft), #75 (Coolify prep), #64 (CRM web), #63 (isolation tenant), #60 (Supabase RLS secrets), #58 (intégration), #56/#54 sécurité, #77/#78 UX/CI brand, #69 revue PR64, etc.
- PR #80 fusionnée (docs progress). PR #24 historiquement fusionnée (notée dans issue #29).
- Branches docs/master-progress-* multiples pour audits continus.
- Aucune fusion ni suppression effectuée dans ce cycle.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main et branches récentes ; PR #81 revendique 496 tests, 488 réussis).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : à surveiller.
- Playwright E2E : verts sur branches CRM (7-12 tests revendiqués sur #64/#81).
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter, non-régression exhaustive, Android release, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (PRs #63, #81).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents et sur branches d'intégration.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter (à résoudre sans fusion).
10. Dérive continue de main vs référence verrouillée (issue #29).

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

- **2026-12-08 21:05 (ce cycle)** : Audit complet actualisé. Main à `44a1286d` (post PR #80 docs). Nouvelle PR #81 draft (bêta web). API routes confirmées. Issue #29 mise à jour (dérive main). Comparaison à audit 2026-12-06. Document mis à jour. Aucune modification métier destructive. PR #4 vérifiée intacte (conflits notés). Open issues et PRs listées.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- **2026-12-04 20:05** : Cycles précédents ont mis à jour le registre (non encore fusionné sur main).
- Comparaison : Progression continue sur branches, main avancée par docs. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
