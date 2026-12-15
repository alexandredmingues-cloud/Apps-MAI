# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-15 14:15 CET  
**SHA main de référence :** `f623fbc492695126d31f04723c5c4bef33f515d2`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL + RLS (migrations jusqu'à 0039 sur main, ~65 fichiers versions) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `f623fbc` (rapports docs). Migrations tête `0039_neutral_lead_assign` (public leads / neutral queue fusionnés via PRs #81/#82/#88). **CI Monty CI et Android Instrumented en échec sur main** (mismatch `project_id='gen-lang-client-0330245181'` vs secret `FIREBASE_EXPECTED_PROJECT_ID` de longueur invalide ~45 car.). ~50 PRs ouvertes (majoritairement draft, agents). PR #4 Flutter intacte. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». CI rouge sur Android bloque tests unitaires/instrumented. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py. Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Garde-fous à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Défectueux (CI rouge) | Échec récurrent sur secret Firebase (B-003). Unit tests non exécutés en CI depuis 2026-12-01. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches et main récent. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci et fusionné (migrations 0038/0039). |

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

- PostgreSQL : migrations jusqu'à 0039 sur main (~65 fichiers). Tête : `0039_neutral_public_lead_assignment`.
- Firestore : règles complexes + tests (firestore.test.js).
- Room Android : entities locales.
- Statut : migrations présentes. Non toutes validées sur base vierge + production-like.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml`, `android-instrumented.yml`, `web-crm-validation.yml`, Flutter, audit, etc.
- **Statut CI main : échec** (Monty CI + Android Instrumented) sur mismatch secret Firebase. Autres jobs souvent verts. Vercel quota limité.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit). Aucune inventée.

## 7. Branches et PRs

- ~50 PRs ouvertes, majoritairement draft (agents OpenHands, Grok, Codex).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés.
- Notables récentes : #105 (suppression résolveur rôle mort), #104 (docs progress), #103 (revalidation session RNIC), #98 (diagnostic CI Firebase), #86 (all-hands).
- Branches docs/master-progress-* multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : tests verts localement / sur branches (centaines de tests). CI bloquée sur Android.
- Frontend : typecheck/lint/build verts sur branches récentes.
- Firestore rules : tests emulator verts.
- Android unit/instrumented : **défectueux en CI** (secret).
- Playwright E2E : verts sur branches CRM.
- Manquants : charge, sécurité multi-agences complets, restauration, Flutter parité, Android release signé.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase rules + tenant context).
2. Stripe webhooks (signature, idempotence).
3. Secrets / config production / Supabase RLS.
4. **Échecs CI Android récurrents** (B-003 : secret FIREBASE_EXPECTED_PROJECT_ID invalide) — bloque tests.
5. Absence de preuves non-régression / restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Conflits PR #4 Flutter.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. **Sécuriser / corriger secret CI Firebase** (action humaine requise : aligner FIREBASE_EXPECTED_PROJECT_ID ou GOOGLE_SERVICES_JSON_BASE64).
3. Stabiliser CI (Android unit + instrumented).
4. Sécuriser isolation multi-agences et Stripe.
5. Corriger bugs ouverts avec tests reproductibles.
6. Compléter stratégie de tests.
7. Améliorer CRM et immobilier.
8. Maintenir ce registre.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-15 14:15 (ce cycle)** : Audit complet actualisé. SHA main `f623fbc`. CI en échec sur secret Firebase (B-003, longueur invalide). Migrations main à 0039 (~65 fichiers). ~50 PRs open (drafts). PR #4 vérifiée intacte (CONFLICTING). Comparaison à cycle 2026-12-11 : progression migrations/leads publics, mais régression CI Android. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent (SHA `44a1286`). CI verte alors. 42 PRs.
- Cycles antérieurs : progression sur branches, main stable jusqu'à fusions récentes.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
