# MON-AGENT MASTER PROGRESS

**Document de pilotage centralisé**  
**Dernière mise à jour** : 2026-11-29 (Audit continu autonome)  
**Branche de référence** : `main` (SHA `341a4816e8fde1bc9e481758b6adf59f0b288ddd`)  
**Objectif** : Suivre l'état réel, les corrections, les tests et les priorités. Aucune fonctionnalité déclarée opérationnelle sans preuve reproductible.

---

## 1. État réel du projet

MON-AGENT (ex-Monty) est une plateforme immobilière multi-plateformes multi-agences multi-pays :

- **Android Kotlin/Jetpack Compose** (`app/`) : CRM, estimation DVF, cartographie/urbanisme, IA via Firebase AI Logic, espaces Conseiller/Vendeur/Acquéreur, Room offline. CI unit tests OK sur main. `google-services.json` ignoré (correct).
- **Backend SaaS FastAPI** (`monty-saas/backend/`) : PostgreSQL 16 + RLS, Redis, Stripe, stockage objet, AI multi-moteurs. Migrations Alembic présentes (0001+). Nombreux PRs agents draft proposent durcissements.
- **Frontend Web Next.js** (`monty-saas/frontend/`) : Espace pro + portail public. Typecheck + build OK. ESLint non bloquant (`|| true`).
- **Flutter** : Migration progressive préparée sur branche `migration/flutter-multiplatform-2026-11` (PR #4 **ouverte, draft, NON FUSIONNÉE — à conserver ainsi**). Consolidation sur #27 (empilée). Kotlin/Firebase/Room conservés.

**CI principale** (`monty-ci.yml`) : Backend unit, Frontend typecheck+build, Android unit. Lint non bloquant. Pas de job PostgreSQL réel / Firestore rules / Alembic dans le workflow principal (proposés dans PRs).

**Contraintes absolues** : Aucune fusion, aucun déploiement production, PR #4 intacte, pas de suppression de fonctionnalités, pas de simulation de réussite.

---

## 2. Inventaire des fonctionnalités (statut vérifié — ne pas confondre code existant et opérationnel)

| Domaine | Fonctionnalité | Statut | Preuve / Commentaire |
|---------|----------------|--------|----------------------|
| CRM | Contacts, acquéreurs, vendeurs, Kanban, échanges, relances, visites, offres | Partiellement fonctionnelle | Code Kotlin + modèles PostgreSQL. PR #25 corrige matching (tests 20+ OK). Persistance SaaS et isolation multi-agences non pleinement prouvées E2E. |
| Immobilier | Estimation DVF, DPE (ADEME), cadastre, urbanisme, mandats, documents, copropriété | Partiellement fonctionnelle | Services Kotlin + Open Data. Backend équivalent en migration. Pas de tests E2E live avec APIs externes. |
| IA | Chatbot, scoring, rédaction, multi-fournisseurs, mémoire | Partiellement fonctionnelle / Contournement mobile | Firebase AI Logic mobile (hors gouvernance backend). Orchestrateur backend documenté. PR #36 audit : statut Partiel. Clés serveur OK, mobile contourne. |
| Applications | Android Kotlin | Fonctionnelle (local + CI unit) | Code complet. Tests unitaires CI OK. |
| Applications | Flutter Android/iOS/Web | Partiellement fonctionnelle (squelette + CI) | PR #4 draft + #27. Tests Flutter OK sur branche. Parité métier non démontrée. **Ne pas fusionner.** |
| Applications | Web Next.js | Partiellement fonctionnelle | Typecheck + build OK. ESLint non bloquant. |
| Sécurité | Isolation multi-agences (RLS PostgreSQL + Firestore) | Partiellement sécurisée | Règles Firestore détaillées. PRs #11/#12/#23/#24 proposent FORCE RLS + contexte signé. Fail-closed non partout prouvé. Rôle runtime superuser dans docker-compose. |
| Paiements | Stripe Checkout + Webhooks (abonnements, Pack Vendeur, RNIC) | Non vérifiée | Code présent. Pas de tests webhook HMAC en CI principale. PRs #5 proposent durcissements. |
| Auth | Firebase exchange, JWT, claims staff/advisor | Défectueuse (P1) | `MontyRole.ADMIN_STAFF` inexistant → 500 sur `/auth/firebase-exchange` pour claims pro. Confirmé dans code `router.py`. |
| Tests | Unitaires backend/Android/Firestore | Partiellement testés | Backend ~100+ tests (skips APK). Android 15. Firestore 10. Anomalies P1 signalées. |

**Règle stricte** : Statut "Fonctionnelle et testée" uniquement avec commande + commit + résultat documenté.

---

## 3. Bugs / Risques ouverts prioritaires

- **P1 Bloquant** : `MontyRole.ADMIN_STAFF` inexistant dans enum → HTTP 500 sur `/api/v1/auth/firebase-exchange` pour tout utilisateur avec claim `staff` ou `advisor`. (Confirmé code + signalé PRs #26/#23/#21/#24). Correction dans PR #24 (non fusionnée).
- **Sécurité RLS** : Contexte GUC forgeable (PRs #11/#12). FORCE RLS + policies service. Rôle runtime doit être non-superuser.
- **CI** : Lint frontend non bloquant (`npm run lint || true`). Pas de job PostgreSQL/Alembic/Firestore rules dans `monty-ci.yml` principal. Skips tests APK.
- **Migrations** : Risque de têtes multiples / conflits révisions sur branches agents (0013+).
- **Flutter** : PR #4 draft — conserver ouverte non fusionnée jusqu'à preuve parité métier + tests navigation/accessibilité/performance.
- **RGPD / Stockage** : Purge cascade incomplète. Documents locaux Android → S3 non migrés. google-services.json absent du dépôt (attendu).
- **IA mobile** : Contourne Monty AI Core (pas de RBAC/quota/anti-injection backend).

---

## 4. Correctifs proposés (PRs agents — tous draft, non fusionnés)

- PR #24 : Fix P1 ADMIN_STAFF + migrations Alembic linéarisées + RLS 0020 + stockage/workers. Tests 178 OK.
- PR #25 : Matching CRM fiabilisé + isolation multi-agences tests. 115+ OK.
- PR #26 : Baseline tests + CI Firestore/Android réparée. Anomalie P1 documentée.
- PR #23 : Durcissement isolation multi-agence (Firestore, RBAC, JWT, SSRF).
- PR #12/#11 : Contexte RLS signé + correctifs régressions.
- PR #27 : Consolidation Flutter (empilée sur #4). Tests 112 OK.
- PR #36 : Audit chatbot AI Core — statut Partiel.
- PR #5 : Durcissement paiements/stockage/sessions (multi-étapes).

**Aucun fusionné. Ordre recommandé de revue** : sécurité/backend (#24/#23/#12) avant CRM/QA/Flutter.

---

## 5. Tests exécutés / références

- Backend `python -m unittest discover` : 90–180 OK selon branche (skips APK documentés).
- Firestore rules : 10/10 (PR #26).
- Android unit : 15/15 sur main.
- Flutter : 96–112 OK (PR #27).
- Typecheck Next.js : OK.
- Alembic upgrade head : OK sur certaines branches (PostgreSQL 16 vierge).

**À faire en priorité** : Tests d'intégration PostgreSQL réel + RLS runtime non-superuser en CI, tests multi-agences A/B, webhooks Stripe HMAC, E2E, non-régression, restauration sauvegardes.

---

## 6. Branches et PR actives (2026-11-29)

**Ouvertes (majoritairement draft)** : #2, #4 (Flutter — **rester ouverte non fusionnée**), #5, #6, #11–#13, #20–#27, #30, #36...

Branches : `agent/*`, `fix/*`, `docs/*`, `migration/flutter-multiplatform-2026-11`, `security/*`.

---

## 7. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS FORCE + policies + rôle runtime non-superuser + Firestore members).
2. Escalade de rôles / JWT / Firebase claims / ADMIN_STAFF.
3. Webhooks Stripe non vérifiés (HMAC, montants, idempotence).
4. SSRF / secrets / clés LLM.
5. RGPD purge incomplète + stockage objet production.
6. Contournement IA mobile.

---

## 8. Prochaines priorités (ordre strict)

1. **Préserver l'existant** (Kotlin, Firebase, Room, PR #4 intacte).
2. **Sécuriser** : Fusionner (après revue humaine) correctifs P1 + RLS signé + isolation multi-agences. Auditer Stripe/webhooks.
3. **Stabiliser CI** : Rendre lint bloquant, ajouter job PostgreSQL réel + Alembic + Firestore rules, supprimer `|| true`.
4. **Corriger** anomalies P1 et migrations conflictuelles.
5. **Tester** : Intégration multi-agences, non-régression, charge, restauration.
6. **Améliorer** CRM (Kanban, relances), estimation fiable, IA multi-fournisseurs avec gouvernance.
7. **Documenter** et itérer.

---

## 9. Historique des notes

- **2026-11-29 (v1)** : Création initiale du registre (branche docs/master-progress-register-2026-11-29).
- **2026-11-29 (v2 — cette mise à jour)** : Audit continu. Confirmation P1 ADMIN_STAFF dans `monty-saas/backend/app/api/v1/router.py`. Revue des 20+ PRs ouvertes (toutes draft). CI lint non bloquant confirmé. Aucune modification de code applicatif, aucune fusion, PR #4 non touchée. Aucune donnée utilisateur modifiée.

---

**Rappel permanent** : Ce document doit être mis à jour après chaque correction/test. Comparer systématiquement aux audits précédents. Ne jamais simuler une réussite. Travailler sur branches dédiées, PRs distinctes, faciles à auditer. Aucune fusion sans validation humaine.
