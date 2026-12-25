# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-25 13:15 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL (RLS avancé, migrations au-delà de 0034 sur main, jusqu'à 0042+ sur branches de sécurité) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Conflits potentiels avec main.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933` (inclut correctifs Sentry B-008, upgrades dépendances, revalidation sessions RNIC, etc.). Nombreuses PRs draft ouvertes (~66 total, majorité draft) centrées sur durcissement RLS multi-agences et isolation utilisateur Monty AI (ex. #128 A-33/A-35 avec migrations 0040/0041, #129 A-28 avec 0042, #127 sondes RLS). CI Monty CI sur main en échec (runs récents conclusion failure, liés principalement à jobs Android / secrets Firebase B-003). Travail multi-agents intensif (OpenHands, etc.) documenté dans PR #86 et cycles all-hands. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes, Android Release signés et CI verte stable ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant renforcée sur branches (RLS signed context, persisted role). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Persistance PostgreSQL démontrée sur branches. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel / En renforcement | Architecture multi-moteurs présente. Isolation utilisateur en cours (PR #129 migration 0042). Mémoire contrôlée, protection données à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant renforcée. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement intensif | Migrations RLS avancées (0040-0042 sur branches). Sondes et policies utilisateur/agence en cours. Règles Firestore détaillées. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (non fusionnée). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented et secrets Firebase (B-003) en échec récurrent. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences en cours de durcissement via RLS.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL nombreuses sur main (au moins jusqu'à 0034+ ; signed context, role hardening, Firebase RPC trust, etc.). Sur branches de sécurité : 0040 (demotion rank), 0041 (persisted role tenant), 0042 (Monty AI user scoped).
- Firestore : règles complexes + tests (firestore.test.js).
- Room Android : entities locales.
- Statut : migrations présentes et testées localement sur bases jetables dans les PRs de sécurité. Non toutes validées sur base production-like. Certification CI (issue #74) toujours pertinente.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (tri-platform), `android-instrumented.yml`, `web-crm-validation.yml`, `monty-audit.yml`, etc.
- Statut CI main : échecs récurrents (Android / secrets Firebase B-003). Backend tests souvent verts (500+ tests). Vercel et autres à surveiller.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI/Sentry, etc. (upgrades récents sur main).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~66 PRs ouvertes, majoritairement draft (travail multi-agents).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Contrainte respectée.
- Actives notables sécurité : #129 (A-28 Monty AI user scope, migration 0042, empilée sur #128), #128 (A-33/A-35 révocation RLS après rétrogradation, 0040/0041), #127 (sondes RLS agency+user), #86 (docs all-hands multi-agents).
- Branches docs/master-progress-* et agent/* multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest (verts sur nombreuses branches, 500-600+ tests avec skips).
- Frontend : typecheck + lint + build souvent verts.
- Firestore rules : tests emulator.
- Android unit : verts. Instrumented / secrets : échecs (B-003).
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets en production-like, restauration backups, Flutter, non-régression exhaustive, Android release signé, ARQ restart réel.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement intensif en cours (policies utilisateur, persisted role, demotion).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase (B-003) / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts (en cours via #129).
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits potentiels sur PR #4 Flutter (sans fusion).
10. Déploiement API production historique en échec (B-001 documenté).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe (poursuivre revues sur #128/#129 sans fusion).
3. Stabiliser CI (surtout Android instrumented / secrets Firebase B-003).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Documenter blocages (secrets, accès externes) et poursuivre tâches indépendantes.

## 11. Historique des notes

- **2026-12-25 13:15 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. CI main en échec (Android/secrets). ~66 PRs open (drafts, focus RLS #128/#129). Migrations main avancées, branches sécurité à 0042. PR #4 intacte. Comparaison à cycle 2026-12-11 : progression significative sur durcissement RLS multi-agences/utilisateur via agents, main avancée mais CI instable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte. Comparaison à cycle 2026-12-10 / 2026-12-06 : progression sur branches, main stable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-06 17:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, 45 versions). CI main verte. Issue #74 ouverte. Comparaison à audits précédents (notamment 15:10 CET). Document mis à jour. Aucune modification métier destructive. PR #4 vérifiée intacte (conflits notés). Open issues et PRs listées.
- **2026-12-06 15:10** : Premier cycle Grok sur main — registre créé, inventaire initial, priorités sécurité/stabilisation.
- **2026-12-04 20:05** : Cycles précédents ont mis à jour le registre (non encore fusionné sur main).
- Comparaison : Progression continue sur branches (surtout sécurité RLS), main avancée mais CI instable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
