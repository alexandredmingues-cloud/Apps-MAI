# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-31 10:05 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à ~0039 sur main selon AGENTS.md, branches jusqu'à 0045) + Redis + Stripe + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. PR #27 empilée dessus. Statut : CONFLICTING probable avec main actuelle.

**Évolution depuis audit précédent (PR #144 cycle 2026-12-28) :** Main stable à SHA `03c5933` (plusieurs jours sans mouvement). ~84 PRs ouvertes (majoritairement drafts, empilées). Activité intense All Hands / OpenHands sur sécurité RLS (A-33/A-35/A-37 etc.), coûts IA (A-44), CI harness (A-48 deadlock, A-49 app path). Issue #74 (certification CI) toujours ouverte. PR #4 Flutter intacte. Aucune fusion ni déploiement effectué par cet agent.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés manquantes. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant renforcée sur branches (RLS signed context, persisted role). Non vérifié E2E complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Persistance PostgreSQL démontrée. Playwright sur branches. Relances auto / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié bout-en-bout. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | A-44 sur branches : kill-switch, daily budget, fail-closed, confidentialité portail. Mémoire et coûts durcis progressivement. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Non vérifié E2E. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations jusqu'à 0045 sur branches. Policies persistées, signed context, demotion revocation (PRs #128 etc.). Anomalies A-37 notées. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft intacte. Parité non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts. Instrumented souvent rouge. Release secrets manquants. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans PRs antérieures. |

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

Statut : code présent, tests partiels, isolation multi-agences en cours de durcissement.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à ~0039 sur main (selon AGENTS.md tête `0039_neutral_lead_assign`). Branches jusqu'à 0045 (agent daily spend RPC).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : fail-fast et RLS renforcés sur branches. Certification issue #74 ouverte.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend.
- Workflows : `monty-ci.yml` (backend, frontend, Android unit, Firestore), `web-crm-validation.yml`, `android-instrumented.yml`.
- Statut CI main : backend/frontend généralement verts ; Android instrumented rouge permanente (B-003). Production API en repli mémoire sans base/RLS (B-001).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI etc.
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
- À auditer régulièrement : vulnérabilités (pip-audit, npm audit).

## 7. Branches et PRs

- ~84 PRs ouvertes, majoritairement draft et empilées.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés.
- Notables récentes : #149 (A-48 deadlock harness), #148/#145 (A-44 kill-switch & cost contract), #147 (A-49 CI app path), #144 (docs progress), #143 (all-hands), #128 (RLS demotion revocation), etc.
- Branches docs/master-progress-* multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest/pytest verts sur CI et branches (jusqu'à 700+ tests).
- Frontend : typecheck/lint/build verts.
- Firestore rules : verts.
- Android unit : verts. Instrumented : à finaliser.
- Playwright E2E : verts sur branches CRM.
- Manquants : charge, sécurité multi-agences exhaustifs, restauration backups, Flutter parité, Android release signé, non-régression complète.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase) — renforcement actif, anomalies résiduelles (A-37).
2. Stripe webhooks.
3. Secrets / config production / Supabase.
4. Échecs CI Android instrumented.
5. Production en repli mémoire (B-001).
6. Protection données IA / mémoire / coûts (en cours).
7. Grants excessifs CI.
8. Conflits PR #4 Flutter.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (Android instrumented, deadlock harness #149).
4. Corriger bugs ouverts avec tests reproductibles (issue #74).
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-31 10:05 (ce cycle)** : Audit actualisé. SHA main `03c5933` stable. ~84 PRs open (drafts empilées). Activité sécurité RLS et CI harness (A-48, A-44, A-49). PR #4 vérifiée intacte. Comparaison à cycle 2026-12-28 (PR #144) : progression sur branches, main inchangée. Document mis à jour. Aucune modification métier.
- **2026-12-28** : Cycle PR #144. SHA main confirmé. Production en repli (B-001). Android rouge (B-003).
- **2026-12-11** : Audit précédent sur SHA antérieur.
- Comparaison : Progression continue sur branches sécurité/CI, main stable. Flutter #4 préservée. Aucun 100 % déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
