# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-28 15:11 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad` (figé depuis ~2026-12-17, 11 jours)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à ~0039 sur main, 0040–0045 sur branches) + Redis + Stripe + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Conflits avec main.

**Évolution depuis cycles précédents (11–26 décembre) :** Main stable à `03c5933`. Activité intense d'agents (All Hands cycles 00-120+) sur branches de sécurité RLS. ~81 PR ouvertes (78+ brouillons), ~460 branches, 24 issues. 0 PR APPROVED. CI backend/frontend/Firestore/Playwright généralement verts ; Android permanent rouge (B-003). Production API en repli mémoire (B-001). PR #4 intacte.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Production non opérationnelle (pas de persistance/RLS). Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase | Partiellement fonctionnel | Code + tests. Isolation sous renforcement (branches). Non E2E complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances) | Partiellement fonctionnel | Critères persistés PostgreSQL sur branches. Tests unitaires/API/Playwright partiels. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet. |
| Marketplace / Annonces | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Code présent. Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture présente. Plafond journalier BUYER/SELLER corrigé sur #142 (0045, non fusionné). |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC | Partiellement fonctionnel | Routers présents. |
| Documents / Copropriété / Espaces | Partiellement fonctionnel | Code Android + backend. Non bout-en-bout. |
| Multi-agences isolation (RLS + Firebase) | Partiellement fonctionnel / En renforcement | Policies durcies 0040–0045 sur branches. Main et production non alignés. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux | Unit OK. Instrumented bloqués B-003. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches. Production absente. |
| Public leads / Neutral queue | Partiellement fonctionnel (branches) | Durci sur branches antérieures. |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`, `/crm/*`, `/billing/*`, `/marketplace/*`, `/portfolio/*`, `/monty-ai/*`, `/notaries-rnic/*`, `/price-index/*`, `/legal-agents/*`, etc.
Statut : code + tests partiels sur branches. Isolation multi-agences à confirmer. Production dégradée.

## 4. Modèles de données & Migrations

- PostgreSQL : ~0039 sur main ; 0040–0045 sur stack (#128 A-33/A-35, #133 A-43, #142 A-44).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
Statut : migrations additives sur branches. Non toutes validées production-like. Production sans base.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map…).
- Next.js frontend (pro + public).
- Workflows : `monty-ci.yml` (backend, frontend, Android unit, Firestore), `web-crm-validation.yml`, `android-instrumented.yml`.
CI main/branches : backend/frontend verts ; Android rouge permanente (B-003).

## 6. Dépendances

- Backend : FastAPI 0.168.0, SQLAlchemy 2.0.36, Alembic 1.14.0, Stripe 11.4.1, etc.
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
À auditer : vulnérabilités (pip-audit, npm audit). Aucune inventée.

## 7. Branches et PRs

- ~81 PR ouvertes, majoritairement draft. ~460 branches.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main.
- Stack notable : #128 (RLS demotion/persisted role), #133 (A-43 identity membership 0044), #142 (A-44 daily budget 0045, dépend #133). CI verte sur têtes.
- Branches docs/master-progress-* et all-hands multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest (556–690 tests OK selon branches, skipped ARQ/APK).
- Frontend : lint/typecheck/build verts.
- Firestore rules : emulator verts.
- Android unit : verts. Instrumented : échec permanent B-003.
- Playwright E2E : verts sur branches CRM.
Manquants : charge, sécurité multi-agences exhaustifs, restauration backups, Flutter, non-régression complète, Android release signé.

## 9. Risques de sécurité prioritaires

1. **B-001 P0** : Production API en repli mémoire (pas de PostgreSQL/RLS/persistance). Health trompeur. Logs Render / vars d'env à vérifier par humain.
2. Isolation multi-agences (RLS stack non fusionnée + production).
3. **B-003** : CI Android rouge (secrets Firebase incohérents) — tests instrumentés jamais exécutés.
4. Stripe webhooks (signature, idempotence, isolation).
5. Secrets / config production.
6. **B-002** : Protection de `main` inactive.
7. Dette de backlog (81 PR draft).
8. Protection données IA / mémoire / coûts.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser : revues 08/09 sur #133/#142, puis fusion contrôlée de la stack RLS (décision humaine).
3. Stabiliser CI (aligner secrets Firebase B-003 — décision humaine).
4. Débloquer production B-001 (logs Render / variables d'environnement — décision humaine).
5. Compléter tests (multi-agences, non-régression, Android, restauration).
6. Améliorer CRM (Kanban, relances) et immobilier (estimation, DVF).
7. Maintenir ce registre à chaque cycle.

## 11. Historique des notes

- **2026-12-28 15:11 (ce cycle)** : Audit complet actualisé. SHA main `03c5933` figé. ~81 PR open (drafts). Stack RLS 0040–0045 (#128/#133/#142) CI verte. Production B-001 repli mémoire confirmé. Android B-003 rouge permanente. PR #4 Flutter intacte (conflits). Comparaison aux cycles 11–26 décembre : progression sur branches sécurité, main et production stables dans leur état dégradé. Aucune modification métier.
- **2026-12-11** : Audit précédent (SHA alors `44a1286`). 42 PR. CI verte. PR #4 intacte.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée. Aucun 100 % déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
