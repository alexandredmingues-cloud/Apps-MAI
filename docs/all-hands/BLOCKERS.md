# Blocages et décisions attendues

Chaque blocage est daté, attribué et appuyé par une preuve. Aucun blocage n'est déclaré sans vérification.

## B-001 — P0 — Déploiement production de l'API en échec depuis le 2026-11-27 : la production sert en repli mémoire, sans base ni RLS

- Constaté le : 2026-12-12T23:50Z par MON-AGENT 00. Re-vérifié le 2026-12-14T00:04Z, puis le 2026-12-16T00:12Z **sur le nouveau `main`**.
- Re-vérification du 2026-12-16T00:12Z : `main` ayant avancé à `898090c497` (6 commits, 2026-12-15T15:02–15:04Z), trois nouveaux déploiements `monty-saas-api` ont été créés et **tous en `failure`** : `8571228773` (`5971bfc1`, échec 15:03:33Z), `8571259731` (`54c4acaf`, échec 15:04:42Z), `8571296795` (`898090c4`, échec 15:05:58Z). Sur les mêmes commits, `monty-site` et `monty-saas-web` sont **verts** (`8571244684`, `8571244669`, succès 15:04:22–15:04:26Z). Le blocage n'est donc ni résolu par les 6 commits du propriétaire, ni lié au frontend. Total : **12 échecs consécutifs** depuis le 2026-11-30.
- Preuve : 9 déploiements `monty-saas-api` en `failure` consécutifs (2026-11-30T19:34:47Z → 2026-12-12T23:47:59Z). Dernier succès : `341a4816e8`, 2026-11-27T09:54:20Z. Déploiements frontend verts sur les mêmes SHA. Le dernier déploiement `8504073404` est toujours `failure` (2026-12-12T23:49:14Z) ; aucun nouveau déploiement depuis, car `main` n'a pas bougé (`f623fbc492`).
- Impact : le code servi par l'API de production n'est pas celui de `main` ; écart de **20 jours** au 2026-12-17 (dernier déploiement réussi le 2026-11-27). Pire que la seule divergence : la production tourne **sans persistance et sans RLS** (voir la ré-vérification du 2026-12-17T01:03Z).
- Cause certaine : inconnue. Hypothèses non vérifiées : échec `alembic upgrade head` sur la base de production, échec de `scripts/provision_rls_context_secret.py`, échec `pip install`/`apt-get apksigner`, ou health check `/api/v1/health`.
- **Ré-verification du 2026-12-17T01:03Z — la production est observable et se contredit elle-même** (lecture seule, aucune action sur Render) :
  - `GET https://monty-saas-api.onrender.com/api/v1/health` → **HTTP 200** : `{"status":"ok","environment":"production","database_configured":false,"storage_mode":"in_memory_fallback","redis_configured":false,"openai_configured":false,"stripe_configured":false}`. L'API de production tourne donc **sans PostgreSQL, sans RLS et sans stockage persistant**, tout en répondant `status: "ok"`.
  - `GET /api/v1/health/ready` → **HTTP 404**. Or cette route existe dans `main` depuis `43d0598f` (2026-12-12T11:17:56Z, « readiness probe »). La production exécute donc un build **antérieur au 2026-12-12**.
  - `GET /openapi.json` → **125 routes**, contre **133** mesurées sur `03c5933` (build local, même `requirements.txt`). Les **8 routes absentes** sont : `/api/v1/health/ready`, `/api/v1/portal/documents/{document_id}`, `/api/v1/portal/documents/{document_id}/content`, `/api/v1/crm/contacts/{contact_id}/search-criteria`, `/api/v1/crm/deal-score`, `/api/v1/crm/public-leads/neutral`, `/api/v1/crm/public-leads/{lead_id}/assign`, `/api/v1/team/invites/claim-authenticated`. Aucune route de production n'est absente de `main` : la production est bien un sous-ensemble ancien, pas une autre application.
  - **Hypothèse principale révisée** : `production_config_errors()` (`app/core/config.py`) refuse le démarrage en production sans `DATABASE_URL` PostgreSQL, sans stockage persistant et sans secret JWT sûr ; `app/main.py` appelle `settings.assert_production_ready()` **au chargement du module**. Si les variables `sync: false` de `render.yaml` (`DATABASE_URL`, `DATABASE_URL_SYNC`, `RLS_CONTEXT_SECRET`, `SUPABASE_*`) ne sont pas renseignées sur Render, chaque nouveau déploiement **échoue au démarrage** et Render continue de servir l'ancien conteneur — celui d'avant le garde-fou, qui répond en repli mémoire. Cette hypothèse explique les trois faits ci-dessus et l'absence de `redis/stripe/openai` configurés dans `/health`. **Non prouvée** : les logs Render restent inaccessibles (aucun jeton).
  - Conséquence produit : les parcours livrés après le 2026-11-27 (critères acquéreur/vendeur persistés, coffre-fort documents, assignation de prospects) **ne sont pas en production**, et rien en production n'est persisté ni isolé par RLS.
  - Mitigation partielle apportée par le cycle 00-34 : **PR #113** (brouillon, tête `3e285cb`) fait renvoyer **503** à `/api/v1/health/ready` quand la production n'est pas prête (migrations, RLS, écriture, stockage). Précision issue des revues : sur `main`, `/api/v1/health` **échoue déjà** en 503 quand aucune base n'est configurée (`deps.get_db_session_factory`), donc un déploiement sans `DATABASE_URL` échouait déjà ; le défaut réel était la readiness qui répondait `200 degraded`. `render.yaml` reste inchangé (un `healthCheckPath` en échec fait sortir l'instance du trafic puis la redémarrer). Elle ne corrige pas B-001 : la production déployée, elle, est un build ancien **sans** ce garde-fou, d'où le `200` en repli mémoire. **Non fusionnée, non déployée.**
- Accès manquant : logs Render (`https://dashboard.render.com/web/srv-dc2rbo6k1f9s738stfj0/deploys/dep-dcetqbnlk1mc73a3d3j0`). Aucun démon Docker local pour reproduire le build.

Options :
1. **Humain transmet les logs Render du déploiement** — avantages : diagnostic immédiat, aucun risque ; inconvénients : action humaine requise. Recommandé.
2. **Humain vérifie les variables d'environnement `sync: false` du service `monty-saas-api` sur Render** (`DATABASE_URL`, `DATABASE_URL_SYNC`, `RLS_CONTEXT_SECRET`, `SUPABASE_*`), sans en publier les valeurs — avantages : teste directement l'hypothèse principale du 2026-12-17, sans secret transmis ; inconvénients : action humaine, réponse binaire (renseignées / absentes). **Recommandé en complément de l'option 1.**
3. **Autoriser un accès lecture Render (clé API en secret)** — avantages : diagnostic reproductible par l'agent ; inconvénients : nouveau secret, portée à définir.
4. **Reproduire le build en local avec Docker** — avantages : isole la phase build ; inconvénients : Docker indisponible ici, ne couvre pas les migrations de production.
5. **Ne rien faire** — avantages : nul ; inconvénients : API de production figée en repli mémoire (aucune persistance, aucune RLS), écart croissant.

Décision attendue : option 1 et/ou 2, avec les logs ou la confirmation des variables.

## B-002 — P0 — Protection de `main` non vérifiable

- Constaté le : 2026-12-12T23:50Z.
- Preuve : `GET /branches/main/protection` → HTTP 403 « Resource not accessible by integration » ; `GET /rulesets` → `[]`.
- Impact : impossible de prouver qu'une revue et une CI sont obligatoires avant fusion ; 8 fusions ont eu lieu dans `main` le 2026-12-12 entre 23:25Z et 23:48Z.
- Dépendance : issue #66 ouverte.
- **Re-mesure du 2026-12-25T01:18Z (cycle 00-82)** : une **seconde voie** confirme l'absence de protection, sans réponse 403. `GET /repos/.../branches/main` renvoie `"protected": false` (champ du document de branche, lisible avec le jeton d'agent), et `GET /rulesets` renvoie toujours `[]`. `GET /branches/main/protection` reste en 403 « Resource not accessible by integration ». Conclusion inchangée et mieux étayée : **aucune règle de protection n'est active sur `main`** ; 8 fusions y ont eu lieu le 2026-12-12 sans revue vérifiable. Décision humaine toujours attendue (options 1 à 3).

Options :
1. **Humain confirme la configuration réelle dans GitHub Settings** (capture ou description) — avantages : rapide, sans risque ; inconvénients : preuve non machine-vérifiable.
2. **Humain accorde un jeton avec permission Administration (lecture)** — avantages : vérification automatisable ; inconvénients : élévation de permission à valider.
3. **Humain active la protection** (revue obligatoire, checks requis, pas de force-push) — avantages : corrige la cause ; inconvénients : peut bloquer les fusions en cours tant que la CI Android est rouge.

Décision attendue : option 1, 2 ou 3.

## B-003 — P1 — Job CI Android en échec sur toutes les branches (secrets Firebase incohérents)

- Constaté le : 2026-12-12T23:50Z. Diagnostic corrigé le 2026-12-13T00:15Z.
- Cause racine (vérifiée) : **incohérence entre deux secrets**, pas un défaut de code. Le `base64 -d` réussit ; c'est `python3 scripts/verify_firebase_config.py` qui sort en code 4 parce que le `project_id` du fichier injecté (`gen-lang-client-0330245181`) ne correspond pas à la valeur du secret `FIREBASE_EXPECTED_PROJECT_ID` (masquée dans les logs). Le garde-fou fait son travail ; la configuration est erronée.
- Preuves :
  - Run `49044006218` (PR #96, commit `c0aa955990`), job `150856873271`, étape « Inject google-services.json from secret » : `[FAIL] project_id='gen-lang-client-0330245181' != attendu '***'.` puis `##[error]Process completed with exit code 4`.
  - Run `49044006164` (Monty CI — Tri-Platform), job `150856873437`, étape « Inject real google-services.json when available » : message et code de sortie identiques.
  - Run `49042818764` (push sur `main`, `f623fbc492`) : message identique → **préexistant sur `main`**, indépendant de la branche et de la PR #96.
  - Récidive vérifiée le 2026-12-14T00:11Z : runs `49183294396` (job `151301014165`, étape 8 « Inject real google-services.json when available ») et `49183294377` (job `151301013877`, étape 9 « Inject google-services.json from secret ») sur le commit `109a18c02852` de la branche `docs/all-hands-mon-agent-team-2026-12-13` — message et code 4 identiques ; les 4 autres jobs du run `49183294396` sont verts. Détail : `WORK_LOG.md` cycle 00-8.
  - Récidive vérifiée le 2026-12-14T00:16Z : commit `26db311b` de la branche `docs/all-hands-mon-agent-team-2026-12-13` — job `151302702897` (Kotlin, étape 8) et job `151302702901` (Emulator, étape 9) des runs `49183826586` / `49183826624` : message et code 4 identiques ; les 6 autres checks sont verts (Backend 533 + 4 tests OK, Frontend, Firestore, Android Release guard, Vercel). Détail : `WORK_LOG.md` cycle 00-9.
  - Reproduction locale (`scripts/verify_firebase_config.py` avec un `google-services.json` synthétique) : exit 0 quand `project_id` == valeur attendue, exit 4 avec le message exact ci-dessus quand la valeur diffère. Le script et le workflow ne sont donc pas en cause.
  - `GET /repos/.../actions/secrets` et `/actions/variables` → HTTP 403 « Resource not accessible by integration » : la valeur réellement configurée ne peut pas être lue par l'agent.
  - **Fait nouveau du 2026-12-15T00:11Z** : le message de `verify_firebase_config.py` publie désormais la longueur du secret attendu. Sur le commit `f843f3e4`, run `49426619674` (Android #143), job `152140535545`, étape 9 : `[FAIL] project_id='gen-lang-client-0330245181' ne correspond pas au secret FIREBASE_EXPECTED_PROJECT_ID (valeur masquée, 45 caractères).` Or un identifiant de projet GCP est limité à 30 caractères (`[a-z0-9-]`), et `_normalize_project_id()` retire guillemets, espaces et casse avant de comparer : une copie correcte mais entourée de guillemets produirait un `[WARN]`, pas un `[FAIL]`. **Conclusion : le secret ne contient pas un `project_id` exploitable.** L'option 1 ci-dessous suppose donc d'abord d'identifier ce que contient réellement le secret — information que l'agent ne peut pas lire (HTTP 403 sur `/actions/secrets`).
  - Récidive vérifiée le 2026-12-16T00:10Z sur le **nouveau `main` `898090c497`** : run `49571066018` (Monty CI), job `152636437340`, étape 8 « Inject real google-services.json when available » → `failure` ; run `49571066014` (Android), job `152636435294`, étape 9 « Inject google-services.json from secret » → `failure`. Les autres jobs de ces runs sont verts (Backend `152636436788`, Frontend `152636437320`, Firestore `152636437543`, Release guard `152636437208`).
  - Chronologie du § « Incident B-003 » de `docs/FIREBASE_SETUP.md` revérifiée par l'API le 2026-12-15T00:15Z : Android Instrumented #22 `success` le 2026-12-01T07:29:37Z avec l'étape 9 `skipped` (secret vide), #23 `failure` dès 2026-12-01T11:29:21Z, #105/#106/#107/#112 `failure` sur `main`, #141 (job `152137670001`, étape 9) et Monty CI #883 (job `152137670424`, étape 8) `failure` sur `cfad5ad7`. Chiffres exacts.
  - Récidive vérifiée le 2026-12-19T01:08Z sur la PR #119 (branche `test/rls-isolation-inventory-2026-12-19`, tête `898c79a3`, base `main` `03c59332`) : run `50423122374` (Android Instrumented), job `155578032717`, étape « Inject google-services.json from secret » → `[FAIL] project_id='gen-lang-client-0330245181' != attendu '***'.` (01:08:42.875Z) puis `##[error]Process completed with exit code 4.` (01:08:42.878Z) ; run `50423122413` (Monty CI), job `155578033176`, étape « Inject real google-services.json when available » → message identique (01:08:52.236Z). Tous les autres checks du commit sont **verts**, y compris `Backend tests with PostgreSQL 16` (job `155577972914`, 3 min 59 s) et `Backend FastAPI & PostgreSQL Tests` (job `155578033145`, 3 min 20 s) : les 9 nouveaux tests RLS de la PR #119 passent sur une vraie base PostgreSQL 16. Le seul rouge est B-003. Détail : `WORK_LOG.md` cycle 00-42.
  - Fréquence mesurée le 2026-12-19T01:10Z : le workflow `Android Instrumented Tests — Emulator` n'a **aucun succès depuis le 2026-12-01T07:29:37Z** (#22, étape sautée faute de secret) ; **25/25** derniers runs listés (2026-12-12T23:55Z → 2026-12-19T01:08Z) en `failure`, dont `main` `03c59332` (run `49939970449`, 2026-12-17T00:18:36Z).
- Impact : deux workflows rouges (`Android Instrumented Tests — Emulator`, `Monty CI — Tri-Platform Verification`) sur toutes les branches. L'étape « Build, install, launch and run instrumented tests » est **sautée** : aucune couverture instrumentée n'est exécutée. La PR #96 porte 2 checks rouges de cette seule cause, sans lien avec son correctif Sentry.
- Note de périmètre : Android est hors périmètre produit et la correction exige la modification d'un secret → **hors autonomie agent, décision humaine**. Aucune modification de code ou de workflow n'est justifiée : le contrôle est correct et le désactiver affaiblirait le garde-fou.

Options :
1. **Aligner `FIREBASE_EXPECTED_PROJECT_ID` sur `gen-lang-client-0330245181`** si c'est bien le projet Firebase de référence — avantages : rétablit la CI en une minute, aucun code à changer ; inconvénients : manipulation de secret, à confirmer par le propriétaire du projet.
2. **Remplacer `GOOGLE_SERVICES_JSON_BASE64`** par le `google-services.json` du projet attendu, si le projet de référence est celui du secret — avantages : corrige la vraie source ; inconvénients : vérifier ensuite `FIREBASE_EXPECTED_SHA1` et l'empreinte du keystore, plus long.
3. **Supprimer `FIREBASE_EXPECTED_PROJECT_ID`** — avantages : CI verte immédiatement ; inconvénients : supprime le contrôle d'identité du projet, non recommandé.
4. **Ne rien faire** — avantages : nul ; inconvénients : CI rouge permanente, tests instrumentés jamais exécutés.

Décision attendue : option 1 ou 2, en précisant quel projet Firebase (`gen-lang-client-0330245181` ou l'autre) est la référence de production. Recommandation : option 1.

## B-004 — P2 — Dette de backlog

- **Re-mesure du 2026-12-25T00:06Z (cycle 00-81)** : **65 PR ouvertes dont 63 brouillons**, **411 branches** (+12 depuis les 399 du cycle 00-80), **24 issues** ; `main` toujours `03c5933` (2026-12-17T00:17:58Z, **8 jours** sans mouvement) ; **0 PR `APPROVED`**. La dette de branches **augmente** alors qu'aucune PR n'a été fermée ni fusionnée : la production de branches documentaires et de branches de correctif continue (B-007). **PR #128** : tête `d146048` **sans aucune revue indépendante** 21 h après les deux délégations du cycle 00-80 (`f9610e8695fd491aa59dd6132e6f80c4`, `92fbcaa6fcec4deeb36789b41ec47df5`), l'API des conversations ne renvoyant pas de JSON exploitable → **statut non vérifiable**. Les revues `6489969925` et `6490045815` portent sur `0c77f89` et ne couvrent pas la tête. Aucune branche supprimée (action irréversible, décision humaine).

- **Re-mesure du 2026-12-24T02:43Z (cycle 00-78)** : **65 PR ouvertes dont 63 brouillons**, **399 branches**, **24 issues** ; `main` toujours `03c5933` (2026-12-17T00:17:58Z) ; **0 PR `APPROVED`**. Dette **stable** (+0 PR, +0 branche) : le cycle est documentaire (vérification du push `1de1542`, corrections A-31/revues). PR #128 : revues 08 (`6489969925`, ACCEPTABLE 0 P1/0 P2/4 P3) et 09 (`6490045815`, FAVORABLE 0 P1/0 P2/5 P3) **rendues sur `0c77f89`**, PR **toujours brouillon**. Aucune branche supprimée (action irréversible, décision humaine).

- **Re-mesure du 2026-12-24T02:29Z (cycle 00-75)** *(horodatage corrigé au cycle 00-78 : le commit `1de1542` date de 02:29:34Z, `02:35Z` était dans le futur — A-31)* : **65 PR ouvertes dont 63 brouillons**, **399 branches**, **24 issues** ; `main` toujours `03c5933` (2026-12-17T00:17:58Z). Aucune PR `APPROVED`. La dette est **stable** (+0 PR, +0 branche) : le cycle a poussé `0c77f89` (A-35, migration `0041`) sur la **branche existante** de la PR #128 (D-2026-12-24-04) au lieu d'ouvrir une PR empilée ; #128 est retitrée « A-33 + A-35, 20 policies » et reste brouillon. Aucune branche supprimée (action irréversible, décision humaine).

- **Re-mesure du 2026-12-24T01:20Z (cycle 00-73)** : **65 PR ouvertes dont 63 brouillons** (dont la nouvelle **#128**, brouillon, base `main`, correctif A-33), **399 branches**, **24 issues** ; `main` toujours `03c5933` (2026-12-17T00:17:58Z). Aucune PR `APPROVED`. La dette augmente de **+1 PR / +1 branche** par rapport au cycle 00-72 (64/62, 398) : le cycle a créé une branche et une PR **indépendante** pour traiter l'ordre de travail A-33, sans nouvelle PR documentaire. Aucune branche supprimée (action irréversible, décision humaine).

- Constaté le : 2026-12-12T23:50Z. Re-vérifié le 2026-12-15T00:05Z.
- **Re-mesure du 2026-12-22T01:25Z (cycle 00-63)** : **63 PR ouvertes dont 61 brouillons**, **375 branches**, **24 issues ouvertes** ; issue #87 à **146 commentaires** ; `main` toujours `03c5933` (2026-12-17T00:17:58Z), **inchangé depuis 5 j 1 h**. **Aucune PR `APPROVED`** : les seules revues formelles sont `COMMENTED` ; la PR #126 porte désormais **2 revues** (08 `6451043545`, 09 `6451066019`) qui convergent sur **1 P2** traité au commit `8a4fe95`. La dette **augmente** : aucun cycle n'a fermé ni fusionné de PR depuis 00-42 ; les correctifs s'empilent sur des branches existantes (D-2026-12-21-03, D-2026-12-22-02) pour ne pas créer de point d'entrée supplémentaire. Aucune branche n'a été supprimée : une suppression de branche distante est une action irréversible, elle reste une décision humaine.
- **Re-mesure du 2026-12-22T00:33Z (cycle 00-62)** : **63 PR ouvertes dont 61 brouillons** (dont la nouvelle **#126**, brouillon, empilée sur #124), **375 branches**, **24 issues ouvertes** ; issue #87 à **140 commentaires** (dernier 2026-12-21T02:29:08Z). **Aucune PR `APPROVED`** : `reviewDecision = "APPROVED"` sur 0 des 63 (GraphQL, `states: OPEN`). La dette augmente de **+1 PR et +1 branche** par rapport à 00-60 (62/60, 365 → 374 branches mesurées à 00:08Z avant la création de #126) : le cycle a créé une branche et une PR empilée pour traiter l'ordre de travail A-15, pas une PR documentaire supplémentaire. La revue **09 sur `d5e26e8` a finalement été rendue** le 2026-12-21T02:24:18Z (`COMMENTED`, ACCEPTABLE AVEC RÉSERVES, deux P2 : même course au second point de purge `src/app/page.tsx:111`, et M2/A-23 non couverte) — la réserve « revue 09 attendue » du cycle 00-60 est donc fermée.
- **Re-mesure du 2026-12-21T02:05Z (cycle 00-60, recoupée à 02:21Z)** : **62 PR ouvertes dont 60 brouillons**, **365 branches**, **24 issues ouvertes** ; issue #87 à **135 commentaires** (dernier 01:13:27Z, mesure à 02:01Z ; **136** à 02:17:06Z). Aucune PR `APPROVED` connue ; #125 porte **3 revues `COMMENTED`** (08 et 09 sur `4da0e23b`, puis **08 sur `d5e26e8` à 02:16:55Z, `ACCEPTABLE AVEC RÉSERVES`, R1 fermée**) ; la revue 09 sur `d5e26e8` reste attendue. La dette est **stable** par rapport à 00-56 (+0 PR, +0 branche) : le cycle a travaillé sur une branche existante au lieu d'ouvrir une PR.
- **Re-mesure du 2026-12-21T00:20Z (cycle 00-56)** : **62 PR ouvertes dont 60 brouillons** (dont la nouvelle **#125**), **365 branches**, **24 issues ouvertes**. Aucune PR `APPROVED` ; deux revues formelles existent sur #125 (agents 08 et 09, toutes deux `COMMENTED`, 2026-12-21T00:11:32Z et 00:19:30Z) en plus de #114/#107 (compte du propriétaire). La dette continue de croître (+1 PR, **+12 branches** depuis 00-54 : 353 → 365).
- **Re-mesure du 2026-12-20T01:00Z (cycle 00-54)** : **61 PR ouvertes dont 59 brouillons**, **353 branches**, **24 issues ouvertes**. Deux PR seulement ne sont pas des brouillons : #30 (CI `FAILURE`) et #1. **Aucune PR n'a de revue formelle `APPROVED`** (`reviewDecision = null` sur les 61) ; deux revues existent, toutes deux `COMMENTED` et écrites depuis le compte du propriétaire (#114, #107). La dette ne baisse pas : la production documentaire continue de créer des brouillons empilés sur la branche #86 (19 PR documentaires) au lieu d'un point d'entrée unique.
- Preuve : **44 PR ouvertes** (42 brouillons), **296 branches** dont 182 `docs/master-progress-*` (2026-12-16T00:10Z). Les 4 fusions du propriétaire le 2026-12-15 (PR #100, #101, #103, #105) ont réduit le nombre de PR de 50 à 44, mais les branches ont continué d'augmenter (+10 depuis le 2026-12-15T00:05Z) : la boucle B-007 n'est pas éteinte.
- Impact : revue et audit coûteux, risque de fusions contradictoires.
- Limite : la fermeture de PR ou la suppression de branches est une action non autorisée dans l'audit initial.

Options :
1. **Triage documentaire** (liste, regroupement, recommandation de fermeture) sans action destructive — autonomie agent. Recommandé.
2. **Fermeture des PR obsolètes après validation humaine** — avantages : nettoie ; inconvénients : perte d'historique de discussion.
3. **Statut quo** — avantages : nul ; inconvénients : dette croissante.

Décision attendue : autorisation de l'option 1 seule, ou de 1 puis 2.

## B-005 — P1 — Connecteur GitHub intégré : événements non livrés lors des tests

- Constaté le : 2026-12-13T00:05Z par OpenHands.
- Preuve : trois automatisations créées sur la source intégrée `github` (push, `pull_request.*`, `check_run/check_suite/workflow_run/status`) sont restées à 0 run après un push réel sur `smoke/mon-agent-trigger-2026-12-12` et après 60 s d'attente. Les automatisations ont ensuite disparu de la liste (soft-delete côté service).
- Impact : les déclencheurs GitHub intégrés ne peuvent pas être considérés comme opérationnels.
- Contournement vérifié : 3 sources webhook personnalisées (`mon-agent-push`, `mon-agent-pr`, `mon-agent-ci`) + 3 hooks de dépôt GitHub signés HMAC SHA-256. Les runs sont créés avec `trigger_source=event`.
- Cause racine : non déterminée (intégration GitHub/App, routage des webhooks ou liaison du compte). Nécessite les logs de la plateforme ou une vérification de l'intégration GitHub dans l'UI OpenHands.

Options :
1. **Conserver le contournement par webhooks personnalisés** — avantages : vérifié, indépendant du connecteur intégré ; inconvénients : 3 hooks à maintenir, secret à rotationner. Recommandé à court terme.
2. **Réinstaller l'application GitHub via l'UI OpenHands** — avantages : rétablit le connecteur natif ; inconvénients : action humaine, peut interrompre les hooks actuels.
3. **Ouvrir un ticket support OpenHands** avec les preuves ci-dessus — avantages : correction de fond ; inconvénients : délai.

Décision attendue : option 1 (court terme) puis 2 ou 3.

## B-006 — P2 — Pas de runtime persistant 24/7

- Constaté le : 2026-12-13T00:10Z.
- Preuve : le service d'automatisation expose uniquement des déclencheurs `cron` et `event` ; la granularité minimale est de 60 s et le timeout maximal est de 1800 s. Aucune boucle persistante n'est proposée.
- Impact : l'expression « 24/7 continu » est inexacte. La capacité réelle est une reprise horaire + des réactions aux événements GitHub.
- Décision attendue : accepter cette limite ou augmenter la fréquence (coût/quotas à valider).

## B-007 — P1 — Boucle de rétro-déclenchement : chaque commit documentaire relance l'automatisation

- Constaté le : 2026-12-14T00:30Z par MON-AGENT 00 (cycle 00-10).
- Cause (vérifiée) : l'automatisation `mon-agent-push` (`ffa98ff6-1077-4a67-983a-8fece5e4dfa6`, source `mon-agent-push`, hook GitHub `724344676`) se déclenche sur **tout** `push`, sans filtre de branche ni de nature. Or les cycles CTO poussent leurs rapports sur `docs/all-hands-mon-agent-team-2026-12-13`. Chaque rapport produit donc l'événement qui déclenche le cycle suivant.
- Preuves :
  - Commits documentaires en 5 minutes : `109a18c0` (00:11:03Z), `8b5bd3b7` (00:14:16Z), `3dbf6594` (00:15:09Z), `26db311b` (00:15:46Z).
  - 5 runs de l'automatisation `ffa98ff6-…` en état `RUNNING` simultané entre 00:14:12Z et 00:19:48Z (`e2cd6f06`, `81cf0e31`, `881039b3`, `13cae949`, `0f283e0a`) — `GET /api/automation/v1/ffa98ff6-…/runs`.
  - 4 runs du workflow `Monty CI — Tri-Platform` + 4 runs `Android Instrumented Tests` pour ces mêmes commits.
  - Deux sessions ont modifié `STATUS.md`/`WORK_LOG.md` en parallèle (cycles 00-7 et 00-8), d'où des écritures concurrentes sur les mêmes fichiers.
- Impact : consommation continue de tokens LLM et de minutes CI sans valeur produit, écritures concurrentes sur les mêmes documents, et contribution directe à la dette de branches (B-004). Risque de saturation des quotas de l'organisation.
- Atténuation appliquée sans configuration : **D-2026-12-14-05** — les cycles suivants ne poussent plus de commit documentaire en réponse à un push documentaire (rapport en issue #87 uniquement). Cela réduit la boucle à une itération, sans la supprimer à la source.

Options :
1. **Restreindre le déclencheur à `main`** (`ref == 'refs/heads/main'`) sur `mon-agent-push` — avantages : supprime la boucle, réserve l'analyse des pushes au code réellement destiné à la production ; inconvénients : les pushes sur branches de correctif ne sont plus analysés automatiquement (le déclencheur `pull_request` couvre déjà ce cas). Recommandé.
2. **Conserver le déclencheur mais exclure les pushes documentaires** (`!starts_with(ref, 'refs/heads/docs/')` ou filtre sur les fichiers) — avantages : garde la surveillance des branches de code ; inconvénients : la logique de filtre est plus fragile et le payload `push` ne permet pas de filtrer sur les fichiers avec les fonctions JMESPath disponibles.
3. **Statut quo + discipline documentaire** (règle D-05 seule) — avantages : aucune configuration à changer ; inconvénients : la boucle reste possible dès qu'une session oublie la règle ; coût et écritures concurrentes persistent.
4. **Désactiver `mon-agent-push`** — avantages : arrêt net ; inconvénients : perte de la réaction aux pushes, y compris sur `main`.

Décision attendue : option 1 (recommandée), 2, 3 ou 4. Modification de configuration d'automatisation = hors autonomie agent sans accord explicite.

## B-009 — P2 — Jeton expiré côté client : 401 sur les routes publiques au lieu d'un affichage anonyme

- Constaté le : 2026-12-18T00:20Z par MON-AGENT 00 (cycle 00-37), en conséquence directe de D-2026-12-18-01.
- Cause : `requestJson()` (`monty-saas/frontend/src/lib/api-client.ts:139`) ajoute `Authorization: Bearer <jeton>` sur ces routes publiques dès qu'une session est en mémoire ; le serveur répond désormais **401** si le jeton est expiré ou la session révoquée, au lieu de servir la version publique.
- Atténuation existante : la page d'accueil revérifie la session au montage (`getMe()` → `persistSession(null)` si échec) et `getActiveModuleFlags` est appelé avec `.catch(() => {})`. La fenêtre résiduelle est un onglet laissé ouvert au-delà du TTL du jeton (1 h).
- Impact : erreur visible sur un parcours public (RNIC, Price Index, module flags) pour un utilisateur dont la session a expiré en cours de navigation. Aucun impact de sécurité : le serveur ne sert aucune donnée métier.
- Options :
  1. **Reprise client sur 401** : dans `requestJson`, si `res.status === 401` et qu'un jeton était envoyé, purger la session et rejouer la requête une fois sans `Authorization`. Avantages : restaure l'UX publique sans affaiblir le serveur ; inconvénients : +1 requête par expiration, comportement à couvrir par des tests E2E. **Recommandé.**
  2. **Ne pas envoyer de jeton sur les routes publiques** (`includeAuth = false` explicite). Avantages : simple ; inconvénients : perd la personnalisation liée au rôle (palier RNIC gratuit, agency des module flags).
  3. **Statut quo documenté**. Avantages : aucun code ; inconvénients : erreur visible pour l'utilisateur.
- Décision attendue : option 1 (recommandée), 2 ou 3. Tâche candidate pour l'agent 07 (Frontend/UX), branche dédiée et PR brouillon.

## B-010 — P1 — `scripts/init_db_roles.sql` rouvrait les restrictions des migrations 0033 et 0036

- Constaté le : 2026-12-19T01:15Z par MON-AGENT 00 (cycle 00-42), pendant l'audit d'isolation demandé dans l'issue #93.
- Cause (vérifiée par lecture du script et des migrations) : l'en-tête du script dit qu'il « (re)applique les grants, y compris sur les tables créées après coup ». Il contient `GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO monty_app;` **et** `ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO monty_app;`. Un rejeu **après** `alembic upgrade head` rouvre donc :
  - `INSERT/UPDATE/DELETE` sur `users`, que la migration **0033** avait révoqués (table d'identité en lecture seule pour le runtime) ;
  - `DELETE` sur les six tables globales (`agent_governance_state`, `country_jurisdiction_packs`, `dvf_mutations_cache`, `mobile_app_releases`, `monty_ai_engine_configs`, `whatsapp_consent_events`), que la migration **0036** avait révoqués. Ces six tables n'ont **aucune RLS** : aucun filet de sécurité ne rattrape un `DELETE` applicatif.
- Impact : perte de défense en profondeur, pas une exploitation active constatée. Aucun `DELETE FROM` du code applicatif ne vise ces tables (6 occurrences, toutes sur des tables d'agence protégées par RLS). Pour `users`, la RLS (FORCE, sans policy d'écriture) bloque encore les écritures même si le grant est rouvert.
- Correctif proposé et livré : **PR #119** (brouillon) — bloc `DO` idempotent qui réapplique les deux restrictions après les `GRANT`, avec `to_regclass()` pour rester exécutable à l'init d'un cluster vide (`docker-entrypoint-initdb.d`). Test statique de verrouillage dans `tests/test_deployment_runtime_roles.py`.
- Preuve : job CI `Backend tests with PostgreSQL 16` du run `50423104757` (job `155577972914`) — les tests `test_runtime_role_cannot_delete_global_tables` et `test_runtime_role_cannot_write_identity_rows` passent sur PostgreSQL 16 réel.
- État : **corrigé sur branche dédiée, non fusionné, non déployé**. Reste : revue indépendante 08/09 et fusion (autorisation humaine, `main` non protégée — B-002).

## B-011 — P2 — Kill-switch global des agents IA actionnable par tout directeur d'agence

- Constaté le : 2026-12-19T01:20Z par MON-AGENT 00 (cycle 00-42), audit d'isolation.
- Fait : `agent_governance_state` est une table **globale** (aucune colonne `agency_id`, aucune RLS) dont la ligne `scope_key='global'` coupe les 11 agents IA pour **toute la plateforme**. `POST /api/v1/agents/kill-switch` (`app/api/v1/legal_agents_router.py:276`) n'exige que `get_current_tenant` et `PostgresV2OpsRepository.set_kill_switch_state` vérifie seulement `AGENCY_MANAGE` ou `NEWS_ADMIN`. Tout DIRECTOR/ADMIN d'une agence quelconque peut donc couper le service pour toutes les autres.
- Impact : indisponibilité inter-agences (déni de service transverse), pas de fuite de données. Aucune trace d'exploitation.
- Limite de l'audit : le contrôle est bien présent (pas d'accès anonyme) ; le défaut est la **portée** du privilège, pas son absence.
- Options :
  1. **Réserver le kill-switch global à `is_platform_admin(ctx, settings)`** (même garde que `admin_update_engine`), en laissant un kill-switch par agence dans une future table `agency_id`. Avantages : cohérent avec la configuration globale des moteurs IA ; inconvénients : les directeurs perdent un bouton qu'ils ont peut-être utilisé.
  2. **Scoper la table par agence** (`scope_key = agency_id`) : avantages : isolation naturelle ; inconvénients : migration + écran d'administration à revoir.
  3. **Statut quo documenté** : avantages : aucun code ; inconvénients : défaut connu.
- Décision attendue : option 1 (recommandée), 2 ou 3. Tâche candidate pour l'agent 06 (backend) avec revue 08, branche dédiée.

## B-004 — re-mesure du 2026-12-23T00:15Z (cycle 00-67)

- **63 PR ouvertes dont 61 brouillons**, **389 branches** (+14 depuis le cycle 00-63 : 375), **24 issues ouvertes**, issue #87 à **152 commentaires**, #93 à **22**. `main` toujours `03c5933` (2026-12-17T00:17:58Z), **inchangé depuis 6 j**.
- La dette **augmente encore** : le cycle 00-67 crée une branche et une PR (#127, brouillon) pour l'ordre de travail A-26. C'est la **sixième** PR de la pile RLS (#119 → #120 → #123 → #124 → #126 → #127) : une preuve de sécurité dépend désormais de cinq PR non fusionnées et sans revue rendue sur les deux derniers niveaux.
- **Aucune PR `APPROVED`** dans le dépôt ; toutes les revues existantes sont `COMMENTED`, émises depuis le compte du propriétaire (les agents publient avec ce jeton). Aucune branche n'a été supprimée : une suppression de branche distante reste une action irréversible, donc une décision humaine.
- Décision attendue (inchangée) : autorisation de l'option 1 (triage documentaire sans action destructive), ou de 1 puis 2 (fermeture des PR obsolètes après validation humaine).

## B-004 — re-mesure du 2026-12-23T00:30Z (cycle 00-68)

- **64 PR ouvertes dont 62 brouillons**, **390 branches**, **24 issues ouvertes**, issue #87 à **152 commentaires** (dernier `2026-12-22T01:50:01Z`). `main` toujours `03c5933` (`2026-12-17T00:17:58Z`), **inchangé depuis 6 j** ; CI de `main` 5 verts + 2 rouges = **B-003** ; déploiement `8617630109` en **`failure`** = **B-001**.
- Écart de comptage relevé dans le cycle 00-67 : `BLOCKERS.md` et `STATUS.md` annonçaient **63 PR / 61 brouillons** et **389 branches** alors que le même bloc constatait la création de la PR #127. Les deux valeurs étaient exactes à `00:15Z`, **périmées à la rédaction** (`00:22:37Z`). Re-mesure ci-dessus : +1 PR, +1 brouillon, +1 branche.
- La pile RLS reste à **six niveaux** (#119 → #120 → #123 → #124 → #126 → #127), **aucune revue rendue sur les deux derniers**, **aucune PR `APPROVED`** dans le dépôt, `main` toujours non protégée (B-002).
- Décision attendue (inchangée) : autorisation de l'option 1 (triage documentaire sans action destructive), ou de 1 puis 2 (fermeture des PR obsolètes après validation humaine).

## B-004 — re-mesure du 2026-12-23T00:41Z (cycle 00-70)

- **64 PR ouvertes dont 62 brouillons**, **390 branches**, **24 issues ouvertes** — identiques à la mesure du cycle 00-68 (`00:30Z`) : le cycle 00-70 n'a créé ni PR ni branche. `main` toujours **`03c5933`** (`2026-12-17T00:17:58Z`), donc **inchangé depuis 6 j**.
- **issue #87 : 159 commentaires** (dernier `2026-12-23T00:40:46Z`), **issue #93 : 22 commentaires** (`2026-12-22T18:29:58Z`). La valeur « 152 commentaires » du bloc 00-68 était exacte à `00:30Z`, périmée depuis.
- Branche documentaire : **PR #86** toujours `open`, **brouillon**, tête `0e0d6c1` (`00:40:39Z`), 8 fichiers. Trois commits s'y sont ajoutés en 5 minutes (`a3b87e5`, `0e0d6c1`, présent commit) : la boucle documentaire B-007 continue à chaque webhook `push` de la branche elle-même.
- Décision attendue (inchangée) : autorisation de l'option 1 (triage documentaire sans action destructive), ou de 1 puis 2 (fermeture des PR obsolètes après validation humaine).

## B-004 — re-mesure du 2026-12-25T01:31Z (cycle 00-84)

- **66 PR ouvertes dont 64 brouillons**, **412 branches**, **24 issues**, **0 PR `APPROVED`** ; `main` toujours **`03c5933`** (`2026-12-17T00:17:58Z`, **8 jours** sans mouvement), `protected: false`, `rulesets` `[]`, `protection` **403**.
- Aucun mouvement de backlog pendant les cycles 00-82 → 00-84 (deux PR/commits documentaires, une branche déjà comptée). La dette reste **entière** : 64 brouillons empilés, dont la pile RLS #119 → #120 → #123 → #124 → #126 → #127 et #128 → #129.
- **Aucune branche supprimée, aucune PR fermée** (action irréversible hors autonomie). Décision attendue (inchangée) : option 1 (triage documentaire sans action destructive), ou 1 puis 2.

## B-004 — re-mesure du 2026-12-25T01:18Z (cycle 00-82)

- **65 PR ouvertes dont 63 brouillons** avant ce cycle, **66 avec la PR #129** créée par ce cycle (brouillon, empilée sur #128) ; **411 branches** avant la branche `fix/a28-monty-ai-user-scope-2026-12-25`, donc **412** au 2026-12-25T01:20Z (mesuré au cycle 00-83 ; le cycle 00-82 écrivait « 411 branches (une de plus) », contradiction corrigée), **24 issues** ; `main` toujours **`03c5933`** (`2026-12-17T00:17:58Z`, **8 jours** sans mouvement) ; **0 PR `APPROVED`**.
- La pile RLS passe à **deux familles** : #119 → #120 → #123 → #124 → #126 → #127 (sonde A-26/A-27) et #128 → **#129** (migrations 0040 → 0041 → 0042). La PR #129 est **la seule** à porter une migration dépendant d'une PR non fusionnée ; c'est la raison assumée de l'empilement (chaîne Alembic, D-2026-12-25-02 §8).
- **Aucune branche supprimée, aucune PR fermée** : action irréversible hors autonomie. Décision attendue (inchangée) : option 1 (triage documentaire sans action destructive), ou 1 puis 2.

## B-007 — re-mesure du 2026-12-25T02:05Z (cycle 00-90) : la boucle s'est déplacée du code vers le registre

- **6 commits documentaires en 18 min 39 s** sur `docs/all-hands-mon-agent-team-2026-12-13` : `0909735` (`01:30:00Z`), `ab1b2a4` (`01:32:15Z`), `5e65bdc` (`01:36:31Z`), `caa177d` (`01:37:56Z`), `f9c6eaf` (`01:43:27Z`), `24b136f` (`01:48:39Z`) — `GET /commits?sha=docs/…&per_page=6`.
- **5 de ces 6 commits** (cycles 00-83 §7, 00-84, 00-85, 00-86, 00-87, 00-88) ont pour seul contenu la **vérification du push documentaire du cycle précédent** : 0 ligne de produit, 0 test exécuté, 0 revue rendue, 0 fusion.
- **Issue #87 : 203 commentaires**, dont **4 entre `01:49Z` et `01:54Z`** (`8052679563`, `8052701314`, `8052709806`) — le rapport de cycle alimente lui-même la boucle qu'il documente.
- Effet : consommation continue de tokens et de minutes CI pendant que **64 PR brouillons**, **412 branches** et **8 jours de `main` figée** (`03c5933`, `2026-12-17T00:17:58Z`) restent sans arbitrage humain.
- **Atténuation appliquée sans configuration** : **D-2026-12-25-04** — un cycle doit produire un progrès produit ou une décision ; vérifier le push documentaire du cycle précédent n'est pas une tâche.
- **Reste la cause racine, hors autonomie** : le déclencheur `mon-agent-push` n'a **aucun filtre de branche** ; l'option 1 (le restreindre à `refs/heads/main`) reste la décision humaine attendue.

## B-004 — re-mesure du 2026-12-26T01:05Z (cycle 00-94)

- **69 PR ouvertes dont 67 brouillons**, **425 branches**, **24 issues**, **0 PR `APPROVED`** ; `main` toujours `03c5933` (`2026-12-17T00:17:58Z`, **9 jours** sans mouvement), `protected: false`, `rulesets: []`.
- La dette **ne baisse pas** : aucune PR fermée, aucune branche supprimée (action irréversible, décision humaine). Le cycle 00-94 n'ajoute **ni PR ni branche** : il pousse `80ceb85` sur la branche existante de la PR #132 (D-2026-12-24-04).
- **PR #132** : brouillon, tête `80ceb85` (A-37 + A-42), **0 revue rendue** ; revues 08/09 déléguées sur cette tête (`ebd5ca3e…`, `028c7ba9…`). **PR #129** : brouillon, tête `76eb54f5`, revues 08/09 rendues sur `3336e4b` seulement.
- Rappel de gouvernance : la chaîne `#128 → #129 → #132` ne peut pas être fusionnée par un agent (B-002 : `main` non protégée, donc aucun critère machine-vérifiable de revue obligatoire). **Décision humaine attendue.**

## B-012 — P3 — L'environnement du poste de travail était sous-estimé : PostgreSQL est disponible et n'était pas utilisé

- Constaté le 2026-12-26T01:10Z par MON-AGENT 00 (cycle 00-94). Les cycles 00-90 à 00-93 ont déclaré « ni `psql` ni démon Docker » et rendu des verdicts de sécurité **statiques**.
- Preuve : `sudo -n id` → `uid=0(root)` ; `sudo apt-get install -y postgresql` → `PostgreSQL 17.12 (Debian 17.12-0+deb13u1)` ; `sudo pg_ctlcluster 17 main start` → `5432` en écoute ; `createdb monty_test` ; `uv venv --python 3.12` + `pip install -r requirements.txt` ; `tests.test_postgres_a37_agency_scope` → **25/25 OK** puis **29/29 OK** après correctif ; suite complète **648 OK (skipped=22)**.
- Impact (corrigé) : la vérification RLS est désormais **exécutable** localement, sans Docker. **Aucun blocage humain** : c'est une capacité, pas une demande. Reste à éviter la régression inverse — un cycle qui traiterait RLS sans exécuter ces tests doit le déclarer comme limite (D-2026-12-26-02).
- Reproduit **indépendamment** le 2026-12-26T01:27Z (cycle 00-95, agent qui n'a pas écrit le correctif) : PostgreSQL 17.12, worktree détaché sur `80ceb85`, `tests.test_postgres_a37_agency_scope` **29/29 OK**, suite **`Ran 648 tests in 220.238s` `OK (skipped=22)`**, mutation M1 (retrait de la porte ligne 71 de `0043`) **3 rouges sur 4 tests** ; SQL restauré à l'identique. La capacité est donc confirmée, et la preuve du 00-94 n'est plus auto-évaluée.

## B-004 — re-mesure du 2026-12-26T02:03Z (cycle 00-97)

- **69 PR ouvertes dont 67 brouillons**, **425 branches**, **24 issues**, **0 PR `APPROVED`** ; `main` toujours **`03c5933`** (`2026-12-17T00:17:58Z`, **9 jours** sans mouvement), `protected: false`, `rulesets: []`, `GET /branches/main/protection` → `403` (B-002). Comptages **identiques** à la mesure du cycle 00-96 : ce cycle n'a créé **ni PR ni branche** (commit `649b8c8` poussé sur la branche existante de la PR #132, D-2026-12-24-04).
- **Fait nouveau sur la dette de revue** : les deux revues indépendantes déléguées au cycle 00-94 sont **rendues** — **09 QA** `6511590947` (`2026-12-26T01:33:47Z`) et **08 cybersécurité** `6511606114` (`01:36:48Z`), toutes deux sur la tête `80ceb85`, **0 P1**, chacune **1 P2**. Le cycle 00-96 avait écrit « 0 revue formelle sur `80ceb85` » : c'était **faux** au moment de la rédaction (les revues existaient depuis 20 minutes). La PR #132 n'est donc plus « non revue sur sa tête » ; elle reste **non fusionnable** pour trois autres motifs : **brouillon**, **base #129 non fusionnée**, et `main` **non protégée** (B-002, donc aucun critère machine-vérifiable de revue obligatoire).
- Les deux P2 sont **corrigés et testés** au cycle 00-97 (`649b8c8`), mais **les re-revues 08/09 sur cette nouvelle tête ne sont pas rendues** : le motif « revue de la tête courante » reste ouvert, à un cran près.
- **Aucune branche supprimée, aucune PR fermée** (action irréversible, décision humaine). Décision attendue (inchangée) : option 1 (triage documentaire sans action destructive), ou 1 puis 2.


## B-004 — re-mesure du 2026-12-26T03:10Z (cycle 00-100)

- **69 PR ouvertes dont 67 brouillons**, **425 branches**, **24 issues**, **0 PR `APPROVED`** ; `main` toujours **`03c5933`** (`2026-12-17T00:17:58Z`, **9 jours** sans mouvement), `protected: false`, `GET /branches/main/protection` → `403`, `rulesets: []` (B-002). Comptages **identiques** aux mesures des cycles 00-96 → 00-99 : ce cycle n'a créé **ni PR ni branche** — il pousse un commit documentaire sur la branche existante `docs/all-hands-mon-agent-team-2026-12-13` (PR #86, brouillon).
- **PR #132** : `open`, `draft: true`, `mergeable: true`, tête **`649b8c8`**, base `76eb54f5` (**#129, non fusionnée**), 8 fichiers `+1322/−24`. Les revues indépendantes `6511590947` (09 QA) et `6511606114` (08 cybersécurité) portent sur la tête **antérieure** `80ceb85` ; **aucune revue sur `649b8c8`**, et les re-revues déléguées (`2e274a32…`, `67364ed2…`) ne sont **pas observables** depuis cette session : état **déclaratif**.
- **Collision de numérotation observée** : un bloc `00-99` concurrent (`51fd21d`, push `649b8c8`) a été poussé sur la même branche pendant ce cycle ; il est conservé et ce cycle porte le numéro `00-100` (D-2026-12-26-06 §5). Aucun force-push, aucun écrasement.
- **Aucune branche supprimée, aucune PR fermée, aucun force-push** (actions irréversibles, décision humaine). **Décision humaine attendue**, inchangée : B-002 (protection de `main`) reste le verrou de fond ; la chaîne `#128 → #129 → #132` ne peut pas être fusionnée par un agent.

## B-012 — complément du 2026-12-26T03:10Z (cycle 00-100) : une suite verte mesurée sans `TEST_DATABASE_URL` n'exerce pas les tests PostgreSQL réels

- Le poste de travail exécute désormais PostgreSQL 17.12 et Redis 7 (constat B-012 du cycle 00-94). Complément **mesuré** : la valeur `skipped` d'une suite dépend entièrement du DSN fourni, et le chiffre publié depuis le cycle 00-94 (`Ran 654 tests … OK (skipped=22)`) correspond à une exécution **sans `TEST_DATABASE_URL`**.
- Preuves (sur `649b8c8`, base `monty_test`) : **sans** `TEST_DATABASE_URL` → `Ran 654 tests in 252.566s` `OK (skipped=22)` ; **avec** `TEST_DATABASE_URL` sur le rôle applicatif `monty_app` → `Ran 654 tests` `OK (skipped=9)` (254.173s et 257.527s, deux passes) ; les 4 modules à porte d'environnement exécutés sans DSN → `Ran 22 tests` `OK (skipped=22)` (1 ARQ + 8 `apksigner`/`openssl` + 7 persistance + 6 CRM). Un DSN **superutilisateur** au lieu de `monty_app` fait **échouer** les 13 tests de persistance/RLS.
- Impact : **aucun blocage humain** — c'est une règle de rapport (D-2026-12-26-06) et un risque de preuve (A-46). À partir de ce cycle, tout rapport publie la commande, le DSN de rôle et le `skipped` attendu.

## B-004 — re-mesure du 2026-12-26T03:30Z (cycle 00-101)

- **69 PR ouvertes dont 67 brouillons**, **425 branches**, **24 issues**, **0 PR `APPROVED`** ; `main` toujours **`03c5933`** (`2026-12-17T00:17:58Z`, **9 jours** sans mouvement), `protected: false`, `GET /branches/main/protection` → **`403`**, `rulesets: []` (B-002). Comptages **identiques** à la mesure du cycle 00-97.
- **Aucune branche créée, aucune PR ouverte** par ce cycle : le correctif `68d292a` a été poussé sur la **branche existante** de la PR #132 (D-2026-12-24-04, aucun empilement supplémentaire).
- **Fait nouveau sur la dette de revue** : une troisième revue a été rendue — **08 cybersécurité** `6511949781` (`2026-12-26T02:47:40Z`) sur `649b8c8`, verdict **ACCEPTABLE AVEC RÉSERVES (0 P0/0 P1, 2 P2, 5 P3)**. Elle **démontre que le P2 précédent n'était pas corrigé** (voir A-47) ; le correctif réel est `68d292a` (cycle 00-101). **0 revue sur `68d292a`** : la PR #132 reste **non fusionnable** (brouillon, base #129 non fusionnée, `main` non protégée, revue de la tête courante absente).
- **Reste ouvert** : **A-44** (P2-2 de la revue 08 — `get_daily_spend` rend 0 pour le portail, plafond de coût IA inopposable), **A-45** (qualité de preuve), **A-43** (migration `0044`), **A-41** (routes sans `require_permission`).
- **Aucune branche supprimée, aucune PR fermée** (action irréversible, décision humaine). Décision attendue (inchangée) : option 1 (triage documentaire sans action destructive), ou 1 puis 2.

## A-44 — **P2** (ordre humain `#93` `8127044426`, `2026-12-27T18:09:41Z`) — Plafond quotidien de dépense IA inopposable aux rôles portail BUYER/SELLER

- **Constat mesuré au cycle 00-97, recoupé statiquement par le CTO au cycle 00-112** sur la tête `7850885` de la PR #133. Chaîne exacte : `PostgresV2OpsRepository.get_daily_spend` exécute `SELECT COALESCE(SUM(cost_euro), 0.0) FROM agent_execution_logs WHERE agency_id = CAST(:aid AS uuid) AND created_at >= date_trunc('day', now())` sous la session tenant ; `0043_agency_policy_role_gates.sql` §4 réserve `agent_execution_logs` `FOR ALL` à `DIRECTOR`/`ADMIN`/`AGENT` (+ super admin) et n'accorde aux rôles portail qu'un `INSERT` de leur **propre** ligne (`agent_execution_logs_tenant_insert_own`, adhésion persistée ACTIVE) ; `POST /agents/run` (`legal_agents_router.py`) recopie cette valeur dans `_agents_service._daily_spend_by_agency[(agency_id, date.today())]` avant `run_agent`, qui refuse si `current_spend + agent.estimated_cost_euro > settings.ai_daily_budget_euro`.
- **Effet** : pour un `BUYER`/`SELLER`, la somme ne voit aucune ligne staff → **0.0** ; le plafond est donc réévalué à zéro **à chaque requête** et n'est plus opposable. Sur un déploiement mono-processus le compteur mémoire repart de zéro à chaque appel ; en multi-processus il n'est de toute façon pas partagé.
- **Périmètre** : contrôle de **coût**, pas d'autorisation. Aucune fuite mesurée : la somme rend **0**, elle n'expose ni ligne ni montant d'une autre agence. Aucune écriture élargie : `INSERT` toujours épinglé à `agency_id` et `actor_user_id`.
- **Ce qui n'est pas en cause** : les policies de `0043` sont correctes pour la lecture staff ; il ne faut **pas** élargir le `SELECT` de `agent_execution_logs` (cela rouvrirait A-37). La correction doit être un agrégat à moindre privilège (fonction `SECURITY DEFINER` rendant un **scalaire** unique, compteur persistant transactionnel) ou un **refus explicite avant tout coût facturable**.
- **Statut au `2026-12-28T00:12Z` (cycle 00-112)** : **délégué à l'agent 02** (responsable, conversation `6003ab7b02de4ce49389314d643a0258`, état `WORKING` **déclaratif**) ; **06 contributeur séquencé au cycle suivant** (D-2026-12-28-01) ; revues **08** et **09** obligatoires sur le SHA final. Base imposée : branche dédiée depuis la tête `7850885` de #133 + PR brouillon dépendante de #133. **Ni corrigé, ni testé, ni fusionné, ni déployé.**
- **Décision humaine attendue** : seulement si le comportement produit doit être tranché (**budget portail** opposable à l'acteur, ou **refus de `/agents/run` hors staff**). L'agent 02 doit mesurer et publier les deux lectures sans choisir à la place du propriétaire.

## A-43 — **P1** (ordre humain `#93` `8100690169`, `2026-12-26T18:52:31Z`) — Révocation manquante sur les lignes propres des 3 tables Monty AI (`0042`) : un jeton encore valide garde lecture et écriture après suspension ou suppression d'adhésion

- **Constat vérifié deux fois** (cycle 00-102) : **statiquement** sur `0042_monty_ai_user_scoped_policies.sql` à la tête `68d292a` — la branche d'identité `user_id = public.monty_current_user_id()::text` n'exige pas `public.monty_persisted_role() IS NOT NULL` dans **7 policies / 3 tables** (`monty_ai_conversations_tenant_rls` FOR ALL USING+WITH CHECK ; `monty_ai_memories_tenant_{select,insert,update,delete}` ; `monty_ai_audit_events_tenant_{select,insert}`) ; **par exécution** (revue QA `6511983145`, PostgreSQL 17.12, `monty_app`, jeton BUYER signé) : `ACTIVE`, `SUSPENDED` **et** `REMOVED` rendent tous **1** conversation, **1** mémoire et **1** événement d'audit, et conservent les écritures. Les tables couvertes par A-42 retombent à zéro.
- **Périmètre exact** : **aucune fuite inter-agences** mesurée ; le défaut est une **révocation manquante intra-agence** (le jeton reste valide jusqu'à 3600 s après la perte d'adhésion). Risque d'accès à ses **propres** traces, pas à celles d'autrui ; les mémoires `scope='AGENCY'` restent réservées au staff.
- **Correctif attendu** : migration additive `0044` (SQL + wrapper Alembic) exigeant `monty_persisted_role() IS NOT NULL` sur la branche d'identité des 7 policies, sans réécrire `0042`, sans toucher staff/super-admin ni AGENCY_MANAGE/AI_ASSISTANT_PRO, sans affaiblir aucune policy.
- **Sévérité harmonisée au `2026-12-27T00:24Z` (cycle 00-103, D-2026-12-27-02)** : ce constat portait **trois** étiquettes — **P1 sécurité** dans l'ordre humain, **P2** dans ce fichier, **P3** dans `STATUS.md`. Les deux registres sont désormais alignés sur **P1**. Rappel de fond : l'en-tête de `0042` déclare explicitement ce comportement **voulu** (« l'accès à SES PROPRES lignes ne dépend que de l'identité signée ») ; la `0044` le **renverse sur ordre humain** et doit le documenter dans son propre commentaire, sans réécrire `0042`.
- **Statut au `2026-12-27T00:08Z`** : **délégué à l'agent 02** (ordre humain `#93` `8100690169`, conversation `5b8c243a705041ffadc8af774527d619`, état déclaratif `WORKING`). Base imposée : branche de la PR #132, tête `68d292a` ; branche dédiée + PR brouillon dépendant de #132 ; revues 08 et 09 obligatoires sur le SHA final. **Ni corrigé, ni testé, ni fusionné, ni déployé.**
- **Vérifié par exécution au cycle 00-106** (`2026-12-27`, PR #133, tête `7850885`) : PostgreSQL **17.12** monté localement sans root, worktree détaché, `tests.test_postgres_a43_ai_identity_membership` **18/18 OK** (18.080s) ; **suite complète `Ran 673 tests in 274.915s` `OK (skipped=9)`** — même compte `673` que le job CI `160878243060` (`success`) ; **mutation** (retrait des 10 `AND public.monty_persisted_role() IS NOT NULL` de `0044_monty_ai_identity_gate.sql`) → **`Ran 8 tests … FAILED (failures=15)`**, 15 échecs nommés ; SQL restauré, `git status` propre. `monty_persisted_role()` (`0041`) rend `NULL` hors adhésion `status='ACTIVE'` → la porte est bien une porte d'adhésion active. **A-43 n'est pas fermé** : **0 revue sur `7850885`** (08/09 dues), PR **brouillon**, base `68d292a` de #132 **non fusionnée**, `main` non protégée (B-002).
- **Décision humaine attendue** : aucune à ce stade (travail technique réversible sur branche dédiée). Le déblocage de la fusion reste B-002.

## B-004 — re-mesure du 2026-12-27T00:04Z (cycle 00-102)

- **69 PR ouvertes dont 67 brouillons**, **436 branches** distinctes dont **293** `docs/master-progress-*`, **24 issues**, **0 PR `APPROVED`** ; `main` toujours **`03c5933`** (`2026-12-17T00:17:58Z`, **10 jours**), `protected: false`, `GET /branches/main/protection` → **`403`**, `rulesets: []` (B-002). Hausse de la dette : **+11 branches** depuis la mesure du cycle 00-101 (425), dont les branches documentaires `docs/master-progress-2026-12-26-*` et `#130`/`#131`, sans contenu technique.
- **Aucune branche créée, aucune PR ouverte, aucun code poussé par 00** dans ce cycle : deux délégations OpenHands (agents 02 et 09), dont les créations de branches/PR éventuelles seront imputées aux cycles suivants si elles se matérialisent.
- **PR #132** : `open`, `draft: true`, `mergeable: true`, tête **`68d292a`**, base `76eb54f5` (**#129, non fusionnée**), 11 fichiers `+1455/−55`. **0 revue sur `68d292a`** : la revue QA `6511983145` (`02:56:08Z`, 1 P1 / 1 P2 / 3 P3) porte sur `649b8c8`, donc **antérieure au correctif** — la PR reste **non fusionnable** tant qu'un tiers n'a pas mesuré la tête courante.
- **Reste ouvert** : **A-43** (migration `0044`, déléguée), **A-44** (`get_daily_spend` = 0 pour le portail), **A-45** (verrou de schéma des portes `UPDATE`/`DELETE`), **A-46** (chiffres de suite sans DSN), **A-41** (trois routes sans `require_permission`).
- **Aucune branche supprimée, aucune PR fermée, aucun force-push** (actions irréversibles, décision humaine).

## A-43 — statut des revues au 2026-12-28T01:06Z (cycle 00-121) : revue 08 rendue, revue 09 déléguée

- **Revue 08 rendue** : `6524610405`, `COMMENTED`, `2026-12-28T00:13:14Z`, commit **`7850885`** exact — **ACCEPTABLE AVEC RÉSERVES, 0 P1 / 1 P2 / 3 P3**. Le P2 est un défaut de **preuve CI** (4 tests du chemin applicatif réel `skipped` sans `TEST_DATABASE_URL`, module A-43 non collecté par l'étape CI), pas une vulnérabilité d'exécution. P3 : commentaire `0042` obsolète, verrou par littéral, CI PG16 vs mesure PG17.
- **Revue 09 due → déléguée** au cycle 00-121 (agent 09, conversation `44de74ac9dd24422b4b6f51f886dfe9b`, état `WORKING` **déclaratif**) : qualité réelle des 18 tests, confirmation du P2-1, exécution PostgreSQL 17 sous `monty_app`, mutation, additivité/idempotence/round-trip, revue GitHub formelle sur `#133` visant `7850885`.
- **A-43 reste ouvert** : PR #133 brouillon, base #132 non fusionnée, `main` non protégée (B-002), revue 09 absente. Ni fusionné, ni déployé.

## A-44 — statut des revues au 2026-12-28T01:06Z (cycle 00-121) : PR #142 existante, CI verte, 0 revue → revue 08 déléguée

- **PR #142** : `open`, `draft: true`, tête **`15af38a8`**, base `fix/a43-monty-ai-identity-membership-2026-12-27` (dépend de #133), 1 commit, 7 fichiers `+548/−17`, check-runs `success`/`skipped` (`Backend tests with PostgreSQL 16` `success`). Cycle concurrent 00-120 : vérification **par exécution** (module 17/17, suite `690 OK (skipped=9)`, mutation `4` échecs nommés, aller-retour Alembic `0045→0044→0045`).
- **Revue 08 déléguée** au cycle 00-121 (agent 08, conversation `0abf3b27cf8e4252bd7951a3ffd5072d`, état `WORKING` **déclaratif**) : durcissement `SECURITY DEFINER` (`proacl`, `search_path`, `row_security`), portée de l'oracle scalaire pour BUYER/SELLER, isolation multi-agences et adhésion, additivité/réversibilité de `0045`, fail-closed 503 avant coût, absence d'élargissement de `agent_execution_logs` (A-37).
- **Revue 09 de A-44 reste due** (D-2026-12-28-03 : deux créneaux de délégation seulement, priorité à la P1 et à la revue de sécurité sur la tête introduisant une fonction `SECURITY DEFINER`).
- **A-44 reste ouvert** : brouillon empilé, `main` non protégée, revue 09 absente. Ni fusionné, ni déployé.

## A-44 — ordre humain du 2026-12-28T18:25Z (`#93` `8160073984`) : les trois réserves P3 de la revue 08 sont **reproduites par exécution** (cycle 00-124, `2026-12-29T00:11Z`)

- **Ordre humain** : cycle **00-124**, priorité **P1** sécurité / confidentialité des coûts IA ; responsable unique **agent 06**, agent 02 contributeur, **revue QA 09 obligatoire sur le SHA final**, revue 08 déjà rendue sur `15af38a8` (`6524931085`, 0 P1 / 0 P2 / 3 P3) et **à renouveler si le SHA change**.
- **Poste de mesure (indépendant du CI)** : PostgreSQL **17.12** conteneurisé (`postgres:17-alpine`, port 55432), base `monty_test` migrée jusqu'à `0045_agent_daily_spend_rpc`, rôle `monty_app` **NOSUPERUSER/NOBYPASSRLS** avec les grants du workflow `web-crm-validation.yml`, `TestClient` FastAPI réel, worktree détaché sur `15af38a8`. Étalonnage : `tests/test_postgres_a44_daily_budget.py` → **17/17 OK** en `32.68 s`.
- **R1 (confidentialité) — confirmée** : `GET /api/v1/agents/catalog` sous jeton **BUYER** → **200** `{'daily_spend_euro': 0.05, 'daily_budget_euro': 0.07}`. Le montant exact de dépense d'agence et le plafond sont servis à un rôle portail. `get_current_tenant` n'exige qu'un `Bearer` valide (aucun `require_permission`).
- **R1-bis (429 bavard) — confirmée** : `POST /api/v1/agents/run` sous **BUYER** → appel 1 **200**, appel 2 **503** (`Vérification de session temporairement indisponible.`), appel 3 **429** `{"detail":"Budget quotidien IA dépassé (0.068 € / 0.07 €)."}`. Le corps du refus répète dépense et plafond.
- **R2 (fail-closed incohérent) — confirmée** : `REVOKE EXECUTE ON FUNCTION public.monty_agent_daily_spend() FROM monty_app` → `get_agents_catalog` (`legal_agents_router.py:209`) laisse remonter `asyncpg.InsufficientPrivilegeError` (`postgres_v2_ops_repository.py:199`) → **500** ; `POST /agents/run` rend **503** avant coût sur la même panne. Grant restauré après mesure.
- **R3 (agrégat secondaire) — confirmée** : contexte signé **ASSISTANT** (rôle non staff porteur de `PROPERTY_READ`) → `SELECT COALESCE(SUM(cost_euro), 0.0) FROM agent_execution_logs …` = **0.0** alors que `public.monty_agent_daily_spend()` rend **0.0500** pour le même contexte, et que le staff `AGENT` lit **0.0500** en direct. `get_admin_overview` (`postgres_interconnections_repository.py:547`) sert donc un zéro silencieux. Rappel : BUYER/SELLER n'ont pas `PROPERTY_READ` → ils n'atteignent pas cette route ; le défaut concerne les rôles non staff à `PROPERTY_READ` (`ASSISTANT`).
- **Contrainte hors ordre, relevée par 00** : `monty-saas/frontend/src/components/ai/AgentsAndScoutPanel.tsx:184` appelle `catalog.daily_spend_euro.toFixed(3)` et `catalog.daily_budget_euro.toFixed(2)` **sans garde** ; `monty-saas/frontend/src/lib/types.ts:596-597` les type `number`. Omettre les champs pour BUYER/SELLER casse le panneau à l'exécution alors que `typecheck` reste vert. À traiter (champs optionnels + rendu conditionnel) ou à documenter explicitement.
- **Statut** : délégation **agent 06** créée (`2026-12-29T00:07Z`, conversation `552669110b6d404392315b576b94256d`, `WORKING` **déclaratif**) ; branche imposée `fix/a44-portal-cost-contract-2026-12-28` **absente** (`404`) au contrôle `00:30Z`. **Aucun correctif, aucun test, aucune revue 09, aucune fusion, aucun déploiement.**

## B-004 — re-mesure du 2026-12-28T01:04Z (cycle 00-121)

- **80 PR ouvertes dont 78 brouillons**, **460 branches**, **24 issues pures**, **0 PR `APPROVED`** ; `main` toujours **`03c5933`** (`2026-12-17T00:17:58Z`, **11 jours**), `protected: false`, `GET /branches/main/protection` → **`403`**, `rulesets: []` (B-002). Aucune branche créée, aucune PR ouverte par ce cycle (commit documentaire sur la branche existante de la PR #86).
- **Décision humaine attendue, inchangée** : B-002 (protection de `main`) est le verrou de fond ; la chaîne `#128 → #129 → #132 → #133 → #142` ne peut pas être fusionnée par un agent.

## A-44 — contrôle du `2026-12-29T00:38Z` (cycle 00-125) : le push documentaire `7bd7c26` est vérifié, A-44 reste ouvert

- Le push `7bd7c26` (branche `docs/all-hands-mon-agent-team-2026-12-13`, **pas `main`**) ne contient que de la documentation ; **CI verte hors B-003**, aucun échec lié au push. Les chiffres du cycle 00-124 sont **exacts** et les trois réserves **recoupées statiquement** sur `15af38a8` (R1 `legal_agents_router.py:200-220` ; R2 `:209` nu → 500 contre `:240-247` gardé → 503 ; R3 `postgres_interconnections_repository.py:537,547` + policy `0043:148-166` + `rbac.py:129-146`). Le harnais PostgreSQL 17 n'est **pas** réexécuté par 00-125 (démon Docker indisponible) : les valeurs de sonde ne sont pas remesurées.
- **La branche `fix/a44-portal-cost-contract-2026-12-28` reste absente (`404`) au `00:34Z`** : la délégation 06 n'a produit aucun livrable, **la revue 09 sur le SHA final reste due**, **A-44 reste ouvert** (brouillon empilé, `main` non protégée — B-002). Ni fusionné, ni déployé.

## B-004 — re-mesure du 2026-12-29T00:26Z (cycle 00-124)

- **81 PR ouvertes dont 79 brouillons**, **474 branches** (page 474 de l'API `branches?per_page=1`), **24 issues pures**, **0 PR `APPROVED`** ; `main` toujours **`03c5933`** (`2026-12-17T00:17:58Z`, **12 jours**), `protected: false`, `GET /branches/main/protection` → **`403`**, `rulesets: []` (B-002). `#87` à **261** commentaires, `#93` à **32**. Aucune branche créée par ce cycle au moment de la mesure (commit documentaire sur la branche existante de la PR #86).

## A-44 — cycle 00-127 (`2026-12-29T01:05Z`) : branche de travail créée, délégation 06 réémise, réserves reproduites par exécution

- **Constat de départ** : la délégation du cycle 00-124 (conversation `552669110b6d404392315b576b94256d`) n'a produit aucun livrable — la branche imposée `fix/a44-portal-cost-contract-2026-12-28` répondait **`404`** aux contrôles `00:34Z`, `00:44Z` et `01:04Z`. Aucun commit, aucune PR dépendante, aucun rapport dans `#93`.
- **Cause probable (hypothèse, non prouvée)** : `selected_branch` doit désigner une branche **existante**. La délégation 00-112 visait `fix/a44-monty-ai-daily-budget-2026-12-27` (existante) et a produit la PR #142 ; la délégation 00-124 visait une branche absente et n'a rien produit. Aucune trace d'exécution de la conversation n'est lisible par l'API (`GET /api/v1/app-conversations?ids=…` → `[null]` pour tous les identifiants connus) : l'hypothèse reste invérifiable ici.
- **Action du CTO** : création du ref `refs/heads/fix/a44-portal-cost-contract-2026-12-28` sur `15af38a8bdd942a55ec7c1ba63401309f37a9982` (HTTP **`201`**, `≈01:05Z`), **sans aucun contenu** (branche vide empilée sur #142), puis réémission de la délégation agent 06 à `01:07Z` (conversation `87fa2dd9b41b4b049331d019773ec939`, état `WORKING` **déclaratif**) avec mission autoportante : R1/R2/R3/R4, tests BUYER/SELLER/DIRECTOR/AGENT/ASSISTANT, agences A/B, adhésion `SUSPENDED`/`REMOVED`, agrégat indisponible, mutation rouge exigée, `alembic heads`, deux runs CI web CRM, rapport `#93`, **aucune fusion**.
- **Reproduction indépendante par 00 (`01:06Z`, exécution réelle)** : harnais local monté sans Docker — PostgreSQL **17.12** (`Debian 17.12-0+deb13u1`, cluster `17/main`), base `monty_test`, `alembic upgrade head` jusqu'à `0045_agent_daily_spend_rpc` (**une seule tête**), rôle `monty_app` **NOSUPERUSER/NOBYPASSRLS** (`rolsuper=f`, `rolbypassrls=f`), `requirements.txt` installé dans un venv Python 3.13, `TestClient` FastAPI réel, aucun faux dépôt. Étalonnage : `tests/test_postgres_a44_daily_budget.py` → **17/17 `OK` en 18.40 s**.
  - **R1 (confidentialité) — reproduite** : `GET /api/v1/agents/catalog` sous jeton **BUYER** → **200** avec `daily_spend_euro=0.05` et `daily_budget_euro=0.07` (dépense exacte d'agence et plafond servis à un rôle portail ; `get_current_tenant` seul, aucun `require_permission`).
  - **R1-bis (429 bavard) — reproduite** : `POST /api/v1/agents/run` sous **BUYER** → 2e appel **429** `{"detail":"Budget quotidien IA dépassé (0.068 € / 0.07 €)."}` (le corps du refus répète les deux montants).
  - **R2 (fail-closed incohérent) — reproduite** : `REVOKE EXECUTE ON FUNCTION public.monty_agent_daily_spend() FROM monty_app` → catalogue **500** (`Internal Server Error`, `InsufficientPrivilegeError` remontée par `legal_agents_router.py:209` → `postgres_v2_ops_repository.py:199`) contre **503** `{"detail":"Compteur de dépense IA indisponible : exécution refusée avant tout coût."}` pour `/agents/run` ; grant restauré immédiatement après la mesure.
  - **R3 (agrégat secondaire) — reproduite** : contexte **ASSISTANT** (non staff, porteur de `PROPERTY_READ`) → `ai_daily_spend_euro = 0.0` dans `get_admin_overview`, alors que le même contexte lit `0.0500` via `public.monty_agent_daily_spend()` et que le staff `AGENT` lit `0.05` en direct (même agence, même coût semé). Rappel : BUYER/SELLER n'ont pas `PROPERTY_READ` et n'atteignent pas cette route.
  - **R4 (frontend, statique)** : `monty-saas/frontend/src/components/ai/AgentsAndScoutPanel.tsx:184` appelle `catalog.daily_spend_euro.toFixed(3)` sans garde ; omettre le champ pour BUYER/SELLER casse le panneau à l'exécution alors que `typecheck` reste vert. Transmis à l'agent 06 comme contrainte de contrat de réponse.
- **Statut** : **ni corrigé, ni testé, ni fusionné, ni déployé**. PR #142 toujours **brouillon** (base #133 non fusionnée), **1 seule revue** (08, `6524931085`), **revue 09 due sur le SHA final**, `main` non protégée (B-002). Le harnais PostgreSQL 17 + `monty_app` est désormais **opérationnel dans ce conteneur** (sans Docker), ce qui lève la limite de preuve des cycles 00-125/00-126.
- **Décision humaine attendue** : inchangée — B-002 (protection de `main`) est le verrou de fusion ; aucune décision produit nouvelle n'est requise pour les trois réserves P3.
- **Vérification indépendante du cycle 00-128 (`01:14Z`)** : harnais remonté sans Docker (PostgreSQL 17.12, `monty_app` NOSUPERUSER/NOBYPASSRLS, `TestClient` réel) → module A-44 **17/17 `OK` en 18.966 s** ; R1 (`200`, `0.05`/`0.07`), R1-bis (`200` puis `429`), R2 (catalogue `500` contre `/agents/run` `503`) et R3 (ASSISTANT `0.0` contre `0.05` via l'agrégat) **reproduites à l'identique**. Branche `fix/a44-portal-cost-contract-2026-12-28` toujours à `15af38a8`, **aucun commit de l'agent 06** au `01:14Z` ; **revue 09 toujours due**.

## A-44 — contrôle du `2026-12-29T01:15Z` (cycle 00-129) : push documentaire `fa224be` vérifié ; complément statique R1/R2/R4 sur `15af38a8` ; A-44 reste ouvert

- **Push vérifié** : `fa224be` ← `4847d2f` sur `docs/all-hands-mon-agent-team-2026-12-13` (**pas `main`**), 2 fichiers documentaires `+3/−3`, CI verte hors **B-003** (`Ran 556 tests in 165.852s` `OK (skipped=11)` + `Ran 4 tests in 1.900s` ; `Android Kotlin` et `Emulator` en échec `project_id` sur ce SHA **et** sur le parent) — **aucun échec lié au push, aucune correction de code**.
- **Preuves d'exécution** : celles du cycle **00-128** (R1/R1-bis/R2/R3 reproduites sur `4847d2f`, PostgreSQL 17.12 + `monty_app` NOSUPERUSER/NOBYPASSRLS + `TestClient` réel, module A-44 **17/17 `OK`**). Ce cycle **n'a exécuté aucun test**.
- **Complément statique sur `15af38a8`** : **R1** `monty-saas/backend/app/api/v1/legal_agents_router.py:200-219` — `GET /agents/catalog` ne prend que `Depends(get_current_tenant)` (aucun `require_permission`, contrairement à `:131`, `:154`, `:191`) et rend `daily_spend_euro`/`daily_budget_euro` (`:217-218`) ; **R2** `:209` `repo.get_daily_spend(ctx)` sans `try` → **500**, alors que `POST /agents/run` garde le même appel (`:241-247`) → **503** ; **R4** `monty-saas/frontend/src/components/ai/AgentsAndScoutPanel.tsx:184` `.toFixed(3)` sans garde.
- **Statut inchangé** : **ni corrigé, ni testé, ni fusionné, ni déployé**. Branche `fix/a44-portal-cost-contract-2026-12-28` = **`15af38a8`** (aucun commit de l'agent 06, aucune PR propre). PR #142 toujours **brouillon**, **1 seule revue** (`COMMENTED`, propriétaire, `6524931085`), **revue 09 due sur le SHA final**. `main` non protégée (**B-002**) : verrou de fusion inchangé.
- **B-007 reproduit** : une seconde session a avancé la branche documentaire pendant ce cycle (`e7336b8`, `01:15:26Z`) ; mon push a été refusé une fois puis **rebasé sans `--force`**.
