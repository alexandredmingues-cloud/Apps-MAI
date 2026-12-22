# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-22 10:15 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à `0039_neutral_lead_assign` sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933` (fix Sentry non-bloquant B-008). Migrations main intègrent désormais 0038/0039 (public lead routing opt-in + neutral assignment). Nombreux PRs de sécurité RLS ouvertes (stack #119-à-#126, etc.). CI backend rapportée verte sur commits récents (ex. 556 tests OK avec skips). PR #4 Flutter toujours intacte en draft.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés non démontrées de manière reproductible sur main. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant renforcée via RLS signed context. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Persistance PostgreSQL démontrée. Critères et matching présents. Kanban/relances E2E non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Garde-fous et mémoire à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Services et cache présents. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant renforcée. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS jusqu'à 0039. Nombreuses PRs de sondes RLS (permissive policies, user_id scope, etc.). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel | Unit tests OK. Instrumented et Release signés à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée via tests d'intégration. |
| Public leads / Neutral queue | Partiellement fonctionnel | Migrations 0038/0039 sur main : opt-in + attribution admin explicite. |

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

Statut : code présent, tests partiels, isolation multi-agences renforcée mais à confirmer exhaustivement.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à `0039_neutral_lead_assign` sur main.
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes et appliquées sur main. Sondes RLS actives sur branches.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests PostgreSQL, frontend lint/typecheck/build, Android unit, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : backend et frontend généralement verts ; Android instrumented à surveiller.

## 6. Dépendances

- Backend : FastAPI ~0.168, SQLAlchemy 2.0.36, etc. (requirements.txt).
- Frontend : Next ^15.5.29, React 19, ESLint 9.
- Android : Compose, Room, Firebase.
- À auditer : pip-audit / npm audit (non bloquant dans certains workflows).

## 7. Branches et PRs

- Nombreuses PRs ouvertes (majoritairement draft), dont stack de sécurité RLS (#123-à-#126 et antérieures).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits potentiels avec main.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest/pytest avec PostgreSQL réel (rapports récents ~556 tests OK avec skips).
- Frontend : lint (eslint --max-warnings 0), typecheck, build.
- Firestore rules : tests emulator.
- Android unit : verts. Instrumented : à confirmer.
- Playwright E2E : présents sur branches.
- Manquants / partiels : tests de charge, restauration backups, Flutter parité, non-régression exhaustive, Android release signé.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules) — sondes et correctifs en cours sur branches.
2. Stripe webhooks (signature, idempotence).
3. Secrets / configuration production.
4. Échecs CI Android instrumented potentiels.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Conflits sur PR #4 Flutter (résolution sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (continuer sondes RLS, Firebase rules).
3. Stabiliser CI (Android instrumented, lint frontend).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests (sécurité multi-agences, E2E, Android, Flutter, restauration).
6. Améliorer CRM et immobilier (estimation, documents).
7. Recherche open-source uniquement si bénéfice réel.
8. Maintenir ce registre à chaque cycle.

## 11. Historique des notes

- **2026-12-22 10:15 (ce cycle)** : Audit actualisé sur main `03c5933`. Migrations à 0039 intégrées. Stack RLS avancée sur branches. PR #4 intacte. Comparaison à 2026-12-11 : progression main (Sentry, leads neutres) et sécurité. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent (SHA `44a1286`).
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
