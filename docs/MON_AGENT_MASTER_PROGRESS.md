# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-21 23:10 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING / dirty), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0039 sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable_state: dirty (CONFLICTING). Base ancienne.

**Évolution depuis audit précédent (2026-12-19) :** Main à SHA `03c5933`. Nombreuses PRs draft ouvertes (~50+), dont série RLS #119-à#125 (inventaire exhaustif, détection policies permissives par évaluation PostgreSQL, sonde rang directeur), fix auth #114 (pas de downgrade anonyme sur Bearer invalide), fix RNIC public 401 #125, docs cycles all-hands multiples. CI Android unit/instrumented rouge récurrente (exit 4 injection google-services.json / mismatch secrets FIREBASE_EXPECTED_*). Backend/frontend CI verts sur main récents. PR #4 intacte avec conflits. Aucune fusion ni déploiement.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration sauvegardes et Android Release signés non démontrés de manière reproductible sur tip main. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant renforcée (PRs #63, #56, #114). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. PR #91 ouverte. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. PR #90 ouverte (IGN). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Fix public session retry #125. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039. PRs #119-à#124 renforcent détection policies permissives. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts (quand secrets OK). Instrumented et injection Firebase rouge (mismatch secrets). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches et tests CI. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci dans branches antérieures. |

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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer sur tip.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à 0039_neutral_lead_assign sur main (chaîne fusionnée).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like en continu. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests PostgreSQL, frontend typecheck/lint/build, Android unit + release-guard, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : backend/frontend verts ; Android unit/instrumented rouge récurrent (exit 4 verify_firebase_config.py — mismatch secrets). Nécessite intervention humaine pour aligner secrets GitHub sans exposition.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer régulièrement : npm audit, pip-audit. Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~50+ PRs ouvertes, majoritairement draft (agents OpenHands / Grok / etc.).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state: dirty (CONFLICTING). Branch: migration/flutter-multiplatform-2026-11. Base ancienne.
- Notables récentes : #125 (RNIC public 401 retry), #124/#123/#120/#119 (RLS permissive detection), #114 (auth no anonymous downgrade), #113 (readiness 503), #92 (backup/restore), #91 (DVF), #90 (cadastre), nombreuses docs all-hands.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main récents, 500+ tests sur branches).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts si secrets alignés ; actuellement rouge.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets sur tip, restauration backups (PR #92), Flutter, non-régression exhaustive, Android release signé, ARQ restart réel.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours via PRs RLS.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase CI mismatch.
4. Échecs CI Android récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Conflits sur PR #4 Flutter (résoudre sans fusion).
9. Main non protégée (protected: false) — risque de fusion accidentelle.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android — alignement secrets humain requis).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-21 23:10 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. ~50+ PRs draft. Série RLS #119-125 et fixes auth/RNIC notés. CI Android rouge confirmée (secrets Firebase). Migrations head 0039. PR #4 vérifiée intacte (dirty/CONFLICTING). Comparaison à cycles 2026-12-19 : progression documentaire et tests RLS, main stable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. 42 PRs. CI verte alors.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
