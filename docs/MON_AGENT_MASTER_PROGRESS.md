# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-19 10:15 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à ~0039 selon AGENTS.md sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933`. Nombreuses PRs draft d'agents (sécurité RLS, auth fail-closed, inventaires). CI backend souvent verte (ex. 566 tests OK). Android instrumented récurrentement rouge (config Firebase). Isolation multi-agences renforcée sur branches (PRs #119/#120). Issue #74 et #93 ouvertes. PR #4 Flutter intacte.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 %. Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés manquantes.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests. Correctif fail-closed sur Bearer invalide en PR #114 (draft). Isolation tenant sous audit. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL. Tests unitaires + API + Playwright sur branches. Relances auto / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Garde-fous à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS. PRs #119/#120 ajoutent inventaire exhaustif et correction grants. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented échecs Firebase. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans PRs antérieures. |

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

Statut : code présent, tests partiels, isolation multi-agences à confirmer sur main.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations Alembic nombreuses (0001 à ~0039). Tête actuelle selon AGENTS.md : `0039_neutral_lead_assign`.
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes. Certification base vierge + production-like en cours (issue #74). PRs récentes renforcent grants et RLS.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests PostgreSQL, frontend typecheck/lint/build, Android unit + release guard, Firestore rules). Autres workflows (web-crm-validation, android-instrumented).
- Statut CI main : backend/frontend souvent verts ; Android instrumented rouge récurrent (B-003 Firebase config).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot).

## 7. Branches et PRs

- Nombreuses PRs ouvertes, majoritairement draft (agents OpenHands / Grok).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits potentiels notés historiquement.
- Actives notables récentes : #119/#120 (RLS inventory + grants + assertion permissive), #114 (auth fail-closed Bearer invalide), cycles docs all-hands.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts récents, ex. Ran 566 tests OK).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : échecs récurrents.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences exhaustifs sur main, restauration backups, Flutter, non-régression exhaustive, Android release signé, ARQ restart complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (PRs #119/#120).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents (Firebase stub/config).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels (corrigés partiellement sur branches).
9. Conflits sur PR #4 Flutter (résolution sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (fusionner/valider PRs RLS après revue) et Stripe.
3. Stabiliser CI (surtout Android instrumented).
4. Corriger bugs ouverts avec tests reproductibles (priorité issues #74/#93).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-19 10:15 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. PRs sécurité récentes (#119/#120/#114) notées. CI backend verte confirmée sur branches. Android instrumented rouge. PR #4 vérifiée intacte. Comparaison à cycle 2026-12-11 : progression sur branches sécurité, main stable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. 42 PRs open.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
