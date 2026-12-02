# Audit de complétude du site MON-AGENT — 2026-12-02

Branche : `fix/site-completion-2026-12-02`
Base : `origin/integration/pr54-pr56-2026-12-01` (`0acf5b41624c9df797661d30ca54662eb5d6d3e2`)
Périmètre : site web Next.js et API FastAPI. Aucun déploiement, aucune fusion vers `main`.

## 1. Inventaire des routes publiques

| Route | Fonction | État | Preuve / limite |
|---|---|---|---|
| `/` | Cockpit Pro : santé API, inscription/connexion agence, déconnexion, HCSF, widgets | Fonctionnel | Build Next.js OK ; auth testée via API réelle |
| `/site` | Site vitrine public FR/PT | Fonctionnel | Tous les liens internes résolvent vers une route existante |
| `/annonces` | Recherche mobilité, filtres, favoris, demande de visite | Fonctionnel | Catalogue de démonstration explicitement signalé ; mode API quand le backend est joignable |
| `/publier` | Publication vendeur et aide à la rédaction | Fonctionnel | Publication via `montyApi.publishMarketplaceListing` ; aucune donnée présentée comme persistée sans API |
| `/actualites` | Hub actualités FR/PT | Fonctionnel | Catalogue local + API selon disponibilité |
| `/actualites/[slug]` | Détail d'article | Fonctionnel | Route dynamique construite |
| `/pro/actualites` | Actualités Pro | Fonctionnel | Route dédiée |
| `/simulateurs` | 6 simulateurs immobiliers | Fonctionnel | Build Next.js OK |
| `/mon-compte` | Espace particulier / portail client | Fonctionnel | Route dédiée, appels API authentifiés |
| `/coproprietes` | Module copropriété | Fonctionnel | Route dédiée |
| `/telecharger` | Téléchargement APK / mobile | Fonctionnel | Route dédiée ; signature Android hors périmètre de cette branche |

Contrôle statique des liens : aucune route morte hors assets publics (`/icon-monty.svg`, `/manifest.webmanifest`, présents dans `public/`).

## 2. Anomalies CRM corrigées

| Anomalie | Correction | Test |
|---|---|---|
| Critères acquéreur incomplets : pas de chambres min/max, budget min, critères indispensables/secondaires | Ajout et validation dans `normalize_contact_search_criteria`, persistance JSONB, formulaires et affichage | `test_phase2_crm_marketplace`, `test_web_crm_e2e_api`, test PostgreSQL réel |
| Critères vendeur incomplets : pas de statut de mandat ni d'état/particularités | Ajout `mandate_status` (`EXCLUSIF`, `SIMPLE`, `SANS_MANDAT`) et `property_condition` | Tests unitaires + E2E HTTP |
| Création vendeur en PostgreSQL : `budget_max` recevait `None` et violait la contrainte `NOT NULL` | Suppression de la clé dupliquée dans le dictionnaire de paramètres SQL | `test_web_crm_e2e_api` (création vendeur 201) |
| Matching : `essential_criteria` était toujours remplacé par `[]` | Branchement des critères persistés dans tous les constructeurs `BuyerMatchInput` | `test_phase2_crm_marketplace`, `test_portfolio_and_public_leads` |
| Matching : chambres min/max et budget minimum ignorés | Ajout de `min_bedrooms`, `max_bedrooms`, `budget_min` au moteur et à l'API `/calculators/matching` | `test_matching_applies_bedrooms_and_minimum_budget` |
| CRM : en cas d'échec API, les anciens contacts restaient affichés en « mode local » | Purge des contacts/leads/tâches et message explicite ; aucune donnée non vérifiée n'est présentée comme persistée | Typecheck + lint + build |

## 3. Tests réellement exécutés

| Commande | Résultat |
|---|---|
| `python -m compileall -q app tests` | OK |
| `python -m unittest tests.test_phase2_crm_marketplace tests.test_portfolio_and_public_leads tests.test_phase1_foundation` | 30 tests OK |
| `python -m unittest tests.test_postgres_persistence_integration` (PostgreSQL réel) | 2 tests OK |
| `python -m unittest tests.test_web_crm_e2e_api tests.test_web_tenant_binding` (PostgreSQL réel) | 6 tests OK |
| `python -m unittest discover -s tests -v` (PostgreSQL réel, `TEST_DATABASE_URL*` + `MONTY_TEST_DATABASE_URL_SYNC` définis) | 405 tests OK, 0 ignoré |
| `npm run typecheck` | OK |
| `npm run lint` | OK (0 warning) |
| `npm run build` | OK (13 pages générées) |
| Navigateur Chromium réel (Next.js `next start` + FastAPI + PostgreSQL) | `/site`, `/annonces`, `/simulateurs`, `/mon-compte`, `/` testés ; login/logout et création CRM acquéreur validés visuellement |

Le test `test_web_crm_e2e_api` couvre : inscription de deux agences, création acquéreur, lecture agence A, absence de lecture agence B, abandon du JWT puis login réel, relecture des critères après reconnexion, modification des critères, refus de modification inter-agences, création vendeur, relecture vendeur après nouveau login.

Le smoke navigateur a vérifié : navigation publique, absence de route morte, bascule FR/PT de la navigation, affichage explicite des annonces de démonstration, calculateur de mensualités, connexion/déconnexion particulier, connexion Pro, ouverture du CRM, création d'un acquéreur avec chambres/budget/critères indispensables et relecture de sa fiche.

Preuve PostgreSQL du contact créé via l'interface (lecture SQL directe, sans secret) :

```text
Navigateur Acquéreur|navigateur.acquereur@monty-test.fr|0|350000|0|Montpellier||
{"sectors": ["Montpellier", "Croix d'Argent"], "max_bedrooms": 4, "min_bedrooms": 2,
 "property_types": ["APPARTEMENT"], "max_budget_euro": 350000, "min_budget_euro": 250000,
 "essential_criteria": ["Terrasse", "Parking"], "secondary_criteria": ["Calme"]}
```

## 4. Tests non exécutés et limites explicites

- **Playwright automatisé** : non ajouté au dépôt. Le projet n'a pas de dépendance Playwright ni de navigateur provisionné dans la CI frontend. Un smoke navigateur Chromium réel a toutefois été exécuté manuellement (voir section 3), et le parcours métier est couvert au niveau HTTP réel par `test_web_crm_e2e_api`.
- **i18n** : la navigation et le pied de page sont traduits FR/PT/EN ; le contenu détaillé des pages vitrine reste en français. Aucun contenu n'est présenté comme traduit s'il ne l'est pas.
- **Supabase distant** : non exécuté dans cette branche. La cible est Supabase. Le projet Supabase documenté dans `docs/POSTGRES_SUPABASE.md` n'est pas aligné avec le head Alembic du dépôt et sa chaîne de connexion n'est pas disponible. Les tests PostgreSQL utilisent une base locale réelle, pas le projet Supabase de production.
- **Android / émulateur** : non exécuté dans cette branche ; hors périmètre web.
- **Signature release** : non modifiée ; aucune clé de production n'a été remplacée.

## 5. Persistance et isolation

- Les tests PostgreSQL réels créent deux agences, ferment le pool SQLAlchemy, rouvrent un nouvel engine et relisent les critères.
- Un processus Python enfant relit également la ligne pour prouver que la persistance ne dépend pas du cache applicatif.
- L'agence B ne lit ni ne modifie les contacts de l'agence A (RLS + filtre `agency_id`).
- La clé RLS de test est provisionnée dans PostgreSQL via `monty_set_rls_context_secret` ; aucune valeur de production n'est utilisée.
