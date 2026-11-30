# Stabilisation `integration/firebase-rls-2026-11-29`

**Date UTC** : 2026-11-30
**HEAD de départ** : `5958c48`
**HEAD testé (code)** : port #21 HTTP/login timing (commit de stabilisation suivant)
**HEAD CI** : `69eec54` — run `46330424804`
**Branche** : `integration/firebase-rls-2026-11-29`
**Interdits respectés** : aucun merge dans `main`, aucun déploiement, aucune DB/secrets de
production modifiés, PR #4 (`aed6a55`) intacte.

## Commits réellement intégrés

- #23 `258ed95` : mergée dans `7e266dc` (Firestore/Java/RBAC/docs) ; tests #23 adaptés
  à l'API #24 dans `a8862bb`.
- #24 `88f7eb2` : mergée dans `98118d7` (PostgreSQL CI, runtime guards, rôles non-superuser).
- Stabilisation : `f673906` (ESLint réel, fixtures APK, migrations `0025`–`0028`).
- Diff restant vs #21/#5 : le code et les tests produit #21/#5 ne sont pas tous portés ;
  seules les migrations de sécurité et les gardes associées le sont.

## Tableau de statut

| Élément | Statut | Preuve / limite |
|---|---|---|
| Firebase token serveur, UUID canonique, membership active, rôles | **VERIFIED (socle #24)** | Suite `test_firebase_exchange_role_escalation` / `test_security_hardening` incluse dans les 322 tests OK. |
| Échange Firebase / revalidation session (fonctions #5) | **PARTIAL** | Fonctions `0026` créées et durcies, mais non câblées au runtime #24 ; pas de test fonctionnel dédié. |
| RLS inter-agences et rôles | **VERIFIED (socle #24)** | Tests PostgreSQL/RLS 322 OK ; `monty_current_*` restent signés (`0023`). |
| SECURITY DEFINER owner/search_path/EXECUTE | **VERIFIED pour les fonctions auditées** | `monty_auth_validate_session` et `monty_auth_firebase_exchange` : owner `monty_auth`, `search_path=pg_catalog,public,pg_temp`, `REVOKE PUBLIC`, EXECUTE `monty_app`/`monty_service`. |
| Migrations #21 `0013` (rnic/seller, GUC brut) | **REJECTED** | Non portée : elle réintroduirait des GUC bruts et des policies supersédées par #24 `0020`–`0022`. |
| Alembic : une tête, upgrade/downgrade | **VERIFIED** | `alembic heads` = `0028_mobile_version_unique` ; upgrade 0024→0028 et downgrade 0028→0024 OK. |
| ESLint frontend | **VERIFIED** | `.eslintrc.json` + `eslint@8.57.1` / `eslint-config-next@15.5.29` ; `npm run lint` exit 0 (warnings only), sans `|| true`. |
| Fixtures APK | **VERIFIED** | Fixture signé-v1 déterministe en mémoire ; les 2 tests APK passent, 0 skip. |
| Backend | **VERIFIED** | `322 tests OK, 0 skip` avec PostgreSQL 17 / `monty_test`. |
| Firestore | **VERIFIED** | `npm test` : 13/13 pass, émulateur Firestore. |
| Frontend | **VERIFIED** | `npm run typecheck` OK ; `npm run lint` OK ; `npm run build` OK. |
| Android | **VERIFIED (CI)** | Job Android `success` sur le run `46330424804`, head `69eec54`. Exécution locale bloquée faute de Gradle/SDK. |
| CI exact-HEAD | **VERIFIED** | Run [46330424804](https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/46330424804), head `69eec54` ; Firestore, Backend, Android et Frontend `success`. |
| Audit indépendant | **PENDING** | Non réalisé par un tiers ; à faire par GPT-6/Hands avant toute recommandation de fusion. |
| Code/tests #21 et #5 (hors migrations) | **PARTIAL** | Throttling/login timing/http hardening/storage fail-fast/RNIC/billing non portés ; pas de revendication de couverture complète. |

## Commandes et résultats

```text
cd monty-saas/backend
MONTY_TEST_DATABASE_URL_SYNC=postgresql+psycopg://monty:monty@127.0.0.1:5432/monty_test \
RLS_CONTEXT_SECRET=... JWT_SECRET=... python -m unittest discover -s tests -v
→ Ran 322 tests, OK

python -m alembic heads
→ 0028_mobile_version_unique (head)
python -m alembic upgrade head / downgrade 0024_role_rank_cap / upgrade head
→ OK

cd ../..
npm test
→ 13 pass, 0 fail (Firestore emulator)

cd monty-saas/frontend
npm run typecheck → OK
npm run lint → OK (warnings only)
npm run build → OK
```

## Risques restants

1. **#21/#5 non complets** : les migrations sont portées, mais le code et les tests
   (throttling, login timing, HTTP hardening, storage fail-fast, RNIC/billing) ne le sont pas.
2. **Fonctions #5 non câblées** : `0026` ajoute les fonctions, mais le runtime #24 ne les
   utilise pas encore ; un test fonctionnel manque.
3. **0028** : l'index unique peut bloquer une base de production contenant déjà des doublons ;
   la migration échoue volontairement avec diagnostic, sans suppression.
4. **0025 marketplace** : la policy anonyme doit être validée sur le portail public réel.
5. **Android** non exécuté localement ; CI finale non lancée.
6. **CI exact-HEAD** : verte sur `69eec54` ; le commit de rapport est docs-only et doit
   être revalidé sur son propre SHA.
7. **Audit indépendant non fait**.

## Recommandation

**NE PAS FUSIONNER.** La branche est un candidat stabilisé, pas une branche prête :
- tests backend/Firestore/frontend verts et migrations sûres ;
- mais throttling/storage fail-fast/RNIC/billing restent partiels et l’audit indépendant
  est en attente. La CI exact-HEAD est verte sur le run final de la PR #40.

Prochaines actions : porter throttling Redis, storage fail-fast et RNIC/billing avec leurs
tests ; faire la revue indépendante ; revalider la CI sur le commit final ; ensuite seulement
recommander la fusion. La PR brouillon #40 existe uniquement pour la CI, sans merge.
