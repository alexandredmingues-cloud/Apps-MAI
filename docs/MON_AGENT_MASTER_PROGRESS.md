# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2027-01-01 14:10 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (figé depuis 2026-12-17)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée et intouchée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Travail sur branche dédiée.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à `0039_neutral_lead_assign` sur main selon AGENTS.md) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée, intouchée depuis 2026-11-29 — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés.

**Évolution depuis audit précédent (2026-12-11 sur main plus ancien) :** Main figé à `03c5933` depuis le 17 décembre 2026. Activité intense sur branches documentaires `docs/all-hands-*` et `verify/*` avec cycles de vérification autonomes (OpenHands) produisant des dizaines de PR brouillons de documentation. Environ 92 PR ouvertes (majoritairement drafts). Issues ouvertes notables : #74 (certification CI PostgreSQL/RLS/ARQ/Firebase), #87 (All Hands multi-agents), #93 (plan fiabilisation site web). CI sur main dernière exécution 2026-12-17 : backend/frontend/Firestore verts, Android échecs B-003 (mismatch secret FIREBASE_EXPECTED_PROJECT_ID). Stack RLS en renforcement sur branches (ex. #128 A-33/A-35 démotion, A-37 policies sans porte de rôle, etc.). Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes, Android Release signés et isolation tenant exhaustive non démontrées de manière reproductible sur le SHA main actuel. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus sur main)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires présents. Isolation tenant sous audit continu sur branches. Non vérifié E2E multi-agences complet sur main. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS jusqu'à 0039 sur main. Nombreuses PRs sécurité ouvertes (#128 et suivantes pour révocation démotion, A-37, etc.). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft intouchée. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented et Release bloqués par B-003 (secret Firebase project_id). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches et tests CI. |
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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer sur main.

## 4. Modèles de données & Migrations

- PostgreSQL : tête `0039_neutral_lead_assign` sur main (AGENTS.md). Nombreuses migrations RLS de durcissement sur branches (0040+ pour démotion, etc.).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes. Issue #74 cible certification complète (vierge, upgrade, rôles, ARQ restart). Non toutes validées de manière indépendante sur base vierge récente.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests PostgreSQL, frontend typecheck/lint/build, Android unit + release guard, Firestore rules). `web-crm-validation.yml` pour CRM.
- Statut CI main : dernier run 2026-12-17 success pour backend/frontend/Firestore ; Android échecs B-003 persistants (secret FIREBASE_EXPECTED_PROJECT_ID vide ou mismatch `gen-lang-client-0330245181`). Vercel/Supabase previews limités.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée. Pas d'alertes code scanning détectées (404 no analysis).

## 7. Branches et PRs

- ~92 PRs ouvertes, majoritairement draft (cycles de vérification documentaire all-hands, sécurité RLS, etc.).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE** (updated_at 2026-11-29). Branch: migration/flutter-multiplatform-2026-11.
- Actives notables : stack sécurité RLS (#128 et suivantes), #86 (docs all-hands), #93 (backlog web), #74 (certification).
- Nombreuses branches `docs/master-progress-*` et `verify/cycle-*` pour audits continus.
- main non protégé (B-002 : protected:false, /protection 403, rulesets []).
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main et branches récentes, ex. 556 tests OK skipped=11).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented / Release : échecs B-003 récurrents.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences exhaustifs, restauration backups, Flutter, non-régression exhaustive, ARQ restart réel complet, certification #74.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours, anomalies A-37 et similaires ouvertes.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning (B-001, B-003).
4. Échecs CI Android récurrents (B-003) et absence de protection main (B-002).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Boucle documentaire excessive (A-52 : pas de CI sur verify/**) diluant le focus produit.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe (finaliser stack RLS sur branches, tester isolation A/B).
3. Stabiliser CI (résoudre B-003 Firebase secrets, protéger main B-002).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents) sur branches web.
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle, en évitant la prolifération de PR documentaires concurrentes.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2027-01-01 14:10 (ce cycle)** : Audit complet actualisé. SHA main `03c5933` figé depuis 2026-12-17. ~92 PR open (drafts, forte activité vérification all-hands). CI main dernier run Dec 17 avec B-003 persistant. Migrations tête 0039. PR #4 vérifiée intacte. Issues #74/#87/#93 ouvertes. Comparaison à cycle 2026-12-11 : main avancée puis figée, activité déplacée sur branches sécurité et docs. Document mis à jour sur branche dédiée. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
