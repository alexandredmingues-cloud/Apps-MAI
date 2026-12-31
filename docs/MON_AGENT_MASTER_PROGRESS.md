# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-31 21:05 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés, mergeable_state: dirty), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0039 sur main, ~65 fichiers versions) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: dirty (conflits). Dernière activité Nov 29 2026.

**Évolution depuis audit précédent (2026-12-31 19:05) :** Main inchangée à SHA `03c5933`. CI sur main : Monty CI en échec (job Android Kotlin Unit Tests échoue sur injection google-services.json / vérification Firebase — B-003) ; backend/frontend/Firestore verts. Android Instrumented en échec récurrent. PRs draft actives : #149 (A-48 harnais PostgreSQL deadlock), #148/#147/#145 (A-44/A-49 kill-switch, budgets IA, rôle applicatif), multiples docs. PR #4 Flutter intacte (draft, dirty, head sha aed6a55). Aucune fusion ni déploiement.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit (PRs sécurité). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir (PRs A-44). |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039 + PRs 0040+. PRs sécurité ouvertes (A-xx). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts sur certaines branches. Instrumented et job unit CI en échec sur main (Firebase inject). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches et tests CI. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci dans migrations 0038/0039. |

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

- PostgreSQL : migrations SQL jusqu'à 0039 sur main (~65 fichiers versions). Chaîne Alembic active.
- Sur branches : 0040+ pour correctifs RLS (demotion, persisted role, etc.).
- Firestore : règles complexes + tests (firestore.test.js).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like. Issues P0 pour certification ouvertes (#74).

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : Monty CI échec (Android unit Firebase), Android Instrumented échec. Branches docs/sécurité variables.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- Nombreuses PRs ouvertes (majoritairement draft, >80).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main (mergeable_state: dirty). Branch: migration/flutter-multiplatform-2026-11. Head: aed6a5501b63ec0b8c42a9331809d22091ec086d. Dernière update 2026-11-29.
- Actives notables : #149 (A-48 harnais PostgreSQL deadlock), PRs sécurité A-44/A-49/A-43/A-37/etc. (RLS, kill-switch, budgets IA), multiples docs/master-progress et all-hands.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest sur CI (verts sur main pour le job backend ; échecs sur Android).
- Frontend : typecheck + lint + build verts sur main.
- Firestore rules : tests emulator verts.
- Android unit : échec sur main (injection Firebase). Instrumented : échecs récurrents.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter, non-régression exhaustive, Android release, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours via PRs A-xx (A-28 à A-49).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production (Firebase inject CI échoue — B-003).
4. Échecs CI Android instrumented et Monty CI sur main.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts (PRs A-44).
8. Conflits sur PR #4 Flutter (à résoudre sans fusion).
9. Kill-switch et contrats de coût portail.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe (poursuivre revue/fusion contrôlée des PRs A-xx sans auto-merge).
3. Stabiliser CI (surtout Android instrumented et Monty CI sur main — Firebase config).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-31 21:05 (ce cycle)** : Audit complet actualisé. SHA main `03c5933` inchangé. CI main rouge confirmée (Monty CI Android unit échec sur Firebase inject ; Instrumented rouge). PR #149 (A-48) active. PR #4 vérifiée intacte (draft, dirty, head aed6a55). Comparaison à cycle 19:05 : pas de progression sur main, branches sécurité/docs continues. Document mis à jour. Aucune modification métier destructive.
- **2026-12-31 19:05** : Audit complet actualisé. SHA main `03c5933`. CI main rouge confirmée (Monty CI Android unit échec sur Firebase inject ; Instrumented rouge). PR #149 (A-48) active. PR #4 vérifiée intacte (draft, dirty). Comparaison à cycle 09:07 : pas de progression sur main, branches sécurité/docs continues. Document mis à jour. Aucune modification métier destructive.
- **2026-12-31 09:07** : Audit complet actualisé. SHA main `03c5933`. CI main en échec (Monty CI + Android Instrumented). Migrations main à 0039. Nombreuses PRs draft sécurité (A-44 etc.) et docs. PR #4 vérifiée intacte (draft, dirty). Comparaison à cycle 2026-12-11 : progression sur branches sécurité/docs, main stable mais CI rouge. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte. Comparaison à cycle 2026-12-10 / 2026-12-06 : progression sur branches, main stable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte. Comparaison à audits précédents (notamment 15:10 CET). Document mis à jour. Aucune modification métier destructive. PR #4 vérifiée intacte (conflits notés). Open issues et PRs listées.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- Comparaison : Progression continue sur branches, main stable mais CI à stabiliser. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
