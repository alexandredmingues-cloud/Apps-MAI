# MON-AGENT MASTER PROGRESS

**Document de pilotage centralisé**  
**Dernière mise à jour** : 2026-11-29 (Audit initial par agent autonome)  
**Branche de référence** : `main` (SHA `341a4816e8fde1bc9e481758b6adf59f0b288ddd`)  
**Objectif** : Suivre l'état réel, les corrections, les tests et les priorités sans jamais déclarer une fonctionnalité opérationnelle sans preuve.

---

## 1. État réel du projet

MON-AGENT (ex-Monty) est une plateforme immobilière tri-plateforme :

- **Android Kotlin/Compose** (`app/`) : fonctionnel en local (Room + Firestore), avec CRM, estimation DVF, cartographie, IA Firebase, espaces Conseiller/Vendeur/Acquéreur. PR #4 Flutter (brouillon) prépare une migration progressive **sans remplacement**.
- **Backend SaaS FastAPI** (`monty-saas/backend/`) : PostgreSQL 16 + RLS (migrations 0001–0012), Redis, Stripe, stockage objet, AI multi-moteurs. Plusieurs PRs agents (22–27) en brouillon proposent des durcissements.
- **Frontend Web Next.js** (`monty-saas/frontend/`) : espace pro + portail public.
- **Flutter** : squelette multiplateforme sur branche `migration/flutter-multiplatform-2026-11` (PR #4 ouverte, draft, non fusionnée — **ne jamais fusionner**).

**CI actuelle** (`monty-ci.yml`) : Backend unit tests, Frontend typecheck+build, Android unit tests. Lint frontend avec `|| true` (à corriger). Pas de job PostgreSQL réel ni Firestore rules dans le workflow principal (ajouts proposés dans PR #26).

**Contraintes absolues respectées** : Aucune fusion, aucun déploiement, PR #4 intacte, Kotlin/Firebase/Room conservés.

---

## 2. Inventaire des fonctionnalités (statut vérifié)

| Domaine | Fonctionnalité | Statut | Preuve / Commentaire |
|---------|----------------|--------|----------------------|
| CRM | Contacts, acquéreurs, vendeurs, Kanban, échanges, relances | Partiellement fonctionnelle | Code Kotlin + modèles PostgreSQL présents. Tests partiels (PR #25 corrige matching). Persistance SaaS non entièrement vérifiée end-to-end. |
| Immobilier | Estimation DVF, DPE, cadastre, urbanisme, mandats, documents | Partiellement fonctionnelle | Services Kotlin + Open Data (BAN, DVF, IGN). Backend Python équivalent en migration. Pas de tests E2E live. |
| IA | Chatbot, scoring, rédaction, multi-fournisseurs | Partiellement fonctionnelle / Simulée côté serveur | Firebase AI Logic mobile. Orchestrateur backend documenté. Pas de preuve de mémoire contrôlée + coûts. |
| Applications | Android Kotlin | Fonctionnelle (local) | Code complet, tests unitaires. CI Android OK sur main. |
| Applications | Flutter Android/iOS/Web | Partiellement fonctionnelle | Squelette + CI (PR #4 + #27). Navigation/tests en cours. Ne pas fusionner #4. |
| Applications | Web Next.js | Partiellement fonctionnelle | Typecheck + build OK. ESLint non bloquant. |
| Sécurité | Isolation multi-agences (RLS + Firestore) | Partiellement sécurisée | Règles Firestore détaillées. PRs #11/#23/#21 durcissent. Fail-closed non partout prouvé. |
| Paiements | Stripe Checkout + Webhooks | Non vérifiée | Code présent. Aucun test webhook HMAC en CI. |
| Tests | Unitaires backend/Android/Firestore | Partiellement testés | Backend ~100+ tests, Android 15, Firestore 10. Skips sur APK. Anomalie P1 `ADMIN_STAFF` (PR #26). |

**Règle** : Aucune fonctionnalité n'est déclarée "Fonctionnelle et testée" sans exécution reproductible documentée.

---

## 3. Bugs / Risques ouverts

- **P1** : `MontyRole.ADMIN_STAFF` inexistant → HTTP 500 sur `/auth/firebase-exchange` pour claims staff/advisor (signalé dans PR #26, #23, #21).
- **Sécurité** : Escalade de rôle possible (PRs #21/#23). Isolation multi-agences à renforcer (FORCE RLS, members obsolètes).
- **CI** : Lint frontend non bloquant (`|| true`). Pas de job PostgreSQL/Alembic dans workflow principal. Skips tests APK.
- **Migrations** : Risque de têtes multiples Alembic (0013 conflictuels dans branches agents).
- **Flutter** : PR #4 draft — ne jamais fusionner sans preuve de parité métier complète.
- **RGPD / Stockage** : Purge cascade incomplète, documents locaux Android non migrés vers S3.

---

## 4. Correctifs réalisés (agents précédents)

- PR #25 : Matching CRM fiabilisé (20 tests OK).
- PR #24 : Migrations Alembic + RLS + stockage (127 tests OK).
- PR #23 : Durcissement isolation multi-agence + JWT + SSRF.
- PR #26 : Baseline tests + CI Firestore/Android réparée.
- PR #27 : Consolidation Flutter (empilée sur #4, 96 tests OK).
- PR #21/#20/#18 : Chaîne APK, résolution rôle Firebase, RLS P0.

**Aucun n'est fusionné.** Tous en draft.

---

## 5. Tests exécutés (références)

- Backend `python -m unittest discover` : 91–127 OK selon branche (skips APK documentés).
- Firestore rules : 10/10 (PR #26).
- Android unit : 15/15.
- Flutter : 96 OK (PR #27).
- Typecheck Next.js : OK.

**À faire** : Tests d'intégration PostgreSQL réel en CI, tests multi-agences, E2E, charge, restauration sauvegardes.

---

## 6. Branches et PR actives (au 2026-11-29)

**Ouvertes (draft)** : #1, #2, #3, #4 (Flutter — **rester ouverte non fusionnée**), #5, #6, #11, #20–#27.

Branches agents : `agent/*`, `migration/flutter-multiplatform-2026-11`, `fix/*`, `security/*`.

---

## 7. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firestore members).
2. Escalade de rôles / JWT / Firebase claims.
3. Webhooks Stripe non vérifiés.
4. SSRF / secrets.
5. RGPD purge incomplète.

---

## 8. Prochaines priorités (ordre strict)

1. **Préserver l'existant** (Kotlin, Firebase, Room, PR #4 intacte).
2. **Sécuriser** : Corriger `ADMIN_STAFF`, renforcer isolation, auditer Stripe/webhooks.
3. **Stabiliser CI** : Rendre lint bloquant, ajouter job PostgreSQL réel, supprimer `|| true`.
4. **Corriger** anomalies P1 et migrations.
5. **Tester** : Intégration multi-agences, non-régression.
6. **Améliorer** CRM Kanban, estimation, IA multi-fournisseurs.
7. **Documenter** et itérer.

---

## 9. Historique des notes

- **2026-11-29** : Création de ce registre. Audit initial basé sur `main`, PHASE_0_AUDIT.md, workflows, migrations 0001-0012, règles Firestore, inventaire code Android/SaaS, et état des 20+ PR ouvertes (dont #4 Flutter draft). Aucune modification de code réalisée. Aucune fusion. Aucune donnée utilisateur touchée.

---

**Rappel** : Ce document doit être mis à jour après chaque correction/test. Comparer systématiquement aux audits précédents. Ne jamais simuler une réussite.
