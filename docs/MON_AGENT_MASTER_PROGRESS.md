# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-29 21:05 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (gelé depuis le 17 décembre 2026)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à **0039** sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés.

**Évolution depuis audit précédent (2026-12-11) :**  
Main figée à `03c5933` depuis 12 jours. Nombre de PR ouvertes passé de ~42 à ~83 (majoritairement drafts). Travail intensif sur branches de sécurité (RLS jusqu’à 0045, A-33/A-35/A-43/A-44/A-49). CI sur main dégradée (Monty CI + Android Instrumented en échec). Web CRM Validation souvent verte sur branches de feature. Issue #74 (certification) toujours ouverte. PR #4 intacte.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 %. Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés non démontrées de manière reproductible sur main.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant renforcée sur branches (RLS 0040+). Non vérifié E2E multi-agences complet sur main. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Travaux A-43/A-44 sur branches (identité, plafond quotidien fail-closed). Mémoire contrôlée, protection données, gestion coûts à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées (993 lignes). Migrations RLS jusqu’à 0039 sur main, 0040+ sur branches. PRs sécurité nombreuses. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unit tests verts. Instrumented en échec permanent sur main. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (opt-in, file neutre, rate limit). |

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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer sur main.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL jusqu’à **0039** sur main.
- Sur branches : jusqu’à 0045 (agent daily spend, persisted role, etc.).
- Firestore : règles complexes (993 lignes) + tests (firestore.test.js).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes. Issue #74 cible certification complète (CI PostgreSQL, RLS, Firebase, ARQ).

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows GitHub : `monty-ci.yml`, `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : **Monty CI et Android Instrumented en échec** sur le tip `03c5933`. Web CRM Validation souvent success sur branches de feature récentes.

## 6. Dépendances

- Backend : FastAPI 0.168.0, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, Sentry-sdk 2.78.0, etc.
- Frontend : Next 15.5+, React 19, ESLint (lint strict).
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~83 PR ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**.
- Actives notables récentes : #147 (A-49 CI path), #145/#142 (A-44 coûts IA), #128 (A-33/A-35 RLS), nombreuses docs/all-hands.
- Branches docs/master-progress-* multiples pour audits continus.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest (verts sur branches récentes, ex. 690+ tests).
- Frontend : typecheck + lint + build verts sur branches.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : **échec récurrent sur main**.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets sur main, restauration backups, Flutter, non-régression exhaustive, Android release, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement avancé sur branches, non intégré sur main.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production.
4. Échecs CI Android instrumented récurrents sur main.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts (travaux A-44 en cours).
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Main gelée avec CI rouge.

## 10. Prochaines priorités (ordre strict)

1. Préserver l’existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented sur main).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Ne pas fusionner sans preuves et revues indépendantes.

## 11. Historique des notes

- **2026-12-29 21:05 (ce cycle)** : Audit complet actualisé. SHA main `03c5933` (gelé). ~83 PR open (drafts). Migrations main à 0039 (branches à 0045). CI main rouge (Monty CI + Android Instrumented). PR #4 vérifiée intacte. Comparaison à cycle 2026-12-11 : progression massive sur branches de sécurité, main stable mais CI dégradée. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA main `44a1286`. 42 PRs. CI verte à l’époque.
- Cycles antérieurs : voir historique précédent.

---

*Document vivant. Chaque cycle compare à l’audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
