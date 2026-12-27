# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-27 19:00 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (pushed 2026-12-17T00:17:58Z)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (mergeable_state: dirty, conflits), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Kotlin/Firebase/Room conservés.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL + RLS (migrations jusqu'à 0039_neutral_public_lead_assignment sur main) + Redis + Stripe + Monty AI Core + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. mergeable_state: dirty (conflits avec main).

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à `03c5933`. CI Monty CI sur ce SHA : failure (job Android Kotlin Unit Tests en échec sur injection google-services.json / project_id mismatch, connu B-003). Backend FastAPI & PostgreSQL, Frontend typecheck/build, Firestore rules, Android Release guard : success. Nombreuses PRs drafts all-hands (~74 open, majoritairement documentation OpenHands). Issue #74 certification toujours ouverte. Issue #93 plan fiabilisation site web ouvert. PR #4 Flutter intacte.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » tant que preuves E2E multi-agences complètes, tests de charge, restauration sauvegardes et Android Release signés ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation sous audit continu. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés, matching amélioré. Tests API + Playwright partiels. Relances / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core | Partiellement fonctionnel | Multi-fournisseurs présent. Mémoire, coûts, vérifiabilité à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Multi-agences isolation (RLS + Firebase) | Partiellement fonctionnel / En renforcement | Migrations RLS jusqu'à 0039. Tests isolation en cours (PRs sécurité). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (dirty). Parité non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests impactés par config Firebase CI. Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches et CI backend. |
| Public leads / Neutral queue | Partiellement fonctionnel | Migrations 0038/0039 présentes sur main. |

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

Statut : code présent, tests partiels, isolation multi-agences à confirmer par preuves reproductibles.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à `0039_neutral_public_lead_assignment` sur main (0001 à 0039, fichiers .py/.sql).
- Firestore : règles complexes + tests emulator verts en CI.
- Room Android : entities locales.
- Statut : migrations présentes. Certification base vierge + RLS role monty_app (NOSUPERUSER/NOBYPASSRLS) ciblée par issue #74. Non toutes validées production-like.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows : monty-ci.yml (failure partielle sur Android Kotlin), android-instrumented.yml, web-crm-validation.yml, flutter-multiplatform.yml, monty-audit.yml, etc.
- Statut CI main (run 49939970671 sur 03c5933) : failure global due job Android Kotlin (injection Firebase fail). Autres jobs success.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit). Aucune inventée.

## 7. Branches et PRs

- ~74 PRs ouvertes (majoritairement drafts documentation all-hands OpenHands, cycles 00-xxx sur branches docs/).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state: dirty. Branch: migration/flutter-multiplatform-2026-11. Dernière maj 2026-11-29.
- Autres notables : PRs sécurité RLS (ex. #133 A-43 migration 0044 sur branches), CRM, etc.
- Aucune fusion ni suppression effectuée par ce cycle.

## 8. Tests et résultats

- Backend : success en CI sur main (556+ tests reportés dans commits).
- Frontend : typecheck + build success.
- Firestore rules : success.
- Android unit : failure en CI due config Firebase (B-003).
- Playwright E2E : verts sur branches.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter parité, non-régression exhaustive, Android release signé, ARQ restart complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase CI (project_id mismatch B-003).
4. Échecs CI Android récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels (issue #74).
9. Conflits sur PR #4 Flutter (résolution sans fusion requise).
10. Main non protégée (rulesets empty, protection 403 — B-002).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android Kotlin/Firebase config et instrumented).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification, #93 pour site web).
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-27 19:00 (ce cycle)** : Audit actualisé. SHA main `03c5933`. CI Monty CI failure partielle (Android Kotlin B-003). ~74 PRs open (drafts all-hands). PR #4 vérifiée intacte (draft, dirty). Migrations à 0039 sur main. Issues #74 et #93 ouvertes. Comparaison à 2026-12-11 : main avancée, CI dégradée sur Android, volume PRs docs élevé. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. CI verte alors. 42 PRs.
- Cycles antérieurs : progression sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
