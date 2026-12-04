# MON-AGENT — Registre de Pilotage Central

**Date de mise à jour :** 2026-12-04 22:10 CET  
**SHA de référence (main) :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Branche de travail :** `docs/master-progress-continuous-grok-2026-12-04-v9`  
**Statut global :** En audit continu / stabilisation prioritaire  
**PR Flutter #4 :** Ouverte, en brouillon, non fusionnée (conservée telle quelle)

## 1. État réel du projet

Plateforme immobilière multi-plateformes (Android Kotlin/Compose + Firebase/Firestore/Room, Backend FastAPI + PostgreSQL 16 + RLS + Redis/ARQ, Frontend Next.js 15 + React 19).

- **Main :** CI Monty (backend Python, Firestore rules, frontend typecheck/lint/build, Android unit tests) configurée pour push/PR sur main/develop.
- Nombreuses PR ouvertes en brouillon (audits, correctifs sécurité, CRM, Flutter, infra).
- Fonctionnalités métier présentes dans le code Kotlin et backend, mais parité Flutter partielle (socle seulement).
- Isolation multi-agences via RLS PostgreSQL + claims Firebase, mais audits ont identifié des points à durcir (filtres explicites agency_id).

**Comparaison aux audits précédents :** Les cycles 2026-12-03 et 2026-12-04 (PR #76, #79) ont documenté des états similaires. Main reste stable ; corrections prioritaires restent dans des branches dédiées non fusionnées.

## 2. Fonctionnalités inventoriées

| Domaine | Statut | Notes |
|---------|--------|-------|
| Android Kotlin CRM / Advisor / Buyer / Seller | Partiellement fonctionnelle / Non vérifiée en E2E | Code présent (ViewModels, Screens, Room, Firestore). Tests unitaires CI. |
| Backend FastAPI (auth, CRM, billing Stripe, AI, DPE, price index) | Partiellement fonctionnelle | Tests unitaires nombreux (centaines dans certaines branches). Migrations 0001-0012 + RLS. |
| Frontend Next.js Pro + Portail public | Partiellement fonctionnelle | Typecheck/build OK en CI. Lint parfois problématique (historique `|| true`). |
| Flutter multiplateforme | Simulée / Socle seulement | PR #4 et #27/#51 : analyse + tests + builds debug OK, mais pas de parité métier complète. Conservée ouverte. |
| Isolation multi-agences | Partiellement sécurisée | RLS + filtres explicites en cours dans PRs. Risque si rôle BYPASSRLS. |
| Stripe webhooks / Billing | Non vérifiée en prod | Code présent. |
| IA multi-fournisseurs / Chatbot | Partiellement | Monty AI Core mentionné. |
| Tests E2E Playwright CRM | Ajoutés dans certaines branches (ex. #64) | Non sur main. |

**Statuts :** Fonctionnelle et testée = prouvée par tests reproductibles sur commit précis. Beaucoup restent Non vérifiées ou Partiellement.

## 3. Bugs / Risques ouverts prioritaires

- CI failures historiques sur branches d'intégration (lint frontend interactif, migrations PostgreSQL vierges).
- Isolation tenant : requêtes dépendant uniquement de RLS (corrigées partiellement dans PRs).
- Flutter : pas de parité, PR #4 à garder ouverte.
- Secrets / config prod : google-services.json gitignored (bon), stubs CI OK.
- Dépendances : à auditer (npm, pip).
- Android Release tests : unitaires OK, instrumentés / signature à finaliser.

## 4. Correctifs réalisés (dans branches, non fusionnés)

- Multiples audits sécurité, CRM persistance, lint, migrations (voir PRs #50, #56, #63, #64, etc.).
- Registres de pilotage précédents (#76, #79).

## 5. Tests exécutés (récents documentés)

- CI main : workflows configurés (backend unittest + Postgres, frontend npm, Android gradle, Firestore rules).
- Sur branches : 400+ tests backend, Playwright E2E CRM dans #64.
- Aucune simulation de succès ici.

## 6. PRs et branches actives (extrait)

- #4 : Flutter migration (draft, open)
- #64 : CRM web completion + E2E
- #63 : isolation tenant
- #79 / #76 : docs progress
- Nombreuses autres en draft.

## 7. Risques sécurité

- Multi-agence : confirmer filtres explicites + RLS partout.
- Firebase rules / claims.
- Stripe webhooks idempotence / signature.
- Pas de secrets exposés dans ce cycle.

## 8. Prochaines priorités

1. Résoudre échecs CI sur branches d'intégration (sans neutraliser tests).
2. Auditer et renforcer isolation multi-agences + Firebase rules.
3. Vérifier migrations PostgreSQL depuis base vierge.
4. Finaliser tests Android / Flutter sans merger #4.
5. Audit dépendances vulnérables.
6. Stratégie tests complète (unit, int, E2E, sécu, multi-agence).
7. Documenter blocages (secrets, accès externes).

## 9. Historique des notes

- 2026-12-04 22:10 CET : Création/actualisation sur base main. Inventaire initial. PR #4 confirmée intacte.
- Cycles précédents (voir PR #76, #79) : états similaires, issues P0 ouvertes (#74 etc.).

**Règles respectées :** Aucune fusion, aucun déploiement, aucune suppression, PR #4 non modifiée. Corrections futures sur branches dédiées avec preuves.
