# Audit CRM-REAL-ESTATE — 30 novembre 2026

- Agent : CRM-REAL-ESTATE (session OpenHands indépendante)
- Branche : `agent/crm-real-estate-audit-2026-11-30`
- Base : `main` @ `341a4816e8fde1bc9e481758b6adf59f0b288ddd` (« feat: secure payment flow and authorize advisors »)
- Périmètre : CRM, agences/équipes, biens/mandats, pipeline, matching, visites, offres, portail particulier, sources externes (DVF, DPE, BAN, cadastre, urbanisme)
- Aucun merge, aucun déploiement, aucune modification de configuration de production.

---

## 1. Méthode et état initial

Commandes exécutées avant toute modification :

```
git status --short --branch            # branche main propre, alignée origin/main
git ls-remote --heads origin           # 40+ branches distantes
curl api.github.com/.../pulls?state=open  # 25 PR ouvertes
git fetch origin agent/crm-real-estate:refs/remotes/origin/agent/crm-real-estate --depth=1
git --no-pager diff --stat origin/main origin/agent/crm-real-estate
cd monty-saas/backend && python -m unittest discover -s tests -v
```

État vérifié, non déduit des titres de PR :

| Élément | Constat |
|---|---|
| `main` | `341a4816`, clone shallow (1 commit visible) |
| PR #4 (Flutter) | ouverte, brouillon, non fusionnée — non touchée |
| PR #25 (`agent/crm-real-estate`) | ouverte, brouillon : 16 fichiers, correctifs matching/RGPD/DVF + tests E2E |
| PR #47 (prompts agents) | ouverte, brouillon — non touchée |
| PR touchant `ademe_dpe_service.py` | **aucune** |
| PR touchant `dvf_sync_service.py`, `price_index_router.py` | #40, #12, #20, #21 → **chevauchement, non modifiés par moi** |
| PR touchant `crm_service.py`, `real_estate_engines.py`, `portfolio_*`, `PortfolioMatchingPipelinePanel.tsx` | #25 → **chevauchement, non modifiés par moi** |

## 2. Carte des workflows réellement branchés

```
Lead public (POST /marketplace/public-leads, sans compte)
   └─> public_inbound_leads (+ pont crm_contacts via fonction SECURITY DEFINER 0008)
Contact CRM (POST /crm/contacts)  ── notes privées, échanges, relances auto, CSV, RGPD
   └─> matching  : /calculators/matching  (calcul sans état, aucun critère stocké)
Bien / mandat (POST, PATCH /portfolio/properties)
   └─> Visite (POST /portfolio/visits : buyer_name TEXTE, pas de FK contact)
   └─> Offre / transaction (POST /portfolio/transactions, PATCH stage OFFRE→COMPROMIS→ACTE)
Portail particulier (/mon-compte) : compte BUYER/SELLER, favoris + documents persistés
   └─> sans compte : favoris et alertes en localStorage uniquement
```

Deux ruptures structurelles :

1. **Visites et offres ne sont pas rattachées à un contact CRM.** La table `visits`/`offers` possède bien `buyer_dossier_id` (FK `buyer_dossiers`), mais `buyer_dossiers` — qui contient `crm_contact_id`, `budget_max`, `sectors`, `property_type`, `min_surface`, `min_rooms`, `essential_criteria` — n'est référencée par **aucun code Python** (`grep -rn buyer_dossiers --include=*.py` → 0 résultat). Les routes n'exposent que `buyer_name` (texte libre).
2. **Les critères d'acquéreur ne sont pas persistés.** `POST /crm/contacts` n'accepte que `city` et `budget_euro` (`crm_router.py` lignes 107-117). Le matching est un calcul sans état : l'écran renvoie les critères du bien lui-même comme critères acquéreur (`buyer_sectors: [selectedProp.sector]`, `buyer_property_type: selectedProp.property_type`, `buyer_essential_criteria: ["DPE <= C"]` figés, `PortfolioMatchingPipelinePanel.tsx` lignes ~283-286).

## 3. Matrice fonctionnelle

### Professionnels (agence)

| Fonctionnalité | Statut | Preuve / limite |
|---|---|---|
| Créer / lister / rechercher un contact | fonctionnelle et vérifiée | `GET|POST /crm/contacts` (CRM_READ/WRITE) + `test_phase2_crm_marketplace` |
| **Modifier un contact** | **absente** | aucun `PATCH /crm/contacts/{id}` ; inventaire des 16 routes CRM |
| **Affecter un contact à un conseiller** | **absente** | `assigned_user_id` = créateur (`ctx.user_id`) à la création, jamais modifiable ; aucun endpoint équipe→contact |
| Notes privées cloisonnées | fonctionnelle et vérifiée | `test_private_notes_strict_isolation_and_rgpd_export_exclusion` |
| Échanges / historique de contact | fonctionnelle et vérifiée | `POST /crm/contacts/{id}/exchanges` ; pas d'écran dédié hors fiche |
| Relances automatiques + clôture | fonctionnelle et vérifiée | `GET /crm/followups/auto`, `POST /crm/followups/{id}/complete` |
| Import/export CSV, RGPD export/purge | fonctionnelle et vérifiée | tests CSV (injection de formules) ; purge partielle corrigée par PR #25 |
| Leads entrants publics + qualification | fonctionnelle et vérifiée | `test_geo_leads_and_module_flags`, `test_portfolio_and_public_leads` |
| Acquéreur avec critères + matching | **partiellement fonctionnelle / défectueuse** | critères non stockés (cf. §2) ; UI circulaire corrigée seulement sur PR #25 |
| Biens + mandats + statuts | fonctionnelle et vérifiée | CRUD `properties`, `mandate` EXCLUSIF/SIMPLE |
| Visites (planification, CR, historique) | **partiellement fonctionnelle** | création + statut + feedback ; pas de lien contact, pas de disponibilités, pas de journal d'événements |
| Offres / négociation / étapes | **partiellement fonctionnelle** | montant non modifiable (seul `stage` est PATCHable), pas de lien contact, pas de pièces de transaction |
| Pipeline / Kanban | **partiellement fonctionnelle** | onglets + listes ; aucun Kanban drag & drop, statuts par sélection |
| Isolation agence A / agence B | **partiellement vérifiée** | tests in-memory uniquement ; SQL sans `WHERE agency_id` explicite (`list_visits`, `list_contacts`) → repose entièrement sur RLS |
| Équipe / rôles / invitations | fonctionnelle (hors périmètre détaillé) | `/team/*`, RBAC `Permission` par route |

### Particuliers

| Parcours | Statut |
|---|---|
| Consulter annonces sans compte | fonctionnel (`GET /marketplace/listings` sans auth) |
| Déposer une demande sans compte | fonctionnel (`POST /marketplace/public-leads`, consentement RGPD obligatoire) — **sans rate-limit ni captcha** |
| Créer un compte BUYER/SELLER | fonctionnel (`/auth/register`, `/auth/login`) |
| Favoris / documents avec compte | fonctionnel (persistés, `BUYER_PORTAL_SELF`/`SELLER_PORTAL_SELF`) |
| Favoris / alertes sans compte | simulé localement (`localStorage`), aucune persistance serveur |
| Partage sécurisé d'un dossier (lien tokenisé) | **absent** (aucun token de partage dans le code) |

## 4. Sources externes : provenance, fraîcheur, erreurs (mesuré le 30/11/2026)

| Source | Statut | Preuve mesurée |
|---|---|---|
| DVF (estimation) | **simulée** | source par défaut `https://api.cquest.org/dvf` → **HTTP 502** ; `sync_sector_from_remote` renvoie `status="fallback_cached"` avec `accepted_rows=16` issus de comparables **de démonstration codés en dur** (`dvf_sync_service.py` lignes 29-44), sans marqueur « démo ». L'écran DVF envoie en plus 16 comparables synthétiques (`SAMPLE_DVF_COMPARABLES`). |
| DPE ADEME | **défectueuse → corrigée dans cette branche** | ancien dataset `dpe-v2-logements-existants` → **HTTP 404** (métadonnées incluses). Dataset actif `meg-83tjwtg8dyz4vv7h1dqe` vérifié en direct. |
| BAN (adresse) | fonctionnelle | `api-adresse.data.gouv.fr` → HTTP 200 ; fallback centroïde ville **étiqueté** `source="fallback_city_centroid"` |
| Cadastre | **absente** | seul un libellé `"non_resolu_par_ban_requiert_cadastre_ign"` existe |
| Urbanisme (GPU/PLU) | **absente** | aucune occurrence dans le dépôt |

## 5. Correction atomique livrée

**Défaut reproduit (avant)** :

```
$ python -c "from app.domain.ademe_dpe_service import ademe_dpe_service; print(ademe_dpe_service.lookup(postal_code='69003', limit=2))"
{'source': 'ADEME Open Data', 'reachable': False, 'count': 0, 'warning': 'API ADEME indisponible (HTTP 404).'}
$ curl -o /dev/null -w "%{http_code}" ".../datasets/dpe-v2-logements-existants"   # 404
```

**Après** (même commande, appel réseau réel) :

```
{'source': 'ADEME Open Data', 'dataset': 'meg-83tjwtg8dyz4vv7h1dqe', 'reachable': True,
 'count': 2, 'latest_issued_date': '2026-01-12', 'warning': None}
{'dpe_number': '2669E0081199X', 'dpe_label': 'E', 'ges_label': 'E', 'city': 'Lyon',
 'postal_code': '69003', 'surface_m2': 73.9, 'construction_year': None, 'issued_date': '2026-01-12'}
```

Fichiers modifiés :

| Fichier | Modification | Raison |
|---|---|---|
| `monty-saas/backend/app/domain/ademe_dpe_service.py` | identifiant de dataset actif + requête sur champs `snake_case` + mapping avec repli sur les anciens libellés + `dataset`/`latest_issued_date` dans la réponse | Le dataset précédent a disparu du catalogue data-fair ; les champs accentués n'existent plus. Le repli évite de casser les transports qui rejouent l'ancien schéma. |
| `monty-saas/backend/tests/test_ademe_dpe_dataset_repair.py` (nouveau) | 6 tests sans réseau | Verrouiller l'identifiant actif, la requête, le mapping nouveau schéma, la compatibilité ancien schéma, le cas HTTP 404 non mis en cache, la provenance/fraîcheur en cache |

Contrat de sortie : champs existants conservés (`source`, `cached`, `reachable`, `count`, `records`, `warning`) ; ajouts seulement (`dataset`, `latest_issued_date`). Aucun changement de route, de migration ni de permission.

Note de mesure : `construction_year` reste `null` sur certains DPE car data-fair **omet les champs nuls** (vérifié : `select=numero_dpe,annee_construction` renvoie des lignes sans la clé). Ce n'est pas une erreur de mapping.

## 6. Tests

### Exécutés

| Commande | Résultat |
|---|---|
| `cd monty-saas/backend && python -m unittest tests.test_ademe_dpe_dataset_repair -v` | **6 OK / 0 KO** |
| `cd monty-saas/backend && python -m unittest discover -s tests -v` **avant** modification | **94 tests : 92 OK / 2 KO / 1 skip** |
| `cd monty-saas/backend && python -m unittest discover -s tests -v` **après** modification | **100 tests : 96 OK / 2 KO / 1 skip** |
| Appel réseau réel ADEME (script Python ci-dessus) | `reachable: True`, 2 enregistrements, fraîcheur `2026-01-12` |
| Appel réseau réel DVF (`sync_sector_from_remote`) | `status='fallback_cached'`, `fetched_rows=0`, `accepted_rows=16` (seeds) |
| `curl` cquest / BAN / ADEME (ancien id) | 502 / 200 / 404 |
| `python -c "from app.api.v1.router import router"` | 143 routes, import sans erreur |

Les 2 échecs et le skip sont **identiques à la baseline** et hors périmètre :

- `test_mobile_releases_and_apk` (2 KO) : APK de production absent du clone (périmètre Flutter).
- `test_verify_firebase_token_enforces_project_and_fail_closed_claims` (skip) : `cannot import name '_resolve_firebase_role' from app.api.v1.router` — le skip est préexistant et masque un test de sécurité (périmètre sécurité).

### Non exécutés (et pourquoi)

| Test | Raison |
|---|---|
| Tests PostgreSQL/RLS réels (isolation agence A/B en base) | aucun PostgreSQL disponible dans la session ; les tests existants couvrent le service in-memory. PR #16/#23/#11 portent la preuve runtime RLS. |
| `npm test` (émulateur Firestore) | périmètre Firestore/Android, hors CRM SaaS ; non lancé pour éviter un téléchargement d'émulateur non nécessaire. |
| Tests Flutter (`monty-saas/mobile`) | PR #4/#27, hors périmètre. |
| `npx tsc --noEmit` | aucun fichier frontend modifié dans cette branche. |

## 7. Risques et régressions

- **Aucune régression attendue** : ajout de champs uniquement, route inchangée, repli sur l'ancien schéma conservé (test dédié).
- **Risque résiduel ADEME** : le dataset `meg-83tjwtg8dyz4vv7h1dqe` peut être renommé à nouveau. Recommandation : rendre l'identifiant configurable et journaliser un `warning` explicite côté supervision.
- **DVF** : tant que la source par défaut est morte, toute estimation affichée est issue de données de démonstration. Risque produit/juridique (information trompeuse) plus que technique.
- **Isolation inter-agences** : `list_visits` / `list_contacts` n'ont pas de filtre `agency_id` explicite ; la sécurité repose sur `tenant_db_session` + RLS. Si l'application tourne avec un rôle propriétaire sans `FORCE ROW LEVEL SECURITY`, fuite inter-agences. Dépendance directe PR #11/#16/#23.
- **Leads publics** : `POST /marketplace/public-leads` sans rate-limit ni captcha, `agency_id` fourni par le client → pollution de la base d'une agence tierce. À traiter côté sécurité (hors de ma branche pour éviter le chevauchement).
- **Droits admin** : `/admin/overview`, `/admin/feature-flags` (GET) exigent `PROPERTY_READ`, pas un droit d'administration. Constat transmis, non corrigé (périmètre sécurité).
- **UI « pro » non cloisonnée côté rendu** : le cockpit CRM est rendu sur `/` après vérification `/auth/me` ; un `localStorage` falsifié n'affiche que des coquilles vides, les données restant protégées par l'API.

## 8. Chevauchements et dépendances

| Sujet | Branche/PR propriétaire | Ma position |
|---|---|---|
| Matching, RGPD, DVF, pré-état daté, écran pipeline | `agent/crm-real-estate` / PR #25 | **non dupliqué** ; mes constats confirment et complètent (persistance des critères, lien contact) |
| RLS, JWT, RBAC, SSRF | PR #23, #11, #12, #16 | dépendance pour l'isolation ; non modifié |
| Migrations, repositories | PR #24 | dépendance ; aucune migration ajoutée |
| DVF, price index | PR #40, #21, #20, #12 | **non modifié** (chevauchement) |
| Flutter / CRM mobile | PR #4, #27 | non touché |
| QA/perf | PR #26 | non touché |

## 9. Décisions demandées à Manus / à l'auditeur indépendant

1. **Valider la correction ADEME** (dataset actif + mapping) et autoriser la publication de la branche en PR brouillon.
2. **Arbitrer la persistance des critères acquéreur** : réutiliser `buyer_dossiers` (déjà migrée, inutilisée) ou ajouter des colonnes à `crm_contacts` ? Décision nécessaire avant toute correction, car elle touche des migrations et donc PR #24/#40.
3. **Arbitrer le rattachement visite/offre → contact** (FK `buyer_dossier_id` ou nouvelle colonne `crm_contact_id`) : impacte migrations et PR #25.
4. **Arbitrer DVF** : remplacer la source morte (`api.cquest.org`) par une source officielle, et interdire l'affichage d'un score calculé sur des comparables de démonstration sans mention explicite.
5. **Prioriser cadastre et urbanisme** : aujourd'hui absents, donc aucune donnée d'urbanisme ne peut être affichée honnêtement.
6. **Transférer à l'agent sécurité** : rate-limit/captcha sur `/public-leads`, granularité des droits `/admin/*`, skip du test Firebase.

## 10. Statut de livraison de ce tour

- Audit factuel : **livré** (ce document).
- Correction atomique : **livrée et vérifiée** (ADEME DPE), sans chevauchement de fichiers.
- Scénarios E2E 1 à 8 : **non exécutés de bout en bout** ; l'analyse statique et les tests existants établissent les statuts ci-dessus. Aucun test E2E HTTP n'a été ajouté dans ce tour pour ne pas dupliquer `test_crm_e2e_and_tenant_isolation.py` (PR #25) ni exiger PostgreSQL.
