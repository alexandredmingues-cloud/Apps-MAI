# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-12 23:05 CET  
**SHA main de référence :** `2834c5482f55374de056c6ee0540dfe22a5e70b8`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0029 sur main, 45 versions ; jusqu'à 0039 sur branches) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `2834c548`. PR #85 ouverte (draft) empilée sur #82 : corrections DVF honnêteté (rejet id_mutation manquant, distance inconnue non inventée), sonde readiness `/api/v1/health/ready` (database, migrations, persistence, RLS), RBAC unique anti-escalade, suppression moderation_note public. Tests : 507 passed / 9 skipped sur PG16. CI PR #85 verte (backend, frontend, Playwright). PR #82 et #81 toujours ouvertes. Issue #74 ouverte. PR #4 Flutter intacte. Aucune fusion ni déploiement.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » tant que preuves E2E multi-agences complètes, tests de charge, restauration sauvegardes et Android Release signés ne sont pas démontrés. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. moderation_note retiré des réponses publiques (PR #85). |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel (amélioré) | Honneteté renforcée (PR #85) : pas de données inventées, provenance, distances inconnues gérées. Synchronisation live non prouvée (source externe). |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | FORCE RLS, runtime_guard, tests isolation croiseée (PR #85). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans PR #82 + #85 : opt-in, file neutre, rate limit, attribution admin, readiness probe. |
| Health / Readiness probe | Fonctionnel (sur PR #85) | GET /api/v1/health/ready distingue config/connexion/migrations/persistence/stockage/RLS. |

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
- `/api/v1/health/ready` (nouveau sur #85)

Statut : code présent, tests unitaires/API partiels, isolation multi-agences renforcée sur branches.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL jusqu'à 0029 sur main. Sur branches : jusqu'à 0039 (neutral lead assign).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests avec PG16, frontend typecheck/lint/build, Android unit, Firestore rules).
- Statut CI main : verte. CI PR #85 : verte (backend PG, frontend, Playwright).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot).

## 7. Branches et PRs

- Nombreuses PRs ouvertes, majoritairement draft (chaîne #58 → #64 → #75 → #81 → #82 → #85).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés.
- Actives notables : #85 (audit bêta DVF/readiness/RBAC), #82 (public leads), #81 (bêta web), etc.
- Branches docs/master-progress-* multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : sur PR #85, 507 passed / 9 skipped (PG16 + RLS isolation).
- Frontend : lint/typecheck/build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : à surveiller.
- Playwright E2E : verts sur branches récentes.
- Manquants / partiels : tests de charge, sécurité multi-agences complets en prod-like, restauration backups, Flutter, non-régression exhaustive, Android release, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcé sur #85.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter ( à résoudre sans fusion).
10. Synchronisation DVF live non prouvée (source externe).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF live, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-12 23:05 (ce cycle)** : Audit actualisé. SHA main `2834c548`. PR #85 (draft) apporte honneteté DVF, readiness probe, RBAC unique, privacy marketplace. Tests 507/9 skipped sur PG16. CI verte. Comparaison à cycle 2026-12-11 : progression significative sur branches de sécurisation/bêta. Document mis à jour. Aucune modification métier destructive. PR #4 intacte.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte. Comparaison à cycle 2026-12-10 / 2026-12-06 : progression sur branches, main stable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte. Comparaison à audits précédents (notamment 15:10 CET). Document mis à jour. Aucune modification métier destructive. PR #4 vérifiée intacte (conflits notés). Open issues et PRs listées.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- **2026-12-04 20:05** : Cycles précédents ont mis à jour le registre (non encore fusionné sur main).
- Comparaison : Progression continue sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
