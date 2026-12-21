# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-21 19:10 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933` (correctif Sentry B-008 le 17/12). ~60–62 PRs ouvertes (majoritairement drafts agents). Travaux actifs sur RLS (sondes permissives, rang de rôle — PR #123/#124), session frontend RNIC (PR #125), et nombreux docs. CI Monty et Web CRM souvent verts ; Android instrumented/unit récurrents rouges (B-003 secrets Firebase incohérents : project_id et longueur). Issue #74 (certification) et #93 (plan fiabilisation) toujours ouvertes. Aucune fusion ni déploiement.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 % sans preuves E2E multi-agences, charge, restauration et Android Release signés.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation sous audit continu. Non vérifié E2E complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Persistance PostgreSQL démontrée sur branches. Relances/Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture présente. Garde-fous à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers + correctifs session (PR #125). |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Sondes RLS actives (PR #123/#124). Policies permissives détectées/testées. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft intacte. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unitaires parfois verts ; instrumentés bloqués par secrets Firebase. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci sur branches antérieures. |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`
- `/api/v1/crm/*`
- `/api/v1/billing/*`
- `/api/v1/marketplace/*`
- `/api/v1/portfolio/*`
- `/api/v1/monty-ai/*`
- `/api/v1/notaries-rnic/*` / RNIC
- `/api/v1/news/*`
- `/api/v1/price-index/*`
- `/api/v1/mobile-releases/*`
- `/api/v1/interconnect/*`
- `/api/v1/legal-agents/*`

Statut : code présent, tests partiels, isolation à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à ~0039 sur branches actives (neutral lead assign). Main plus en retrait.
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : fail-fast renforcé. Certification (issue #74) toujours ouverte.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map…).
- Next.js frontend (pro + public).
- Workflows : `monty-ci.yml`, `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI : verts fréquents hors Android (B-003 secrets).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI/Sentry…
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot).

## 7. Branches et PRs

- ~60–62 PRs ouvertes, majoritairement draft (agents OpenHands/Codex).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**.
- Actives notables : #125 (RNIC session retry), #123/#124 (RLS probes), nombreux docs/master-progress.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest/pytest verts sur CI (500+ tests sur branches récentes).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : intermittents. Instrumented : rouges (secrets).
- Playwright E2E : verts sur branches CRM/RNIC.
- Manquants : charge, sécurité multi-agences exhaustifs, restauration backups, Flutter, non-régression complète, Android release signé.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase rules) — renforcement actif.
2. Stripe webhooks (signature, idempotence).
3. Secrets / configuration production (B-003 Firebase bloquant CI Android).
4. Échecs CI Android récurrents.
5. Absence de preuves non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels (issue #74).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (corriger secrets Firebase pour Android — action humaine).
4. Corriger bugs ouverts avec tests reproductibles (priorité #74, #93).
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source uniquement si bénéfice réel.
8. Maintenir ce registre à chaque cycle.

## 11. Historique des notes

- **2026-12-21 19:10 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. ~60–62 PRs open (drafts). B-003 secrets Firebase confirmé bloquant Android. Travaux RLS et session RNIC actifs. PR #4 intacte. Comparaison à cycle 2026-12-11 : progression sur branches sécurité/docs, main stable, CI Android toujours rouge. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. 42 PRs. CI verte hors instrumented.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée. Aucun « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
