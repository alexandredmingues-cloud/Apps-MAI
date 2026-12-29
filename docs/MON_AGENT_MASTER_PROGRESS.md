# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-29 22:05 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0039 sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11) :** SHA main avancé à `03c5933` (fix Sentry B-008). CI Monty CI et Android Instrumented **échouent** sur les derniers runs main (ex. run 49939970671 failure). Migrations maintenant jusqu'à 0039 sur main. Nombreuses PRs draft ouvertes (sécurité RLS, CRM, docs). Issue #74 toujours ouverte. PR #4 Flutter intacte.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». CI rouge sur main constitue un risque prioritaires. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation sous audit continu. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés, matching amélioré. Tests sur branches. Relances/Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture présente. Durcissement coûts en cours (PRs A-44). |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code présent. Non vérifié E2E. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS jusqu'à 0039. Nombreuses PRs sécurité ouvertes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft intacte. Parité non démontrée. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unit verts. Instrumented échoue récemment. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (migrations 0038/0039). |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`
- `/api/v1/crm/*`
- `/api/v1/billing/*`
- `/api/v1/marketplace/*`
- `/api/v1/portfolio/*`
- `/api/v1/monty-ai/*` / agents
- `/api/v1/notaries-rnic/*`
- `/api/v1/news/*`
- `/api/v1/price-index/*`
- `/api/v1/mobile-releases/*`
- `/api/v1/interconnect/*`
- `/api/v1/legal-agents/*`

Statut : code présent, tests partiels. Isolation multi-agences sous renforcement.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à 0039 sur main (0001 → 0039 neutral public lead assignment, CRM criteria, RLS hardening, etc.).
- Firestore : règles détaillées + tests emulator.
- Room Android : entities locales.
- Statut : présentes. Certification (issue #74) toujours ouverte. CI récente rouge.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend (pro + public).
- Workflows : `monty-ci.yml`, `android-instrumented.yml`, `web-crm-validation.yml`.
- **Statut CI main :** Rouge sur derniers runs (Monty CI + Android Instrumented). À stabiliser en priorité.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI/Sentry, etc.
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
- À auditer régulièrement (pip-audit, npm audit).

## 7. Branches et PRs

- Nombreuses PRs ouvertes (majoritairement draft), dont sécurité RLS (#133, #132, #129...), CRM, docs, A-44 coûts IA.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits potentiels notés. Aucune action de fusion.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest/pytest. Suites élevées sur branches récentes, mais CI main récente en échec.
- Frontend : typecheck/lint/build.
- Firestore rules : tests emulator.
- Android unit : verts. Instrumented : échecs récents.
- Manquants : charge, restauration backups, Flutter parité, non-régression exhaustive, Android release signé complet.

## 9. Risques de sécurité prioritaires

1. **CI rouge sur main** (Monty CI + Android Instrumented) — priorité immédiate.
2. Isolation multi-agences (RLS + Firebase) — renforcement en cours via PRs.
3. Stripe webhooks (signature, idempotence).
4. Secrets / config production.
5. Dépendances vulnérables potentielles.
6. Protection données IA / coûts / mémoire.
7. Grants excessifs CI (issue #74).
8. Conflits PR #4 Flutter (à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. **Stabiliser CI main** (analyser et corriger échecs Monty CI + Android Instrumented).
3. Sécuriser isolation multi-agences et Stripe.
4. Corriger bugs ouverts avec tests reproductibles (priorité #74).
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre à chaque cycle.

## 11. Historique des notes

- **2026-12-29 22:05 (ce cycle)** : Audit actualisé. SHA main `03c5933`. CI main rouge confirmée (runs récents failure). Migrations main à 0039. PR #4 Flutter vérifiée intacte (draft, non fusionnée). Nombreuses PRs sécurité ouvertes. Comparaison à 2026-12-11 : progression migrations et correctifs, mais régression CI. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. CI verte à l'époque. Migrations 0029.
- Cycles antérieurs : progression continue sur branches, main stable jusqu'à récents échecs CI.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
