# MON-AGENT — Registre de Pilotage Centralisé

**Dernière mise à jour :** 2026-11-29 18:10 CET  
**Commit de base audité :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd` (main)  
**Branche de travail :** `docs/master-progress-init-2026-11-29`  
**Responsable :** Agent technique senior (autonomie permanente)

## 1. État réel du projet

Plateforme immobilière multi-plateformes **MONTY IMMOBILIER / MON-AGENT** :
- **Android** : Kotlin + Jetpack Compose + Room + Firebase (Firestore + Auth + AI Logic) — fonctionnel localement mais dépendant de `google-services.json` (gitignored).
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001–0012 sur main, 0020–0024 sur branches actives) + Redis + Stripe + Object Storage.
- **Frontend Web** : Next.js 15.5+ / React 19, i18n FR/PT/EN, espace pro + portail public.
- **Flutter** : migration en cours sur PR #4 (draft, non fusionnée) et PR #27 (empilée). **PR #4 doit rester ouverte, en brouillon, non fusionnée.**

**Statut global actuel : Partiel / Instable.**  
De nombreuses PR ouvertes avec CI en échec. Isolation multi-agences et RLS en cours de durcissement intensif.

## 2. Inventaire des fonctionnalités (statut réel — non vérifié = non opérationnel)

| Domaine | Fonctionnalité | Statut | Notes |
|---------|-----------------|--------|-------|
| Auth | Firebase + JWT exchange | Partiel | P1 ADMIN_STAFF corrigé dans #24, CI KO |
| Multi-agences | RLS PostgreSQL + Firestore | Partiel | #23/#24 avancés, CI KO, tests manquants |
| CRM | Contacts, matching, Kanban | Partiel | #25 corrige matching, tests OK locaux |
| Immobilier | DVF, DPE, estimation, cadastre | Non vérifié | Services Kotlin présents |
| IA | Monty AI Core multi-providers | Partiel | Audit #36 : Web pro OK, mobile contourne, B2C absent |
| Paiements | Stripe Checkout + Webhooks | Non vérifié | Règles Firestore bloquent écriture client |
| Mobile | Android Kotlin | Partiel | Tests unitaires OK dans certaines PR, CI KO sans google-services |
| Mobile | Flutter | Absente sur main | PR #4 draft |
| Documents | Vault vendeur/acquéreur | Non vérifié | Code présent |

## 3. Bugs / échecs CI ouverts

- CI `Monty CI — Tri-Platform Verification` **en échec** sur la majorité des PR récentes (#23, #24, etc.).
  - Job Android : échec compilation/tests (probablement `google-services.json` manquant ou stub).
  - Job Backend : échecs tests (APK synthétique, RLS, etc.).
  - Job Frontend : souvent OK, mais `npm run lint || true` masque des erreurs.
- PR #4 Flutter : doit rester draft, non fusionnée.
- 22+ PR ouvertes, beaucoup en draft.

## 4. Correctifs réalisés (historique récent)

- Nombreuses branches agents (`agent/security-rls-auth`, `agent/backend-api-storage`, `agent/crm-real-estate`, etc.).
- Durcissement RLS jusqu'à migration 0024 (cap de rang par rôle signé).
- Tests d'intégration AI, matching CRM, etc.
- **Aucun correctif fusionné dans main** à ce stade de cet audit.

## 5. Tests exécutés

| Date | Commande | Commit / Branche | Résultat | Notes |
|------|----------|------------------|-----------|-------|
| 2026-11-29 | CI Android + Backend | #23 / #24 | ÉCHEC | Voir Actions GitHub |
| 2026-11-29 | `python -m unittest` (local agents) | diverses | 100–288 OK | Selon branches |
| 2026-11-29 | `flutter test` | #27 | 112/112 OK | Empilé sur #4 |

## 6. Résultats CI

Dernières runs (29 nov 2026) : majorité **failure** sur Android et Backend. Frontend souvent success.  
Workflow : `.github/workflows/monty-ci.yml`.

## 7. PR et branches

- **PR #4** : `migration/flutter-multiplatform-2026-11` → main — **DRAFT, à conserver ouverte non fusionnée**.
- PR #23 : security isolation multi-agence.
- PR #24 : fix backend migrations/RLS.
- PR #25 : fix CRM matching.
- PR #26 : QA/performance.
- PR #27 : Flutter consolidation (empilée sur #4).
- PR #36 : audit chatbot.
- Nombreuses autres en draft.

## 8. Risques de sécurité

- Isolation multi-agences non totalement prouvée en CI.
- Clés LLM côté serveur (OK), mais mobile contourne via Firebase AI.
- `google-services.json` absent du dépôt (attendu), mais bloque CI.
- Règles Firestore complexes — audit nécessaire.
- Stripe webhooks à vérifier.

## 9. Prochaines priorités

1. **Stabiliser CI** : corriger échecs Android (stub google-services), Backend, supprimer `|| true` sur lint.
2. Finaliser et documenter isolation multi-agences (RLS + Firestore).
3. Audit complet des règles Firebase et Stripe.
4. Vérifier persistance CRM et tests non-régression.
5. Conserver parité métier Kotlin pendant migration Flutter.
6. Créer registre de tests reproductibles.

## 10. Historique des notes

- **2026-11-29** : Initialisation du registre. Audit de surface réalisé via API GitHub. CI en échec systématique. PR #4 protégée. Prochaine action : audit CI détaillé et corrections prioritaires sur branche dédiée.

---

*Document vivant. Chaque correction ou audit doit mettre à jour ce fichier avec preuves (commande, commit, résultat).*
