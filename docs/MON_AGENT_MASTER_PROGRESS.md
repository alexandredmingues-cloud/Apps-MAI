# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-24 20:15 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à **0039** sur main : neutral public lead assignment) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Conflits avec main à résoudre sans fusion.

**Évolution depuis audit précédent (2026-12-24 18:07 et 2026-12-11) :** Main à `03c5933`. Activité forte sur branches de sécurité RLS (PR #128 révocation effective après rétrogradation sur 20 policies, PR #127 sonde agency+user scope, PR #126 user_id scope, etc.). ~63+ PRs ouvertes, majoritairement draft. **CI main rouge** : Monty CI et Android Instrumented failed récemment (ex. run #904 le 17/12 sur 03c5933). PR #4 Flutter intacte. Aucune fusion ni déploiement.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». CI main défectueuse. Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés manquantes. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit intensif (PRs RLS). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation multi-agences à confirmer par tests. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Mémoire contrôlée, protection données, coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement fort | Migrations jusqu'à 0039. PRs #128 (révocation 20 policies), #127 (agency-user), #126 (user_id) pour durcissement. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented et CI main rouges. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (opt-in, file neutre, rate limit). |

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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences sous audit actif.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à **0039** sur main. Branches avec 0040/0041 (révocation RLS).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes. CI main échouée. Certification (issue #74) en cours.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml`, `android-instrumented.yml`, `web-crm-validation.yml`.
- **Statut CI main : ROUGE** (Monty CI et Android Instrumented failed récemment sur main). Web CRM Validation parfois verte sur branches sécurité.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, Sentry-sdk, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot).

## 7. Branches et PRs

- ~63+ PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés.
- Focus actuel : PRs sécurité RLS (#128, #127, #126, #124, #123, #120, #119, etc.).
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest (verts sur branches sécurité récentes, 585+ tests).
- Frontend : typecheck + lint + build verts sur branches.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented / CI main : rouges.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets en prod-like, restauration backups, Flutter, non-régression exhaustive, Android release, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement actif via PRs draft.
2. **CI main rouge** (bloque stabilisation et certification).
3. Stripe webhooks (signature, idempotence, isolation).
4. Secrets / configuration production / Supabase RLS provisioning.
5. Échecs CI Android instrumented récurrents.
6. Absence de preuves complètes de non-régression et restauration.
7. Dépendances vulnérables potentielles.
8. Protection données IA / mémoire / coûts.
9. Conflits sur PR #4 Flutter (sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. **Stabiliser CI main** (analyser et corriger échecs Monty CI + instrumented avec tests reproductibles).
3. Sécuriser isolation multi-agences (continuer revues/PRs RLS sans fusion prématurée).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-24 20:15 (ce cycle)** : Audit actualisé. SHA main `03c5933`. Migrations à 0039. **CI main rouge** confirmée (Monty CI + Android Instrumented). ~63+ PRs draft, focus RLS/sécurité (#128 révocation, #127 sonde, etc.). PR #4 intacte. Issue #74 ouverte. Comparaison à 18:07 et 2026-12-11 : progression sécurité sur branches, régression CI. Document mis à jour. Aucune modification métier destructive.
- **2026-12-24 18:07** : Audit actualisé. SHA main `03c5933`. PRs sécurité RLS très actives (#128 révocation 20 policies, #127/#126 sondes scopes). ~60+ PRs open draft. PR #4 intacte. Comparaison à cycle matin et 2026-12-11 : progression sécurité continue sur branches. Document mis à jour. Aucune modification métier destructive.
- **2026-12-24 11:05** : Cycle précédent du jour.
- **2026-12-11 14:15** : Audit. SHA `44a1286`. Migrations à 0029. 42 PRs.
- Cycles précédents : progression continue sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % ».

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
