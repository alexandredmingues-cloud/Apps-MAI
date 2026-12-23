# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-23 12:06 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16/17 + RLS (migrations jusqu'à 0039 sur branches, tête `0039_neutral_lead_assign`) + Redis + Stripe + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public + APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : CONFLICTING avec main. PR #27 empilée.

**Évolution depuis audit précédent (matin du 2026-12-23 / 2026-12-11) :** Main stable à SHA `03c5933` (dernier push ~2026-12-17). CI main **en échec** sur derniers runs (Monty CI + Android Instrumented). Pile de PRs draft RLS active et testée (#119 → #120 → #123 → #124 → #126 → #127). Tests backend jusqu'à 621 OK sur branches avec PostgreSQL 17. PR #4 Flutter intacte. Aucune fusion ni déploiement effectué.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Preuves RLS renforcées sur branches non fusionnées. CI main rouge. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Isolation tenant sous audit intensif (PRs RLS). |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Persistance PostgreSQL démontrée sur branches. E2E navigateur partiels. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | RLS en place. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Dette RLS intra-agence notée sur tables monty_ai_* (filtre app-level seulement). |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Correctifs 401 publics en PR #125 (draft). |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Sondes RLS détaillées (PRs #119-#127). Dette intra-agence mesurée. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING). Parité non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts. Instrumented en échec sur main. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée. |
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

Statut : code présent, tests partiels, isolation multi-agences en cours de preuve.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à 0039 (`0039_neutral_lead_assign`) sur branches actives. Main à SHA `03c5933`.
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : sondes RLS actives sur branches (agency, user-scoped, mixed). Dette mesurée sur monty_ai_* tables.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend.
- Workflows : monty-ci.yml, android-instrumented.yml, web-crm-validation.yml, flutter-multiplatform.yml.
- Statut CI main : **échec** sur derniers runs (2026-12-17, run ~49939970671 Monty CI + Instrumented). Branches RLS : verte (ex. 621 tests OK).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
- À auditer : vulns (pip-audit, npm audit, Dependabot).

## 7. Branches et PRs

- Nombreuses PRs ouvertes (draft), notamment pile RLS : #119 → #120 → #123 → #124 → #126 → #127 (sondes agency+user scope, dette A-26/A-28 mesurée).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main.
- Autres notables : #125 (fix 401 RNIC public), #114 (auth Bearer invalide), #113 (readiness 503), etc.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : jusqu'à 621 tests OK (skipped=19) sur branches RLS avec PostgreSQL 17.12 local / 16 CI.
- Frontend : typecheck/lint/build verts sur branches récentes. Playwright 26 passed.
- Firestore rules : tests emulator.
- Android unit : verts. Instrumented : **échec récurrent sur main**.
- Sondes RLS : 25/25 + mutations détectées sur #127.
- Manquants : charge, restauration backups, Flutter parité, Android release signé, E2E multi-agences complets.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase) — renforcement actif, dette intra-agence sur monty_ai_* mesurée (filtre app-level seulement, A-28 à traiter par migration dédiée).
2. Stripe webhooks.
3. Secrets / config production.
4. Échecs CI Android instrumented + Monty CI sur main.
5. Preuves non-régression et restauration.
6. Dépendances vulnérables.
7. Protection données IA / mémoire.
8. Conflits PR #4 Flutter.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (adresser dette A-28 sur monty_ai_* via migration dédiée + revue).
3. Stabiliser CI main (diagnostiquer échecs Android instrumented / Monty CI depuis 2026-12-17).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-23 12:06 (ce cycle)** : Audit actualisé. SHA main `03c5933`. CI main confirmée en échec (runs 2026-12-17). Pile RLS (#119-#127) active avec tests 621 OK et sondes détaillées (dette intra-agence mesurée). PR #4 intacte. Comparaison à cycle matin : précision sur CI rouge. Document mis à jour. Aucune modification métier destructive.
- **2026-12-23 09:07** : Audit précédent du jour. SHA `03c5933`. Pile RLS active. CI mentionnée verte sur branches.
- **2026-12-11 14:15** : Audit antérieur. SHA `44a1286`. 42 PRs. CI verte. PR #4 intacte.
- **2026-12-06** : Cycles antérieurs.
- Comparaison : Progression continue sur branches sécurité/RLS. Flutter #4 préservée. Main CI rouge. Aucun 100 % déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
