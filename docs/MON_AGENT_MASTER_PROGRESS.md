# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-19 12:15 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Kotlin/Firebase/Room conservés.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL (RLS, migrations jusqu'à 0039_neutral_lead_assign) + Redis + Stripe + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : draft, conflits possibles avec main.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c59332` (fix Sentry B-008). Nombreuses PRs draft ouvertes (sécurité RLS #119/#120, auth, docs all-hands cycles). CI Monty CI sur main en échec récurrent à cause du job Android Instrumented (B-003 : secret Firebase google-services.json mismatch project_id). Backend tests verts sur branches (jusqu'à 566 tests). Activité multi-agents intensive sur docs et sécurité. PR #4 intacte.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration sauvegardes et Android Release signés manquantes. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant renforcée (PRs récentes). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching. Tests unitaires + API + Playwright sur branches. Relances auto / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Garde-fous à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS jusqu'à 0039. Inventaire exhaustif en PR #119/#120. Tests détectant policies permissives corrigés. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (non fusionnée). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unit tests verts. Instrumented échoue sur secret Firebase (B-003, 25+ runs). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches. |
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

Statut : code présent, tests partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à `0039_neutral_public_lead_assignment` (tête actuelle selon AGENTS.md et tree).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. Inventaire RLS exhaustif en cours (PR #119).

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (tri-platform), `android-instrumented.yml` (souvent failure), `web-crm-validation.yml` (success sur branches), `flutter-multiplatform.yml`, `monty-audit.yml`, etc.
- Statut CI main : Monty CI failure dû à Android (B-003). Backend/frontend verts hors cela.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI/Sentry, etc. (requirements.txt + requirements-dev.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit). Épingles récentes (Sentry).

## 7. Branches et PRs

- Nombreuses PRs ouvertes, majoritairement draft (docs all-hands cycles 00-xx, sécurité).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Branch migration/flutter-multiplatform-2026-11. PR #27 empilée.
- Actives notables : #120 (détection policy RLS permissive), #119 (inventaire RLS exhaustif + script rôles), #114 (auth Bearer invalide), #113 (readiness 503), #98 (diagnostic CI Firebase), etc.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : jusqu'à 566 tests OK sur branches récentes (PostgreSQL réel, skipped ~19-173 selon config).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : failure récurrent (secret Firebase project_id mismatch, exit 4).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter, non-régression exhaustive, Android release signé, ARQ restart réel.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement actif (inventaire, assertions corrigées).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase CI (B-003).
4. Échecs CI Android instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels (script rôles aligné en PR #119).
9. Conflits potentiels sur PR #4 Flutter (préservée).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented B-003 : secret Firebase à aligner sans exposer).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Documenter blocages (secrets externes, interventions humaines).

## 11. Historique des notes

- **2026-12-19 12:15 (ce cycle)** : Audit complet actualisé. SHA main `03c59332`. Migrations tête 0039. CI main failure Android (B-003). PRs #119/#120 renforcent RLS (inventaire 50 tables, détection policy permissive). Multi-agents docs actifs. PR #4 vérifiée intacte (draft). Comparaison à cycle 2026-12-11 : progression sécurité sur branches, main stable hors CI Android. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. 42 PRs open. PR #4 CONFLICTING.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
