# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-17 12:07 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0039 sur main) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933` (fusion squash PR #108 pour B-008 Sentry). Migrations tête `0039_neutral_public_lead_assignment`. CI Monty CI sur main : **failure** (Android Kotlin Unit Tests — injection google-services.json, B-003 préexistant). Backend FastAPI & PostgreSQL : success (556 tests OK, skipped=11). Frontend, Firestore, Android Release guard : success. ~51 PRs ouvertes (majoritairement draft). PR #113 (readiness probe 503, B-001) ouverte draft. PR #4 Flutter intacte. Aucune fusion ni déploiement effectué par cet agent.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 % sans preuves E2E multi-agences, charge, restauration, Android Release signés reproductibles.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests échouent sur injection Firebase (B-003). Instrumented rouge. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches et CI backend. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (opt-in agences, file neutre, rate limit). |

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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer. 12 routers identifiés.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à 0039 sur main (`0039_neutral_public_lead_assignment`). ~33 fichiers .py de versions.
- Firestore : règles complexes + tests (firestore.test.js) verts en CI.
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes. Non toutes validées sur base vierge + production-like.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml`, `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main (run 49939970671 sur 03c5933) : failure global (Android unit B-003). Backend success, Frontend success, Firestore success, Release guard success. Instrumented failure.

## 6. Dépendances

- Backend : FastAPI (0.168.0 récent), SQLAlchemy 2.0.36, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (Dependabot désactivé / accès limité). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~51 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés.
- Notables : #113 (B-001 readiness 503), #112 (docs B-008), #108 fusionné (Sentry).
- Branches docs/master-progress-* pour audits continus.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : 556 tests OK (skipped=11) sur CI PostgreSQL 16 (job 153925155909).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : failure (injection google-services.json / verify_firebase_config.py exit 4, B-003).
- Instrumented : failure.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter, non-régression exhaustive, Android release signé, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning (B-001 production dégradée).
4. Échecs CI Android récurrents (B-003 Firebase config mismatch).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Conflits sur PR #4 Flutter ( à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android B-003 et instrumented).
4. Corriger bugs ouverts avec tests reproductibles (B-001, B-003).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-17 12:07 (ce cycle)** : Audit actualisé. SHA main `03c5933` (B-008 fusionné). Migrations à 0039. CI main failure (Android unit B-003). Backend 556 OK, Frontend/Firestore/Release guard OK. ~51 PRs open (drafts). PR #4 vérifiée intacte (CONFLICTING). PR #113 B-001 ouverte. Comparaison à cycle 2026-12-11 : progression main (Sentry, migrations), CI Android toujours rouge. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. CI verte alors. Migrations 0029.
- **2026-12-06** : Cycles précédents. PR #4 préservée.
- Comparaison : Progression continue sur main (B-008), CI Android non stabilisée. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
