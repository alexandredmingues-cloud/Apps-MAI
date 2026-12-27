# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-27 11:04 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (2026-12-17, fix Sentry B-008)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (mergeable_state: dirty, conflits), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Main non protégée (`protected: false`).

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à **0039** sur main : neutral public lead assignment) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet. FastAPI 0.168.0, sentry-sdk[fastapi]==2.78.0.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : draft, mergeable_state dirty (conflits avec main avancée). Dernière mise à jour PR 2026-11-29.

**Évolution depuis audit précédent (2026-12-11 sur main) :** Main avancée à `03c5933` (fix Sentry empêchant le démarrage). Migrations main à 0039. Nombreuses PRs draft empilées (sécurité RLS 0040–0044 sur #128/#132/#133 etc., cycles all-hands docs). ~70+ PR ouvertes (majoritairement drafts). Issues ouvertes : 24 (dont #87 all-hands agents, #93 plan site web, #74 certification CI). PR #4 intacte. Aucune fusion ni déploiement effectué par cet agent.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 %. Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés toujours manquantes de manière reproductible sur main.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit continu sur branches. Non vérifié E2E multi-agences complet sur main. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés (0030+), matching amélioré. Tests sur branches. Relances auto / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Durcissement mémoire/coûts/réponses vérifiables en cours sur branches (0042+). |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant renforcée sur branches. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS jusqu'à 0039 sur main. Durcissements 0040–0044 (rôle persisté, identity gate) sur PRs draft empilées. Règles Firestore complexes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented souvent rouge (B-003 project_id mismatch). Release secrets manquants → guard non bloquant. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur main depuis 0038/0039) | Opt-in, file neutre, rate limit. |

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

Statut : code présent sur main, tests unitaires/API partiels, isolation multi-agences à confirmer de bout en bout.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à **0039_neutral_public_lead_assignment** sur main (chaîne continue depuis 0001). Fichiers .py/.sql appariés.
- Sur branches draft : jusqu'à 0044 (identity gate Monty AI, persisted role tenant, demotion revocation — PRs #128, #132, #133 etc.).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes et testées sur CI (alembic upgrade head). Certification production-like (issue #74) toujours ouverte. Main non protégée.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests PostgreSQL, frontend lint/typecheck/build, Android unit + release guard, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : verte pour Monty CI sur dernier commit. Android instrumented récurrentement rouge (B-003). Vercel previews actives.

## 6. Dépendances

- Backend : FastAPI==0.168.0, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, sentry-sdk[fastapi]==2.78.0, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée. Code scanning non activé (404).

## 7. Branches et PRs

- ~70+ PRs ouvertes, majoritairement draft (cycles all-hands docs, correctifs RLS empilés).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state: dirty (conflits). Branch: migration/flutter-multiplatform-2026-11. Base obsolète.
- Actives notables : PRs sécurité #128 (0040/0041), #132 (0043), #133 (0044), nombreux docs/all-hands-* .
- Branches docs/master-progress-* et agent/* multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main et branches récentes, 500+ tests reportés).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : échecs récurrents (project_id stub vs attendu).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets sur main, restauration backups, Flutter, non-régression exhaustive, Android release signé, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement actif sur branches draft (0040+), non encore sur main.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning. Main non protégée.
4. Échecs CI Android instrumented récurrents (B-003).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter (base obsolète).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (fusionner progressivement les correctifs RLS validés) et Stripe.
3. Stabiliser CI (surtout Android instrumented B-003 et branches d'intégration).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion (rebase ou update base).

## 11. Historique des notes

- **2026-12-27 11:04 (ce cycle)** : Audit complet actualisé. SHA main `03c5933` (Sentry B-008). Migrations main à 0039. ~70+ PRs draft ouvertes (RLS 0040–0044, all-hands docs). 24 issues ouvertes. PR #4 vérifiée intacte (draft, dirty). CI main verte hors instrumented récurrents. Comparaison à cycle 2026-12-11 : main avancée, durcissements sécurité sur branches, registre main obsolète. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte. Comparaison à cycle 2026-12-10 / 2026-12-06 : progression sur branches, main stable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte. Comparaison à audits précédents (notamment 15:10 CET). Document mis à jour. Aucune modification métier destructive. PR #4 vérifiée intacte (conflits notés). Open issues et PRs listées.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- **2026-12-04 20:05** : Cycles précédents ont mis à jour le registre (non encore fusionné sur main).
- Comparaison : Progression continue sur branches (sécurité RLS, docs), main stable mais en retard sur les derniers correctifs. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
