# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2027-01-01 17:10 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (2026-12-17)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à ~0039 sur branches, tête actuelle documentée 0039_neutral_lead_assign) + Redis + Stripe + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à `03c5933` avec correctifs Sentry (B-008) et sécurité. CI Monty CI sur main : **failure** due à job Android (B-003). Backend FastAPI & PostgreSQL, Frontend typecheck/lint/build, Firestore rules, Android Release guard : **success**. Nombreux PRs ouverts (~90+, majoritairement drafts documentaires all-hands). PR #4 Flutter intacte.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 %. Backend et frontend stables sur CI; Android bloqué par configuration secrets.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées + tests emulator verts. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Défectueux (B-003) | Unit tests verts (quand stub). Instrumented/Release bloqués par mismatch secrets Firebase. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur CI backend (RLS avec rôle monty_app). |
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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations Alembic (tête documentée 0039_neutral_lead_assign sur branches).
- Firestore : règles complexes + tests (firestore.test.js) verts en CI.
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (principal), `android-instrumented.yml`, `web-crm-validation.yml`, `flutter-multiplatform.yml`, etc.
- **Statut CI main (run 49939970671, SHA 03c5933) :**
  - Backend FastAPI & PostgreSQL Tests : success
  - Frontend Next.js Typecheck & Build : success
  - Firestore Security Rules : success
  - Android Release — Firebase stub & signing guard : success
  - Android Kotlin Unit Tests & Firebase Config Check : **failure** (B-003)

## 6. Dépendances

- Backend : FastAPI==0.168.0, Starlette==1.10.0, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, sentry-sdk[fastapi]==2.78.0, etc.
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- Nombreux PRs ouverts (~90+, majoritairement draft all-hands docs).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés. Branch: migration/flutter-multiplatform-2026-11. PR #27 empilée.
- Autres notables : PRs sécurité, CRM, leads publics, CI diagnostics (ex. #98 pour B-003 explicite).
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI verts (556 tests mentionnés dans commits récents).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts avec stub; **échec injection/verify réel (B-003)**.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter parité, non-régression exhaustive, Android release signé complet.

## 9. Risques de sécurité prioritaires

1. **B-003 : Mismatch secrets Firebase** — `GOOGLE_SERVICES_JSON_BASE64` project_id=`gen-lang-client-0330245181` ≠ `FIREBASE_EXPECTED_PROJECT_ID` (45 chars, projet différent). Action humaine requise dans Settings > Secrets. Bloque jobs Android CI.
2. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours.
3. Stripe webhooks (signature, idempotence, isolation).
4. Secrets / configuration production.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Conflits sur PR #4 Flutter ( à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. **Documenter et signaler B-003 pour correction humaine des secrets** (aligner FIREBASE_EXPECTED_PROJECT_ID sur gen-lang-client-0330245181 ou remplacer le JSON).
3. Sécuriser isolation multi-agences et Stripe.
4. Stabiliser CI Android une fois secrets corrigés.
5. Corriger bugs ouverts avec tests reproductibles.
6. Compléter stratégie de tests.
7. Améliorer CRM et immobilier.
8. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
9. Maintenir ce registre à chaque cycle.

## 11. Historique des notes

- **2027-01-01 17:10 (ce cycle)** : Audit actualisé. SHA main `03c5933`. CI failure B-003 confirmée (job Android inject/verify). Backend/Frontend/Firestore verts. PR #4 intacte. Nombreux drafts docs. Comparaison à 2026-12-11 : progression main (Sentry, sécurité), CI Android toujours bloquée par secrets. Document mis à jour. Aucune modification métier.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. CI verte alors. 42 PRs.
- Cycles antérieurs : voir historique précédent.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
