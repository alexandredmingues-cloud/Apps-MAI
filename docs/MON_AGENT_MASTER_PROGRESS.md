# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-15 13:10 CET  
**SHA main de référence :** `f623fbc492695126d31f04723c5c4bef33f515d2`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à **0039_neutral_lead_assign** sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING.

**Évolution depuis audit précédent (2026-12-14 / PR #104 et cycle 09:15) :** Main stable à SHA `f623fbc`. Migrations tête unique 0039 confirmée (fichiers 0001–0039 présents). ~50 PRs ouvertes (majoritairement draft). CI récurrente en échec sur Android Instrumented Tests et Monty CI (Tri-Platform) pour les PRs récentes (#98, #86, #105, #104, #103…) principalement liée à la configuration Firebase (project_id / secrets GOOGLE_SERVICES_JSON_BASE64 / FIREBASE_EXPECTED_PROJECT_ID). Web CRM Validation parfois verte. Issue #74 (certification CI PostgreSQL/RLS/ARQ/Firebase) toujours ouverte. PR #4 intacte.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 %. CI rouge empêche des preuves de non-régression complètes sur main pour Android.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel / En renforcement | Code + tests. PRs #100 (cap role membership), #101 (fail-closed revalidation), #105 (suppression résolveur mort). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents (IGN). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel / En renforcement | PR #103 (revalidation tenant avant palier RNIC gratuit). |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039. PRs sécurité ouvertes (#100, #101, #103, #105). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unit tests verts (stub). Instrumented + config réelle en échec récurrent (Firebase). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches et main récent. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (opt-in, file neutre, rate limit). |

## 3. API et routes principales (FastAPI v1)

Confirmées par code (router.py et sous-routers) :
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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer sur CI verte.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à **0039_neutral_public_lead_assignment** sur main. Tête unique confirmée (fichiers 0001–0039 présents).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales (AcquereurEntity etc.).
- Statut : migrations présentes. Certification complète (base vierge, grants RLS, ARQ restart) ciblée par issue #74 (ouverte, non certifiée).

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, urbanisme, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub actifs : monty-ci.yml (Tri-Platform), android-instrumented.yml, web-crm-validation.yml, + autres (Flutter, Android Beta APK, Grok Code Audit, Monty Audit).
- **Statut CI (2026-12-15) :** Android Instrumented et Monty CI en échec récurrent sur PRs récentes (Firebase project_id / secrets). Web CRM Validation souvent success. Backend/Frontend/Firestore rules verts quand le job passe.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). PRs de upgrade présentes (#89).

## 7. Branches et PRs

- ~50 PRs ouvertes, majoritairement draft (liste partielle : #105, #104, #103, #102, #101, #100, #99, #98, #97, #96, #94, #92, #91, #90, #89, #86…).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés.
- Aucune fusion ni suppression effectuée dans ce cycle.

## 8. Tests et résultats

- Backend : unittest + pytest (verts sur jobs success).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts avec stub, **échec** avec config réelle.
- Android instrumented : échecs récurrents.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups (PR #92 draft), Flutter, non-régression exhaustive, Android release, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase expected project_id mismatch (bloque CI Android).
4. Échecs CI Android instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter ( à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. **Blocage humain : aligner secrets GitHub Actions `FIREBASE_EXPECTED_PROJECT_ID` / `GOOGLE_SERVICES_JSON_BASE64` pour débloquer CI Android.** Documenté dans PRs #97/#98.
3. Sécuriser isolation multi-agences et Stripe.
4. Stabiliser CI (surtout Android instrumented après secret).
5. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
6. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
7. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
8. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
9. Maintenir ce registre à chaque cycle.
10. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-15 13:10 (ce cycle)** : Audit complet actualisé. SHA main `f623fbc`. CI Android Instrumented / Monty CI **rouge** récurrent sur PRs récentes (cause principale : configuration Firebase secrets / project_id). Migrations tête 0039 confirmée. ~50 PRs draft ouvertes. PR #4 vérifiée intacte. Issue #74 ouverte. Comparaison à cycle 2026-12-14 et 09:15 : état similaire, CI toujours bloquée par secret. Document mis à jour. Aucune modification métier destructive. Blocage documenté pour intervention humaine sur secrets GitHub.
- **2026-12-15 09:15** : Audit précédent sur cette branche. SHA `f623fbc`. CI rouge notée.
- **2026-12-14 16:15** : Audit (PR #104). Même SHA, CI rouge notée.
- **2026-12-11 14:15** : SHA `44a1286`. CI verte alors.

**Blocages nécessitant intervention humaine :**
- Mise à jour des secrets GitHub Actions : `FIREBASE_EXPECTED_PROJECT_ID` doit correspondre au `project_id` du `google-services.json` encodé en `GOOGLE_SERVICES_JSON_BASE64` (observé : gen-lang-client-0330245181).
- Revue et fusion éventuelle des PRs draft de sécurité/CI (hors autonomie : aucune fusion).

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
