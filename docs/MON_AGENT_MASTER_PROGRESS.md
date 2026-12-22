# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-22 19:15 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (fix Sentry B-008 : télémétrie ne bloque plus le démarrage API)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16/17 + RLS (migrations 0001 → 0039 neutral public lead assignment sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés.

**Évolution depuis audit 2026-12-11 :** Main à `03c5933`. Migrations sur main jusqu’à **0039**. Activité intense sur branches sécurité RLS (sondes user_id, rangs de rôles, PR #126 et similaires), docs all-hands (cycles 00-xx), corrections factuelles. ~63 PRs ouvertes (majoritairement draft), ~24 issues ouvertes. CI Monty CI souvent verte sur main/branches test ; échecs récurrents sur branches docs pour mismatch Firebase `project_id` (**B-003**). Backend tests ~556–596 OK, Playwright verts sur branches récentes. B-008 (Sentry) corrigé sur main.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés manquantes. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Isolation tenant sous audit (sondes RLS). E2E multi-agences non complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires/API/Playwright OK. Relances/Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core | Partiellement fonctionnel | Multi-fournisseurs présent. Mémoire, protection données, coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Isolation tenant en cours. |
| Documents / Copropriété / Espaces vendeur-acquéreur | Partiellement fonctionnel | Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Firestore ~993 lignes. Migrations RLS jusqu’à 0039. Sondes sécurité actives. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts. Instrumented à finaliser / échecs. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (opt-in, file neutre, rate limit). |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`, `/crm/*`, `/billing/*`, `/marketplace/*`, `/portfolio/*`, `/monty-ai/*`, `/notaries-rnic/*`, `/news/*`, `/price-index/*`, `/mobile-releases/*`, `/interconnect/*`, `/legal-agents/*`

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer via sondes RLS.

## 4. Modèles de données & Migrations

- PostgreSQL : **0001 → 0039** sur main (neutral public lead assignment, public lead routing opt-in, users RLS hardening, firebase client identity, etc.).
- Firestore : règles complexes + `firestore.test.js` (~1500 lignes).
- Room Android : entities locales.
- Issue #74 : certification CI PostgreSQL/RLS/ARQ/Firebase toujours ouverte.

## 5. Interfaces & Workflows

- Android Compose, Next.js frontend, workflows : `monty-ci.yml`, `android-instrumented.yml`, `web-crm-validation.yml`.
- CI main : majoritairement verte. Android instrumented souvent rouge. **B-003** (Firebase project_id ≠ attendu) sur branches docs.

## 6. Dépendances (backend main)

```
fastapi==0.168.0, sqlalchemy[asyncio]==2.0.36, alembic==1.14.0,
redis==5.2.1, arq==0.26.1, stripe==11.4.1, openai==1.59.6,
sentry-sdk[fastapi]==2.78.0, ...
```
À auditer : vulnérabilités (pip-audit, npm audit, Dependabot).

## 7. Branches et PRs

- ~63 PRs ouvertes (drafts).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**.
- Actives : #126 (sonde RLS user_id), #125 (RNIC public), #124 (rang directeur), branches docs/all-hands, master-progress.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : ~556–596 tests OK sur branches récentes.
- Frontend : typecheck + lint + build verts.
- Firestore rules : emulator verts.
- Android unit : verts. Instrumented : à surveiller.
- Playwright E2E : verts sur branches CRM/sécurité.
- Manquants : charge, sécurité multi-agences exhaustive, restauration backups, Flutter, non-régression complète, Android release, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase + contexte tenant) — renforcement en cours.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / config production / Supabase RLS.
4. Échecs CI Android instrumented + **B-003** Firebase project_id.
5. Absence de preuves non-régression / restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Issue #74 (certification CI).
9. Conflits PR #4 (à résoudre sans fusion).
10. B-008 Sentry corrigé sur main.

## 10. Prochaines priorités (ordre strict)

1. Préserver l’existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (Android instrumented + B-003 Firebase).
4. Corriger bugs ouverts avec tests reproductibles (priorité #74).
5. Compléter stratégie de tests.
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-22 19:15 (ce cycle)** : Audit actualisé. SHA main `03c5933`. Migrations 0039 sur main. ~63 PRs, ~24 issues. B-003 noté, B-008 corrigé. PR #4 intacte (draft). Comparaison à 2026-12-11 : progression sécurité RLS + stabilisation main. Aucune modification métier destructive.
- **2026-12-11 14:15** : SHA `44a1286`. 42 PRs. CI verte. PR #4 CONFLICTING.
- Cycles antérieurs : progression sur branches, main stable. Flutter #4 préservée. Aucun « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l’audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
