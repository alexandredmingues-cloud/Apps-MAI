# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-19 20:06 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL + RLS (migrations jusqu'à ~0039 selon AGENTS.md) + Redis + Stripe + Monty AI Core + DPE ADEME + DVF + stockage objet. sentry-sdk épinglé à 2.78.0 (B-008).
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Conflits potentiels avec main avancée.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à `03c5933` (fix Sentry B-008). CI Monty CI et Android Instrumented échouent sur main (conclusion: failure sur derniers runs, B-003 Android Firebase config connu). ~57 PRs ouvertes (majoritairement draft, agents OpenHands). PRs sécurité actives : #119/#120 (inventaire RLS exhaustif + correction assertion permissive), #114 (auth fail-closed). Issue #74 toujours pertinente. PR #4 Flutter intacte. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». CI main non verte. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Renforcé (fail-closed, revalidation session). Tests présents. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Persistance PostgreSQL démontrée sur branches antérieures. Relances / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture présente. Protection données / coûts à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Services présents. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Isolation tenant renforcée. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code présent. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | PRs #119/#120 ajoutent inventaire exhaustif et correction détection policies permissives. Grants init_db_roles.sql corrigés. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft intacte. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unit verts. Instrumented échouent (B-003 Firebase project_id mismatch). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée antérieurement. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci dans PRs antérieures. |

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

Statut : code présent, tests partiels, isolation multi-agences en cours de renforcement.

## 4. Modèles de données & Migrations

- PostgreSQL : nombreuses migrations (0001 à 0039+ selon docs). RLS multi-tenant actif.
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes. Certification (issue #74) toujours ouverte. PRs RLS en cours.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend.
- Workflows : monty-ci.yml, android-instrumented.yml, web-crm-validation.yml, etc.
- **Statut CI main :** Échecs récents (Monty CI + Android Instrumented) sur `03c5933`. B-003 Android persistant. Backend/frontend verts hors Android selon messages de commits.

## 6. Dépendances

- Backend : FastAPI==0.168.0, SQLAlchemy 2.0.36, sentry-sdk[fastapi]==2.78.0, Starlette 1.10.0, etc.
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit).

## 7. Branches et PRs

- ~57 PRs ouvertes, majoritairement draft (agents OpenHands).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Branch: migration/flutter-multiplatform-2026-11.
- Actives notables : #120 (fix assertion RLS permissive), #119 (inventaire RLS exhaustif + fix grants), #114 (auth fail-closed), #86 (docs all-hands), etc.
- Branches docs multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : suites ~556-566 tests OK (skipped variables), selon commits récents.
- Frontend : typecheck/lint/build verts sur branches.
- Android unit : verts. Instrumented : échecs récurrents (B-003).
- Playwright E2E : verts sur branches antérieures.
- Manquants : charge, sécurité multi-agences exhaustive (en cours via #119), restauration backups, Flutter, non-régression complète.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase + tenant) — renforcement actif (PRs #119/#120).
2. Stripe webhooks.
3. Secrets / config production / Supabase.
4. Échecs CI Android instrumented (B-003) récurrents.
5. Absence de preuves E2E multi-agences et restauration.
6. Dépendances.
7. Protection données IA.
8. Grants excessifs (corrigé partiellement dans #119).
9. Conflits potentiels PR #4 Flutter.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (finaliser revue #119/#120) et Stripe.
3. Stabiliser CI (résoudre B-003 Android ou isoler).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-19 20:06 (ce cycle)** : Audit actualisé. SHA main `03c5933`. CI main échec (B-003 Android + Monty CI). PRs sécurité RLS #119/#120 actives (inventaire exhaustif, correction assertion, fix grants). Backend deps mises à jour (FastAPI 0.168, sentry 2.78). PR #4 intacte. Comparaison à 2026-12-11 : progression sécurité sur branches, main avancée mais CI non verte. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. CI verte alors. 42 PRs.
- Cycles antérieurs : progression continue, Flutter #4 préservée. Aucun 100 % déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
