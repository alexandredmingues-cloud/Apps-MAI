# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2027-01-01 15:15 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (gelé depuis 2026-12-17)  
**Agent :** Grok 4.7 (cycle autonome)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS + Redis + Stripe + Monty AI Core + DPE ADEME + DVF + stockage objet. Fail-fast production, vérification rôle runtime.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n.
- **Flutter** : Préparation sur PR #4 (ouverte, draft, CONFLICTING probable) + PR empilées #27 / #51. Kotlin/Firebase/Room conservés. Parité métier non démontrée.

**Comparaison à audit précédent (2026-12-11) :** Main stable et non mise à jour depuis le 17 décembre 2026. Activité intense sur branches documentaires `docs/all-hands-*` et `verify/*` (cycles de vérification par agents All Hands). Nombreuses PR draft ouvertes (principalement documentation). Issue #87 (configuration 13 agents + 24/7) et #93 (backlog site web P0-P3) toujours actives. CI Monty CI verte sur derniers runs de la branche docs (Jan 1). Android instrumented souvent court. Aucune fusion effectuée.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration backups, Android Release signés et parité Flutter absents. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré sur branches. Tests unitaires + API + Playwright OK sur branches. Relances / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Mémoire contrôlée, protection données, gestion coûts à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS. PRs sécurité ouvertes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits). PR #27/#51 empilées. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented à finaliser. Release dépend de secrets. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans PRs précédentes. |

## 3. API et routes principales (FastAPI v1)

Routes sous `/api/v1/` : auth, crm, billing, marketplace, portfolio, monty-ai, notaries-rnic, news, price-index, mobile-releases, interconnect, legal-agents, etc.

Statut : code présent sur main, tests unitaires/API partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations Alembic sur main jusqu'à au moins 0012 (et au-delà selon AGENTS.md historique). Tête exacte à confirmer par `alembic heads` sur clone.
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like en continu. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests PostgreSQL, frontend lint/typecheck/build, Android unit + release guard, Firestore rules). `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : dernier run Dec 17 (Monty CI). Activité récente sur branches docs (CI verte).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer régulièrement : vulnérabilités (pip-audit, npm audit, Dependabot).

## 7. Branches et PRs

- Nombreuses PR ouvertes (draft), majoritairement documentation All Hands / verify cycles.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits notés.
- PR empilées Flutter : #27, #51.
- Branches docs/master-progress-* et verify/* multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main historique et branches récentes, centaines de tests).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : à surveiller.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter parité, non-régression exhaustive, Android release signé, ARQ restart réel.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Protection de `main` (protected: false selon rapports récents).
9. Conflits sur PR #4 Flutter.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74, #93).
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source uniquement si bénéfice réel.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2027-01-01 15:15 (ce cycle)** : Audit actualisé. Main gelée à `03c5933` depuis 2026-12-17. Activité documentaire intense sur All Hands. PR #4 intacte. Issues #87/#93 ouvertes. CI récente verte sur branches docs. Document mis à jour. Aucune modification métier.
- **2026-12-11 14:15** : Audit précédent. SHA main `44a1286`. 42 PRs open. PR #4 CONFLICTING.
- Comparaison : Main stable, progression documentaire continue, Flutter préservée. Aucun progrès « 100 % ».

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
