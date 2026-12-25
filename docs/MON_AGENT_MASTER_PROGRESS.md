# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-25 17:10 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés, mergeable_state: dirty), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à ~0039 sur branches, main à état 03c5933) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : CONFLICTING / dirty. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933` (commits sécurité Sentry, dépendances, etc.). CI sur main en échec récent (Monty CI et Android Instrumented). ~66 PRs ouvertes (majoritairement draft). Focus intense sur sécurité RLS : PRs #123-à-#129 (sondes RLS, révocation démotion A-33/A-35 migrations 0040/0041, isolation utilisateur Monty AI A-28 migration 0042). Issue #93 (backlog Hands), #87 (all-hands), #74 (certification CI) ouvertes. PR #4 Flutter intacte avec conflits. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Renforcement RLS en cours sur branches (preuves tests unitaires élevées : 500-600+ tests backend sur branches sécurité). Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit intensif (PRs RLS). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Persistance PostgreSQL démontrée. Matching amélioré. Tests API + Playwright sur branches. Kanban/relances E2E non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel / En renforcement | Architecture multi-moteurs. Isolation utilisateur RLS en cours (PR #129 migration 0042). Mémoire contrôlée à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Services présents. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services + PR #90 (IGN réel). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code présent. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement actif | Migrations RLS jusqu'à 0042 sur branches. Sondes exhaustives (PRs #119-#127). Révocation effective post-rétrogradation (PR #128). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts. Instrumented échecs sur main. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée. |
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

Statut : code présent, tests partiels, isolation multi-agences en cours de durcissement via RLS.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations Alembic (main ~ jusqu'à état correspondant 03c5933). Branches sécurité à 0042 (Monty AI user-scoped, persisted role tenant, demotion rank).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. Certification (issue #74) en cours.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests PostgreSQL, frontend lint/typecheck/build, Android unit + release guard, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : échecs récents (Monty CI, Android Instrumented sur SHA 03c5933). Branches sécurité souvent vertes (Web CRM Validation success).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI/Sentry, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit). Aucune inventée. Code scanning non activé (404).

## 7. Branches et PRs

- ~66 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state: dirty. Branch: migration/flutter-multiplatform-2026-11. Base ancienne.
- PRs notables récentes : #129 (A-28 Monty AI isolation 0042), #128 (A-33/A-35 révocation 0040/0041), #127 (sonde A-26), #126 (sonde user_id), #123-#124 (détecteurs RLS permissifs), #114 (Bearer invalide), #113 (sonde dispo 503), etc.
- Nombreuses branches docs/master-progress-* et agent/* pour audits continus.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest (500-600+ tests sur branches RLS, OK avec skips). Preuves sur PostgreSQL 17.12 jetable.
- Frontend : typecheck + lint + build (verts sur branches).
- Firestore rules : tests emulator.
- Android unit : verts. Instrumented : échecs récurrents sur main.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets en prod, restauration backups (PR #92), Flutter, non-régression exhaustive, Android release signé (secrets manquants souvent), ARQ restart réel.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement actif (PRs #128/#129).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents et sur main.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts (en cours via RLS user-scoped).
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter ( à résoudre sans fusion).
10. CI rouge sur main (Monty CI, Android).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (finaliser revues 08/09 sur PRs RLS, fusion humaine) et Stripe.
3. Stabiliser CI (surtout Android instrumented et main).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-25 17:10 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. CI main rouge confirmée. ~66 PRs open (drafts). Focus RLS : PRs #128 (0040/0041 révocation), #129 (0042 Monty AI user isolation), sondes #123-#127. PR #4 vérifiée intacte (dirty/CONFLICTING). Issues #93/#74/#87 ouvertes. Comparaison à cycle 2026-12-11 : progression majeure sur sécurité RLS (branches), main avancée mais CI instable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte. Comparaison à cycle 2026-12-10 / 2026-12-06 : progression sur branches, main stable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte. Comparaison à audits précédents (notamment 15:10 CET). Document mis à jour. Aucune modification métier destructive. PR #4 vérifiée intacte (conflits notés). Open issues et PRs listées.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- **2026-12-04 20:05** : Cycles précédents ont mis à jour le registre (non encore fusionné sur main).
- Comparaison : Progression continue sur branches (surtout sécurité RLS), main avancée mais CI rouge. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
