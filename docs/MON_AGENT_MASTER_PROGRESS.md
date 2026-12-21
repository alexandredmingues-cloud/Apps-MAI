# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-21 09:15 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à 0039) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : CONFLICTING. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-19) :** Main avancée à SHA `03c5933`. Nombreuses PRs draft ouvertes (agents IA) sur sécurité RLS (détection policies permissives #120-#124), correctifs frontend RNIC (#125), et mises à jour de ce registre (#121, #122). CI Monty CI et Android Instrumented en échec récurrent sur main (cause documentée : mismatch secrets Firebase `GOOGLE_SERVICES_JSON_BASE64` / expected project ID / SHA1 vs `scripts/verify_firebase_config.py`). Migrations head 0039. PR #4 intacte.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 %. Intervention humaine requise pour aligner les secrets GitHub (CI rouge).

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation sous audit continu. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Persistance PostgreSQL démontrée sur branches. E2E navigateur partiels. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | RLS en place. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core | Partiellement fonctionnel | Multi-fournisseurs présent. Garde-fous à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Services présents. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC | Partiellement fonctionnel | Correctifs session 401 en cours (PR #125). |
| Documents / Copropriété / Espaces | Partiellement fonctionnel | Code Android + backend. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | PRs #119-à-#124 renforcent la détection de policies permissives (y compris conditionnées au rang). Tests évaluation PostgreSQL réelle. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING). Parité non démontrée. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unit tests impactés par config Firebase. Instrumented souvent rouge. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée. |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`
- `/api/v1/crm/*`
- `/api/v1/billing/*`
- `/api/v1/marketplace/*`
- `/api/v1/portfolio/*`
- `/api/v1/monty-ai/*`
- `/api/v1/notaries-rnic/*` / rnic
- `/api/v1/news/*`
- `/api/v1/price-index/*`
- `/api/v1/mobile-releases/*`
- `/api/v1/interconnect/*`
- `/api/v1/legal-agents/*`

Statut : code présent, tests partiels, isolation multi-agences en cours de durcissement.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à 0039 (neutral lead assign et précédentes).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes. Certification (issue #74) toujours ouverte.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend (pro + public).
- Workflows : `monty-ci.yml` (backend, frontend, Android unit, Firestore), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : échecs récents (Android unit/injection google-services + instrumented). Cause : verification Firebase config vs secrets.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, etc.
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
- Audits récents (sur branches) : npm audit clean, pas de vulns critiques notées. À reconfirmer.

## 7. Branches et PRs

- Nombreuses PRs ouvertes (50+), majoritairement draft (agents OpenHands / Grok / etc.).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. CONFLICTING avec main. Branch: migration/flutter-multiplatform-2026-11. PR #27 empilée.
- Récentes notables : #125 (RNIC public session retry on 401), #124/#123/#120 (RLS permissive policy detectors with real PG evaluation + rank seeding), #122/#121 (mises à jour registre cycle 19).
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : tests élevés sur branches (500+), y compris intégration PG + RLS.
- Frontend : typecheck/lint/build/Playwright verts sur branches récentes.
- Android : unit impactés par secrets Firebase. Instrumented à finaliser.
- Manquants : charge, restauration backups, non-régression exhaustive, Flutter parité, Android release signé complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase) — renforcements en cours via tests détection policies (y compris rank-gated).
2. Stripe webhooks.
3. Secrets / config production / alignement Firebase CI (bloquant CI verte).
4. Échecs CI Android récurrents.
5. Absence preuves complètes non-régression / restauration.
6. Dépendances.
7. Protection données IA.
8. Conflits PR #4 (sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (continuer renforcement RLS tests) et Stripe.
3. Stabiliser CI : intervention humaine pour secrets Firebase (GOOGLE_SERVICES_JSON_BASE64 + expected IDs/SHA) afin de débloquer Android unit/instrumented.
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-21 09:15 (ce cycle)** : Audit actualisé. SHA main `03c5933`. CI rouge confirmée (Firebase config verification). Nombreuses PRs draft sur sécurité RLS (détection réelle policies permissives par évaluation PG + seeding membership/rank) et frontend RNIC. PR #4 vérifiée intacte (CONFLICTING). Migrations 0039. Comparaison à cycle 2026-12-19 : progression sécurité sur branches, main stable mais CI bloquée par secrets. Document mis à jour. Aucune modification métier destructive.
- **2026-12-19** : Cycles précédents (PRs #121/#122) ont noté CI rouge et SHA `03c5933`.
- **2026-12-11** : Audit précédent (SHA `44a1286`).
- Comparaison : Progression continue sur branches (sécurité RLS), main avancée, CI bloquée. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
