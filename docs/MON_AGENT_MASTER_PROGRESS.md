# MON-AGENT — Registre de pilotage central

**Date de l'audit :** 2026-12-07 (CET)  
**SHA main de référence :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Branche de travail :** `docs/master-progress-init-grok-2026-12-07`  
**PR associée :** (ouverte en brouillon, non fusionnée)  

> Document vivant. Comparaison systématique aux audits précédents (aucun fichier existant sur main à ce jour). Aucune déclaration de 100 % sans preuves.  
> Règles absolues respectées : aucune fusion, aucun déploiement production, aucune suppression, PR #4 Flutter conservée ouverte/brouillon/non fusionnée.

## 1. État réel du projet

- **Architecture :** Tri-plateforme (Android Kotlin + Web Next.js + Backend FastAPI/PostgreSQL + Redis/ARQ).
- **Main :** Stable sur le SHA ci-dessus. CI Monty CI configurée (backend tests + PostgreSQL, Firestore rules, frontend typecheck/lint/build, Android unit tests).
- **Migrations PostgreSQL :** 0001 à 0029 (RLS multi-tenant, signed context, etc.).
- **PR #4 (Flutter) :** Ouverte, draft, non fusionnée, état `dirty` (conflits). Contrainte absolue : rester ainsi.
- **Nombreuses PR draft ouvertes** (docs, fixes sécurité, CRM, infra, etc.) — aucune fusion effectuée par cet agent.
- **Firebase / Firestore / Room / Kotlin :** Conservés. Remplacement non démontré.

## 2. Inventaire des fonctionnalités (statut réel)

| Domaine | Fonctionnalité | Statut | Notes |
|---------|-----------------|--------|-------|
| Auth | Register / Login / Dev-session / Team invites | Partiellement fonctionnelle | Code + tests unitaires présents. Multi-agence / RLS non prouvée end-to-end en prod. |
| CRM | Contacts, acquéreurs, vendeurs, matching | Partiellement fonctionnelle | Critères persistés dans certaines branches/PRs. Persistance et isolation non certifiées sur main. |
| CRM | Kanban, historique, relances, visites, offres | Non vérifiée / partielle | Code existant, tests incomplets. |
| Immobilier | Estimation, DVF, DPE, cadastre, urbanisme | Partiellement fonctionnelle | Services Android + backend présents. Fiabilité et données réelles non prouvées. |
| Immobilier | Mandats, espace vendeur/acquéreur, documents, copropriété | Partiellement fonctionnelle | Portails Compose présents. Parité et sécurité multi-agence à auditer. |
| Marketplace / Portfolio / Leads | Annonces, pipeline, leads publics | Partiellement fonctionnelle | Routers et migrations présents. |
| Billing | Stripe Checkout + Webhooks (abonnements, packs) | Partiellement fonctionnelle | Code présent. Audit webhooks et isolation requis. |
| IA | Monty AI Core multi-fournisseurs, chatbot | Partiellement fonctionnelle | Architecture présente. Mémoire, coûts, vérifiabilité à renforcer. |
| Mobile | Android Kotlin (Compose, Room, Firebase) | Fonctionnelle (compilation/tests unitaires) | CI compile + unit tests. Release APK / navigation non certifiés. |
| Mobile | Flutter multiplateforme | Absente / socle seulement | PR #4 : squelette + CI. Pas de parité métier. |
| Web | Next.js (espace pro + public) | Partiellement fonctionnelle | Typecheck/build OK en CI. Lint parfois problématique. E2E limités. |
| Sécurité | RLS multi-agence, Firebase rules, isolation | Partiellement fonctionnelle | Nombreuses migrations et PR de durcissement. Non prouvée en conditions réelles. |

**Légende :** Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

## 3. API et routes principales (`/api/v1`)

- Health, Auth (register, login, dev-session, team invites, Firebase exchange)
- CRM router
- Marketplace router
- Billing router (Stripe)
- Portfolio, Interconnect, Legal agents, Notaries/RNIC
- Monty AI router
- Mobile releases, Price index, News

Toutes les routes existent en code. Isolation tenant et tests d'intégration complets non certifiés sur main.

## 4. Modèles de données et migrations

- PostgreSQL : migrations 0001–0029 (RLS, signed context, marketplace, AI, mobile releases, DVF geospatial, etc.).
- Firestore : règles + tests émulateur présents.
- Room (Android local) + entités CRM.
- Modèles Pydantic / Kotlin correspondants.

## 5. Interfaces et workflows

- Android : Compose screens (auth, advisor, buyer, seller, components).
- Web : Next.js pages (pro + public).
- Workflows GitHub : `monty-ci.yml` (tri-platform).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis/ARQ, OpenAI, Stripe, etc. (voir `requirements.txt`).
- Frontend : Next.js 15+, React 19.
- Android : Gradle, Firebase, Room, Compose.

Vulnérabilités à auditer (npm audit, etc.).

## 7. Branches et PR (extrait)

- PR #4 : Flutter (ouverte, draft, dirty) — **ne pas fusionner**.
- Nombreuses PR draft : audits, fixes RLS, CRM, docs de progression, infra Coolify, etc.
- Branches `docs/master-progress-*` multiples.

## 8. Tests et résultats

- CI Monty CI : jobs backend (unittest + Postgres), Firestore rules, frontend (typecheck/lint/build), Android unit tests.
- Statut exact des derniers runs à vérifier manuellement (pas de secrets exposés ici).
- Tests E2E Playwright présents dans certaines branches (ex. PR #64).
- Tests Android Release non finalisés.
- Aucune simulation de réussite.

## 9. Bugs ouverts / risques prioritaires

- Isolation multi-agences (RLS + filtres applicatifs) non prouvée end-to-end.
- Persistance CRM et matching à certifier.
- Webhooks Stripe à auditer.
- Configuration production / secrets.
- Lint frontend parfois interactif ou `|| true` (interdit).
- PR #4 en conflits.
- Vulnérabilités dépendances à scanner.

## 10. Correctifs réalisés (cet audit)

- Création du registre de pilotage (ce document).
- Aucune modification métier.

## 11. Prochaines priorités (ordre : préserver → sécuriser → stabiliser → corriger → tester → améliorer)

1. Vérifier et documenter le statut exact de la CI sur main.
2. Auditer les règles Firebase et l'isolation multi-agences (preuves reproductibles).
3. Corriger tout échec ESLint/TypeScript sans `|| true`.
4. Auditer Stripe webhooks et persistance CRM.
5. Stratégie de tests complète (unitaires, intégration, sécurité, multi-agences, E2E).
6. Recherche open source pertinente (licence, maintenance, sécurité).

## 12. Historique des notes

- **2026-12-07 :** Audit initial. Registre créé. Inventaire factuel établi à partir du code et des PR ouvertes. Aucune fonctionnalité déclarée opérationnelle sans preuve de tests. PR #4 intacte.

---

*Comparaison au précédent : premier registre sur main. Cycles suivants mettront à jour ce fichier.*
