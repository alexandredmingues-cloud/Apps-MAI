> **Statut 2026-11-30 — superseded par §10 du protocole (commit `9628ad8`).**
> Manus est en pause. Ce document conserve les décisions techniques de convergence,
> mais aucune tâche ne doit être attribuée à Manus. L'exécution est coordonnée par Hands.

# Décisions de convergence (historique Manus)

**Date** : 2026-11-29
**Autorité historique** : Manus (avant §10 ; Manus est désormais en pause)
**Branche d'exécution** : `integration/firebase-rls-2026-11-29`
**Interdits maintenus** : `main` en lecture seule, PR #4 Flutter non touchée, aucun
merge de PR, aucun déploiement.

## Décisions

1. **#24 `5300a64` est le socle backend/RLS.** `0015_harden_functions` + `0020`–`0024`
   restent l'autorité : contexte RLS signé, cap du rang, claim authentifié, secret
   provisionné. Aucune renumérotation de cette chaîne.
2. **#23 `258ed95` est la couche SECURITY.** Firestore rules/tests (entitlements
   server-owned), auth Java, RBAC/JWT/SSRF, docs. Elle est mergée **après** #24.
3. **#21 `7eb1fad` est donneur de hardening.** Ses tests Firebase role resolution,
   throttling, login timing, HTTP, storage fail-fast et APK sont portés sur #24.
   Ses migrations `0013`/`0014` ne sont **pas** fusionnées telles quelles : `0014`
   devient `0027` ; `0013` devient `0025` **sans** ses anciennes policies `rnic`/
   `seller`, supersédées par #24 `0020`.
4. **#5 `5e2b2b3` est source-only.** Sa base `brand` n'est **pas** mergée. Seuls
   `0015` (session revalidation) → `0026`, `0018` (unicité version mobile) → `0028`,
   `notaries_rnic_router.py` et les tests associés sont portés. `0016`/`0017` ne sont
   pas portés (doublons/supersédés par #24).
5. **Chaîne Alembic unique** : `0012 → 0015_harden_functions → 0020 → 0021 → 0022 →
   0023 → 0024 → 0025_rls_foundation_other_tables → 0026_auth_session_revalidation →
   0027_mobile_release_object_key → 0028_mobile_release_version_uniqueness`.
6. **Ordre** : #24, puis #23 (fait), puis #21, puis #5. PR #4 Flutter reste intacte.
7. **Aucun merge dans `main`, aucun déploiement** avant les gates complets.

## Phase 1 exécutée — #24 + #23

- Branche : `integration/firebase-rls-2026-11-29`
- Merge : `7e266dc` (#23 dans #24) ; conflit `create_invite` résolu en conservant
  l'interdiction SUPER_ADMIN de #24 et le message fail-closed de #23.
- Adaptation tests : `a8862bb` ; `claim_invite` avec `email`, contexte RLS signé
  `app.rls_context_token` au lieu des GUC bruts.
- Tests : **314 OK**, 105 skips. Les 105 skips sont les tests PostgreSQL : le serveur
  n'est plus installé dans le conteneur après reset (`psycopg` → connexion refusée).
  Les 288 tests #24 (dont 2 skips) avaient été validés avant le reset (§18).
- Aucun fichier de `main`, aucune PR #4, aucun merge de PR.

## Phase 2 à exécuter

1. Réinstaller PostgreSQL (ou rétablir le service), créer `monty_test` + rôles
   `monty_app`/`monty_service`/`monty_auth`, provisionner le secret, relancer les 105
   tests DB.
2. Porter #21 : `0025`, `0027`, tests Firebase/throttling/HTTP/APK ; rebaser sur le
   `router.py`/`security.py`/`rbac.py` de #24 ; **exclure** les anciennes policies
   rnic/seller.
3. Porter #5 : `0026`, `0028`, RNIC/billing/tests ; ne pas merger la base brand.
4. Vérifier `alembic heads` unique, upgrade 0020→head, downgrade, 5 RPC sans
   `set_config`, RLS/Firebase/Firestore, 0 conflit résiduel.
5. Ouvrir une PR brouillon d'intégration (token GitHub requis) ; fermer #5/#21/#24
   comme superseded après validation ; #23 mise à jour.

## Blocages

- **PostgreSQL absent** du conteneur après reset : 105 tests DB non exécutables ici.
- **Aucun token GitHub** : impossible de modifier les corps de PR ou d'ouvrir la PR
  d'intégration.
- **#5 base brand** : décision maintenue, extraction uniquement.
- **#21 migrations concurrentes** : port obligatoire, pas de merge direct.
