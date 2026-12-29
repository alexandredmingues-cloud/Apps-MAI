# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-29 18:10 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL + RLS (migrations 0001 à 0039 sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. PRs empilées (#27, #51, etc.).

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933`. Migrations jusqu'à 0039 fusionnées. CI main : échecs sur Monty CI et Android Instrumented (runs du 17 déc.). Nombreuses PRs draft ouvertes (sécurité RLS A-xx, docs cycles). Web CRM Validation verte sur branches récentes. Issue #74 toujours ouverte. PR #4 intacte.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 %. Preuves E2E multi-agences complètes, tests de charge, restauration, Android Release manquantes.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation sous audit continu (PRs RLS). |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés (0030), matching. Playwright verts sur branches. Relances/Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Multi-moteurs. Durcissement coûts/mémoire en cours (PRs A-44 etc.). |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code présent. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations jusqu'à 0039 + PRs A-28 à A-49 ouvertes (draft). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft. Parité non démontrée. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unit parfois verts, instrumented échecs. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (0038/0039). |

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

Statut : code présent, tests partiels, isolation à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à **0039_neutral_public_lead_assignment** sur main (0001 → 0039).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : présentes. Certification (issue #74) en cours.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend (pro + public).
- Workflows : `monty-ci.yml`, `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main (03c5933) : Monty CI et Android Instrumented en échec (17 déc.). Web CRM Validation verte sur PRs récentes.

## 6. Dépendances

- Backend : FastAPI==0.168.0, SQLAlchemy==2.0.36, Alembic==1.14.0, Redis==5.2.1, Stripe==11.4.1, OpenAI==1.59.6, Sentry==2.78.0 (requirements.txt).
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit).

## 7. Branches et PRs

- Nombreuses PRs ouvertes (draft majoritaire) : sécurité RLS (A-28 à A-49, #128-à #147), docs cycles (all-hands, master-progress), Flutter empilées.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : tests verts sur branches récentes (centaines).
- Frontend : typecheck/lint/build partiels.
- Firestore : tests emulator.
- Playwright E2E : verts sur Web CRM Validation.
- Android : unit variables, instrumented échecs.
- Manquants : charge, sécurité multi-agences exhaustifs, restauration, Flutter parité, non-régression complète.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase) — PRs de durcissement ouvertes (A-33, A-35, A-37, A-43, etc.).
2. Stripe webhooks.
3. Secrets / config production.
4. Échecs CI Android instrumented et Monty CI sur main.
5. Preuves non-régression et restauration absentes.
6. Dépendances.
7. Protection IA / coûts / mémoire.
8. Conflits potentiels sur PR #4 (non fusionner).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (Monty CI + Android instrumented).
4. Corriger bugs avec tests reproductibles (issue #74).
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre.

## 11. Historique des notes

- **2026-12-29 18:10 (ce cycle)** : Audit actualisé. SHA main `03c5933`. Migrations à 0039. CI main rouge (Monty CI / Instrumented). Nombreuses PRs RLS draft. Web CRM verts. PR #4 intacte. Comparaison à 2026-12-11 : progression migrations et branches sécurité, CI main dégradée.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. CI verte alors. Migrations à 0029.
- Cycles antérieurs : progression continue sur branches, main stable jusqu'alors.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
