# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-29 23:05 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à **0039** sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés.

**Évolution depuis registre 2026-12-11 :** Main avancé à SHA `03c5933` (B-008 Sentry). Migrations main jusqu'à 0039. CI Monty CI sur main en **failure** uniquement à cause du job Android Kotlin (mismatch project_id Firebase). Backend, Firestore et frontend verts. Nombreuses PRs draft de durcissement sécurité (A-33/35, A-43, A-44, A-28, A-49…).

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 % sans preuves E2E multi-agences, charge, restauration et Android Release signés reproductibles.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation sous audit continu (PRs sécurité). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés, matching amélioré. Tests unitaires/API/Playwright OK sur branches. Persistance démontrée. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Durcissement coûts/rôles en cours (A-44). |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant renforcée. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS jusqu'à 0039. PRs A-33/A-35/A-43/A-28 ouvertes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (non fusionnée). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit échoue sur mismatch secrets Firebase. Instrumented échoue. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée (job CI + tests). |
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

Statut : code présent, tests partiels, isolation multi-agences sous renforcement.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à **0039** sur main (0001 → 0039 neutral public lead assignment, signed context, role hardening, DVF geospatial, CRM criteria, etc.).
- Firestore : règles complexes + tests firestore.test.js (verts en CI).
- Room Android : entities locales.
- Statut : migrations présentes et appliquées en CI. Certification complète (issue #74) toujours ouverte.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend (pro + public).
- Workflows : `monty-ci.yml`, `android-instrumented.yml`, `web-crm-validation.yml`.
- **Statut CI main (run 49939970671 / SHA 03c5933)** :
  - Backend FastAPI & PostgreSQL : success
  - Firestore Security Rules : success
  - Frontend Next.js : success
  - Android Release guard : success (skip release si secrets manquants)
  - **Android Kotlin Unit : failure** — `project_id='gen-lang-client-0330245181' != attendu secret FIREBASE_EXPECTED_PROJECT_ID` dans `scripts/verify_firebase_config.py`.
- Android instrumented : failure récurrente.

## 6. Dépendances

- Backend : FastAPI==0.168.0, starlette==1.10.0, sentry-sdk[fastapi]==2.78.0, SQLAlchemy 2.0.36, etc.
- Frontend : Next 15.5+, React 19.
- Dependabot : désactivé sur le dépôt.
- À auditer : pip-audit / npm audit (non exécutés ici).

## 7. Branches et PRs

- ~81 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**.
- Sécurité notables : #128 (A-33+A-35), #129 (A-28), #133 (A-43), #142/#145 (A-44), #147 (A-49), etc.
- Nombreuses branches docs/all-hands et docs/master-progress pour travail continu.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : suite + persistance/RLS verts sur main (dernier run).
- Frontend : typecheck/lint/build verts.
- Firestore : verts.
- Android unit : échec mismatch secrets Firebase.
- Android instrumented : échec.
- Manquants / partiels : charge, sécurité multi-agences exhaustive, restauration backups, Flutter, non-régression complète, Android release signé.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase) — renforcement en cours via PRs draft.
2. Stripe webhooks (signature, idempotence, isolation).
3. **Mismatch secrets Firebase** bloquant CI Android unit sur main.
4. Échecs Android instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances (Dependabot désactivé).
7. Protection données IA / mémoire / coûts (A-44 en cours).
8. Conflits éventuels sur PR #4 (non fusionnée).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. **Aligner le secret FIREBASE_EXPECTED_PROJECT_ID** sur le project_id réel du google-services.json injecté (`gen-lang-client-0330245181`) pour débloquer le job Android unit.
3. Sécuriser isolation multi-agences (poursuivre PRs A-33/35/43/28/44).
4. Stabiliser CI Android instrumented.
5. Auditer Stripe webhooks et règles Firebase.
6. Compléter stratégie de tests (E2E multi-agences, charge, restauration, Android Release).
7. Améliorer CRM et immobilier.
8. Maintenir ce registre à chaque cycle.

## 11. Historique des notes

- **2026-12-29 23:05 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. CI Monty CI failure sur Android Kotlin (mismatch project_id Firebase documenté). Backend/Firestore/frontend verts. Migrations main à 0039. ~81 PRs open (drafts sécurité). PR #4 intacte. Dependabot désactivé. Comparaison au cycle 2026-12-11 : progression migrations et PRs sécurité, régression CI Android sur secrets. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent (SHA `44a1286`).
- Cycles antérieurs : voir historique précédent.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
