# MON-AGENT — Registre de pilotage central

**Date de mise à jour :** 2026-12-04 17:07 CET (cycle autonome continu)  
**Branche de référence analysée :** `main` (SHA `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`) + branches actives (fix/certification-2026-12-02, PR #64, #63, #75, #4, #76, etc.)  
**Auteur :** Audit autonome continu (Grok 4.7)  
**Statut :** Audit actualisé — aucune fonctionnalité déclarée 100 % sans preuve d’exécution reproductible. Comparaison systématique aux audits précédents (branche `docs/master-progress-continuous-grok-2026-12-04-v4` et antérieurs).

## 1. État réel du projet

Plateforme immobilière multi-pays (FR active, PT isolé & prêt) tri-plateforme :
- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0029+) + Redis (rate limiting + ARQ) + Stripe + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (draft, ouverte, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Head de PR #4 sur SHA ancien (aed6a55), base main historique.

**Évolution depuis audit précédent (15:30 CET 04/12) :** Confirmation de l'état. Aucune fusion ni déploiement depuis. PR #4 Flutter confirmée ouverte, draft=true, non fusionnée. CI main verte (dernier run Monty CI success). ~22 issues ouvertes, majoritairement P0 certification/CRM/sécurité. Dependabot alerts désactivés. Nombreuses PRs draft. Aucune modification destructive. Aucun code scanning alert.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit (PRs #63, #56, #23). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré (PR #64). Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent (portfolio_router, models). Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks (abonnements, Pack Vendeur, Pass RNIC) | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours (PR #63). |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées (memberUids + status ACTIVE + claims). Migrations RLS jusqu'à 0029. PRs sécurité ouvertes. Rapport SECURITY.md détaillé. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes (PR #64). |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*` (Firebase exchange, sessions)
- `/api/v1/crm/*` (contacts, acquéreurs, vendeurs, matching)
- `/api/v1/billing/*` (Stripe checkout, webhooks)
- `/api/v1/marketplace/*`
- `/api/v1/portfolio/*`
- `/api/v1/monty-ai/*`
- `/api/v1/notaries-rnic/*`
- `/api/v1/news/*`
- `/api/v1/price-index/*`
- `/api/v1/mobile-releases/*`
- `/api/v1/interconnect/*`
- `/api/v1/legal-agents/*`

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : ~22+ migrations SQL (0001 initial multi-tenant RLS → 0029 DVF geospatial, signed context, role hardening, etc.).
- Firestore : règles complexes (agencies, members, properties, clients, seller_dossiers, etc.) + tests (firestore.test.js).
- Room Android : entities locales (Acquereur, etc.).
- Statut : migrations présentes, fail-fast renforcé sur certaines PRs. Non toutes validées sur base vierge + production-like. Issue #74 cible certification 0032-0036.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend tests, frontend typecheck/lint/build, Android unit, Firestore rules). Autres workflows sur branches (web-crm-validation, android-instrumented, flutter).
- Statut CI main : verte pour Monty CI. Android instrumented souvent rouge. Vercel quota limité. Échecs récents sur branches d'intégration sécurité. Lint frontend historique avec || true à corriger.

## 6. Dépendances

- Backend : FastAPI 0.115.6, SQLAlchemy 2.0.36, Alembic 1.14.0, Redis 5.2.1, Stripe 11.4.1, OpenAI 1.59.6, etc. (requirements.txt).
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot — actuellement désactivé).

## 7. Branches et PRs

- ~37+ PRs ouvertes, majoritairement draft.
- PR #4 Flutter : ouverte, draft, non fusionnée (obligatoire — vérifiée via API, draft=true, state=open). Head SHA aed6a55, mergeable_state dirty.
- Actives : #64 (CRM web, CI verte), #63 (isolation tenant), #60 (Supabase RLS secrets), #75 (Coolify prep), #76 (registre précédent), #56/#54 sécurité, #58 intégration, etc.
- Branches docs/master-progress-* multiples pour audits continus.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts sur main et branches récentes, ex. 423+ tests).
- Frontend : typecheck + lint + build verts sur branches récentes ; lint historique avec || true non validé.
- Firestore rules : tests emulator verts.
- Android unit : verts. Instrumented : à surveiller.
- Playwright E2E : verts sur branches CRM (7 tests).
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter, non-régression exhaustive, Android release, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android instrumented récurrents et sur branches d'intégration.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles (Dependabot désactivé).
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Lint frontend non strict (|| true) dans certains workflows historiques.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android instrumented et branches d'intégration ; corriger lint frontend).
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.

## 11. Historique des notes

- **2026-12-04 17:07 (ce cycle)** : Audit complet actualisé. Confirmation PR #4 ouverte/draft/non fusionnée. CI main verte confirmée. Aucun code scanning alert. 22 issues ouvertes listées. Dependabot désactivé noté. Comparaison à audits précédents. Document mis à jour sur nouvelle branche. Aucune modification métier destructive.
- **2026-12-04 15:30** : Audit complet actualisé. Confirmation PR #4 ouverte/draft/non fusionnée. CI main verte confirmée. 22 issues ouvertes listées. Dependabot désactivé noté. Comparaison à audits précédents. Document mis à jour sur nouvelle branche. Aucune modification métier destructive.
- **2026-12-04 13:05** : Audit complet actualisé. Confirmation PR #4 ouverte/draft/non fusionnée via API. Note sur lint frontend || true. Comparaison à audits précédents. Document mis à jour sur nouvelle branche. Aucune modification métier destructive. Open issues et PRs listées.
- **2026-12-04 12:10** : Audit complet actualisé. Clone local réussi. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, plus récentes sur branches certif), CI récente verte. Issue #74 avec preuves sur branche fix/certification. Comparaison à audits précédents. Document mis à jour. Aucune modification métier destructive. PR #4 vérifiée intacte. Open issues listées. Branche dédiée créée depuis main.
- **2026-12-04 09:07** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, plus récentes sur branches certif), CI récente verte. Issue #74 avec preuves sur branche fix/certification. Comparaison à audits précédents. Document mis à jour. Aucune modification métier destructive. PR #4 vérifiée intacte. Open issues listées. Branche dédiée créée depuis main.
- **2026-12-03 23:11** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations (jusqu'à 0029 sur main, plus récentes sur branches certif), CI récente verte. Issue #74 avec preuves sur branche fix/certification. Comparaison à audits précédents. Document mis à jour. Aucune modification métier destructive. PR #4 vérifiée intacte. Open issues listées.
- **2026-12-03 21:08** : Audit complet actualisé. Confirmation structure, règles Firestore, migrations, CI main verte. Comparaison à audits précédents. Échecs CI notés. Issue #74 intégrée comme priorité. Document mis à jour. Aucune modification métier destructive. PR #4 vérifiée intacte.
- **2026-12-03 18:09** : Audit complet actualisé. Confirmation structure, règles Firestore détaillées, migrations jusqu'à 0029, CI main verte.
- **2026-12-03 (précédent)** : Mise à jour continue. CI main verte, activité CRM/sécurité.
- **2026-12-02** : Création et mises à jour multiples du registre.

---
*Document maintenu de manière autonome et continue. Comparaison systématique aux audits précédents. Aucune déclaration de 100 % sans preuves. PR #4 Flutter reste ouverte, en brouillon et non fusionnée. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
