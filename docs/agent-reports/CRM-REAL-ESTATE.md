# Rapport de preuves — CRM-REAL-ESTATE

- Agent : CRM-REAL-ESTATE (pilotage Manus)
- Branche : `agent/crm-real-estate`
- Base : `origin/main` @ `341a481`
- Date : 2026-11-29
- Commits :
  - `0145adc` — `fix(crm): fiabiliser matching acquéreurs/biens et durcir services CRM`
  - `926528c` — `docs(crm): rapport de preuves CRM-REAL-ESTATE et PR prête`
  - commit suivant — mise à jour du blocage PR dans ce rapport

## 0. Cartographie des entités CRM (biens / mandats / acquéreurs / vendeurs)

| Entité | Source de vérité | Champs clés | Liens |
|---|---|---|---|
| Contact CRM | `app/domain/crm_service.py::CrmContact` + `postgres_crm_repository` | `role` (BUYER/SELLER/LEAD/PROSPECT/PARTNER), `city`, `budget_euro`, `country_code`, base légale + rétention RGPD | 1..n échanges, notes privées, relances, export RGPD |
| Lead public entrant | `portfolio_and_leads_service.py::PublicInboundLead` | `lead_kind`, `budget_euro`, `min_rooms`, `horizon`, consentement RGPD | `crm_contact_id` (pont CRM), qualification mots-clés |
| Bien / mandat | `PortfolioProperty` (mémoire) et table `properties` (Postgres) | `price`, `surface`, `bedrooms`, `dpe`, `mandate` (`EXCLUSIF`/`SIMPLE`), `docs_ratio` | visites, transactions/offres, matching |
| Visite | `PortfolioVisit` + table `visits` | `buyer_name` (texte), `date_label`, `status`, `feedback` | bien uniquement (pas de FK contact) |
| Offre / transaction | `PortfolioTransaction` + table `offers` | `offer_euro`, `stage` (OFFRE/COMPROMIS/ACTE), `notary_target_date` | bien uniquement (pas de FK contact) |
| Annonce marketplace | `MarketplaceListing` | `publisher_type`, `moderation_status`, prix, surface, géoloc | modération, recherche multi-modes |
| Évaluation DVF / délai de vente | `real_estate_engines.py` | comparables DVF, critères, score | utilisé par les écrans pipeline |

Chaîne métier réelle : `lead web → contact CRM (BUYER/SELLER) → bien/mandat → matching (budget + secteur + typologie + critères) → visite → offre → compromis/acte → pré-état daté`.
Le maillon visites/offres n'est **pas** relié à `crm_contacts` (uniquement `buyer_name` en texte) : voir §6.

## 1. État initial constaté

- Branche courante à l'ouverture : `agent/crm-real-estate` (conforme), working tree propre.
- `git log --oneline -3` : `7648468 docs(agents)` sur la branche, `341a481` sur `origin/main` (clone shallow).
- Modules audités : `crm_service.py` (434 l.), `real_estate_engines.py` (1178 l.), `marketplace_service.py` (405 l.), `portfolio_and_leads_service.py` (740 l.), `pre_etat_date.py` (319 l.), `postgres_portfolio_leads_repository.py`.
- Défauts reproductibles identifiés avant modification (preuves §4) :
  1. matching : secteur vide ou jeton partiel validait à tort la localisation (`"Port"` ⊂ `"Porto"`), score 99/99 ;
  2. matching : typologie incompatible (Maison vs Appartement) sans pénalité ni alerte (97/99) ;
  3. matching : critères **essentiels** non satisfaits sans aucun impact (99/99 malgré Terrasse/Parking/DPE refusés) ;
  4. matching : budget inconnu (0 €) produisait « Dépassement budgétaire significatif (+300000 €) » ;
  5. matching : minima surface/chambres à 0 généraient « minimum souhaité : 0 m² » / « conforme aux 0 requises » ;
  6. DVF : critère vide héritait silencieusement de la 1re ligne des barèmes (ex. `+1 %` au lieu de `+5 %` DPE seul) ;
  7. finance : `duration_years=0` provoquait une `ZeroDivisionError` ;
  8. CRM RGPD : `retention_until` invalide accepté puis crash à la première relance ; purge n'effaçait ni échanges ni tâches (1 échange conservé après purge) ;
  9. portefeuille : auto-matching circulaire (typologie/surface/chambres recopiées du bien) → un acquéreur **sans ville** était notifié `BUYER_MATCH_FOUND` ;
  10. marketplace : `max_price_euro=0` désactivait le filtre (renvoyait tout), coordonnées GPS non bornées acceptées ;
  11. pré-état daté : une vente postérieure au trimestre remboursait 1 jour à l'acquéreur (écrêtage), trimestre inversé non rejeté.

## 2. Baseline des tests

| Commande | Résultat | Détail |
|---|---|---|
| `cd monty-saas/backend && python -m unittest tests.test_phase2_crm_marketplace -v` | OK | `Ran 6 tests … OK` |
| `cd monty-saas/backend && python -m unittest discover -s tests -v` | KO partiel | `Ran 94 tests`, `FAILED (failures=2, skipped=1)` |

Échecs préexistants, hors périmètre CRM (FLUTTER) : `test_mobile_releases_and_apk` (`test_staged_production_apk_is_present_signed_and_verifiable`, `test_admin_upload_publish_recommend_and_download_counter`) — APK absent du clone. Skip préexistant : `test_verify_firebase_token_enforces_project_and_fail_closed_claims` (FastAPI/SQLAlchemy non installés).

## 3. Modifications

`git diff --stat origin/main...HEAD` (avant le commit de ce rapport) :

```
 docs/agent-reports/.gitkeep                                                     |   0
 docs/agents/CHARTE_CRM-REAL-ESTATE.md                                           |  52 ++++++++++
 docs/agents/COORDINATION.md                                                     |  41 ++++++++
 docs/agents/RAPPORT_PREUVES_TEMPLATE.md                                         |  38 +++++++
 monty-saas/backend/app/db/postgres_portfolio_leads_repository.py                |   9 +-
 monty-saas/backend/app/domain/crm_service.py                                    |   7 +
 monty-saas/backend/app/domain/marketplace_service.py                            |   4 +-
 monty-saas/backend/app/domain/portfolio_and_leads_service.py                    |  12 +-
 monty-saas/backend/app/domain/pre_etat_date.py                                  |  11 +-
 monty-saas/backend/app/domain/real_estate_engines.py                            | 181 +++++++++----
 monty-saas/backend/tests/test_phase2_crm_marketplace.py                         | 320 +++++++++++++++++++
 monty-saas/backend/tests/test_portfolio_and_public_leads.py                     |  61 +++-
 monty-saas/backend/tests/test_pre_etat_date_and_agents.py                       |  40 +++
 monty-saas/frontend/src/components/portfolio/PortfolioMatchingPipelinePanel.tsx |  31 +-
 14 files changed, 733 insertions(+), 74 deletions(-)
```

Détail par défaut :

| # | Correction | Fichier(s) |
|---|---|---|
| 1 | `sector_matches()` : normalisation accents/casse/ponctuation, sous-chaîne bornée, jeton ≥ 4 lettres ; un secteur vide ne matche rien | `real_estate_engines.py`, `postgres_portfolio_leads_repository.py` |
| 2 | Typologie incompatible : `-10` + alerte explicite | `real_estate_engines.py` |
| 3 | Critères essentiels : non satisfait → `-6` + alerte (satisfait → `+3/+4`) | `real_estate_engines.py` |
| 4 | Prix bien ≤ 0 ou budget ≤ 0 → critère neutralisé, aucune fausse alerte de dépassement | `real_estate_engines.py` |
| 5 | Surface/chambres évaluées seulement si minimum > 0 (plus de raison « minimum 0 m² ») | `real_estate_engines.py` |
| 6 | `_lookup_delta("")` → ` 0.0` (plus d'héritage du 1er barème) | `real_estate_engines.py` |
| 7 | `compute_finance_metrics` rejette `duration_years <= 0` | `real_estate_engines.py` |
| 8 | `retention_until` validé ISO à la création ; purge RGPD supprime échanges + relances | `crm_service.py` |
| 9 | Auto-matching sans critères recopiés du bien ; ignore anonymisés et acquéreurs sans ville | `portfolio_and_leads_service.py` |
| 10 | `max_price_euro=0` filtre tout ; coordonnées GPS bornées | `marketplace_service.py` |
| 11 | Prorata non écrêté (vente après trimestre) ; trimestre inversé rejeté | `pre_etat_date.py` |
| 12 | Écran matching : secteurs et typologie acquéreur saisissables (plus de critères copiés du bien) | `PortfolioMatchingPipelinePanel.tsx` |

## 4. Commandes exécutées et preuves

### 4.1 Avant / après sur le matching (module `origin/main` rejoué hors dépôt)

```
--- secteur vide + buyer Lyon
  OLD score: 99  OLD matched: ['Localisation cible validée : .', ...]  OLD alerts: []
  NEW score: 82  NEW alerts: ['Secteur (non renseigné) hors de la liste prioritaire.']
--- Port Marianne vs Porto
  OLD score: 99  OLD matched: ['Localisation cible validée : Port Marianne (Jacques Cœur).']
  NEW score: 82  NEW alerts: ['Secteur (Port Marianne (Jacques Cœur)) hors de la liste prioritaire.']
--- typologie Maison vs Appartement
  OLD score: 97  OLD alerts: []
  NEW score: 87  NEW alerts: ["Typologie incompatible : bien Appartement alors que l'acquéreur cible Maison."]
--- critères essentiels non satisfaits (DPE F)
  OLD score: 99  OLD alerts: ['DPE F : vigilance ...']
  NEW score: 87  NEW alerts: ['Critère essentiel non satisfait : Terrasse.', '... Parking.', '... DPE <= C.', 'DPE F ...']
--- budget inconnu (0)
  OLD score: 58  OLD alerts: ["Dépassement budgétaire significatif (+300000 € ...)"]
  NEW score: 83  NEW alerts: ['Budget acquéreur non renseigné : critère budget neutralisé.']
--- surface/chambres minima non renseignés (0)
  OLD score: 99  OLD matched: ['Surface confortable de 70 m² (minimum souhaité : 0 m²).', ...]
  NEW score: 90  (aucune raison surface/chambres)
```

### 4.2 Avant / après portefeuille et RGPD

```
OLD buyer sans ville + bien Lyon -> ['BUYER_MATCH_FOUND']
NEW buyer sans ville + bien Lyon -> ['PROPERTY_CREATED']
OLD purge -> exchanges restants: 1
NEW purge -> exchanges restants: 0 (couvert par test_rgpd_purge_also_clears_exchanges_and_followups)
```

### 4.3 Avant / après DVF

```
OLD blank DVF total_adjustment_percent: 1
NEW blank DVF total_adjustment_percent: 5
```

### 4.4 Vérification TypeScript de l'écran CRM modifié

```
cd monty-saas/frontend && npm ci --no-audit --no-fund   # 107 packages, exit 0
cd monty-saas/frontend && npx tsc --noEmit               # exit 0
```

(`node_modules/` est git-ignoré ; `tsconfig.tsbuildinfo` régénéré puis remis à l'état versionné.)

## 5. Tests finaux

| Commande | Résultat | Nombre OK/KO |
|---|---|---|
| `cd monty-saas/backend && python -m unittest tests.test_phase2_crm_marketplace -v` | OK | 20 OK / 0 KO |
| `cd monty-saas/backend && python -m unittest tests.test_portfolio_and_public_leads tests.test_pre_etat_date_and_agents -v` | OK | 10 OK / 0 KO |
| `cd monty-saas/backend && python -m unittest discover -s tests -v` | KO partiel préexistant | **108 OK / 2 KO / 1 skip** (111 tests) |
| `cd monty-saas/frontend && npx tsc --noEmit` | OK | exit 0 |

Les 2 KO restants sont **identiques à la baseline** et hors périmètre (`test_mobile_releases_and_apk`, fichiers FLUTTER).

Nouveaux tests (17) :

- `MatchingEdgeCaseTests` (10) : secteur vide/partiel, accents, typologie, critères essentiels, budget/prix manquants, minima non renseignés, cumul prix/surface/localisation/statut, bornes 12–99, DVF critère vide, durée crédit.
- `CrmRgpdHardeningTests` (2) : date de rétention invalide, purge échanges/relances.
- `MarketplaceEdgeCaseTests` (2) : prix max 0 strict, coordonnées GPS.
- `PortfolioAndPublicLeadsTests.test_auto_match_does_not_use_property_as_buyer_criteria` (1).
- `PreEtatDateProrataEdgeCasesTests` (2) : vente hors trimestre, trimestre inversé.

## 6. Audit fonctionnel des workflows (éléments absents / simulés / incohérents)

Vérifié de bout en bout avec données de test (voir tests ci-dessus). Constats restants :

1. **Visites et offres non reliées aux contacts** : `PortfolioVisit.buyer_name` et `PortfolioTransaction.buyer_name` sont des chaînes libres, sans `contact_id`. Impossible de relier une visite à l'acquéreur CRM, donc pas d'historique visites dans la fiche contact ni de relance automatique fiable (`last_visit_days_ago` est un champ statique du seed).
2. **Pas de mise à jour/archivage d'un contact** : `crm_router` expose list/create/notes/échanges/relances/CSV/RGPD/leads/mots-clés, mais **aucun PATCH/DELETE contact**. Or le matching dépend de `city` et `budget_euro` : un conseiller ne peut pas corriger ces critères → matching figé sur les données de création. (Router hors périmètre : à arbitrer par Manus/BACKEND.)
3. **Mandat = simple champ texte** (`EXCLUSIF`/`SIMPLE`) : pas d'entité mandat (dates de début/fin, commission, numéro, pièces). Le « mandat » n'est pas auditable ni expirable.
4. **Pas de Kanban réel** : le pipeline est une vue à onglets (Biens / Matching / Visites / Transactions). Aucun board drag-and-drop par étape commerciale, aucune notion de « stage prospect » côté contact. Les entrées « Vendeurs » / « Acquéreurs » du shell sont marquées « Phase 3 » (non implémentées).
5. **Matching acquéreur global absent** : l'endpoint `/calculators/matching` score **un** bien contre **un** acquéreur ; pas d'endpoint « meilleurs biens pour ce contact » ni « meilleurs acquéreurs pour ce bien » côté API CRM (seules des notifications heuristiques). L'écran pipeline appelait le moteur avec les critères recopiés du bien (corrigé ici).
6. **Portail particulier** : favoris et documents existent (`/portal/favorites`, `/portal/documents`) mais il n'y a pas de dépôt de pièces côté vendeur (upload) ni de suivi d'offre.
7. **Multi-agence** : isolation OK par `TenantContext` + RLS ; l'auto-matching lit les contacts de l'agence courante uniquement (`list_contacts`).

## 7. Risques et limites

- Le score de compatibilité a changé de sémantique (moins de bonus automatiques) : les seuils consommateurs `>= 65` restent cohérents, mais un acquéreur sans ville ou sans budget n'est plus jamais « compatible » côté portefeuille — comportement volontaire, à valider produit.
- `sector_matches` est volontairement simple (sous-chaîne + jetons ≥ 4 lettres). Pas de géocodage : « Croix-Rousse » ne matchera pas « Lyon » si le libellé ne contient pas la ville.
- Le repository Postgres utilise toujours un seuil budgétaire à 90 % du prix (marge négociation/travaux) distinct du score domaine : harmonisation possible mais hors périmètre minimal.
- Les seeds démo restent en mémoire ; les tests d'intégration Postgres utilisent des faux sessions (pas de vraie base dans l'environnement).
- Aucune migration Alembic modifiée (réservé BACKEND).
- Les 2 échecs APK préexistants ne sont pas traités (ownership FLUTTER).

## 8. PR dédiée (titre + corps prêts)

**Titre** : `fix(crm): fiabiliser le matching acquéreurs/biens et durcir CRM, marketplace, portefeuille et pré-état daté`

**Corps** :

> Cette PR a été préparée par un agent IA (OpenHands / CRM-REAL-ESTATE) pour le compte de Manus.
>
> ## Problème
> Le scoring acquéreur ↔ bien validait des localisations à tort (secteur vide, « Port » vs « Porto »), ignorait les incompatibilités de typologie et les critères essentiels, et transformait un budget inconnu en « dépassement significatif ». Côté portefeuille, l'auto-matching recopiait les critères du bien (circulaire) et notifiait des acquéreurs sans ville. La purge RGPD laissait les échanges et relances.
>
> ## Changements
> - `real_estate_engines.py` : `sector_matches()` normalisé ; pénalités typologie et critères essentiels ; budget/prix manquants neutralisés ; surface/chambres évaluées seulement si exigées ; DVF critère vide = 0 % ; durée de crédit nulle rejetée.
> - `crm_service.py` : validation de `retention_until` ; purge RGPD des échanges et relances.
> - `portfolio_and_leads_service.py` + `postgres_portfolio_leads_repository.py` : matching non circulaire, secteur partagé, anonymisés/non localisables ignorés.
> - `marketplace_service.py` : `max_price_euro=0` strict, coordonnées GPS bornées.
> - `pre_etat_date.py` : prorata correct hors trimestre, trimestre inversé rejeté.
> - Front `PortfolioMatchingPipelinePanel` : saisie des secteurs et de la typologie recherchés.
>
> ## Tests
> - `python -m unittest tests.test_phase2_crm_marketplace` → 20 OK
> - `python -m unittest discover -s tests` → 108 OK, 2 KO préexistants APK (hors périmètre), 1 skip
> - `npx tsc --noEmit` → OK
>
> ## Risques
> Score plus strict (acquéreur sans ville/budget non « compatible »). Aucune migration, aucun changement `main`.

## 9. BLOCAGES POUR MANUS

- [ ] Aucun blocage technique sur le périmètre autorisé.
- [ ] **PR** : la branche est poussée (`926528c`), mais `GITHUB_TOKEN` est absent et `gh` n'est pas authentifié (`gh auth status` → not logged in) ; l'ouverture automatique de PR a échoué. **Action Manus** : ouvrir une PR **en brouillon** `agent/crm-real-estate` → `main` avec le titre/corps du §8.
- [ ] **Hors périmètre (à arbitrer)** :
  - ajouter `PATCH /crm/contacts/{id}` (édition budget/ville/typologie) — `app/api/v1/crm_router.py` appartient à BACKEND/INTEGRATION ;
  - lier visites et offres à `crm_contacts` (FK `contact_id`) — migration Alembic réservée BACKEND ;
  - endpoints de matching inversé (« biens pour un acquéreur », « acquéreurs pour un bien ») — API hors périmètre ;
  - board Kanban pipeline et pages Vendeurs/Acquéreurs — front hors périmètre CRM strict.
