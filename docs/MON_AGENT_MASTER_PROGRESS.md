# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-27 14:20 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (2026-12-17, fix Sentry B-008)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Travail sur branche dédiée.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations nombreuses ; tête variable, 0044 sur PR #133) + Redis + Stripe + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Kotlin/Firebase/Room conservés.

**Évolution depuis audit précédent (2026-12-11 et cycle 12:05 aujourd'hui) :** Main à SHA `03c5933`. Activité récente intense sur branches docs/all-hands-* avec cycles de vérification indépendante (00-107 à 00-110), corrections d'exactitude de compteurs et horodatages dans registres. PR #133 (draft) : correctif RLS A-43, migration 0044 exigeant `monty_persisted_role() IS NOT NULL` sur branche d'identité Monty AI pour empêcher accès post-SUSPENDED. ~70+ PRs ouvertes majoritairement draft. CI main stable hors Android instrumented. Aucune fusion ni déploiement.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration backups, Android Release signés non exhaustifs. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés. Tests unitaires + API + Playwright partiels. Relances / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture présente. Mémoire contrôlée à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Services présents. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code présent. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS, règles Firestore. PR #133 renforce porte d'identité Monty AI (0044). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft intacte. Parité non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts. Instrumented souvent rouges (B-003). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches. |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`
- `/api/v1/crm/*`
- `/api/v1/billing/*`
- `/api/v1/marketplace/*`
- `/api/v1/portfolio/*`
- `/api/v1/monty-ai/*`
- `/api/v1/notaries-rnic/*`
- Autres : news, price-index, mobile-releases, interconnect, legal-agents.

Statut : code présent, tests partiels, isolation à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : nombreuses migrations SQL (0001+), tête sur main ~0029-0039, branches avancées (0044 dans #133 pour identity gate).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. Certification (issue #74) en cours.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend.
- Workflows : monty-ci.yml (backend, frontend, Android unit, Firestore), web-crm-validation.yml, android-instrumented.yml.
- Statut CI main : verte pour Monty CI hors Android instrumented. Activité docs récente sans CI code.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités via pip-audit / npm audit. Aucune inventée.

## 7. Branches et PRs

- Nombreuses PRs ouvertes (~70+), majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**.
- Récentes notables : #133 (fix RLS A-43, migration 0044, draft, tests 673 OK sur CI), cycles docs #134-#137 (vérifications registres, exactitude, collisions numérotation), #87 (all-hands), #93 (plan fiabilisation site).
- Branches docs/all-hands-* et agent/* multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest/pytest verts sur CI main et branches récentes (ex. 556-673 tests).
- Frontend : typecheck/lint/build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : à surveiller (souvent échecs B-003).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences exhaustifs, restauration backups, Flutter, non-régression complète, Android release, ARQ restart complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (#133).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production.
4. Échecs CI Android instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels (issue #74).
9. Conflits potentiels sur PR #4.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (Android instrumented).
4. Corriger bugs ouverts avec tests reproductibles (priorité #74 certification).
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre à chaque cycle.
9. Auditer et prioriser PRs draft sécurité (#133 etc.).

## 11. Historique des notes

- **2026-12-27 14:20 (ce cycle)** : Audit raffiné. SHA main `03c5933`. Détails PR #133 (0044 identity gate, tests 673 OK), cycles all-hands 00-107+ (vérifications, corrections exactitude). ~70 PRs draft. PR #4 intacte. Comparaison à cycle 12:05 et 2026-12-11 : progression documentaire et sécurité RLS. Document mis à jour. Aucune modification métier destructive.
- **2026-12-27 12:05** : Cycle précédent du jour. SHA `03c5933`. Nombreuses branches docs.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. 42 PRs.
- Cycles antérieurs : progression sur branches, main stable. Flutter #4 préservée. Aucun 100 % déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
