# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-24 19:05 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés, mergeable_state dirty), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16/17 + RLS (migrations jusqu'à au moins 0039_neutral_lead_assign sur main selon AGENTS.md, avec extensions sécurité sur branches) + Redis + Stripe + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : CONFLICTING / dirty. Dernière activité 2026-11-29.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933`. Nombreuses PRs draft ouvertes centrées sur le durcissement RLS multi-agences (ex. #128 révocation effective post-rétrogradation, #127/#126 sondes user_id/agency_id, etc.). CI Monty CI structurée (backend + RLS proof, frontend, Android unit, Firestore). Issue #74 et autres ouvertes. PR #4 Flutter intacte avec conflits. Aucune fusion ni déploiement effectué par cet agent.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes, Android Release signés et parité Flutter ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit intensif (PRs RLS). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés, matching. Tests unitaires + API + Playwright sur branches. Relances / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture présente. Protection données / coûts à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement fort | Migrations RLS avancées, sondes détecteurs sur branches (#126-#128). Règles Firestore détaillées. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits). Parité non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel | Unit verts. Instrumented / Release à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches. |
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

- PostgreSQL : migrations Alembic (tête main ~0039 selon docs internes ; branches sécurité jusqu'à 0041+).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast et preuves RLS renforcées sur branches. Certification complète (issue #74) en cours.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend.
- Workflows : `monty-ci.yml` (backend tests + RLS proof avec rôle monty_app, frontend lint/typecheck/build, Android unit + release guard, Firestore).
- Statut CI : structurée pour preuves PostgreSQL réelles. Android instrumented à surveiller.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, etc.
- Frontend : Next, React 19, Tailwind.
- Android : Compose, Room, Firebase.
- À auditer régulièrement : vulnérabilités (pip-audit, npm audit).

## 7. Branches et PRs

- Nombreuses PRs ouvertes (draft), majoritairement sécurité/RLS/sondes.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main (mergeable_state: dirty). Branch: migration/flutter-multiplatform-2026-11.
- Actives notables récentes : #128 (révocation RLS post-rétrogradation), #127 (sonde agency+user), #126 (sonde user_id), etc.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + preuves RLS réelles (rôle monty_app) sur CI.
- Frontend : typecheck + lint + build.
- Firestore rules : tests emulator.
- Android unit : verts. Instrumented / Release : partiels.
- Manquants / partiels : tests de charge, restauration backups, Flutter parité, non-régression exhaustive multi-agences E2E complets.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement actif via PRs draft.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production.
4. Échecs CI Android instrumented.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Conflits sur PR #4 Flutter (résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (Android instrumented).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-24 19:05 (ce cycle)** : Audit actualisé sur main `03c5933`. PRs sécurité RLS avancées (#128 et antérieures) ouvertes en draft. PR #4 vérifiée intacte (draft, dirty). Document mis à jour. Comparaison à cycle 2026-12-11 : progression sur branches sécurité, main avancée, aucun merge. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. 42 PRs, CI verte, PR #4 CONFLICTING.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
