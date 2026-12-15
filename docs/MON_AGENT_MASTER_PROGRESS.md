# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-15 16:20 CET  
**SHA main de référence :** `898090c4970c2296a18ea937ad25c4f985e2c40b` (arbre courant) / base récente `f623fbc492695126d31f04723c5c4bef33f515d2`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à ~0039) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : CONFLICTING/DIRTY.

**Évolution depuis audit précédent (2026-12-11 / PR #104 cycle 2026-12-14) :** 
- Correctifs sécurité fusionnés aujourd'hui (15 déc.) : PR #100 (cap Firebase staff to persisted role), #101 (fail-closed session revalidation), #103 (revalidate session before free RNIC tier), #105 (remove dead Firebase role resolver).
- CI main : échecs persistants sur jobs Android (project_id mismatch `gen-lang-client-0330245181` vs secret FIREBASE_EXPECTED_PROJECT_ID — B-003, action humaine requise). Backend/Firestore/Frontend souvent verts.
- Migrations tête : 0039_neutral_lead_assign (sur branches/main récent).
- PR #4 Flutter vérifiée intacte (draft, non fusionnée, conflits).
- Nombreuses PR draft ouvertes (sécurité, CI, geo, docs).
- Aucune fusion ni déploiement effectué par cet agent.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés non démontrés de manière reproductible sur le SHA courant. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel / Renforcé | Correctifs #100/#105 fusionnés. Isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents (PR #90 ouverte). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel / Renforcé | Correctif #103 fusionné. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS. Correctifs sécurité récents. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. **INTACTE**. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts (quand config OK). Instrumented / config Firebase en échec (secret mismatch). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci dans branches (opt-in, file neutre, rate limit). |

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
- `/api/v1/geo/*` (cadastre/urbanisme en PR)

Statut : code présent, tests unitaires/API partiels, isolation multi-agences renforcée récemment.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL jusqu'à 0039 sur main récent (0001 initial multi-tenant RLS → 0039 neutral lead assign, signed context, role hardening, etc.).
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé. Non toutes validées sur base vierge + production-like de façon exhaustive. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public : annonces, coproprietes, mon-compte, urbanisme, etc.).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit + release guard, Firestore rules), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : échecs Android récurrents (Firebase project_id mismatch). Autres jobs souvent verts. Vercel quota limité.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~50 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés. Branch: migration/flutter-multiplatform-2026-11.
- Correctifs sécurité récents fusionnés (#100, #101, #103, #105).
- Actives notables : #98 (CI Firebase diagnostics), #90 (cadastre/urbanisme), #104/#99 (docs progress), #93 (backlog site web), etc.
- Branches docs/master-progress-* multiples pour audits continus.
- Aucune fusion ni suppression effectuée par cet agent.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main et branches récentes, centaines de tests).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts quand config Firebase alignée. Instrumented / release config : échecs secrets.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets exhaustifs, restauration backups, Flutter, non-régression exhaustive, Android release signé, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours, correctifs récents.
2. Stripe webhooks (signature, idempotence, isolation) — à confirmer par tests.
3. Secrets / configuration production / Firebase project_id mismatch (B-003 — action humaine).
4. Échecs CI Android récurrents.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter ( à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe (poursuivre audits).
3. Stabiliser CI (surtout Android — alignement secrets humain + diagnostics #98).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents, cadastre).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-15 16:20 (ce cycle)** : Audit complet actualisé post-fusions sécurité (#100/#101/#103/#105). SHA courant `898090c...`. CI Android en échec (mismatch project_id). PR #4 vérifiée intacte. Migrations ~0039. Comparaison à cycle 2026-12-14 / 2026-12-11 : progression sécurité sur main, CI Android bloquée par secret. Document mis à jour. Aucune modification métier destructive.
- **2026-12-14** : Cycle PR #104. SHA `f623fbc`. CI échecs Android. Migrations 0039. PR #4 intacte.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
