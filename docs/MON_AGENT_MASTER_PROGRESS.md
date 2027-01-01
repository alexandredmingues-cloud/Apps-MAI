# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2027-01-01 23:20 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING/dirty), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0039 sur main, 65 fichiers py+sql) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : CONFLICTING (dirty). PR #27 empilée dessus.

**Évolution depuis audit précédent :** Main figée à SHA `03c5933` (dernier push ~2026-12-17). **Correction factuelle :** le dernier run Monty CI sur main (run `49939970671`) conclut **failure** — pas vert. Détail jobs : Backend success, Frontend success, Firestore rules success, Android Release guard success (build réel skipped faute de secrets release), **Android Kotlin Unit Tests failure** à l’étape « Inject real google-services.json when available » (B-003 : project_id du secret ≠ `FIREBASE_EXPECTED_PROJECT_ID`). Instrumented également en failure. 93+ PRs ouvertes (majoritairement draft). Issue #74 ouverte. PR #4 Flutter intacte.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL (0030), matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire, protection données, coûts à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services (0029). |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS jusqu’à 0039. PRs sécurité ouvertes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Défectueux récurrents (B-003) | Unit tests non exécutés sur main (échec injection google-services). Instrumented failure. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée en CI backend (RLS + rôle monty_app). |
| Public leads / Neutral queue | Partiellement fonctionnel | Migrations 0038/0039. |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`, `/crm/*`, `/billing/*`, `/marketplace/*`, `/portfolio/*`, `/monty-ai/*`, `/notaries-rnic/*`, `/news/*`, `/price-index/*`, `/mobile-releases/*`, `/interconnect/*`, `/legal-agents/*`

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations 0001 → 0039 sur main (65 fichiers py+sql).
- Firestore : règles complexes + tests emulator verts en CI.
- Room Android : entities locales.
- Issue #74 cible certification CI PostgreSQL/RLS/ARQ/Firebase.

## 5. Interfaces & Workflows

- Android Compose, Next.js, workflows `monty-ci.yml`, `android-instrumented.yml`, `web-crm-validation.yml`.
- **CI main (run 49939970671, 2026-12-17) :** Backend ✅ | Frontend ✅ | Firestore ✅ | Android Release guard ✅ (skip build) | **Android Kotlin ❌ (B-003)** | Instrumented ❌.

## 6. Dépendances

Backend / Frontend / Android standards. À auditer (pip-audit, npm audit). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~93 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state: dirty. Head `aed6a55`.
- Branches docs/master-progress-* et verify/* nombreuses.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : verts sur main (unittest + persistence/RLS).
- Frontend : typecheck + lint + build verts.
- Firestore rules : verts.
- Android unit sur main : **non exécutés** (échec avant Gradle à cause de B-003).
- Manquants : charge, sécurité multi-agences E2E, restauration backups, Flutter, non-régression exhaustive, Android release signé.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase rules + tenant context).
2. Stripe webhooks (signature, idempotence, isolation).
3. **B-003 — secrets Firebase CI** (`GOOGLE_SERVICES_JSON_BASE64` / `FIREBASE_EXPECTED_PROJECT_ID` incohérents) → bloque job Android unit sur main.
4. Secrets release manquants → pas de build Release signé en CI.
5. Protection de `main` non vérifiable (B-002).
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Conflits PR #4 Flutter (sans fusion).
9. CI absente sur branches verify/** (A-52).

## 10. Prochaines priorités (ordre strict)

1. Préserver l’existant (Kotlin, Firebase, Room, PR #4 intacte).
2. **Blocage humain B-003** : aligner `FIREBASE_EXPECTED_PROJECT_ID` avec le project_id réel du secret `GOOGLE_SERVICES_JSON_BASE64` (ou inversement). Non corrigeable sans accès secrets.
3. Sécuriser isolation multi-agences et Stripe.
4. Stabiliser CI Android (unit + instrumented) une fois B-003 résolu.
5. Corriger bugs ouverts avec tests reproductibles (issue #74).
6. Compléter stratégie de tests.
7. Améliorer CRM / immobilier / IA progressivement.
8. Recherche open-source uniquement si bénéfice réel + licence OK.
9. Maintenir ce registre à chaque cycle.

## 11. Historique des notes

- **2027-01-01 23:20 (ce cycle)** : Correction factuelle CI. Run main `49939970671` = failure (Android Kotlin B-003). Backend/Frontend/Firestore verts. PR #4 intacte. Document corrigé. Aucune modification métier.
- **2027-01-01 23:10** : Audit initial du cycle ; CI décrite à tort comme verte (erreur corrigée ci-dessus).
- **2027-01-01 20:05** : Audit PR #157.
- Comparaison : Main stable code-wise depuis 2026-12-17 ; CI Android bloquée par secret (B-003) depuis au moins cette date. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l’audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
