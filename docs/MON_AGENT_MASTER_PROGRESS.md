# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-16 13:10 CET  
**SHA main de référence :** `898090c4970c2296a18ea937ad25c4f985e2c40b`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING noté), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0039, ~65 fichiers versions) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : CONFLICTING avec main.

**Évolution depuis audit précédent (2026-12-11) :** Main avancé à SHA `898090c` (fix security upgrade deps). CI Monty CI et Android Instrumented échouent sur PRs récentes principalement à cause de B-003 (mismatch Firebase project_id secret vs google-services.json injecté). Nombreuses PRs draft ouvertes (~50). PR #111 (ce registre cycle) ouverte. Issue #74 (certification) toujours ouverte. Aucune fusion ni déploiement.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration backups, Android Release signés non démontrées reproductibles. Aucune déclaration 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Relances auto / Kanban E2E navigateur incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Mémoire contrôlée, protection données, gestion coûts à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents (Android + backend). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unit tests verts. Instrumented échec B-003 Firebase secret. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans PRs récentes. |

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

- PostgreSQL : migrations jusqu'à 0039_neutral_public_lead_assignment ( ~65 fichiers .py/.sql ).
- Firestore : règles complexes + tests firestore.test.js.
- Room Android : entities locales.
- Statut : présentes, non toutes validées sur base vierge + production-like.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, etc.).
- Workflows : monty-ci.yml, android-instrumented.yml, web-crm-validation.yml.
- Statut CI main : échecs Android (B-003). Autres jobs souvent verts.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc. (upgrade récent sur main).
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit).

## 7. Branches et PRs

- ~50 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main.
- PRs notables : #108/#109/#110 (Sentry init resilience B-008), #111 (registre), #98 (Firebase CI diagnostic), etc.
- Branches docs/master-progress-* multiples.
- Aucune fusion ni suppression.

## 8. Tests et résultats

- Backend : unittest/pytest verts sur CI (555 tests reportés sur branches).
- Frontend : typecheck/lint/build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : échec B-003.
- Playwright E2E : verts sur branches CRM.
- Manquants : charge, sécurité multi-agences complets, restauration backups, Flutter, non-régression exhaustive, Android release signé, ARQ restart complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase rules + tenant context).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / config production / Supabase.
4. Échecs CI Android récurrents (B-003 Firebase secret mismatch : project_id injecté gen-lang-client-0330245181 vs secret attendu invalide/différent).
5. Absence preuves non-régression / restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs CI.
9. Conflits PR #4 Flutter.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (corriger B-003 humanement : aligner secrets Firebase ; autres jobs).
4. Corriger bugs ouverts avec tests reproductibles (B-008 Sentry, issue #74).
5. Compléter stratégie tests (unit, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-16 13:10 (ce cycle)** : Audit actualisé. SHA main `898090c`. CI échecs Android B-003 confirmés. Migrations à 0039. ~50 PRs draft. PR #4 intacte CONFLICTING. Comparaison à 2026-12-11 : main avancé, deps upgrade, Sentry issues ouvertes. Document mis à jour. Aucune modif métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. CI verte alors. 42 PRs.
- Cycles antérieurs : progression sur branches, main stable. Flutter #4 préservée.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
