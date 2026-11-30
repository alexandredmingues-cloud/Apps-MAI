# Rapport de preuves — INTEGRATION

- Agent : INTEGRATION (exécution technique P0/P1 pour Manus)
- Branche : `integration/firebase-rls-2026-11-29` (branche de PR #40)
- Base : `main`
- Date : 2026-11-30
- Commit(s) : `5bd2442` (correctifs) + commits de documentation sur la même branche
- HEAD de code vérifié : `5bd2442` ; HEAD final (docs inclus) également au vert
- Environnement : Python 3.13.15, PostgreSQL 17.12, apksigner 35.0.2-1, OpenSSL 3.5.7, Node 20

## 1. État initial constaté

- PR #40 (`integration/firebase-rls-2026-11-29`) ouverte, HEAD `b38a5b2`, 5 contrôles CI au vert.
- Issue #45 : `validate_apk_bytes` ne contrôlait que la présence de fichiers `.SF`/`.RSA`/`.DSA`/`.EC`
  dans `META-INF` (ou le marqueur `APK Sig Block 42`), sans vérifier cryptographiquement la signature
  ni le certificat attendu. Les tests de release étaient couplés aux tests de signature APK.
- Issue #46 : l'évaluation Monty Price Index pouvait retomber silencieusement sur des comparables
  synthétiques (secteur/ville) même quand une adresse réelle était fournie ; la provenance et la
  fraîcheur n'étaient pas exposées ; aucune requête DVF géolocalisée n'existait.
- Les migrations DVF ne stockaient ni latitude/longitude ni provenance.

## 2. Baseline des tests

Baseline mesurée sur `b38a5b2` dans un worktree propre, PostgreSQL de test disponible :

| Commande | Résultat | Détail |
|---|---|---|
| `python -m unittest discover -s tests` | **338 OK** | 94,5 s, aucune régression de référence |

## 3. Modifications

`git diff --stat b38a5b2...HEAD` (périmètre de ce commit) :

```
 .github/workflows/monty-ci.yml                                      |   2 +
 monty-saas/backend/alembic/versions/0029_dvf_geospatial_cache.py    |  28 +
 monty-saas/backend/alembic/versions/0029_dvf_geospatial_cache.sql   |  16 +
 monty-saas/backend/app/api/v1/mobile_releases_router.py             |   4 +
 monty-saas/backend/app/api/v1/price_index_router.py                 |  59 +-
 monty-saas/backend/app/core/apk_verification.py                     | 160 +
 monty-saas/backend/app/core/config.py                               |   4 +
 monty-saas/backend/app/db/postgres_v2_ops_repository.py             | 127 +-
 monty-saas/backend/app/domain/dvf_sync_service.py                   |  17 +-
 monty-saas/backend/app/domain/mobile_releases_service.py            |  76 +-
 monty-saas/backend/app/domain/monty_price_index_service.py          | 179 +-
 monty-saas/backend/app/domain/real_estate_engines.py                |   3 +
 monty-saas/backend/app/workers/redis_tasks.py                       |  12 +-
 monty-saas/backend/scripts/verify_release_apk.py                    |  52 +
 monty-saas/backend/tests/test_convergence_migrations.py             |   3 +-
 monty-saas/backend/tests/test_mobile_releases_and_apk.py            | 220 +-
 monty-saas/backend/tests/test_monty_price_index.py                  |  79 +
 monty-saas/backend/tests/test_postgres_migrations_integration.py    |  58 +-
 monty-saas/backend/tests/test_v2_production_completeness.py         |   6 +-
 monty-saas/frontend/src/components/price-index/MontyPriceGauge.tsx |  40 +
 monty-saas/frontend/src/lib/types.ts                                |  26 +
 render.yaml                                                         |   8 +
 22 files changed, 1069 insertions(+), 117 deletions(-)
```

- **APK / Issue #45** : nouveau module `app/core/apk_verification.py` (apksigner, certificat
  SHA-256 épinglé, fail-closed), `MobileReleasesService` vérifie avant écriture disque,
  routes d'upload transmettent la politique de confiance, script `verify_release_apk.py`.
- **DVF / Issue #46** : colonnes `latitude`, `longitude`, `source`, `address_label` (migration 0029
  additive), requêtes `list_dvf_comparables_near` (haversine SQL) et `list_dvf_comparables_by_sector`,
  ingestion des coordonnées dans le worker et `DvfSyncService`.
- **Moteur prix** : plus de fallback synthétique quand une adresse/CP réel est demandé ; filtres
  fraîcheur, surface, type résidentiel et distance ; provenance/fraîcheur/détail par comparable
  exposés dans l'API et affichés dans `MontyPriceGauge`.
- **CI / production** : installation d'`apksigner` dans le job backend ; `render.yaml` installe
  `apksigner` et déclare `APK_SIGNING_CERT_SHA256` (secret) + `APKSIGNER_BIN`.
- Fichiers hors périmètre évités : `main`, PR #4, aucune fusion, aucun déploiement.

## 4. Commandes exécutées et preuves

```
# Baseline
cd /tmp/apps-mai-baseline/monty-saas/backend
MONTY_TEST_DATABASE_URL_SYNC=postgresql+psycopg://monty:monty@127.0.0.1:5432/monty_test \
  python -m unittest discover -s tests
→ Ran 338 tests ... OK

# Signature APK réelle (certificat attendu, certificat étranger, APK altéré)
python -m unittest tests.test_mobile_releases_and_apk -v
→ Ran 8 tests ... OK

# Comparables DVF, provenance, fraîcheur, filtres
python -m unittest tests.test_monty_price_index -v
→ Ran 8 tests ... OK

# Migration 0029 + requête haversine PostgreSQL
python -m unittest tests.test_postgres_migrations_integration.DvfGeospatialRepositoryTests -v
→ Ran 1 test ... OK

# Suite complète finale
MONTY_TEST_DATABASE_URL_SYNC=postgresql+psycopg://monty:monty@127.0.0.1:5432/monty_test \
  python -m unittest discover -s tests
→ Ran 347 tests in 97.1 s ... OK

# Frontend
cd monty-saas/frontend
npm run typecheck        → OK
npm run lint             → OK (warnings préexistants)
NEXT_TELEMETRY_DISABLED=1 npm run build → OK

# CI exact-HEAD 5bd2442 (code) puis HEAD de documentation
Vercel Preview Comments                 → success
Firestore Security Rules                → success
Frontend Next.js Typecheck & Build      → success
Android Kotlin Compile & Unit Tests     → success
Backend FastAPI & Domain Tests          → success
```

## 5. Tests finaux

| Commande | Résultat | Nombre OK/KO |
|---|---|---|
| Suite backend complète | OK | 347 OK / 0 KO |
| Tests APK (apksigner réel) | OK | 8 OK / 0 KO |
| Tests prix + DVF | OK | 8 OK / 0 KO |
| Migration PostgreSQL 0029 | OK | 1 OK / 0 KO |
| Frontend typecheck + lint + build | OK | 3 OK / 0 KO |
| CI GitHub exact-HEAD | OK | 5 jobs success |

## 6. Sécurité

- [x] Aucun secret, jeton, clé ou donnée personnelle ajouté (le secret APK reste dans Render, `sync: false`).
- [x] Aucune règle RLS/Firestore affaiblie ; migration 0029 strictement additive.
- [x] Une seule tête Alembic (`0029_dvf_geospatial_cache`), test de convergence mis à jour.
- [x] Aucun déploiement, aucune fusion, `main` et PR #4 intactes.
- Vérification APK : fail-closed si `apksigner` absent, si la politique de certificat manque,
  si plusieurs signataires ou si le certificat diffère. Le certificat attendu est une empreinte
  SHA-256 de 64 caractères hexadécimaux.
- DVF : les requêtes SQL sont paramétrées ; aucun nom de table/colonne fourni par l'utilisateur.

## 7. Risques et limites

- **Render** : le `buildCommand` installe désormais `apksigner` via `apt-get`. À valider au premier
  déploiement ; si l'image de build refuse `apt-get`, il faudra fournir une image avec le SDK Android.
- **Secret requis** : sans `APK_SIGNING_CERT_SHA256` renseigné dans Render, tous les uploads APK sont
  refusés (comportement voulu, mais l'exploitant doit fournir l'empreinte du certificat de production).
- **DVF source** : toutes les lignes DVF ne portent pas de latitude/longitude. En l'absence de
  coordonnées, le repli secteur est explicite (`distance non géolocalisée`) et la précision de
  géocodage est exposée dans `geocoding.precision`.
- **Fallback secteur** : la distance affichée pour ce repli provient de la ligne DVF, pas d'un calcul
  adresse à adresse ; l'interface l'indique via la provenance et la précision.
- **Frontend** : warnings ESLint préexistants (fonts, hooks, `<img>`), sans erreur de build.
- **PR #40** : le diff global reste volumineux (branche empilée) ; ce commit ne touche que le périmètre
  décrit ci-dessus.

## 8. BLOCAGES POUR MANUS

- [x] Aucun blocage technique.
- [ ] Action Manus : fournir l'empreinte SHA-256 du certificat APK de production dans
      `APK_SIGNING_CERT_SHA256` (Render), puis valider le build Render avec `apt-get`.
- [ ] Action Manus : décider de la fusion de PR #40 (non effectuée par l'agent).

## 9. PR candidate

- Titre : `fix(price-index): DVF géolocalisé + vérification cryptographique APK`
- Base : `main`
- Dépend de : PR #40 (`integration/firebase-rls-2026-11-29`)
- Doit passer avant / après : avant merge de PR #40 ; après les migrations 0025→0028
- Corps prêt dans : ce rapport (section 3 et 4)
