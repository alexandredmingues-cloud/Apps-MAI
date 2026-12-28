# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-28 16:32 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (commit `fix(backend): la télémétrie Sentry ne peut plus empêcher le démarrage de l API (B-008)`, ~11 jours sans mouvement sur main)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (dirty/CONFLICTING), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient. 54 fichiers Kotlin. Conservé intégralement.
- **Backend SaaS** : FastAPI + PostgreSQL (RLS, migrations **0001 à 0039_neutral_lead_assign** sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet. Tests : ~47 fichiers de tests backend.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK. Scripts lint/typecheck/build/e2e présents.
- **Flutter** : Migration préparée sur **PR #4** (ouverte, **draft**, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Base ancienne (`341a4816`), mergeable_state=`dirty`. Kotlin/Firebase/Room conservés. Aucun Flutter sur main.

**Évolution depuis audit précédent (registre sur main daté 2026-12-11, SHA `44a1286`) :**  
Main avancé à `03c5933` (B-008 Sentry non bloquant au démarrage). Migrations main à **0039**. ~80 PRs ouvertes / ~78 brouillons (stack RLS/sécurité jusqu'à **0045** sur branches empilées, A-44 budget IA quotidien, etc.). All Hands actif (cycles 00-120+ documentaires). Production API en repli mémoire sans base/RLS (B-001). CI backend/frontend verts sur branches récentes ; Android instrumented rouge permanente (B-003). Main non protégée (B-002). PR #4 intacte (draft, dirty). Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés non démontrés de manière reproductible sur main. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests (firebase exchange, timing, role escalation). Isolation tenant renforcée sur branches (004x). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés (0030), matching, leads publics neutres (0038/0039). Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | portfolio_router présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs + legal_agents_router. Budget quotidien opposable en cours de durcissement (A-44 / 0045 sur PR draft). Mémoire contrôlée, protection données, gestion coûts à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services + price_index_router. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur + tests contrat. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents (Android + backend). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore (993 lignes). Migrations RLS jusqu'à 0039 sur main, 0045+ sur branches. PRs sécurité ouvertes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (dirty). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts (workflow monty-ci). Instrumented rouge permanente (B-003). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. Production en mode mémoire (B-001). |
| Public leads / Neutral queue | Partiellement fonctionnel (sur main) | 0038/0039 présents sur main. |

## 3. API et routes principales (FastAPI v1)

Routers présents : auth (via deps), crm, billing, marketplace, portfolio, monty-ai, notaries-rnic, news, price-index, mobile-releases, interconnect, legal-agents.

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer en production.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL **0001 à 0039_neutral_lead_assign** sur main (tête confirmée).
- Sur branches empilées : jusqu'à 0045 (agent daily spend RPC, etc.).
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé. Production en repli mémoire. Issue certification toujours ouverte.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests PostgreSQL 16 + RLS monty_app, frontend lint/typecheck/build, Android unit + release guard), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : backend/frontend verts sur branches récentes ; Android instrumented rouge permanente. Vercel/Supabase previews partiels.

## 6. Dépendances

- Backend : FastAPI 0.168.0, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, Sentry 2.78.0, etc. (requirements.txt).
- Frontend : Next ^15.5.29, React ^19.0.0, ESLint ^9.39.5, Playwright ^1.65.2.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~80 PRs ouvertes, majoritairement draft (All Hands cycles documentaires + stack sécurité RLS 004x).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state=`dirty`. Branch: migration/flutter-multiplatform-2026-11.
- Actives notables : stack A-43/A-44 (identité membership + budget IA quotidien), PRs all-hands 00-120+, docs master-progress multiples.
- Branches docs/master-progress-* et agent/* nombreuses.
- Aucune fusion ni suppression effectuée. Main non protégée (B-002).

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main et branches récentes, ex. 690 tests sur branches avec PostgreSQL réel + monty_app).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : rouge permanente (B-003).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets en production, restauration backups, Flutter, non-régression exhaustive, Android release signé, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Production API en repli mémoire sans base/RLS (B-001) — isolation multi-agences non effective en prod.
2. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours sur branches non fusionnées.
3. Stripe webhooks (signature, idempotence, isolation).
4. Secrets / configuration production / Supabase RLS provisioning.
5. Échecs CI Android instrumented récurrents (B-003).
6. Main non protégée (B-002) + nombreuses branches/PRs draft.
7. Absence de preuves complètes de non-régression et restauration.
8. Dépendances vulnérables potentielles.
9. Protection données IA / mémoire / coûts (A-44 en cours).
10. Conflits sur PR #4 Flutter (à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (résoudre B-001 production memory mode) et Stripe.
3. Stabiliser CI (surtout Android instrumented B-003).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-28 16:32 (ce cycle)** : Audit complet actualisé indépendant sur clone de main `03c5933`. Migrations main confirmées à 0039. ~80 PRs open / majoritairement draft (stack jusqu'à 0045, All Hands 00-120+). Production en mode mémoire (B-001). CI backend/frontend verts, Android rouge (B-003). PR #4 vérifiée intacte (draft, dirty). Comparaison au registre précédent (2026-12-11 / SHA 44a1286) : main avancé, migrations +10, PRs stackées sécurité, blocages production/Android persistants. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent sur main `44a1286`. Migrations à 0029. 42 PRs open.
- Cycles antérieurs documentés dans le registre.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
