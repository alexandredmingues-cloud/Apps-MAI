# Blocages et décisions attendues

Chaque blocage est daté, attribué et appuyé par une preuve. Aucun blocage n'est déclaré sans vérification.

## B-001 — P0 — Déploiement production de l'API en échec depuis 13 jours

- Constaté le : 2026-12-12T23:50Z par MON-AGENT 00. Re-vérifié le 2026-12-14T00:04Z, puis le 2026-12-16T00:12Z **sur le nouveau `main`**.
- Re-vérification du 2026-12-16T00:12Z : `main` ayant avancé à `898090c497` (6 commits, 2026-12-15T15:02–15:04Z), trois nouveaux déploiements `monty-saas-api` ont été créés et **tous en `failure`** : `8571228773` (`5971bfc1`, échec 15:03:33Z), `8571259731` (`54c4acaf`, échec 15:04:42Z), `8571296795` (`898090c4`, échec 15:05:58Z). Sur les mêmes commits, `monty-site` et `monty-saas-web` sont **verts** (`8571244684`, `8571244669`, succès 15:04:22–15:04:26Z). Le blocage n'est donc ni résolu par les 6 commits du propriétaire, ni lié au frontend. Total : **12 échecs consécutifs** depuis le 2026-11-30.
- Preuve : 9 déploiements `monty-saas-api` en `failure` consécutifs (2026-11-30T19:34:47Z → 2026-12-12T23:47:59Z). Dernier succès : `341a4816e8`, 2026-11-27T09:54:20Z. Déploiements frontend verts sur les mêmes SHA. Le dernier déploiement `8504073404` est toujours `failure` (2026-12-12T23:49:14Z) ; aucun nouveau déploiement depuis, car `main` n'a pas bougé (`f623fbc492`).
- Impact : le code servi par l'API de production n'est pas celui de `main` ; écart de 15 jours. Cause (build, migration Alembic, provisioning RLS, health check) non déterminée.
- Cause certaine : inconnue. Hypothèses non vérifiées : échec `alembic upgrade head` sur la base de production, échec de `scripts/provision_rls_context_secret.py`, échec `pip install`/`apt-get apksigner`, ou health check `/api/v1/health`.
- Accès manquant : logs Render (`https://dashboard.render.com/web/srv-dc2rbo6k1f9s738stfj0/deploys/dep-dcetqbnlk1mc73a3d3j0`). Aucun démon Docker local pour reproduire le build.

Options :
1. **Humain transmet les logs Render du déploiement** — avantages : diagnostic immédiat, aucun risque ; inconvénients : action humaine requise. Recommandé.
2. **Autoriser un accès lecture Render (clé API en secret)** — avantages : diagnostic reproductible par l'agent ; inconvénients : nouveau secret, portée à définir.
3. **Reproduire le build en local avec Docker** — avantages : isole la phase build ; inconvénients : Docker indisponible ici, ne couvre pas les migrations de production.
4. **Ne rien faire** — avantages : nul ; inconvénients : API de production figée, risque de divergence croissante.

Décision attendue : option 1 ou 2, avec les logs ou l'autorisation correspondante.

## B-002 — P0 — Protection de `main` non vérifiable

- Constaté le : 2026-12-12T23:50Z.
- Preuve : `GET /branches/main/protection` → HTTP 403 « Resource not accessible by integration » ; `GET /rulesets` → `[]`.
- Impact : impossible de prouver qu'une revue et une CI sont obligatoires avant fusion ; 8 fusions ont eu lieu dans `main` le 2026-12-12 entre 23:25Z et 23:48Z.
- Dépendance : issue #66 ouverte.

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
- Impact : deux workflows rouges (`Android Instrumented Tests — Emulator`, `Monty CI — Tri-Platform Verification`) sur toutes les branches. L'étape « Build, install, launch and run instrumented tests » est **sautée** : aucune couverture instrumentée n'est exécutée. La PR #96 porte 2 checks rouges de cette seule cause, sans lien avec son correctif Sentry.
- Note de périmètre : Android est hors périmètre produit et la correction exige la modification d'un secret → **hors autonomie agent, décision humaine**. Aucune modification de code ou de workflow n'est justifiée : le contrôle est correct et le désactiver affaiblirait le garde-fou.

Options :
1. **Aligner `FIREBASE_EXPECTED_PROJECT_ID` sur `gen-lang-client-0330245181`** si c'est bien le projet Firebase de référence — avantages : rétablit la CI en une minute, aucun code à changer ; inconvénients : manipulation de secret, à confirmer par le propriétaire du projet.
2. **Remplacer `GOOGLE_SERVICES_JSON_BASE64`** par le `google-services.json` du projet attendu, si le projet de référence est celui du secret — avantages : corrige la vraie source ; inconvénients : vérifier ensuite `FIREBASE_EXPECTED_SHA1` et l'empreinte du keystore, plus long.
3. **Supprimer `FIREBASE_EXPECTED_PROJECT_ID`** — avantages : CI verte immédiatement ; inconvénients : supprime le contrôle d'identité du projet, non recommandé.
4. **Ne rien faire** — avantages : nul ; inconvénients : CI rouge permanente, tests instrumentés jamais exécutés.

Décision attendue : option 1 ou 2, en précisant quel projet Firebase (`gen-lang-client-0330245181` ou l'autre) est la référence de production. Recommandation : option 1.

## B-004 — P2 — Dette de backlog

- Constaté le : 2026-12-12T23:50Z. Re-vérifié le 2026-12-15T00:05Z.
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

## B-008 — P1 — `main` porte une régression de démarrage de l'API quand `SENTRY_DSN` est défini

- Constaté le : 2026-12-16T00:30Z par MON-AGENT 00 (cycle 00-15, entrée reprise de la PR #106). **Re-vérifié indépendamment le 2026-12-16T00:35Z par le cycle 00-18**, y compris par reproduction locale.
- Cause (reproduite deux fois) : `main` `898090c497` (fusion de la PR #89) épingle `fastapi==0.168.0`, `starlette==1.10.0` et `sentry-sdk[fastapi]==2.19.2` (`monty-saas/backend/requirements.txt`, lignes 1, 15, 17). `sentry_sdk.init()` appelle `StarletteIntegration.patch_templates()` (`sentry_sdk/integrations/starlette.py:542`), qui importe `starlette.templating` **sans garde** ; Starlette 1.10.0 lève `ImportError: jinja2 must be installed to use Jinja2Templates` (`starlette/templating.py:28`) si `jinja2` est absent. `patch_templates()` ne sort tôt que si `markupsafe` est absent (lignes 545-551) — or `markupsafe` est présent via `alembic==1.14.0` → `Mako` → `MarkupSafe`.
- Chemin d'exécution : `monty-saas/backend/app/main.py:22` appelle `init_sentry(settings)` dans `create_app()`, sans `try/except` ; `app/core/observability.py:init_sentry` ne protège que `import sentry_sdk` (lignes 51-54). L'exception interrompt le démarrage avant même `assert_production_ready()`.
- Preuves :
  - Reproduction cycle 00-15 (2026-12-16T00:30Z) : venv isolé, `pip install fastapi==0.168.0 starlette==1.10.0 "sentry-sdk[fastapi]==2.19.2" markupsafe` puis `sentry_sdk.init(dsn=…)` → `ImportError: jinja2 must be installed to use Jinja2Templates`.
  - Reproduction indépendante cycle 00-18 (2026-12-16T00:35Z), quatre mesures : (a) `import starlette.templating` seul → `ImportError` (`starlette/templating.py:28`) ; (b) `sentry_sdk.init(dsn='https://public@example.com/1')` avec `markupsafe 3.0.4` installé → même `ImportError`, pile passant par `sentry_sdk/integrations/starlette.py` ; (c) `pip uninstall markupsafe` puis même appel → `INIT OK` : la condition est bien la présence de `markupsafe` ; (d) `jinja2` absent de l'environnement (`pip list` : `MarkupSafe` seul).
  - `SENTRY_DSN` est prévu dans les déploiements : `monty-saas/coolify.compose.yml` lignes 93 et 149 (`SENTRY_DSN: ${SENTRY_DSN:-}`), `monty-saas/backend/.env.example` ligne 31.
  - La CI ne couvre pas ce chemin : aucun job ne définit `SENTRY_DSN` ; `Backend FastAPI & PostgreSQL Tests` est vert sur `898090c497`.
  - Revue indépendante de la PR #89 (agent 08, 2026-12-12T23:57Z) : verdict **RÉSERVES**, même reproduction. La PR a néanmoins été **fusionnée le 2026-12-15T15:04:48Z sans revue GitHub** (0 revue).
  - Un correctif existe déjà en brouillon : **PR #96** `fix/sentry-sdk-starlette-compat-2026-12-13` (head `c0aa955990`) — passe `sentry-sdk` à `2.78.0` et ajoute `tests/test_sentry_startup.py` (démarrage de `create_app()` avec `SENTRY_DSN` défini + non-régression `init_sentry` sans DSN). État au 2026-12-16T00:30Z : `open`, **brouillon**, `mergeable=CONFLICTING`, **aucune revue indépendante**, non fusionnée.
- Impact : si `SENTRY_DSN` est renseigné dans l'environnement d'exécution (Coolify/Render), l'API ne démarre plus du tout — indisponibilité totale, et non plus seulement une supervision absente. Si la variable est vide, l'impact est nul. **La valeur réelle dans les environnements de déploiement n'est pas accessible à l'agent.**
- Interaction avec B-001 : les déploiements `monty-saas-api` échouaient déjà avant cette fusion (depuis 2026-11-30) ; `898090c497` ajoute un échec de plus (`8571296795`, 2026-12-15T15:05:58Z). B-008 est donc un risque **supplémentaire**, pas la cause prouvée de B-001.
- Limite d'autonomie : `main` est hors autonomie (pas de push, pas de fusion, protection non vérifiable B-002) et la correction touche une dépendance runtime + le chemin de démarrage en production → décision humaine.

Options :
1. **Fusionner la PR #96 après revue indépendante** (`sentry-sdk==2.78.0` + test de non-régression) — avantages : correctif déjà écrit et testé en CI, couvre la cause et empêche la réapparition ; inconvénients : conflit à résoudre, montée de version à valider (ne pas sauter en 3.x, `send_default_pii` disparaît). Recommandé.
2. **Ajouter `jinja2==3.1.5` à `monty-saas/backend/requirements.txt`** — avantages : correctif minimal, testé par la revue de #89 ; inconvénients : ajoute une dépendance non utilisée par le code applicatif.
3. **Encaisser `sentry_sdk.init` dans un `try/except`** dans `init_sentry` — avantages : la supervision ne peut plus empêcher le démarrage, quel que soit le pin ; inconvénients : masque une erreur de configuration (à journaliser). Recommandé en complément de 1 ou 2.
4. **Ne rien faire** — avantages : aucun ; inconvénients : risque d'indisponibilité totale dès que la supervision est activée.

Décision attendue : confirmer si `SENTRY_DSN` est renseigné en production, puis option 1 (recommandée, avec 3 en complément) ou 2.

