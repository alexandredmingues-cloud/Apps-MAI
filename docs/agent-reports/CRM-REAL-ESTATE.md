# Rapport de preuves — CRM-REAL-ESTATE

- Agent : CRM-REAL-ESTATE (pilotage Manus)
- Branche : `agent/crm-real-estate`
- Base : `origin/main` @ `341a481`
- Date : 2026-11-29
- Commits :
  - `0145adc` — `fix(crm): fiabiliser matching acquéreurs/biens et durcir services CRM`
  - `926528c` — `docs(crm): rapport de preuves CRM-REAL-ESTATE et PR prête`
  - `5f8a193` — `docs(crm): préciser le blocage d'ouverture de PR (token absent)`
  - `6ffdcb5` — `test(crm): scénarios bout en bout et isolation multi-agence`
  - commit suivant — mise à jour de ce rapport (scénarios E2E, isolation, inventaire)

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

`git diff --stat origin/main...HEAD` (avant le commit de mise à jour de ce rapport) :

```
 docs/agent-reports/.gitkeep                                                     |   0
 docs/agent-reports/CRM-REAL-ESTATE.md                                           | 218 +++++++++++++++++
 docs/agents/CHARTE_CRM-REAL-ESTATE.md                                           |  52 ++++++
 docs/agents/COORDINATION.md                                                     |  41 +++++
 docs/agents/RAPPORT_PREUVES_TEMPLATE.md                                         |  38 ++++
 monty-saas/backend/app/db/postgres_portfolio_leads_repository.py                |   9 +-
 monty-saas/backend/app/domain/crm_service.py                                    |   7 +
 monty-saas/backend/app/domain/marketplace_service.py                            |   4 +-
 monty-saas/backend/app/domain/portfolio_and_leads_service.py                    |  12 +-
 monty-saas/backend/app/domain/pre_etat_date.py                                  |  11 +-
 monty-saas/backend/app/domain/real_estate_engines.py                            | 181 +++++++++----
 monty-saas/backend/tests/test_crm_e2e_and_tenant_isolation.py                   | 405 +++++++++++++++++++++++++++++
 monty-saas/backend/tests/test_phase2_crm_marketplace.py                         | 320 +++++++++++++++++++
 monty-saas/backend/tests/test_portfolio_and_public_leads.py                     |  61 +++-
 monty-saas/backend/tests/test_pre_etat_date_and_agents.py                       |  40 +++
 monty-saas/frontend/src/components/portfolio/PortfolioMatchingPipelinePanel.tsx |  31 +-
 16 files changed, 1356 insertions(+), 74 deletions(-)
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
| `cd monty-saas/backend && python -m unittest tests.test_crm_e2e_and_tenant_isolation -v` | OK | 7 OK / 0 KO |
| `cd monty-saas/backend && python -m unittest tests.test_portfolio_and_public_leads tests.test_pre_etat_date_and_agents -v` | OK | 10 OK / 0 KO |
| `cd monty-saas/backend && python -m unittest discover -s tests -v` | KO partiel préexistant | **115 OK / 2 KO / 1 skip** (118 tests) |
| `cd monty-saas/frontend && npx tsc --noEmit` | OK | exit 0 |

Les 2 KO restants sont **identiques à la baseline** et hors périmètre (`test_mobile_releases_and_apk`, fichiers FLUTTER).

Nouveaux tests (24) :

- `MatchingEdgeCaseTests` (10) : secteur vide/partiel, accents, typologie, critères essentiels, budget/prix manquants, minima non renseignés, cumul prix/surface/localisation/statut, bornes 12–99, DVF critère vide, durée crédit.
- `CrmRgpdHardeningTests` (2) : date de rétention invalide, purge échanges/relances.
- `MarketplaceEdgeCaseTests` (2) : prix max 0 strict, coordonnées GPS.
- `PortfolioAndPublicLeadsTests.test_auto_match_does_not_use_property_as_buyer_criteria` (1).
- `PreEtatDateProrataEdgeCasesTests` (2) : vente hors trimestre, trimestre inversé.
- `CrmEndToEndScenarioTests` (2) et `MultiAgencyIsolationTests` (5) : voir §5.1 et §5.2.

### 5.1 Scénarios métier de bout en bout

Fichier : `monty-saas/backend/tests/test_crm_e2e_and_tenant_isolation.py::CrmEndToEndScenarioTests`.
Commande : `python -m unittest tests.test_crm_e2e_and_tenant_isolation -v` → `Ran 7 tests … OK`.

Scénario `test_full_buyer_journey_from_public_lead_to_notary_pre_etat` (données réalistes, agence `agency-a`) :

| Étape | Action | Assertions prouvées |
|---|---|---|
| 1. Lead web | `submit_public_lead(BUYER_CONCIERGE, Lyon, 430 k€, horizon « Sous 3 mois », consentement RGPD)` | lead `NEW` rattaché à `agency-a`, `crm_contact_id` créé, téléphone masqué `[tél-masqué-rgpd]` dans les notes |
| 1bis. Qualification | `qualify_lead` | score **90**, étape `RECHERCHE_ACTIVE` |
| 2. Contact CRM | `list_contacts(role=BUYER, query=email)` | 1 contact, ville `Lyon`, budget `430000` |
| 3. Mandat | `create_property(…, mandate=EXCLUSIF, 415 k€, Lyon 3e)` | mandat `EXCLUSIF`, agence `agency-a`, notification `BUYER_MATCH_FOUND` mentionnant « Claire Martin (82%) » |
| 4. Matching | `compute_compatibility` avec critères réels (terrasse, tram, ≥ 60 m², 2 ch.) | score **99**, aucune alerte, tous les critères essentiels satisfaits |
| 5. Visite | `create_visit` puis `update_visit_status(REALISEE, feedback)` | statut `PLANIFIEE` → `REALISEE`, compte rendu conservé |
| 6. Offre | `create_transaction(OFFRE, 408 k€)` → `COMPROMIS` → `ACTE` | étapes successives, notifications `TRANSACTION_COMPROMIS` / `TRANSACTION_ACTE`, tâches auto « Pré-État Daté L.721-2 » et « acte définitif » |
| 7. Pré-état daté | `compute_pre_etat_date` + `render_pre_etat_date_html` (tantièmes 410 + 12 / 10000, vente 15/05/2026) | `export_allowed=True`, quote-part **4,22 %**, prorata **44/91 j**, part vendeur 348,13 € + remboursement acquéreur 371,87 € = 720 €, fonds ALUR 940 €, HTML conforme L.721-2 |

Scénario `test_marketplace_moderation_workflow_from_particulier_to_publication` :
`publish_listing(PARTICULIER)` → `A_VERIFIER` (invisible en recherche) → `list_pending_moderation` → `moderate_listing(approve=True)` → `PUBLIEE` (visible dans `search_listings` Lyon, 60 min tram).

### 5.2 Isolation multi-agence

Fichier : `…::MultiAgencyIsolationTests`. Deux `TenantContext` `agency-a` / `agency-b` (DIRECTOR) + un AGENT A.

| Test | Donnée créée par A | Vérification B | Exception attendue |
|---|---|---|---|
| `test_contacts_notes_and_exchanges_are_isolated` | contact CRM + notes + échanges | `list_contacts(B) == []` | `add_private_note`, `log_exchange`, `export_contact_rgpd` → `PermissionError` |
| `test_properties_mandates_visits_and_transactions_are_isolated` | bien/mandat, visite, transaction | `list_properties/visits/transactions(B) == []` | `update_property` (prix et mandat), `create_visit`, `create_transaction`, `update_visit_status`, `update_transaction_stage` → `PermissionError` |
| `test_public_leads_are_isolated` | lead public `agency-a` | `list_public_leads(B) == []` | `update_public_lead_status` → `PermissionError` |
| `test_notifications_and_auto_tasks_are_isolated` | bien A → notification + tâche | `list_notifications(B) == []`, `list_auto_tasks(B) == []` | — |
| `test_marketplace_moderation_is_isolated` | annonce particulier `agency-a` (`A_VERIFIER`) | `list_pending_moderation(B) == []` | `moderate_listing(B)` → `PermissionError` ; A approuve avec succès |

Complément : `test_contacts_notes_and_exchanges_are_isolated` vérifie que `SUPER_ADMIN` voit bien les contacts inter-agences (seul rôle à déroger), et la RLS SQL est déjà couverte par `test_postgres_repository_rls_and_security_definer` / `test_migration_0008_enforces_rls_and_rgpd_consent`.

## 6. Audit fonctionnel des workflows (éléments absents / simulés / incohérents)

Vérifié de bout en bout avec données de test (voir §5.1) et en isolation multi-agence (§5.2). Constats restants, **non corrigés** car hors périmètre ou relevant d'une décision produit :

1. **Visites et offres non reliées aux contacts** : `PortfolioVisit.buyer_name` et `PortfolioTransaction.buyer_name` sont des chaînes libres, sans `contact_id`. Impossible de relier une visite à l'acquéreur CRM, donc pas d'historique visites dans la fiche contact ni de relance automatique fiable (`last_visit_days_ago` reste un champ statique du seed, jamais mis à jour par `update_visit_status`).
2. **Pas de mise à jour/archivage d'un contact** : `crm_router` expose list/create/notes/échanges/relances/CSV/RGPD/leads/mots-clés, mais **aucun PATCH/DELETE contact**. Or le matching dépend de `city` et `budget_euro` : un conseiller ne peut pas corriger ces critères → matching figé sur les données de création. (Router hors périmètre : à arbitrer par Manus/BACKEND.)
3. **Mandat = simple champ texte** (`EXCLUSIF`/`SIMPLE`) : pas d'entité mandat (dates de début/fin, commission, numéro, pièces, avenants). Le mandat n'est ni auditable ni expirable.
4. **Pas de Kanban réel** : le pipeline est une vue à onglets (Biens / Matching / Visites / Transactions). Aucun board drag-and-drop par étape commerciale, aucune notion de « stage prospect » côté contact. Les entrées « Vendeurs » / « Acquéreurs » du shell sont marquées « Phase 3 » (non implémentées).
5. **Matching acquéreur global absent** : l'endpoint `/calculators/matching` score **un** bien contre **un** acquéreur ; pas d'endpoint « meilleurs biens pour ce contact » ni « meilleurs acquéreurs pour ce bien ». Seules des notifications heuristiques existent (désormais non circulaires).
6. **Portail particulier partiel** : favoris et documents existent (`/portal/favorites`, `/portal/documents`) mais pas de dépôt de pièces côté vendeur (upload) ni de suivi d'offre.
7. **Pré-état daté non persisté ni rattaché au dossier** : `compute_pre_etat_date` est un calcul pur (aucune table, aucun lien vers la transaction/le compromis). Le parcours E2E prouve le calcul et l'export HTML, pas un stockage.
8. **Pas de déduplication des leads publics** : `submit_public_lead` crée systématiquement un nouveau contact CRM, même si l'e-mail existe déjà (contrairement à l'import CSV qui déduplique). Risque de doublons contacts.
9. **Incohérence SUPER_ADMIN** : `CrmService.list_contacts` et `MarketplaceService.list_pending_moderation` dérogent à l'agence pour `SUPER_ADMIN`, mais `PortfolioAndLeadsService.list_properties/list_visits/list_transactions/list_public_leads` filtrent strictement sur `ctx.agency_id` → un super-admin ne voit pas le portefeuille des autres agences. À harmoniser.
10. **Recherche marketplace `SECTOR_LIST` non bornée** : ce mode renvoie toutes les annonces du pays (`within_perimeter=True` par construction) sans filtre ville/région ; seul `RADIUS_KM`/`TRAVEL_TIME` borne réellement.
11. **Géocodage de secours silencieux** : `_resolve_city_geo` retombe sur Lyon (FR) / Lisbonne (PT) quand la ville est inconnue, sans signaler l'approximation → distances affichées potentiellement trompeuses.
12. **`CrmContact.budget_euro` sur les vendeurs** : le champ est renseigné pour les contacts `SELLER` (seed 540 k€) alors qu'il n'a de sens que pour un acquéreur ; sémantique ambiguë pour les écrans.

## 7. Risques et limites

- Le score de compatibilité a changé de sémantique (moins de bonus automatiques) : les seuils consommateurs `>= 65` restent cohérents, mais un acquéreur sans ville ou sans budget n'est plus jamais « compatible » côté portefeuille — comportement volontaire, à valider produit.
- `sector_matches` est volontairement simple (sous-chaîne + jetons ≥ 4 lettres). Pas de géocodage : « Croix-Rousse » ne matchera pas « Lyon » si le libellé ne contient pas la ville.
- Le repository Postgres utilise toujours un seuil budgétaire à 90 % du prix (marge négociation/travaux) distinct du score domaine : harmonisation possible mais hors périmètre minimal.
- Les scénarios de bout en bout sont exécutés sur les services domaine en mémoire (mêmes classes que l'API en fallback sans `DATABASE_URL`), pas sur une vraie base PostgreSQL : le parcours SQL/RLS reste couvert par les faux sessions existants.
- Aucun test navigateur (Playwright) : l'écran CRM est validé par `tsc --noEmit` uniquement.
- Les seeds démo restent en mémoire ; les tests d'intégration Postgres utilisent des faux sessions (pas de vraie base dans l'environnement).
- Aucune migration Alembic modifiée (réservé BACKEND).
- Les 2 échecs APK préexistants ne sont pas traités (ownership FLUTTER).

## 8. PR dédiée (titre + corps prêts)

**Titre** : `fix(crm): fiabiliser le matching acquéreurs/biens, durcir CRM/marketplace/portefeuille et ajouter scénarios E2E + isolation multi-agence`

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
> - `python -m unittest tests.test_crm_e2e_and_tenant_isolation` → 7 OK (parcours lead → acte → pré-état daté, isolation agence A/B)
> - `python -m unittest discover -s tests` → 115 OK, 2 KO préexistants APK (hors périmètre), 1 skip
> - `npx tsc --noEmit` → OK
>
> ## Risques
> Score plus strict (acquéreur sans ville/budget non « compatible »). Aucune migration, aucun changement de `main`.

## 9. BLOCAGES POUR MANUS

- [ ] Aucun blocage technique sur le périmètre autorisé.
- [ ] **PR** : la branche est poussée (dernier commit code/tests `6ffdcb5`), mais `GITHUB_TOKEN` est absent et `gh` n'est pas authentifié (`gh auth status` → not logged in) ; l'ouverture automatique de PR a échoué. **Action Manus** : ouvrir une PR **en brouillon** `agent/crm-real-estate` → `main` avec le titre/corps du §8.
- [ ] **Hors périmètre (à arbitrer)** :
  - ajouter `PATCH /crm/contacts/{id}` (édition budget/ville/typologie) — `app/api/v1/crm_router.py` appartient à BACKEND/INTEGRATION ;
  - lier visites et offres à `crm_contacts` (FK `contact_id`) — migration Alembic réservée BACKEND ;
  - endpoints de matching inversé (« biens pour un acquéreur », « acquéreurs pour un bien ») — API hors périmètre ;
  - board Kanban pipeline et pages Vendeurs/Acquéreurs — front hors périmètre CRM strict ;
  - déduplication des leads publics par e-mail (doublons CRM) ;
  - harmoniser la visibilité `SUPER_ADMIN` entre CRM et portefeuille ;
  - borner le mode marketplace `SECTOR_LIST` par ville/région.
