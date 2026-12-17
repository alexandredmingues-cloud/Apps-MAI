# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-17 09:08 UTC  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à au moins 0034/0039 sur branches, tête actuelle non encore fusionnée complètement sur main) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11) :** Main avancé à SHA `03c5933` (fusion squash PR #108 pour B-008 Sentry). Environ 51 PRs ouvertes (majoritairement draft). Production (monty-saas-api.onrender.com) dégradée : database_configured=false, storage in_memory_fallback, readiness 404 (B-001). CI : backend/frontend/Firestore verts récents ; Android unit/instrumented rouges (B-003 secrets Firebase). Aucune fusion ni déploiement effectué par cet agent.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 % sans preuves E2E multi-agences, charge, restauration, Android Release signé.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit. Non vérifié E2E complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL. Tests unitaires + API + Playwright sur branches. Relances/Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core | Partiellement fonctionnel | Multi-fournisseurs présent. Mémoire/coûts/protection à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC | Partiellement fonctionnel | Isolation en cours. |
| Documents / Copropriété / Espaces | Partiellement fonctionnel | Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS avancées. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING). Parité non démontrée. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unit verts partiels. Instrumented rouge (secrets Firebase B-003). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans PRs récentes. |
| Health / Readiness probes | Défectueux en prod | PR #113 propose correction 503 (non fusionnée). Prod dégradée B-001. |

## 3. API et routes principales (FastAPI v1)

Routes présentes : auth, crm, billing, marketplace, portfolio, monty-ai, notaries-rnic, news, price-index, mobile-releases, interconnect, legal-agents, health/ready.

Statut : code + tests partiels. Isolation multi-agences à confirmer. Production dégradée.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à ~0034+ (ex. 0033 users RLS hardening, 0034 firebase RPC). Tête branches ~0039 (neutral lead assign). Main avancé depuis 0029.
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : présentes, fail-fast renforcé. Certification (issue #74) toujours ouverte.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend.
- Workflows : monty-ci.yml (backend PG tests, frontend lint/typecheck/build, Android unit + release-guard, Firestore).
- CI main : backend/frontend verts récents ; Android rouge (B-003). Production non alignée (dernier deploy ~2026-11-27).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI/Sentry, etc.
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
- À auditer : pip-audit / npm audit. Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~51 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. CONFLICTING. 
- Notables récentes : #113 (readiness 503, draft), #112/#110/#109 (docs B-008), #108 (Sentry resilience, fusionnée en squash), #111 (docs progress), etc.
- Branches docs/master-progress-* et agent/* multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : 550+ tests OK récents (skipped variables selon env PG).
- Frontend : typecheck/lint/build verts.
- Firestore : tests emulator verts.
- Android unit : verts partiels ; instrumented/release rouge (secrets).
- Playwright E2E : verts sur branches.
- Manquants : charge, sécurité multi-agences complets, restauration, Flutter parité, Android release signé, prod réelle.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase + tenant).
2. Stripe webhooks.
3. Configuration production / secrets (B-001, B-003).
4. Échecs CI Android récurrents.
5. Absence preuves non-régression / restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA.
8. Grants CI (issue #74).
9. Conflits PR #4 Flutter.
10. Production dégradée (database non configurée).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (Android secrets B-003) et production (B-001).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-17 09:08 (ce cycle)** : Audit actualisé. SHA main `03c5933`. ~51 PRs open (drafts). Production dégradée (B-001). CI Android rouge (B-003). PR #4 intacte CONFLICTING. Migrations avancées. Comparaison à 2026-12-11 : main avancé (Sentry B-008 fusionné), volume PRs accru, prod non alignée. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. 42 PRs. CI verte. Migrations main 0029.
- Cycles antérieurs : progression sur branches, main stable. Flutter #4 préservée. Aucun 100 % déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
