# Sources de données immobilières officielles

Ce document est le registre de référence des données publiques utilisées par MON-AGENT.
Chaque donnée affichée doit pouvoir être reliée à une ligne de ce registre.

Dernière vérification des endpoints : **2026-12-12**.

## 1. Registre des sources

| Source | Éditeur | Endpoint vérifié | Licence / conditions | État intégration |
|---|---|---|---|---|
| DVF géolocalisées (Etalab) | DGFiP / Etalab | `https://files.data.gouv.fr/geo-dvf/latest/csv/{millesime}/communes/{dept}/{insee}.csv` — HTTP 200 | Licence Ouverte 2.0 (Etalab). Données publiques, pas de quota applicatif connu. | **Intégré** : import CSV, parsing, validation, provenance. |
| DVF brut (data.gouv.fr) | DGFiP | `https://www.data.gouv.fr/api/1/datasets/demandes-de-valeurs-foncieres/` — HTTP 200 | Licence Ouverte 2.0 | **Documenté** (fallback non utilisé). |
| DVF+ CEREMA | CEREMA | `https://dvfplus.cerema.fr/` | Licence Ouverte / conditions CEREMA | **Documenté** : pas d'API publique stable constatée. |
| DPE logements existants | ADEME | `https://data.ademe.fr/data-fair/api/v1/datasets/meg-83tjwtg8dyz4vv7h1dqe/lines` — HTTP 200 | Licence Ouverte 2.0. 16,1 M lignes ; ~37 700 pour Montpellier. Pas de clé requise. | **Intégré** : lookup + contrôle de rattachement. |
| BAN / Géocodage | IGN / DINUM | `https://api-adresse.data.gouv.fr/search/?q=...` — HTTP 200 ; `https://geo.api.gouv.fr/communes/{insee}` — HTTP 200 | Licence Ouverte 2.0. Limite d'usage raisonnable (~50 req/s). | **Intégré** (géocodage existant) + communes INSEE. |
| Cadastre / APICarto | IGN | `https://apicarto.ign.fr/api/cadastre/parcelle?code_insee=34172` — HTTP 200 (≈10 s) | Licence Ouverte 2.0. Réponses lourdes : limiter par parcelle/section. | **Documenté** : endpoint validé, connecteur non branché. |
| Géoportail de l'urbanisme (GPU) | IGN / DGALN | `https://www.geoportail-urbanisme.gouv.fr/api/document?code_insee=34172` — HTTP 200 | Licence Ouverte 2.0 | **Documenté** : zonage PLU non branché. |
| API Carto (GPU) | IGN | `https://apicarto.ign.fr/api/gpu/...` | Licence Ouverte 2.0 | **Documenté**. |
| Géorisques | BRGM / MTECT | `https://www.georisques.gouv.fr/api/v1/gaspar/risques?code_insee=34172` — HTTP 200 | Licence Ouverte 2.0 | **Documenté** : endpoint validé, connecteur non branché. |
| INSEE (démographie, revenus, logements) | INSEE | `https://api.insee.fr/...` — nécessite OAuth (client id/secret). Endpoint métadonnées testé : HTTP 404 sur le chemin public. | Licence Ouverte 2.0 ; inscription OAuth obligatoire. | **Documenté uniquement** : accès authentifié à provisionner. |
| SITADEL (autorisations d'urbanisme) | SDES / CGDD | `https://data.statistiques.developpement-durable.gouv.fr/dido/api/v1/datafiles` — HTTP 200 | Licence Ouverte 2.0 ; API DiDo. | **Documenté** : catalogue accessible, extraction non branchée. |
| CEREMA (territoires, habitat) | CEREMA | Portails data.cerema.fr | Licence Ouverte 2.0 selon jeux de données | **Documenté**. |
| ADEME DPE (ancien schéma) | ADEME | Ancien dataset `dpe03existant` (avant juillet 2021) | Licence Ouverte 2.0 | **Non intégré** : schéma distinct, non prioritaire. |

## 2. Modèle de provenance DVF

Chaque mutation stockée dans `dvf_mutations_cache` conserve :

- `mutation_id` : identifiant source DVF (`id_mutation`), clé d'unicité ;
- `date_mutation`, `year`, `data_year` (millésime) ;
- `price_euro`, `surface_m2`, `property_type` ;
- `latitude`, `longitude`, `distance_meters` ;
- `address_label`, `code_insee`, `code_postal`, `cadastral_refs`, `rooms`, `land_surface_m2` ;
- `source` (ex. `dvf_geolocalisee_etalab`) et `source_url` ;
- `collected_at` (date de collecte) ;
- `data_kind` : `OFFICIAL_IMPORTED`, `GEOLOCATED`, `ENRICHED`, `SYNTHETIC_DEMO`, `UNKNOWN` ;
- `validation_status` : `VALIDATED`, `PARTIAL`, `REJECTED`, `UNVERIFIED`, `SYNTHETIC_DEMO` ;
- `synced_at`, `updated_at`.

Règles :

1. Seuls `OFFICIAL_IMPORTED`, `GEOLOCATED` et `ENRICHED` avec statut `VALIDATED` ou
   `PARTIAL` alimentent les estimations. `SYNTHETIC_DEMO` et `UNKNOWN` sont exclus
   par les requêtes SQL et comptabilisés séparément dans `/calculators/dvf/cache-status`.
2. Une ligne sans coordonnées reste `OFFICIAL_IMPORTED` + `PARTIAL` : elle est réelle
   mais non géolocalisée, donc utilisable uniquement hors recherche par distance.
3. Un lot DVF (plusieurs lignes `id_mutation` identiques) est agrégé en une mutation
   unique. Les dépendances, garages et parkings sont exclus de la surface habitable.
4. Une mutation est rejetée si : nature ≠ vente, types de biens mélangés, prix ou
   surface absents, prix/m² hors bornes (300–45 000 €/m²), date invalide, coordonnées
   hors France, mutation antérieure à 2014.
5. Aucun échantillon synthétique n'est généré pour compléter une estimation, et tout
   comparable marqué `SYNTHETIC_DEMO` est exclu avant calcul.
6. Une distance `0` signifie « distance inconnue » (ex. recherche sectorielle ou
   comparables fournis sans coordonnées) : elle n'est jamais assimilée à une proximité
   de 0 m et ne bonifie pas l'indice de confiance.

## 3. Journal d'import

Table `dvf_import_runs` : une ligne par tentative d'import (secteur, code INSEE,
millésime, dataset, URL, statut, lignes lues/acceptées/rejetées/doublons, erreur,
horodatages). Exposée via `GET /api/v1/legal/calculators/dvf/import-runs`.

## 4. Rattachement DPE

Un DPE n'est marqué `is_verified_for_property = true` que si :

- le **numéro ADEME** correspond exactement (`verified_number`) ; ou
- l'**adresse**, la **surface** (±15 %) et le **type de logement** concordent
  (`verified_address`).

Sinon le statut est `probable_address` (à confirmer), `candidates_only` (diagnostics
du secteur, jamais attribués au bien) ou `unavailable`. Une recherche par code postal
seul ne peut jamais produire un DPE vérifié.

## 5. Estimation

Le moteur (`compute_dvf_valuation_report`, `MontyPriceEngine`) ne produit une
estimation que si le nombre de comparables officiels retenus atteint le seuil
configuré. Sinon il retourne `status = INSUFFICIENT_DATA` et
« Données insuffisantes pour une estimation fiable. »

Les repères `MONTPELLIER_SECTORS`, `NATIONAL_BENCHMARKS_M2` et `CITY_COORDINATES`
sont des **hypothèses internes non sourcées**. Ils sont exposés avec
`data_status = HYPOTHESIS` et ne doivent jamais être présentés comme des références
de marché actuelles.

## 6. Quotas et limites

| Fournisseur | Limite connue | Recommandation |
|---|---|---|
| geo-dvf (fichiers statiques) | Pas de quota annoncé ; fichiers de plusieurs Mo par commune | Import incrémental par millésime, cache local PostgreSQL. |
| ADEME data-fair | Pas de quota annoncé ; pagination `size` max raisonnable | `size ≤ 60`, cache TTL 30 min. |
| BAN `api-adresse` | ~50 req/s recommandé | Cache + batch. |
| APICarto | Réponses lentes (≈10 s), pas de quota documenté | Appels ciblés, timeout 25 s. |
| Géorisques | Pas de quota annoncé | Cache par code INSEE. |
| INSEE | OAuth requis, quotas selon contrat | Provisionner un client dédié. |
| SITADEL DiDo | API catalogue, pas de quota documenté | Extraction planifiée hors ligne. |

## 7. Variables d'environnement

- `DVF_SOURCE_URL` : surcharge optionnelle de l'URL DVF (par défaut, résolution
  automatique geo-dvf par code INSEE et millésime).
- Aucune clé privée ADEME/BAN/Géorisques n'est nécessaire ; ne jamais exposer de
  secret dans le frontend.

## 8. Rollback

La migration `0032_dvf_provenance_import` est réversible :

```sql
ALTER TABLE dvf_mutations_cache
  DROP COLUMN IF EXISTS source_url,
  DROP COLUMN IF EXISTS collected_at,
  DROP COLUMN IF EXISTS data_year,
  DROP COLUMN IF EXISTS validation_status,
  DROP COLUMN IF EXISTS data_kind,
  DROP COLUMN IF EXISTS updated_at;
DROP TABLE IF EXISTS dvf_import_runs;
```

Aucune donnée utilisateur n'est supprimée par cette migration.
