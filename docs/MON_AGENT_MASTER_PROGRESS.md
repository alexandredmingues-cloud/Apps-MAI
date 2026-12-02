# MON-AGENT — Registre de Pilotage Centralisé

**Date de création / dernière mise à jour :** 2026-12-02
**Auditeur :** Grok (xAI) — Mission Autonome Permanente
**SHA de référence (main) :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`
**Branche de travail :** `docs/master-progress-audit-grok-2026-12-02-v1`

> Ce document est le registre unique de pilotage. Chaque audit doit être comparé au précédent. Ne jamais déclarer une fonctionnalité « opérationnelle » sans preuve de test reproductible.

---

## 1. État réel du projet (synthèse)

| Domaine | État | Preuve / Commentaire |
|---------|-------|----------------------|
| Backend FastAPI + PostgreSQL + RLS | Partiellement fonctionnel | Migrations 0001–0029 présentes ; tests unitaires + intégration CI verts sur branches récentes ; isolation multi-agences renforcée dans PRs ouvertes mais non fusionnées |
| Frontend Next.js (CRM, portail) | Partiellement fonctionnel | CI typecheck/lint/build verts ; Playwright E2E ajoutés dans PR #64 (draft) |
| Application Android (Kotlin + Compose + Room + Firebase) | Fonctionnelle (code présent) | Compile et tests unitaires dans CI ; Firebase/App Check/Firestore actifs ; google-services.json non versionné |
| Migration Flutter | Squelette / brouillon | PR #4 **ouverte, draft, non fusionnée** — doit le rester |
| IA multi-fournisseurs | Code présent | Monty AI Core + Firebase AI Logic ; non vérifié en production |
| Stripe / Billing | Code présent | Webhooks et checkout dans billing_router ; non audité en profondeur ici |
| Sécurité multi-agences / RLS | En cours de durcissement | Plusieurs PRs draft (#60, #63, etc.) ciblent RLS et isolation |
| CI/CD | Active | Workflows Monty CI + Web CRM Validation ; nombreux runs verts récents |

**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 intacte.

---

## 2. Inventaire des fonctionnalités

### Backend (monty-saas/backend)
- **CRM** (contacts, notes privées, échanges, relances auto, import/export CSV, RGPD) : Code présent + tests ; persistance PostgreSQL via PostgresCrmRepository. **Partiellement fonctionnelle** (isolation renforcée en PRs ouvertes).
- **Leads publics / qualification** : Présent.
- **Marketplace / portfolio** : Présent.
- **Billing Stripe** : Routes checkout + webhook. **Non vérifiée** (webhooks non testés end-to-end ici).
- **Interconnexions** (notaires, RNIC, etc.) : Présent ; isolation tenant en cours (#63).
- **IA** (Monty AI Core) : Présent.
- **Mobile releases / APK** : Présent.
- **Price Index / DVF** : Présent.

### Frontend Web (monty-saas/frontend)
- Espace pro CRM, portail public, i18n. **Partiellement fonctionnel** (E2E dans PR #64).

### Android (app/)
- Jetpack Compose, Room, Firestore, Google Sign-In, services DVF, urbanisme, IA, espaces vendeur/acquéreur. **Code présent et compilable** ; tests unitaires CI. Fonctionnalités runtime dépendent de google-services.json local.

### Flutter
- Squelette dans PR #4 (draft). **Absente en production / non fusionnée**.

---

## 3. API et routes principales

Préfixe `/api/v1/` :
- `/crm/*` (contacts, notes, exchanges, followups, import-csv, export-csv, rgpd, public-leads, keywords)
- `/billing/*`
- `/marketplace/*`
- `/interconnect/*`
- `/monty-ai/*`
- `/mobile-releases/*`
- Autres : legal_agents, price_index, etc.

---

## 4. Modèles de données & migrations

- PostgreSQL + RLS : migrations Alembic `0001` à `0029` (initial multi-tenant, CRM, marketplace, DVF, AI, RLS hardening, etc.).
- Firestore : règles dans `firestore.rules` + tests `npm test`.
- Room (Android) : entités locales (AcquereurEntity, etc.).

---

## 5. Interfaces / UI

- Android Compose : AdvisorWorkspace, BuyerPortal, Auth, etc.
- Next.js : composants CRM (CrmCockpitPanel, etc.).

---

## 6. Workflows GitHub

- `.github/workflows/monty-ci.yml` : backend tests, Firestore rules, frontend typecheck/lint/build, Android unit tests.
- Workflows additionnels visibles dans Actions (Web CRM Validation avec Playwright).

---

## 7. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis/ARQ, Stripe, etc. (voir requirements.txt).
- Frontend : Next.js 15.5+, React 19.
- Android : Jetpack Compose, Room, Firebase.
- Flutter : en cours dans PR #4.

---

## 8. Branches et PR (au 2026-12-02)

**PR ouvertes principales (drafts) :**
- #4 : Flutter multiplateforme — **doit rester ouverte, draft, non fusionnée**.
- #64 : Compléter CRM web + Playwright E2E + isolation (CI verte, base integration/).
- #63 : Isolation tenant interconnexions.
- #60 : Fix Supabase RLS secret.
- #59 : Plan migration Firebase → Supabase.
- #58 : Candidat intégration #54+#56.
- Autres drafts et rapports.

**Branches actives** : nombreuses (fix/, docs/, test/, migration/, integration/).

---

## 9. Tests et résultats

- Backend : unittest discover — nombreux OK (ex. 418–423 tests dans PRs récentes).
- Frontend : typecheck, lint, build OK ; Playwright E2E dans #64.
- Android : testDebugUnitTest dans CI.
- Firestore rules : npm test.
- **Non exécutés ici** : charge, restauration backups, devices physiques, production.

---

## 10. Modules Flutter et Kotlin

- Kotlin : complet dans `app/src/main/java/com/example/` (data, ui, firebase, security).
- Flutter : squelette uniquement dans branche de PR #4.

---

## 11. Bugs ouverts / risques

- Isolation multi-agences dépendante de RLS + filtres explicites (en durcissement).
- Secrets / config prod (Supabase, Stripe, Firebase) non accessibles — blocages documentés dans PRs.
- Nombreuses PRs draft non intégrées → risque de divergence.
- google-services.json absent du repo (intentionnel).

---

## 12. Correctifs réalisés (cette session)

- Création de ce registre initial.
- Aucune modification de code métier (audit uniquement pour le moment).

---

## 13. Résultats CI récents

Actions GitHub montrent des runs verts sur branches récentes (Web CRM Validation, etc.). Voir https://github.com/alexandredmingues-cloud/Apps-MAI/actions

---

## 14. Risques de sécurité

- Contournement potentiel RLS si rôle BYPASSRLS / SUPERUSER (adressé dans PRs).
- Webhooks Stripe : à auditer en profondeur.
- Firebase rules : tests présents, à revalider.

---

## 15. Prochaines priorités

1. Consolider et auditer les PRs de sécurité (#63, #60, #64) sans fusion.
2. Vérifier isolation multi-agences avec rôles réels (BYPASSRLS).
3. Audit Stripe webhooks + tests.
4. Maintenir PR #4 ouverte.
5. Continuer inventaire détaillé des tests et dépendances vulnérables.
6. Mettre à jour ce registre après chaque correction.

---

## 16. Historique des notes

- **2026-12-02** : Initialisation du registre par audit autonome. Inventaire structurel basé sur arbre Git, README, CI, PRs ouvertes et extrait de routes CRM. Aucune modification destructive. Comparaison future requise.

**Fin du rapport initial.**
