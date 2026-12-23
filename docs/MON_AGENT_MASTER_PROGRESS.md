# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-23 10:06 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles. Travail sur branche dédiée + PR distincte.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL (16 en CI, 17 local) + RLS + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Conflits avec main notés. Aucune modification apportée à #4.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933`. Nombreuses PRs draft ouvertes (~64), majoritairement générées par agents IA (OpenHands, Codex). Focus récent sur sondes RLS avancées (#126 user-scoped, #127 agency+user mixed tables). Migrations tête `0039_neutral_lead_assign` (selon AGENTS.md). CI Monty CI verte sur branches récentes (ex. 621 tests backend OK sur SHA de #127). PR #4 intacte. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Preuves RLS renforcées sur branches mais dettes identifiées (ex. filtres utilisateur intra-agence sur tables monty_ai_* uniquement applicatifs, pas RLS). Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation sous audit continu. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Persistance PostgreSQL démontrée. E2E navigateur partiels. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture présente. Protection données / mémoire à durcir (dette RLS #127). |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Isolation en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Sondes RLS #126/#127 (25+21 tests, mutations prouvées). Dette A-28 sur monty_ai_*. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits). Parité non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts. Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée. |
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

Statut : code présent, tests partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à `0039_neutral_lead_assign` (tête selon AGENTS.md). Nombreux fichiers versions + SQL.
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : migrations présentes et testées en CI (alembic upgrade head). Certification production-like non complète (issue #74).

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests PostgreSQL, frontend lint/typecheck/build, Android unit + release-guard, Firestore rules). Autres workflows (android-instrumented, web-crm-validation).
- Statut CI : verte sur branches récentes pour backend/frontend. Android instrumented à surveiller.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune inventée.

## 7. Branches et PRs

- ~64 PRs ouvertes, majoritairement draft (agents IA).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main. Branch: migration/flutter-multiplatform-2026-11.
- Actives notables récentes : #127 (sonde RLS agency+user A-26, 25 tests, 621 suite OK), #126 (sonde user_id A-15, 21 tests), #86 (config multi-agents All Hands).
- Branches docs/master-progress-* pour audits continus.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (621 tests OK sur SHA #127, skipped=19). Sondes RLS avec mutations prouvées.
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented / Release : partiels (secrets requis).
- Playwright E2E : verts sur branches.
- Manquants / partiels : tests de charge, sécurité multi-agences exhaustifs, restauration backups, Flutter, non-régression exhaustive, ARQ restart complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase) — dettes identifiées (A-28 monty_ai_* intra-agence), sondes en cours.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase.
4. Échecs CI Android instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts (dette RLS).
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter (résoudre sans fusion).
10. Production API en repli mémoire (B-001 historique).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (corriger A-28 via migration dédiée + revues) et Stripe.
3. Stabiliser CI (Android instrumented, certification #74).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM et immobilier.
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-23 10:06 (ce cycle)** : Audit actualisé. SHA main `03c5933`. ~64 PRs open (drafts, agents IA). PRs #126/#127 apportent sondes RLS avancées (user-scoped + mixed agency/user) avec tests + mutations. Dette A-28 documentée (filtres monty_ai_* applicatifs seulement). Migrations tête 0039. CI verte sur SHA récents (621 tests). PR #4 intacte. Comparaison à 2026-12-11 : progression sécurité RLS sur branches, main avancée. Document mis à jour sur branche dédiée. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. 42 PRs open. PR #82/#81. Migrations 0029/0039. PR #4 intacte.
- **2026-12-06 17:07** : Audit complet. Migrations 0029. Issue #74. PR #4 intacte.
- **2026-12-06 15:10** : Premier cycle Grok — registre créé.
- Comparaison : Progression continue sur branches (sondes RLS), main stable avancée. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
