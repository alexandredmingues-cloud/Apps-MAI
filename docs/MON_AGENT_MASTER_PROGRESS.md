# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-21 14:14 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations avancées, tête actuelle autour de 0039+ sur branches) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Conflits potentiels avec main à résoudre sans fusion.

**Évolution depuis audit précédent (2026-12-11) :** Main stable à SHA `03c5933`. Environ 62 PRs ouvertes (majoritairement draft, agents OpenHands/Codex actifs). PRs récentes notables : #125 (fix reprise anonyme RNIC public sur 401), #124/#123 (sondes RLS permissives et rang directeur), #98 (diagnostic CI Firebase secrets). Issues ouvertes : #93 (plan fiabilisation site), #74 (certification CI PostgreSQL/RLS/ARQ/Firebase), #87 (config multi-agents). CI : Monty CI et Web CRM Validation souvent verts sur branches récentes ; Android instrumented/Firebase config check récurrentement rouge (mismatch secrets project_id). Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés toujours manquantes. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant sous audit continu (sondes RLS). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés, matching amélioré. Tests unitaires + API + Playwright sur branches. Relances auto / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture présente. Garde-fous à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Services présents. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Fix 401 public en cours (PR #125). |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code présent. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Sondes RLS améliorées (PRs #123/#124). Règles Firestore complexes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft intacte. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts. Instrumented/Firebase config rouge (secrets). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci sur branches antérieures. |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`
- `/api/v1/crm/*`
- `/api/v1/billing/*`
- `/api/v1/marketplace/*`
- `/api/v1/portfolio/*`
- `/api/v1/monty-ai/*`
- `/api/v1/notaries-rnic/*` / rnic
- `/api/v1/news/*`
- `/api/v1/price-index/*`
- `/api/v1/mobile-releases/*`
- `/api/v1/interconnect/*`
- `/api/v1/legal-agents/*`

Statut : code présent, tests partiels, isolation multi-agences sous surveillance.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL avancées (tête branches ~0039+). RLS renforcée.
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : présentes, certification issue #74 ouverte.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend (pro + public).
- Workflows : monty-ci.yml, android-instrumented.yml, web-crm-validation.yml.
- Statut CI : verts sur frontend/backend branches récentes ; Android Firebase config check rouge récurrent (B-003 secrets).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit). Aucune inventée.

## 7. Branches et PRs

- ~62 PRs ouvertes, majoritairement draft (agents OpenHands actifs).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Branch: migration/flutter-multiplatform-2026-11.
- Actives notables : #125 (RNIC 401 retry), #124/#123 (RLS detectors), #98 (Firebase CI diagnostic), multiples docs/master-progress-* et agent/*.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest/pytest verts sur CI branches récentes (500+ tests).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented / Firebase config : rouge (secrets mismatch).
- Playwright E2E : verts sur branches (ex. 26 passed sur #125).
- Manquants : charge, sécurité multi-agences exhaustive, restauration backups, Flutter parité, Android release signé complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase + tenant context) — sondes en cours.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase project_id mismatch (B-003).
4. Échecs CI Android instrumented récurrents.
5. Absence de preuves non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels workflows CI (issue #74).
9. Conflits potentiels PR #4 Flutter (à résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented / secrets Firebase).
4. Corriger bugs ouverts avec tests reproductibles (priorité #74 certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM et immobilier.
7. Recherche open-source uniquement si bénéfice réel.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-21 14:14 (ce cycle)** : Audit complet actualisé. SHA main `03c5933`. ~62 PRs open (drafts, agents actifs). PR #125/#124/#123 récentes (RNIC retry, RLS sondes). Issue #74/#93 ouvertes. CI mixte (Android Firebase rouge). PR #4 vérifiée intacte (draft). Comparaison à cycle 2026-12-11 : progression sur branches sécurité/tests, main stable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. 42 PRs. PR #4 intacte.
- **2026-12-06 17:07** : Audit antérieur.
- Comparaison : Progression continue sur branches (sondes RLS, fixes publics), main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
