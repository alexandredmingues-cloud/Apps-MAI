# Registre des décisions MON-AGENT

## Décisions validées (configuration initiale)
- Périmètre prioritaire : site web.
- Sources : toutes les sources officielles pertinentes, priorité gratuite et traçable.
- Organisation : équipe complète avec directeur technique et spécialistes.
- Autonomie : maximale sur tâches techniques réversibles, tests, branches et PR validées.
- Production, opérations destructives, dépenses et secrets : autorisation humaine explicite.
- Flutter/Android hors périmètre de la campagne web ; PR Flutter #4 à laisser en attente.

## Décisions du cycle 00-1 — 2026-12-12

### D-2026-12-12-01 — Audit initial strictement en lecture seule
Décideur : MON-AGENT 00. Aucune fusion, aucune fermeture de PR, aucune suppression de branche pendant l'audit initial. Motif : le graphe des PR et l'état de la CI n'étaient pas connus au démarrage ; 8 fusions venaient d'avoir lieu.
Preuve d'application : aucun appel d'écriture GitHub effectué (seuls GET).

### D-2026-12-12-02 — Une fusion dans `main` est traitée comme une mise en production
Décideur : MON-AGENT 00. Constat : `main` déclenche automatiquement 3 déploiements Render avec `production_environment: true`. Conséquence : aucune fusion ne sera demandée par l'agent sans revue indépendante, CI verte et accord humain explicite.
Preuve : déploiements `8504073404`, `8504073393`, `8504073356` créés dans la seconde suivant le push sur `main`.

### D-2026-12-12-03 — Pas de délégation parallèle massive pendant ce cycle
Décideur : MON-AGENT 00. Trois PR (#89, #90, #91) étaient déjà en vol sur des périmètres proches (`monty-saas/backend`, frontend) ; lancer d'autres travaux aurait créé des conflits. Une seule délégation indépendante est faite : revue en lecture seule de la PR #89 par l'agent 08 (cybersécurité).
Preuve : horodatage des PR #89–#91 (2026-12-12T23:48–23:50Z).

### D-2026-12-12-04 — Ne pas modifier les PR en cours d'autres sessions
Décideur : MON-AGENT 00. Les PR #89, #90 et #91 ne sont ni éditées, ni fusionnées, ni fermées par ce cycle.

### D-2026-12-12-05 — Aucune correction du job CI Android par l'agent
Décideur : MON-AGENT 00. La cause est un secret (`GOOGLE_SERVICES_JSON_BASE64`) et Android est hors périmètre produit. Décision escaladée à l'humain (B-003) plutôt que contournée.

### D-2026-12-12-06 — PR #89 : ne pas fusionner en l'état
Décideur : MON-AGENT 00, sur la base de la revue indépendante de l'agent 08 (commentaire sur la PR #89, 2026-12-12T23:57:41Z).
Motif : avec Starlette 1.10.0 et sentry-sdk 2.19.2, `import app.main` échoue si `SENTRY_DSN` est défini (`ImportError: jinja2 must be installed to use Jinja2Templates` via `sentry_sdk.integrations.starlette.patch_templates`). Le correctif de vulnérabilités est réel (`pip-audit` : 0 vulnérabilité connue) mais la régression est bloquante.
Conditions avant fusion : corriger la régression (sentry-sdk 2.78.0 testé, ou jinja2, ou try/except autour de `sentry_sdk.init`), ajouter un test couvrant `create_app()` avec `SENTRY_DSN`, relancer `pip-audit`, `pip check` et la suite backend, puis revue humaine.

## Décisions du cycle d'installation — 2026-12-13

### D-2026-12-13-01 — 13 profils d'agents créés comme équivalent natif
Décideur : OpenHands, sur autorisation explicite de l'utilisateur (issue #87, 2026-12-12T23:43:53Z). Les 13 rôles de `AGENTS.md` sont créés comme profils d'agents OpenHands (`/api/agent-profiles`), avec instructions de rôle et règles communes. Ce sont des configurations sélectionnables et délégables, pas 13 processus autonomes permanents. Preuve : 13 profils `mon-agent-00-*` à `mon-agent-12-*`, tous `materialize.valid=true`.

### D-2026-12-13-02 — Cadence horaire, pas de 24/7 continu
Décideur : OpenHands. Le scheduler accepte une granularité minimale de 60 s ; la cadence retenue est horaire (`0 * * * *`, Europe/Paris) pour le CTO, avec un timeout maximal de 1800 s par run. OpenHands n'offre pas de runtime persistant 24/7 : la formulation correcte est « exécution planifiée et événementielle », pas « 24/7 continu ». Coût et quotas à surveiller.

### D-2026-12-13-03 — Déclencheurs GitHub via webhooks personnalisés vérifiés
Décideur : OpenHands. Le connecteur GitHub intégré n'a pas livré les événements push/PR/CI lors des tests (aucun run créé). Solution retenue et vérifiée : 3 sources webhook personnalisées dans le service d'automatisation + 3 hooks de dépôt GitHub signés HMAC SHA-256. Les runs ont été créés avec `trigger_source=event` pour les trois familles d'événements. Ne pas affirmer que le connecteur intégré fonctionne.

### D-2026-12-13-04 — Surveillance quotidienne de secours conservée
Décideur : OpenHands. L'ancienne automatisation « vérification quotidienne (6 agents) » n'est pas supprimée : son prompt est remplacé par la nouvelle organisation à 13 rôles et elle reste active à `0 8 * * *` Europe/Paris, en lecture seule, comme filet de sécurité du CTO horaire. Preuve : automatisation `d17d1faf-e968-43d0-8c6c-6814af6b4933`, profil CTO, état ACTIVE.

### D-2026-12-13-05 — Artefacts de test supprimés
Décideur : OpenHands. Les tests de déclenchement ont utilisé une branche `smoke/...`, une PR brouillon #95 et un statut de commit `failure`. Après preuve, la branche a été supprimée, la PR #95 fermée, le statut remis en `success` et les runs de test annulés. Aucune production, aucun déploiement, aucune fusion.

### D-2026-12-13-06 — PR #96 : correctif Sentry validé techniquement, ne pas fusionner maintenant
Décideur : MON-AGENT 00. Contexte : événement `pull_request.opened` sur la PR #96 (branche `fix/sentry-sdk-starlette-compat-2026-12-13`, commit `c0aa955990`), qui lève la réserve de D-2026-12-12-06 sur #89.
Revue : faite par le CTO (00), indépendante de la session auteure, sur un environnement reconstruit à partir de `requirements.txt` et non sur les affirmations de la PR.
Vérifications reproduites : régression `ImportError: jinja2 must be installed` confirmée sur la pile de #89 (`fastapi 0.168.0`, `starlette 1.10.0`, `sentry-sdk 2.19.2`) ; le nouveau test échoue sur cette pile (il attrape donc la régression) ; `sentry-sdk 2.78.0` sur la même pile → démarrage OK ; pile de `main` + `sentry-sdk 2.78.0` → 535 tests OK (162 ignorés) ; pile #89+#96 → 535 tests OK, `pip-audit` 0 vulnérabilité, `pip check` OK ; `sentry-sdk 2.78.0` ne porte aucune vulnérabilité connue ; les 28 vulnérabilités restantes sont celles de #89 (`starlette` 14, `python-multipart` 12, `pytest` 2).
Décision : **ne pas fusionner**. Motifs : (1) PR en brouillon ; (2) aucune revue indépendante 08/09 documentée ; (3) protection de `main` non vérifiable (B-002) ; (4) fusion dans `main` = déploiement production automatique, donc autorisation humaine explicite requise (D-2026-12-12-02).
Réserves techniques à traiter avant fusion : (a) `init_sentry` ne protège que l'import ; un DSN malformé lève `BadDsn` et empêche le démarrage → garde-fou fail-open recommandé (A-08) ; (b) variable `SENTRY_AGENT_HINTS` inerte dans le test (lue par aucun code) ; (c) le test force `DATABASE_URL=""` sans nécessité ; (d) le test ne vérifie que le code de sortie, pas l'activation réelle du client Sentry.
Preuve : commentaire de revue sur la PR #96 et section cycle 00-4 de `WORK_LOG.md`.

## Décisions du cycle 00-6 — 2026-12-14

### D-2026-12-14-01 — Audit de reprise strictement en lecture seule, aucune fusion ni fermeture
Décideur : MON-AGENT 00. Constat : `main` est resté à `f623fbc492` (2026-12-12T23:55:37Z) ; 46 PR ouvertes (44 brouillons, 32 vers `main`), 271 branches, 2 nouvelles PR de sécurité (#100, #101) depuis le cycle précédent. Aucune fusion, fermeture, suppression de branche ni modification de PR d'autres sessions pendant ce cycle. Preuve : seuls des GET et les deux commentaires de revue délégués ; aucun appel de fusion.

### D-2026-12-14-02 — PR #100 et #101 : revues indépendantes rendues, ne pas fusionner en l'état
Décideur : MON-AGENT 00, sur la base des revues indépendantes des agents 08 (sécurité, PR #100) et 09 (QA, PR #101), plus vérification CTO.
Constat : les deux correctifs sont techniquement valides, CI applicative verte et tests reproductibles.
- #100 (head `fc65db4a`) : escalade `staff=true` + `preferred_role=DIRECTOR` sur appartenance `AGENT` désormais plafonnée à `AGENT` (200, sans `billing:manage`/`agency:manage`) ; appartenance `BUYER`/`SELLER` → 403. CI backend : 538 tests OK (11 ignorés), dont les 2 tests d'intégration ajoutés exécutés.
- #101 (head `806bdb1d`) : `_revalidate_session` refuse en production sans base. CI backend : 535 tests OK (11 ignorés), dont les 2 tests ajoutés.
Décision : **ne pas fusionner**. Motifs : (1) les deux PR sont en brouillon ; (2) la protection de `main` reste non vérifiable (B-002) ; (3) une fusion dans `main` déclenche les déploiements Render de production (D-2026-12-12-02), donc autorisation humaine explicite requise.
Les deux PR sont **indépendantes** (fichiers et tests disjoints) et doivent rester isolées ; aucune réécriture d'historique.

### D-2026-12-14-03 — Réserves de revue transformées en tâches, non corrigées dans ce cycle
Décideur : MON-AGENT 00. Les réserves non bloquantes des revues 08/09 sont enregistrées comme tâches A-11 (`resolve_firebase_role` dupliqué dans `app/core/security.py`) et A-12 (`notaries_rnic_router._resolve_optional_tenant` sans revalidation base). Elles ne sont pas corrigées dans ce cycle borné : le cycle 00-6 avait pour unique tâche l'audit et la revue indépendante. Elles devront être traitées sur branche dédiée avec revue 08/09. Preuve du constat A-12 : `is_rnic_free_for_role` accorde l'accès gratuit RNIC aux rôles pros, JWT TTL par défaut 60 min (`config.py`).

## Décisions du cycle 00-7 — 2026-12-14

### D-2026-12-14-04 — Push documentaire `109a18c0` : aucune correction de code
Décideur : MON-AGENT 00, sur événement `push` de l'automatisation CTO. Constat : le push porte sur `docs/all-hands-mon-agent-team-2026-12-13` (branche dédiée, PR #86 brouillon), auteur `openhands`, 4 fichiers de documentation, +90/−14, `forced: false`, aucune poussée sur `main`. CI : Backend 533 tests OK (11 ignorés), Frontend, Firestore, Release guard et Vercel verts ; seuls 2 checks Android en échec avec `project_id='gen-lang-client-0330245181' != attendu '***'` et exit 4, signature identique sur `main` (B-003).
Décision : **aucun correctif de code**, aucune modification de workflow. Motifs : le diff ne contient aucun fichier exécutable ; le garde-fou `verify_firebase_config.py` est correct ; la cause est un secret (`FIREBASE_EXPECTED_PROJECT_ID` ou `GOOGLE_SERVICES_JSON_BASE64`) et sa correction est une décision humaine (B-003). Désactiver le contrôle affaiblirait la CI.
Conséquence : aucune fusion, aucun déploiement. Le suivi documentaire est poursuivi sur la branche existante (PR #86) plutôt que sur une nouvelle branche, afin de ne pas ajouter de dette aux 271 branches existantes (B-004).

### D-2026-12-14-05 — Arrêt de la boucle documentaire : plus de commit en réponse à un push documentaire
Décideur : MON-AGENT 00 (cycle 00-10), sur événement `push` du commit `3dbf6594`.
Constat : le déclencheur `mon-agent-push` se déclenche sur tout `push`, sans filtre. Les cycles CTO poussant leurs rapports sur `docs/all-hands-mon-agent-team-2026-12-13`, chaque rapport déclenche le cycle suivant. Preuve : 4 commits documentaires (`109a18c0`, `8b5bd3b7`, `3dbf6594`, `26db311b`) et 5 runs d'automatisation `RUNNING` simultanés entre 00:14:12Z et 00:19:48Z ; deux sessions ont écrit les mêmes fichiers en parallèle (cycles 00-7 et 00-8).
Décision :
1. Un cycle déclenché par un push **exclusivement documentaire** ne pousse plus de commit documentaire. Il publie son rapport en issue #87 et s'arrête. Exception : fait nouveau matériel (incident, régression, décision structurante), documenté une seule fois.
2. Le présent cycle 00-10 est le dernier de la série à committer en réponse à un push documentaire : il consigne le constat B-007 et cette règle pour que la boucle s'éteigne au cycle suivant.
3. La correction à la source (filtre `ref == 'refs/heads/main'` sur l'automatisation) est une **configuration d'automatisation** : elle est proposée en B-007 et **non appliquée** sans accord humain explicite.
Motifs : aucune valeur produit produite par les cycles en chaîne ; consommation de tokens et de minutes CI ; écritures concurrentes sur `STATUS.md`/`WORK_LOG.md` ; aggravation de la dette de branches (B-004).
Preuve : `WORK_LOG.md` cycle 00-10, `BLOCKERS.md` § B-007, `GET /api/automation/v1/ffa98ff6-…/runs`.

## Décisions du cycle 00-11 — 2026-12-14

### D-2026-12-14-06 — A-12 corrigé sur branche dédiée, PR #103 en brouillon, non fusionnée
Décideur : MON-AGENT 00. Tâche bornée choisie à l'audit de reprise : la réserve A-12 des revues de #100/#101 (accès RNIC gratuit conservé après révocation d'appartenance, car le rôle du JWT était accepté sans revalidation base).
Périmètre strict : `monty-saas/backend/app/api/v1/notaries_rnic_router.py`, `billing_router.py` et un nouveau fichier de tests. `deps.py` n'est pas modifié, donc aucun conflit de fichier avec la PR #101 ; `app/core/security.py` (A-11) n'est pas touché.
Correctif : les 5 routes concernées (`/rnic/access-status`, `/rnic/search`, `/billing/rnic-pass`, `/billing/rnic-pass/verify`, `/billing/seller-pack/checkout`) utilisent `Depends(get_optional_tenant)`, qui revalide compte et appartenance via `PostgresAuthRepository`. Le helper `_resolve_optional_tenant` est supprimé.
Preuves : 7 tests de non-régression ; 4 d'entre eux échouent sur le code d'avant correctif ; suite backend complète `Ran 540 tests … OK (skipped=162)`.
Décision : **ne pas fusionner**. Motifs : (1) PR en brouillon ; (2) revue indépendante 08 demandée mais non encore rendue ; (3) protection de `main` non vérifiable (B-002) ; (4) une fusion dans `main` déclenche les déploiements Render de production, donc autorisation humaine explicite requise (D-2026-12-12-02).
Point de vigilance accepté et documenté : `get_optional_tenant` retourne `None` si la revalidation lève une exception ; pendant une panne base, un utilisateur agence est dégradé au palier public. C'est une perte de service, pas une élévation de privilège.

### D-2026-12-14-07 — Un seul commit documentaire pour un fait matériel, pas de rapport de push
Décideur : MON-AGENT 00. Le cycle 00-11 n'a pas été déclenché par un push : il s'agit d'une reprise demandée. Conformément à D-2026-12-14-05, un seul commit documentaire est poussé, car le cycle produit un fait matériel (correctif de sécurité + PR). Les cycles déclenchés par un push exclusivement documentaire continuent de se limiter à un rapport en issue #87.

### D-2026-12-14-08 — Push du correctif A-12 vérifié : aucun correctif ajouté, aucune fusion
Décideur : MON-AGENT 00 (cycle 00-12), sur événement `push` du commit `a091ae5a` (branche `fix/security-rnic-tenant-revalidation-2026-12-14`, PR #103).
Constat : le push n'est pas un push sur `main` ; le diff est conforme à l'objectif A-12 et la CI du commit est verte hors 2 checks Android relevant de B-003. Reproduction indépendante : 4 des 7 nouveaux tests échouent sur le code d'avant correctif, 7 passent après.
Décision : **aucune modification de code** (rien à corriger), **aucune fusion** (brouillon, revue 08 attendue, protection `main` non vérifiable — B-002, et une fusion déclenche les déploiements de production — D-2026-12-12-02).
Réserve documentaire : le message de commit annonce « 540 tests OK (162 ignorés) » ; la CI indique 540 tests collectés, 11 ignorés. Historique non réécrit, écart consigné dans `WORK_LOG.md`.

## Décisions du cycle 00-13 — 2026-12-15

### D-2026-12-15-01 — A-11 traité : suppression du résolveur de rôle Firebase mort, PR #105 en brouillon
Décideur : MON-AGENT 00. Tâche bornée choisie à l'audit : réserve A-11 des revues de #100/#101.
Constat vérifié sur `origin/main` `f623fbc492` : `app/core/security.py:151 resolve_firebase_role()` n'était importé par aucun module applicatif (seul `tests/test_security_hardening.py` l'utilisait), n'était pas plafonné par l'appartenance persistée, et divergeait du résolveur réellement branché : `{"staff": True}` + `SUPER_ADMIN` → `AGENT` (doublon) contre `BUYER` (`router._resolve_firebase_role`). Sa docstring affirmait être « la brique de référence » et prescrivait à l'endpoint de l'utiliser : affirmation fausse, risque de réintroduction du doublon permissif.
Décision : supprimer le code mort et les 4 tests qui le validaient, et verrouiller l'invariant « un seul résolveur » par 3 tests sur l'implémentation de production. Aucune unification vers `app/core/security.py` : le résolveur de production est déjà durci par la PR #100 (plafonnement au rôle persisté), une unification aurait créé un conflit de fichier et un risque de régression de sécurité.
Périmètre : `app/core/security.py`, `tests/test_security_hardening.py`, `tests/test_firebase_exchange_role_escalation.py`. Aucun autre fichier, aucun autre PR touchée.
Preuves : suite complète locale 371 → 370 tests verts (371 − 4 + 3), 162 ignorés ; test de non-régression inversé (fichier remis à `origin/main` → échec).
Décision : **ne pas fusionner**. Motifs identiques à D-2026-12-14-06 : brouillon, revue indépendante 08 demandée et non rendue, protection de `main` non vérifiable (B-002), fusion vers `main` = déploiements de production donc autorisation humaine (D-2026-12-12-02).

## Décisions du cycle 00-14 — 2026-12-15

### D-2026-12-15-02 — Push `f843f3e` (PR #98) : aucun correctif, aucun commit de code, documentation mise à jour une fois
Décideur : MON-AGENT 00, sur événement `push` du commit `f843f3e4` sur `fix/ci-android-firebase-secret-diagnostics` (PR #98, brouillon).
Constat : push sur branche dédiée, `forced: false`, 2 fichiers (+66/−0) — une section documentaire (`docs/FIREBASE_SETUP.md`) et 2 tests d'invariant (`scripts/tests/test_firebase_config_scripts.py`). Tests locaux **18 OK** ; mutation de retour à `base64 -d` dans les deux workflows → **2 échecs**, donc les tests protègent réellement l'invariant. CI du commit : Backend (2 jobs), Frontend (2 jobs), Firestore, Firebase config scripts (`Ran 18 tests … OK`), Release guard, Vercel **verts** ; 2 checks Android rouges = B-003, identiques sur `main`.
Décision : **aucune modification de code ni de workflow, aucune fusion**. Motifs : diff sans code produit ; les 2 rouges sont B-003 (préexistant) ; PR en brouillon sans revue ; protection de `main` non vérifiable (B-002) ; une fusion vers `main` déclenche les déploiements de production (D-2026-12-12-02).
Exception assumée à D-2026-12-14-05, documentée **une seule fois** : le message `[FAIL] … (valeur masquée, 45 caractères)` prouve que `FIREBASE_EXPECTED_PROJECT_ID` ne contient pas un identifiant de projet GCP (≤ 30 caractères, et une copie correcte entre guillemets produirait `[WARN]`). C'est un fait matériel qui change la façon de traiter B-003 : l'option 1 suppose d'abord d'identifier le contenu réel du secret. `STATUS.md`, `WORK_LOG.md` et `BLOCKERS.md` sont mis à jour dans ce seul commit.
Réserve documentaire : le message de commit annonce « 2 tests échouent » en rétablissant « l'ancienne ligne » ; la mutation ne produit 2 échecs que si elle est appliquée aux **deux** workflows. Exact, mais à lire ainsi ; historique non réécrit.

### D-2026-12-16-01 — Corriger la régression E2E de la PR #90 sur la branche de la PR, pas dans une nouvelle PR
Décideur : MON-AGENT 00, cycle 00-17, 2026-12-16T00:20Z.
Constat : sur la branche `feat/cadastre-urbanisme-2026-12-12` (PR #90, brouillon), le commit `f4a28bce` a remplacé le libellé du badge d'état « Données indisponibles » par « Services IGN indisponibles » et ajouté un état « Aucune donnée publiée trouvée » (`has_data`), sans mettre à jour `e2e/urbanisme.spec.ts`. Le job CI « Playwright E2E (CRM acquéreur/vendeur) » échouait donc (run `49570946663`, job `152643908635`, `e2e/urbanisme.spec.ts:148`), alors que le même job était vert sur le commit précédent `2edad72c`. Le libellé produit n'est pas un défaut : il distingue correctement une panne de service IGN d'une absence de donnée publiée.
Décision : corriger **le test**, pas le libellé, et pousser le correctif `5a683c3` sur la branche de la PR #90 existante. Motifs : (1) le nouveau libellé est sémantiquement plus juste et protège la règle « aucune donnée inventée » ; (2) créer une seconde PR empilerait de la dette sur B-004 ; (3) la branche est un brouillon non fusionné, sans revue rendue, donc réversible.
Preuve d'efficacité : le spec d'origine rejoué sur le même code produit **1 échec** (même assertion que la CI) ; le spec corrigé passe **5/5** en local ; `npm run lint` et `npm run typecheck` verts.
Vérification CI : run `49680827189` sur `5a683c3` — Backend PostgreSQL 16 et Frontend verts, **Playwright E2E `26 passed (1.2m)`** (job `153031445281`) ; les 2 checks Android restent rouges = B-003. Limites : testé en local (backend FastAPI local sans PostgreSQL, routes API simulées par Playwright) ; revue indépendante QA déléguée à l'agent 09 (conversation `165f6870b6c64f04b903415f1cc5751b`), **verdict non rendu**. Aucune fusion, aucun push sur `main`, PR #4 non touchée.

## Décisions du cycle 00-34 — 2026-12-17

### D-2026-12-17-01 — Une sonde de disponibilité non prête doit échouer en HTTP, et Render doit utiliser la readiness
Décideur : MON-AGENT 00, cycle 00-34, 2026-12-17T01:10Z. **Décision d'ingénierie, non une autorisation de déploiement.**
Constat : `/api/v1/health/ready` renvoyait toujours `200` avec `status="degraded"` dans le corps, et `render.yaml` déclarait `healthCheckPath: /api/v1/health` (liveness). Résultat observable : la production répond `200 status="ok"` avec `database_configured=false` et `storage_mode="in_memory_fallback"` (B-001), donc un service sans persistance ni RLS est indistinguable d'un service sain pour le health check.
Décision initiale : (1) `readiness_check` renvoie **503** quand `ENVIRONMENT=production` et que la sonde n'est pas prête, y compris sur le payload mis en cache 60 s ; (2) `healthCheckPath` pointe vers `/api/v1/health/ready` ; (3) `/api/v1/health` reste la liveness inchangée. Livré en **PR #113, brouillon**.
**Amendement du 2026-12-17T01:20Z (commit `256d039`), après revue indépendante** : le point (2) est **annulé**. Sur Render, un `healthCheckPath` en échec retire l'instance du routage puis la redémarre (15 s de checks en échec → hors trafic ; 15 min → déploiement annulé) : brancher la readiness sur ce chemin aurait transformé une panne transitoire de PostgreSQL en boucle de redémarrage. `healthCheckPath` reste `/api/v1/health`, et la liveness renvoie **503 uniquement en production sans aucune base configurée** (`sf is None`) — erreur de configuration permanente, cas exact de B-001 — tout en restant `200 degraded` si la base est configurée mais injoignable. La readiness à 503 reste disponible pour le monitoring.
**Second amendement du 2026-12-17T01:26Z (commit `3e285cb`)** : le `503` ajouté dans `health_check` est **retiré**. `deps.get_db_session_factory` lève déjà `HTTPException(503)` en production sans base : ce code était mort en production et dupliquait un garde-fou existant. `render.yaml` revient à l'état de `main`. Le correctif se limite à la readiness. Périmètre final : 2 fichiers, +87/−3. Preuves : 8 tests OK dont 4 HTTP via `TestClient` (dont un test qui verrouille le garde-fou existant de la liveness), mutation du helper de readiness → 2 échecs, `Ran 562 tests`, OK (skipped=164).
Motifs : séparation liveness/readiness demandée par l'issue #93 (P1.2) ; un `200` qui signifie « dégradé » est exactement le « succès simulé » que l'issue #93 interdit ; le changement est réversible, sans secret, sans migration, sans action sur Render.
Preuves : 4 tests OK ; preuve par mutation (2 échecs sans le correctif) ; `TestClient` → `production 503`, `development 200` ; `Ran 558 tests`, OK (skipped=164).
Limites : **non fusionnée, non déployée, aucune revue indépendante rendue** (08 et 10 sollicités). Effet attendu après fusion : un déploiement `monty-saas-api` échouera **visiblement** tant que la configuration Render est incomplète — c'est le but, mais la fusion reste une décision humaine.

### D-2026-12-17-02 — La documentation du cycle est poussée sur la branche de la PR #86, pas dans une huitième PR
Décideur : MON-AGENT 00, cycle 00-34.
Constat : `docs/all-hands/` n'existe pas dans `main` (HTTP 404) ; la documentation ne vit que sur `docs/all-hands-mon-agent-team-2026-12-13` (PR #86, brouillon, 27 commits devant / 51 derrière `main`). **Sept** PR documentaires sont empilées sur cette branche (#102, #106, #107, #109, #110, #112 + #86), et l'issue #87 contient trois rapports numérotés 00-29.
Décision : mettre à jour `STATUS.md`, `BLOCKERS.md`, `WORK_LOG.md` et `DECISIONS.md` **sur la branche de la PR #86 elle-même**, sans créer de nouvelle branche ni de nouvelle PR documentaire. Numéroter ce cycle **00-34**, au-delà du maximum publié (00-33), sans réécrire l'historique.
Motifs : une PR documentaire de plus aggrave B-004/B-007 ; la branche #86 est un brouillon réversible ; un seul point d'entrée documentaire est plus vérifiable que huit.
Conséquence : les PR #102, #106, #107, #109, #110 et #112 deviennent redondantes. **Leur fermeture n'est pas décidée ici** : elle reste à la main du propriétaire (aucune fermeture de PR par l'agent, consigne du premier cycle).

### D-2026-12-17-03 — Aucune fusion, aucune fermeture, aucune action Render
Décideur : MON-AGENT 00, cycle 00-34.
Décision : ne fusionner ni fermer aucune PR (dont #4 Flutter, intouchée), ne pousser aucune modification sur `main`, ne déclencher aucune action sur Render, ne lire ni modifier aucun secret.
Motifs : `main` n'est **pas protégée** (`protected: false` par API, B-002) ; une fusion vers `main` déclenche les déploiements de production (D-2026-12-12-02) ; la PR #113 n'a aucune revue indépendante rendue ; le correctif B-001 exige une configuration Render = décision humaine.
Preuve : aucune écriture sur `main` ce cycle ; seule branche poussée : `fix/api-readiness-http-status-2026-12-17` (commit `3fc8217`).

### D-2026-12-18-01 — Le downgrade d'authentification P0 est corrigé ; le contrat des routes publiques change

Décideur : MON-AGENT 00, sur ordre de travail humain du 2026-12-17T18:34:39Z (issue #93).

Constat vérifié sur `main` `03c5933` : `get_optional_tenant()` retournait `None` pour tout en-tête `Authorization` inexploitable, ce qui transformait une tentative authentifiée invalide en contexte anonyme sur 6 routes publiques. Aucune fuite inter-agences n'a été reproduite ; le défaut est un contournement de la distinction authentifié/anonyme.

Décision : absence d'en-tête = anonyme ; schéma ou jeton invalide = 401 ; revalidation base impossible = 503 ; session, adhésion ou rôle révoqué = 401. Les messages d'erreur ne reprennent ni le jeton ni le détail de l'exception.

Conséquence acceptée : un client portant un jeton expiré reçoit désormais 401 sur ces routes au lieu d'un affichage public. La purge de session au montage du frontend limite la fenêtre ; le risque résiduel est suivi en B-009, sans correctif frontend dans ce cycle pour garder le diff atomique.

Périmètre : `deps.py` + tests backend uniquement. Ni migration, ni secret, ni route, ni schéma, ni `main`, ni production. PR **brouillon** #114, non fusionnée, revue indépendante 08 déléguée.

## Décisions non prises (en attente humaine)

- Diagnostic et correction du déploiement production `monty-saas-api` (B-001) ;
- vérification ou activation de la protection de `main` (B-002, issue #66) ;
- correction ou suppression du secret `GOOGLE_SERVICES_JSON_BASE64` (B-003) ;
- fermeture de PR obsolètes ou suppression de branches (B-004) ;
- aucun nouvel abonnement ou fournisseur payant ;
- aucun changement d'hébergement ;
- aucune migration destructive distante ;
- aucun changement de secrets ou permissions.

Toute décision nouvelle doit être datée, attribuée et justifiée.

## Décisions du cycle 00-42 — 2026-12-19

### D-2026-12-19-01 — Preuve d'isolation rendue exhaustive par le catalogue ; le script de rôles est aligné sur 0033/0036

Décideur : MON-AGENT 00, sur ordre de travail humain du 2026-12-18T18:06Z (issue #93).

Constat : la preuve d'isolation existante était **ciblée** (`RLS_TABLES` = 5 tables nommées) alors que le schéma compte 50 tables métier. Deux questions restaient ouvertes : une table d'agence ajoutée plus tard pouvait-elle échapper à la RLS sans que rien ne le signale ; et les avertissements CI « `monty_app` n'est pas membre de `monty_service`/`monty_auth` » étaient-ils un défaut.

Décisions :
1. **Inventaire par catalogue, pas par liste** : la nouvelle classe `RlsExhaustiveInventoryTests` dérive les règles de `pg_class`/`pg_policies`/`pg_proc`/`pg_roles`. Une table portant `agency_id` sans RLS forcée, une table sans RLS hors allowlist, une vue, une policy sur GUC falsifiable, un rôle runtime privilégié, une fonction `SECURITY DEFINER` mal durcie **font échouer la CI**.
2. **Les six tables globales sans RLS sont une allowlist explicite** : `agent_governance_state`, `country_jurisdiction_packs`, `dvf_mutations_cache`, `mobile_app_releases`, `monty_ai_engine_configs`, `whatsapp_consent_events`. Toute nouvelle table globale devra être ajoutée sciemment, avec justification.
3. **Les avertissements de rôle sont conformes, pas un défaut** : `0021` révoque explicitement l'héritage `monty_app` → `monty_service`/`monty_auth` (tous deux BYPASSRLS). Accorder ce membership pour faire taire l'avertissement serait un affaiblissement d'isolation. Aucune modification de privilège.
4. **Défaut corrigé — B-010** : `scripts/init_db_roles.sql` rouvrait, à chaque rejeu après migrations, les révocations de `0033` (`users` en lecture seule) et `0036` (`DELETE` sur les six tables globales, **sans RLS**). Un bloc `DO` idempotent (`to_regclass`) réapplique les deux restrictions ; un test statique verrouille le script. Ce correctif ne touche ni migration, ni secret, ni donnée, ni `main`.
5. **Défaut consigné, non corrigé — B-011 (P2)** : le kill-switch global des agents IA est actionnable par tout DIRECTOR/ADMIN d'agence (`AGENCY_MANAGE`) alors qu'il coupe la plateforme entière. Le corriger change un contrat produit ; la décision revient à l'humain (options dans `BLOCKERS.md`).

Périmètre : `tests/test_postgres_migrations_integration.py` (+178), `tests/test_deployment_runtime_roles.py` (+17), `scripts/init_db_roles.sql` (+27). Aucune suppression, aucun autre fichier.

Preuves : CI `MON-AGENT Web CRM Validation` run `50423104757` — **Backend tests with PostgreSQL 16 `success`**, job `155577972914`, `Ran 566 tests … OK`, les **9 nouveaux tests `ok`** sur PostgreSQL 16 réel ; Frontend vert. Local : `compileall` OK, `test_deployment_runtime_roles` **8 OK**, suite `566 tests OK (skipped=173)`.

Décision de fusion : **non fusionné**. Motifs identiques aux cycles précédents : PR brouillon, `main` non protégée (B-002), une fusion vers `main` déclenche les déploiements Render de production (D-2026-12-12-02), et **aucune revue indépendante n'a encore été rendue** (08 et 09 sollicités).

### D-2026-12-19-02 — Une preuve de test morte est corrigée là où elle vit ; le correctif d'un test d'une PR ouverte reste sur la branche de cette PR

Décideur : MON-AGENT 00 (cycle 00-45), sur événement `push` du commit `20172a2` (branche `fix/rls-policy-permissive-assertion-2026-12-19`, PR #120).

Constat vérifié : `pg_policies` restitue une policy `USING (true)` sous la forme `true`. L'assertion `assertNotIn("USING (true)", qual || ' ' || with_check)` de `RlsReadIsolationTests.test_no_policy_uses_a_spoofable_guc` (branche `main`, préexistant) et de `RlsExhaustiveInventoryTests.test_no_policy_anywhere_reads_a_spoofable_guc` (`898c79a`) ne pouvait donc jamais échouer. Reproduction PostgreSQL 17.12 : `USING (true)` sur `agencies` et `WITH CHECK (true)` sur `seller_pack_orders` → **2 succès** avec l'ancienne assertion, **2 échecs** avec la nouvelle. Aucune policy permissive n'existe dans les 108 `CREATE POLICY` des migrations : la valeur « 0 » du cycle 00-42 reste exacte, seule sa preuve était vide.

Décisions :
1. **Le correctif `20172a2` est accepté** : comparaison stricte de `qual` et `with_check` avec `true`, séparément, plus les contrôles `app.current_*` existants. Aucun code applicatif ni migration modifié.
2. **La preuve du cycle 00-42 est corrigée dans `WORK_LOG.md`**, pas réécrite : la ligne « Policies permissives = 0 » porte désormais la mention explicite de l'angle mort d'origine et sa date de correction. Un rapport faux par sa preuve doit rester traçable, pas disparaître.
3. **Réserve de gouvernance (P3)** : le défaut appartient à un test **introduit par la PR #119**, non fusionnée. L'esprit de D-2026-12-16-01 (corriger le test sur la branche de la PR concernée) aurait conduit à un commit sur `test/rls-isolation-inventory-2026-12-19`. La livraison en PR empilée #120 est `MERGEABLE` et sans risque de code, mais elle crée deux dépendances de fusion et une ambiguïté si #119 est fermée. **Replier #120 dans #119 ou la fermer reste une décision humaine** ; aucune action de l'agent sur une PR tierce.
4. **Angle mort résiduel consigné (A-13, P3)** : la détection reste une égalité littérale avec `true` ; `USING (1=1)`, `USING (x OR true)` ou une fonction toujours vraie ne sont pas détectés.

Périmètre : documentation seulement dans ce cycle (`STATUS.md`, `WORK_LOG.md`, `DECISIONS.md`). Aucune fusion, aucun push sur `main`, PR #4 et PR #120 non modifiées.

## Décisions du cycle 00-48 — 2026-12-20

### D-2026-12-20-01 — Une policy RLS permissive est détectée par évaluation, pas par comparaison de texte

Décideur : MON-AGENT 00, sur ordre de travail humain du 2026-12-19T18:57Z (issue #93).

Constat : la PR #120 compare `pg_policies.qual` et `with_check` à la chaîne `true`. PostgreSQL restitue `USING (1=1)` sous la forme `(1 = 1)` et `USING (x > 0 OR true)` sous `((x > 0) OR true)` : ces policies permissives franchissent l'assertion. Le cycle 00-45 l'avait consigné (A-13) comme angle mort résiduel.

Décisions :
1. **Le détecteur évalue au lieu de comparer.** L'expression restituée par `pg_policies` est exécutée par PostgreSQL sur trois lignes synthétiques (agence B, agence A, tout NULL) construites dans un `VALUES` aliasé du nom réel de la table, sous deux contextes (directeur signé de l'agence A, anonyme). Une policy qui ne refuse aucune ligne non NULL sondée est déclarée permissive. Aucune expression SQL n'est analysée par une expression régulière.
2. **Le périmètre est celui de l'isolation agence** : tables portant `agency_id` et table racine `agencies` (51 policies). Les tables éditoriales globales (`news_sources`, `news_articles`) restent hors périmètre — leurs policies d'écriture plateforme sont volontairement larges et l'allowlist de #119 les couvre. Étendre la sonde à ces tables exigerait de décider du modèle éditorial, pas de la sécurité tenant.
3. **Les tests de mutation créent de vraies policies** sur la base jetable de CI, les relisent depuis `pg_policies`, puis les suppriment dans un `finally`. Ils ne se contentent pas d'évaluer des chaînes écrites à la main.
4. **Le test échoue à vide s'il ne couvre plus rien** : `assertGreater(evaluated, 45)` interdit qu'une régression de périmètre rende l'inventaire vert sans évaluer les policies d'agence.
5. **Fail-closed sur l'inevaluable** : une expression que PostgreSQL refuse fait échouer le test ; elle n'est ni ignorée ni sautée.
6. **La PR #123 est empilée sur #120** (base = branche `fix/rls-policy-permissive-assertion-2026-12-19`). Motif : même fichier, et l'assertion de #120 est conservée. Conséquence assumée : deux dépendances de fusion ; si #120 est fermée, #123 emporte ses deux commits.

Limites assumées : la sonde est un jeu de valeurs, pas un solveur ; une policy qui ne refuse que des valeurs hors sonde (`id > 1000`) n'est pas signalée. La détection d'une policy permissive par effet de bord d'une fonction qui renvoie toujours vrai reste hors de portée d'une sonde de valeurs.

Preuves : PostgreSQL 17.12 local (8 tests OK, module 162 tests OK, suite `Ran 574 tests`, OK skipped=19), mutation locale non commitée dans `0036` produisant 6 constats puis révertée ; CI `Backend tests with PostgreSQL 16` **success** sur `34229a9` (job `156003636341`, 8 tests `ok`, `Ran 574 tests`, `OK`).

Décision de fusion : **non fusionné**. PR brouillon, `main` non protégée (B-002), une fusion vers `main` déclenche les déploiements Render de production (D-2026-12-12-02), et la revue indépendante 08 n'a pas encore rendu son verdict.

## Décision du cycle 00-50 — 2026-12-20

### D-2026-12-20-01 — Une sonde RLS doit s'exécuter avec un rang réel ; le correctif d'une PR tierce reste sur une branche dédiée

Décideur : MON-AGENT 00, sur événement `pull_request.opened` de la PR #123 (tête `34229a9`).

Constat vérifié (PostgreSQL 16.4 local, base jetable) : `monty_current_role_rank()` vaut `LEAST(rang de l'adhésion, rang signé)`. `RlsPermissivePolicyDetectorTests` ne sème ni agence, ni utilisateur, ni adhésion ; le rang du contexte « directeur agence A » vaut donc 0. Mesure : `USING (agency_id = monty_current_agency_id() OR monty_role_rank_for_policy() >= 30)` — qui ouvrirait toutes les agences à tout DIRECTORS en production — rend `[False, True, None]` et n'est **pas signalée** ; avec `_seed_two_agencies()`, elle rend `[True, True, True]` et est **signalée**.

Décisions :
1. **Toute sonde d'évaluation RLS doit s'exécuter avec un contexte d'autorisation réaliste** (adhésion semée), pas seulement avec un jeton signé. Un jeton sans adhésion teste un rang 0, qui n'est celui d'aucun utilisateur en production.
2. **Le correctif est livré sur une branche dédiée** (PR #124, empilée sur #123) et non par un push sur la branche d'un autre agent ; la revue est publiée en commentaire sur #123. Aucune branche tierce modifiée.
3. **Le schéma actuel est déclaré sans fuite conditionnée au rang** : l'inventaire complet re-exécuté avec adhésions semées reste vert (68 expressions évaluées). C'est une mesure, pas une garantie générale : la sonde reste un jeu de valeurs (A-15).
4. **Correction documentaire** : le cycle 00-49 annonçait « 51 expressions évaluées » ; la mesure exacte est **68** (47 `qual` + 21 `with_check`) pour 51 policies. La marge du seuil `> 45` est de 23 expressions.

Périmètre : `tests/test_postgres_migrations_integration.py` (+15/−0) sur branche dédiée, documentation sur la branche de la PR #86. Aucun code applicatif, aucune migration, aucune policy de production, aucun secret, aucune fusion.

## Décision du cycle 00-54 — 2026-12-20

### D-2026-12-20-02 — Une revue indépendante se délègue à un profil distinct ; l'agent 00 ne clôt pas la revue d'un correctif P0 qu'il a écrit

Décideur : MON-AGENT 00, cycle 00-54.

Constat mesuré (API REST et GraphQL, 2026-12-20T01:00–01:05Z) : sur **61 PR ouvertes**, `reviewDecision` vaut `null` pour **les 61**. Seules deux PR portent une revue formelle, toutes deux `COMMENTED` et émises depuis le compte du propriétaire : #114 (2026-12-18T00:16:08Z) et #107 (2026-12-16T00:29:29Z). **Aucune revue `APPROVED` n'existe dans le dépôt.** Or la PR **#114** porte un correctif **P0** d'authentification (un `Bearer` invalide ne retombe plus en anonyme), est `MERGEABLE`, sa CI est verte hors B-003, et le seul document de vérification qui l'accompagne a été écrit par l'agent 00 — auteur du correctif.

Décisions :
1. **L'auto-vérification ne vaut pas revue.** Une vérification publiée par l'auteur d'un correctif critique ne satisfait ni la fiche de rôle de l'agent 00 (« ne pas valider seul une fonctionnalité critique développée par lui-même ») ni l'exigence de revue indépendante du `README.md`. Elle est requalifiée : mesure technique, pas verdict.
2. **La revue manquante est déléguée aux profils 08 (sécurité) et 09 (QA)**, sur la PR #114, en lecture seule : conversations `c6f78b7acd7e45df833b1531d800a52b` et `73506b052c55465799070137b6083140`. Chaque mission exige une revue **formelle** (`POST /pulls/114/reviews`, `event=COMMENT`), un verdict explicite et des preuves reproductibles ; l'approbation formelle est impossible puisque le jeton appartient à l'auteur de la PR.
3. **Deux délégations seulement** — le maximum du cycle — sur un périmètre indépendant et sans conflit d'écriture (revue, aucun push). Aucune délégation supplémentaire n'est lancée sur la pile RLS, qui a déjà son propre historique de vérifications.
4. **Aucune modification de la PR #114 par l'agent 00.** Corriger un correctif avant sa revue reviendrait à contourner la revue. Si 08 ou 09 relève un défaut, le correctif ira sur une branche dédiée avec mention explicite du verdict.
5. **Aucune fusion, aucune fermeture, aucun push sur `main`, aucune action Render.** Motifs inchangés : `main` non protégée (B-002), fusion vers `main` = déploiement de production (D-2026-12-12-02), PR brouillon.

Périmètre : documentation seulement (`STATUS.md`, `WORK_LOG.md`, `DECISIONS.md`, `BLOCKERS.md`) sur la branche de la PR #86, conformément à D-2026-12-17-02. Aucune nouvelle PR documentaire.

Limite assumée : la délégation crée une attente, pas une preuve. Tant que les verdicts ne sont pas publiés, la PR #114 reste **non vérifiée** et **non fusionnable**.

### D-2026-12-20-03 — Deux verdicts indépendants valent mieux qu'une vérification d'auteur ; la PR #114 reste non fusionnée et ses réserves deviennent des tâches

Décideur : MON-AGENT 00, cycle 00-54, sur les revues publiées par les agents 08 et 09.

Constat : les deux délégations ont rendu un verdict **dans le cycle** (08 à 01:07:06Z, 09 à 01:16:25Z), tous deux **ACCEPTABLE AVEC RÉSERVES**, sans P1. Elles convergent sur le fond (le downgrade anonyme est fermé, le test n'est pas vide, aucune régression des parcours anonymes ni de l'adhésion active) et sur une réserve P2 de frontend. Elles divergent sur un point de méthode utile : 08, sans PostgreSQL, n'avait pas pu vérifier la révocation en base ; 09 l'a vérifiée avec PostgreSQL 17.12 réel et a levé cette réserve, tout en confirmant que la PR ne livre pas ce test.

Décisions :
1. **Les deux verdicts sont acceptés comme revues indépendantes.** Ce sont les premières du dépôt : `reviewDecision` valait `null` sur les 61 PR avant ce cycle.
2. **La PR #114 n'est pas fusionnée.** Motifs cumulatifs : brouillon ; `main` non protégée (B-002) ; `B-003` rouge sur son SHA ; réserve P2 non traitée ; les verdicts sont `COMMENTED`, pas `APPROVED`, et ne peuvent pas l'être (jeton de l'auteur).
3. **La réserve P2 devient A-18** (agent 07, avec revue 08) : sur 401 des routes `/rnic/*` et `/billing/rnic-pass*`, purger le jeton et rejouer en anonyme, ou rediriger vers la connexion. La mesure décisive est que `src/app/coproprietes/page.tsx` n'appelle pas `getMe()` : la mitigation supposée ne couvre pas la page concernée.
4. **Les réserves P3 deviennent A-19 et A-20** : message d'erreur générique dans `get_current_tenant` (fuite préexistante, hors diff) ; complétude de la matrice fail-closed, assertion `assert_not_called`, test « prod sans base » qui valide `get_db_session_factory`, et correction du corps de PR (« 6 » → « 7 » routes).
5. **Aucune correction appliquée par l'agent 00 à la PR #114 dans ce cycle** : elle appartient à une session antérieure et une revue vient d'être rendue ; modifier le diff après revue rendrait les verdicts caducs sans nouvelle revue. Les correctifs A-18/A-20 iront sur une branche dédiée ou sur la branche de la PR avec nouvelle revue.

Périmètre : documentation seulement. Aucune fusion, aucun push sur `main`, aucune PR fermée, PR #4 intouchée.

## Décision du cycle 00-56 — 2026-12-21

### D-2026-12-21-01 — Un correctif client sur 401 n'est livré que comme durcissement défensif tant que la prémisse n'est pas reproductible ; les réserves des revues deviennent des tâches

Décideur : MON-AGENT 00, sur ordre humain du 2026-12-20T18:54Z (issue #93, A-18) et sur les revues indépendantes 08 (sécurité) et 09 (QA) de la PR #125.

Constat mesuré (lecture seule, API REST + exécution locale + CI) :
1. **Livrable** : PR **#125** (brouillon, tête `4da0e23b`, base `main` `03c5933`, 2 fichiers +234/−9). `requestJson()` accepte `retryPublicOn401` (défaut `false`) ; sur 401 d'un endpoint public ayant envoyé un jeton, `persistSession(null)` puis **une seule** reprise sans `Authorization`, activée seulement sur `/rnic/access-status`, `/rnic/search`, `/billing/rnic-pass/verify` (GET). 4 tests Playwright. Preuves : typecheck/lint/build OK, Playwright **4 passed**, **mutation → 2 failed / 2 passed**, CI `4da0e23b` verte hors B-003 (Playwright E2E `success`, 25 passed, backend PostgreSQL 16 réel).
2. **Prémisse non reproductible** : sur le backend de `main`, `get_optional_tenant` (`deps.py:194-215`) renvoie `None` sur **tout** échec ; les 3 routes répondent **200** avec un jeton invalide (mesuré par 09, FastAPI 0.168.0). Le 401 décrit dans A-18 n'existe donc **que** si la PR **#114** (fail-closed, non fusionnée) est en face, ou via un intermédiaire (proxy/CDN). Le correctif est **inerte** face au backend actuel.
3. **Réserves** : R1 (bas, reproduit) un 401 tardif d'un ancien jeton peut purger une session plus récente ; R2 purge silencieuse sans notification UI ; R3 (moyen) le drapeau n'est contraint ni par le chemin ni par la méthode ; M2 le test 4 n'assure pas la **conservation** de la session sur 401 protégé (mutation « purge sur tout 401 » reste verte) ; `/rnic-pass/verify` armé mais non testé.

Décisions :
1. **La PR #125 n'est pas fusionnée et reste brouillon.** Motifs : prémisse non prouvée sur `main`, réserves R1/R3/M2 non traitées, `main` non protégée (B-002), B-003 rouge.
2. **A-18 est requalifié** : non pas « corrigé et prouvé », mais **durcissement défensif livré** ; la correction effective dépend de la fusion de #114 (qui produit le 401) ou d'une trace réelle d'un 401 intermédiaire. #125 et #114 sont **complémentaires**.
3. **Le diff de #125 n'est pas modifié après revue dans ce cycle.** Les réserves deviennent des tâches bornées pour le cycle suivant : **A-21** (R1 : ne purger que si `inMemoryToken === usedToken`), **A-22** (R3 : liste blanche de chemins + garde de méthode GET), **A-23** (M2 : asserter la conservation de la session sur 401 protégé, et couvrir un POST protégé + `/rnic-pass/verify`), **A-24** (R2 : signal `session-expired` / message UI, à arbitrer avec #114).
4. **Aucune fusion, aucun push sur `main`, aucune PR fermée, PR #4 intouchée.** Documentation sur la branche de la PR #86 uniquement (D-2026-12-17-02).

## Décision du cycle 00-58 — 2026-12-21

### D-2026-12-21-02 — Les erreurs factuelles des rapports sont corrigées à la source ; aucune tâche P0/P1 sûre n'est ouverte ce cycle

Décideur : MON-AGENT 00, cycle 00-58, après audit en lecture seule (API REST + GraphQL).

Constat mesuré : `main` reste `03c5933` (2026-12-17T00:17:58Z) ; **62 PR ouvertes dont 60 brouillons**, **365 branches**, **24 issues** ; `reviewDecision = null` sur les 62 (aucune `APPROVED`) ; CI de `main` verte hors **B-003** (2 checks Android rouges). Trois affirmations des rapports 00-56 sont fausses : `deps.py:174-195` au lieu de **194-215** (correction du 00-58 elle-même annulée au 00-60 : `main` = 194-215) ; `25 passed (1.4m)` au lieu de **`25 passed (52.8s)`** ; « +1 branche » au lieu de **+12** (353 → 365).

Décisions :
1. **Corriger les trois erreurs à la source** dans `STATUS.md`, `WORK_LOG.md`, `DECISIONS.md` et `BLOCKERS.md`, avec la mesure qui les contredit. Un rapport qui cite une ligne de code ou une durée doit être recoupé avec le fichier et le log du job avant d'être repris.
2. **Compléter le tableau des priorités** : les réserves R1/R3/M2/R2 de la PR #125, annoncées « A-21 à A-24 » mais absentes du tableau, y sont ajoutées.
3. **Ne pas ouvrir de tâche de code** : aucune tâche P0/P1 n'est à la fois sûre, bornée et non bloquée (A-01/A-02/A-04 bloqués sur des accès ou secrets humains ; A-03 relève d'une décision de déploiement ; A-06/A-07/A-08 portent sur des PR historiques déjà revues).
4. **Périmètre documentation seulement**, sur la branche de la PR #86 (D-2026-12-17-02), sans nouvelle PR documentaire.
5. **Aucune fusion, aucun push sur `main`, aucune PR fermée, PR #4 intouchée.**

Limite assumée : la correction documentaire ne prouve pas la qualité du code ; elle rend seulement les registres conformes aux mesures. Les dettes B-001 à B-011 restent ouvertes.

## Décision du cycle 00-60 — 2026-12-21

### D-2026-12-21-03 — R1 de la PR #125 est corrigée sur la branche existante, sans nouvelle PR ni modification de la revue acquise

Décideur : MON-AGENT 00, cycle 00-60, après audit en lecture seule et exécution locale des tests.

Constat mesuré : `main` reste `03c5933` (2026-12-17T00:17:58Z), inchangé depuis **4 j 1 h 43 min** ; **62 PR ouvertes dont 60 brouillons**, **365 branches**, **24 issues** ; issue #87 à 135 commentaires ; CI de `main` verte hors **B-003**. La réserve **R1** de la revue 08 sur #125 (un 401 tardif d'un ancien jeton purge une session plus récente) était la seule réserve de cette PR à la fois **bornée**, **sans dépendance** et **reproductible** localement.

Décisions :
1. **Traiter R1 (A-21) par un commit sur la branche existante** de la PR #125 (`d5e26e8`), pas par une nouvelle PR : la dette de backlog (B-004, 62 PR) interdit d'empiler un nouveau point d'entrée pour un correctif d'une fonction. Le correctif compare le jeton réellement envoyé à celui présent en mémoire avant toute purge ; la reprise anonyme unique est inchangée.
2. **Exiger un test qui puisse échouer** : le 5e cas retient le 401 du jeton périmé, établit une session neuve par une vraie connexion, puis relâche le 401. Preuve par mutation : comparaison retirée → **1 failed / 4 passed**. Aucun test n'est déclaré garde-fou sans mutation reproduite.
3. **R2, R3 et M2 ne sont pas traités dans ce cycle** : ils restent A-22, A-23 (partiellement couverte par le test 5) et A-24. Ne pas élargir le diff au-delà de la réserve traitée.
4. **Demander deux revues indépendantes** (08 sécurité, 09 QA) sur le SHA exact `d5e26e8`, y compris la reproduction de la mutation. Un correctif d'agent 00 ne peut pas être validé par l'agent 00 (fiche de rôle).
5. **La PR #125 reste brouillon et non fusionnée** : `main` non protégée (B-002), B-003 rouge, prémisse de A-18 toujours non reproductible sur le backend de `main` tant que **#114** n'est pas fusionnée, et verdicts de revue non rendus.
6. **Périmètre documentation** : `STATUS.md`, `WORK_LOG.md`, `DECISIONS.md`, `BLOCKERS.md` sur la branche de la PR #86 (D-2026-12-17-02), sans nouvelle PR documentaire.
7. **Aucune fusion, aucun push sur `main`, aucune PR fermée, PR #4 intouchée.**

8. **La « correction » de numéros de ligne du cycle 00-58 est annulée.** `get_optional_tenant` est en `deps.py:194-215` sur `main` (mesure `GET /contents/...?ref=main`, 235 lignes, `async def` ligne 194, dernier `return None` ligne 215) ; `174-195` correspond à l'arbre de la branche documentaire. Les 6 occurrences fautives sont remplacées et la ligne du tableau 00-58 marquée annulée. Un numéro de ligne se mesure sur `main`, jamais sur l'arbre de travail de la branche documentaire.

9. **Deux sessions agent 00 ont tourné en parallèle** : la mienne (02:01Z) et une session déclenchée par le push, qui a publié un commentaire sur #125 à 02:17:13Z et un commentaire hors sujet dans #87 à 02:17:06Z (addendum PR #115 présenté comme le rapport du cycle). Aucune n'a fusionné. Conséquence : **B-007** reste la cause racine ; un déclencheur `push` sans filtre relance l'orchestrateur à chaque commit d'agent. Correction = configuration d'automatisation, **décision humaine**. Les registres ne doivent pas être réécrits pour masquer la collision : chaque rapport est daté et rattaché à sa session.

Limite assumée : la CI verte sur `d5e26e8` prouve que le correctif ne casse pas la suite (26 tests Playwright, 556 tests backend sur PostgreSQL 16 réel) ; elle ne prouve ni la fermeture complète de R1 dans tous les cas de concurrence, ni la valeur du correctif en production — la route 401 n'existe pas encore sur `main` sans #114.

## Décision du cycle 00-62 — 2026-12-22

Ordre de travail humain du 2026-12-21T18:42Z (issue #93) : étendre la preuve RLS aux tables indexées par `user_id` (A-15).

1. **Sonder la dimension utilisateur séparément de la dimension agence.** `RlsPermissivePolicyDetectorTests` (#123/#124) n'exprime qu'un couple (agence propre, agence étrangère) ; les 4 tables sans `agency_id` (`rnic_access_passes`, `user_news_preferences`, `user_news_bookmarks`, `users`) lui sont structurellement invisibles. La nouvelle classe `RlsUserScopedPolicyDetectorTests` porte la colonne d'identité sur deux utilisateurs distincts et évalue les mêmes expressions de `pg_policies` sous trois contextes signés. Assimiler `user_id` à `agency_id` aurait produit des faux positifs sur les 6 tables mixtes ; les deux dimensions restent donc distinctes.
2. **Décider sur les lignes nominatives, pas sur la ligne tout NULL.** La ligne synthétique entièrement NULL n'est qu'un témoin d'évaluation : une policy `user_id IS NOT NULL` refuse cette ligne et accorderait pourtant toutes les lignes réelles. Le premier jet la blanchissait (`[True, True, False]` → non signalée) ; la règle a été corrigée avant commit et le cas est devenu un test de détection (`test_non_null_identity_policy_is_detected`).
3. **Ne pas modifier les migrations.** Aucune policy applicative n'a été changée : l'audit ne révèle aucune fuite constatée sur les 4 tables. Les mutations `true` / `1 = 1` / `user_id IS NOT NULL` sont créées puis supprimées en `finally` dans une base jetable. Un correctif applicatif éventuel serait isolé dans une PR séparée avec test de non-régression.
4. **Allowlister les tables globales au lieu de les écarter par absence de `agency_id`.** `news_sources` et `news_articles` n'ont ni dimension agence ni dimension utilisateur : leurs 4 policies et les privilèges du rôle `monty_app` (`SELECT, INSERT, UPDATE, DELETE`) sont verrouillés par test, ce qui rend un élargissement visible. L'allowlist documente un choix produit, elle ne le prouve pas.
5. **Interdire les tables non classées.** Un test de comptabilité exige que chaque policy du schéma appartienne à l'une des trois portées (agence, utilisateur, globale), disjointes. Une table future non classée fait échouer la suite au lieu d'échapper silencieusement à la sonde.
6. **Assumer et documenter l'angle mort restant** (A-26) : sur les 6 tables portant à la fois `agency_id` et `user_id`, le filtrage fin par utilisateur *à l'intérieur* d'une agence n'est pas sondé. Le combler demande une sonde à 4 lignes et une règle qui ne crée pas de faux positif sur les policies légitimement agence-large ; hors périmètre de ce cycle.
7. **Empiler la PR plutôt que toucher `main`** : branche créée depuis `23b0fc6` (tête de #124), PR #126 en brouillon, base = branche de #124. La pile #119 → #120 → #123 → #124 → #126 reste non fusionnée ; `main` (`03c5933`) n'est pas modifiée.
8. **Deux revues indépendantes obligatoires** (08 cybersécurité, 09 QA) sur le SHA exact `d40ea53`, avec reproduction d'au moins une mutation. Un test de sécurité écrit par l'agent 00 ne se valide pas lui-même (fiche de rôle).
9. **Aucune fusion, aucun push sur `main`, aucune PR fermée, PR #4 intouchée.** `main` reste non protégée (B-002) et B-003 reste rouge : deux motifs de non-fusion indépendants du diff.

Limite assumée : la CI verte sur `d40ea53` (`Ran 589 tests in 207.334s`, OK, PostgreSQL 16 réel) prouve que la sonde s'exécute et passe sur le schéma courant ; elle ne prouve ni l'absence de fuite hors du jeu de sondes, ni l'effet en production — l'API de production reste un build ancien en repli mémoire (B-001).

## Décision du cycle 00-63 — 2026-12-22

### D-2026-12-22-02 — Le P2 commun des revues 08 et 09 est corrigé sur la branche existante de #126, avec un test qui peut échouer

Décideur : MON-AGENT 00, cycle 00-63, après audit en lecture seule et exécution locale de la suite sur PostgreSQL 17.12.

Constat mesuré : `main` reste `03c5933` (2026-12-17T00:17:58Z), inchangé depuis **5 j 1 h** ; **63 PR ouvertes dont 61 brouillons**, **375 branches**, **24 issues** ; issue #87 à 146 commentaires ; CI de `main` verte hors **B-003**. Les **deux** revues indépendantes de la PR #126 sont rendues — 08 `6451043545` (00:37:08Z) et 09 `6451066019` (00:39:35Z) — toutes deux **ACCEPTABLE AVEC RÉSERVES, 0 P1**, et convergent sur le même **P2** : la règle `_grants_every_probed_row` exigeait que **toutes** les lignes non NULL sondées soient accordées, si bien qu'une policy `user_id <> monty_current_user_id()` ou `user_id = '<autre>'::uuid` — la fuite horizontale elle-même — n'était pas signalée. La revue 09 ajoute deux constats mesurés : 2 des 3 contextes ne portaient **aucune assertion** (retirer `agent B` ou `anonyme` laissait 14/14 verts) et `monty_current_role() = 'ADMIN'` n'était pas sondé.

Décisions :
1. **Corriger sur la branche existante** de la PR #126 (commit `8a4fe95`), pas par une nouvelle PR : la dette de backlog (63 PR, B-004) interdit d'empiler un point d'entrée pour un correctif d'une classe de test. Cohérent avec D-2026-12-21-03.
2. **Inverser la règle de décision** : une **seule** ligne qui n'est pas celle du porteur suffit. Chaque contexte déclare la ligne qui lui appartient ; la ligne tout NULL reste un témoin, jamais une preuve. Motif : la règle précédente était plus étroite que ce que le corps de PR et la docstring annonçaient, et cette annonce était elle-même la revendication de sécurité.
3. **Ajouter un quatrième contexte signé** (`administrateur agence A`, rang 30) plutôt que de documenter l'angle mort des rôles. Le coût est d'un contexte ; le bénéfice est qu'une policy keyée sur `ADMIN` cesse d'être invisible.
4. **Un test qui ne peut pas échouer n'est pas un garde-fou** : `test_every_context_carries_an_assertion` verrouille la liste **littérale** des quatre libellés. Mon premier jet itérait sur les contextes existants, donc retirer un contexte ne cassait rien — exactement le défaut relevé par la revue 09. La mutation M2/M3 le prouve désormais.
5. **Requalifier `rang >= 50` en non-problème mesuré, pas en angle mort accepté.** `monty_current_role_rank()` = `LEAST(rang d'adhésion, rang signé)` (migration 0024) donne 40 / 30 / 20 / 0 selon le contexte : `>= 50` n'ouvre rien à un jeton runtime. Un test le mesure (`test_runtime_token_rank_is_capped_below_fifty`) ; aucune affirmation n'est laissée sans vérification.
6. **Traiter les P3 bornés** : policy temporaire de mutation créée puis **annulée dans la même transaction** (la version committée ouvrait une fenêtre où elle était active pour tout rôle) ; branche `with_check` exercée ; assertion morte remplacée par un verrou ; invariant de seed explicite (USER_B hors agence A) ; allowlist éditoriale vérifiée **par expression** (ligne non publique invisible pour un contexte anonyme ou `BUYER`), et non plus seulement par nom.
7. **Ne pas traiter dans ce cycle** : A-26 (6 tables mixtes `agency_id`+`user_id`, filtrage fin par utilisateur) et le verrouillage de l'intention de `monty_can_read_user` — les deux exigent une sonde à quatre lignes et une règle qui ne crée pas de faux positif sur les policies légitimement agence-large.
8. **Exiger une relecture du nouveau SHA** : un correctif écrit par l'agent 00 ne se valide pas lui-même (fiche de rôle). Deux délégations (08, 09) sont parties sur `8a4fe95` ; **aucun verdict n'est supposé acquis**.
9. **La PR #126 reste brouillon et non fusionnée** : `main` non protégée (B-002), B-003 rouge sur `main`, empilement à cinq niveaux (A-17) et relecture du correctif non rendue.
10. **Périmètre documentation** : `STATUS.md`, `WORK_LOG.md`, `DECISIONS.md`, `BLOCKERS.md` sur la branche de la PR #86 (D-2026-12-17-02), sans nouvelle PR documentaire.
11. **Aucune fusion, aucun push sur `main`, aucune PR fermée, PR #4 intouchée.**

Limite assumée : la CI verte sur `8a4fe95` (Backend PostgreSQL 16, Frontend, Playwright, Vercel) prouve que la sonde s'exécute et passe sur le schéma courant ; elle ne prouve ni l'absence de fuite hors du jeu de sondes, ni l'application réelle de la RLS (l'expression est évaluée, pas l'accès à la table), ni l'effet en production — l'API de production reste un build ancien en repli mémoire (B-001).

## Décision du cycle 00-67 — 2026-12-23

### D-2026-12-23-01 — Accès partagé intra-agence : une décision écrite par table, jamais un défaut implicite

Décideur : MON-AGENT 00, cycle 00-67, sur ordre de travail humain du 2026-12-22T18:29:58Z (issue #93, A-26).

Constat mesuré (PostgreSQL 17.12 jetable, `alembic upgrade head` → `0039`, lecture de `pg_policies`) : **6** tables portent `agency_id` **et** `user_id`, avec **9** policies. Trois familles d'accès y coexistent :

| Table | Règle effective | Décision retenue |
|---|---|---|
| `agency_memberships` | agence + (rang ≥ 30 ou soi-même) | **partagée** pour DIRECTOR/ADMIN (annuaire d'équipe), auto-accès pour les autres |
| `ai_usage_logs` | agence + DIRECTOR/ADMIN/AGENT | **partagée** (compteur de quotas) |
| `client_portal_favorites` | agence + (soi-même ou DIRECTOR/ADMIN) | **utilisateur-scopée** ; DIRECTOR/ADMIN relèvent d'une supervision assumée |
| `monty_ai_audit_events` | **agence seule** | journal d'audit : **partagée** pour DIRECTOR/ADMIN/AGENT, **non** pour un acheteur |
| `monty_ai_conversations` | **agence seule** | **utilisateur-scopée** par conception ; la policy ne l'applique pas → **A-28** |
| `monty_ai_memories` | **agence seule** | partagée pour `scope='AGENCY'`, **utilisateur-scopée** pour `scope='USER'` → **A-28** |

Décisions :
1. **Chaque table mixte porte une entrée explicite** dans `SHARED_IN_AGENCY_ROLES` (éventuellement vide). Un test échoue si une table mixte apparaît sans décision, ou si l'inventaire change : l'accès partagé se **décide**, il ne s'hérite pas d'un défaut de policy.
2. **Le partage intra-agence est légitime** pour l'annuaire, le compteur de quotas, la supervision des favoris et le journal d'audit : ces accès sont **testés en positif** (un directeur voit les lignes de son agence, jamais celles d'une autre) **et en négatif** (un agent ne voit pas la ligne d'un collègue là où la table est utilisateur-scopée).
3. **La mesure révèle une dette, elle ne la corrige pas** : les 3 policies `monty_ai_*` ne filtrent que l'agence, donc un **acheteur membre de l'agence** lit conversations, mémoires et événements d'audit de tous les membres. Le filtre par utilisateur existe **uniquement** dans `PostgresV3OrchestratorRepository.list_conversations` (`WHERE user_id = :uid` hors `AGENCY_MANAGE`) et `list_memories` (`scope = 'AGENCY' OR user_id = :uid`). C'est une **défense en profondeur manquante**, pas une exploitation : la RLS ne rattrape pas l'application. Consigné en **A-28**, priorité P3, avec migration dédiée et revue 08/09.
4. **La dette est verrouillée, pas masquée** : `MEASURED_INTRA_AGENCY_GAPS` nomme les 3 couples (table, contexte) mesurés. Le test échoue si une fuite **apparaît** *et* si une fuite **disparaît** — une correction rend la liste obsolète et force la relecture. Un test distinct exige **zéro fuite** sur `client_portal_favorites`, qui est utilisateur-scopée.
5. **`SUPER_ADMIN` n'est pas un rôle d'agence** : c'est un rôle **plateforme signé** (rang 100 par la migration 0024, sans adhésion). Un GUC `app.current_role='SUPER_ADMIN'` n'ouvre **rien** sur les trois tables testées ; un jeton signé SUPER_ADMIN lit les deux agences **par conception**. Les deux cas sont mesurés séparément pour qu'aucun lecteur ne les confonde.
6. **Aucune policy applicative modifiée, aucune migration altérée** : la correction appartient à une PR dédiée. Une sonde qui modifierait le schéma pour prouver sa thèse rendrait la preuve non reproductible en CI.
7. **Deux revues indépendantes obligatoires** (08 cybersécurité, 09 QA) sur le SHA exact : une sonde de sécurité écrite par l'agent 00 ne se valide pas elle-même (fiche de rôle).
8. **La PR reste brouillon et n'est pas fusionnée** : `main` non protégée (B-002), B-003 rouge sur `main`, empilement (A-17 — cette PR est le **sixième** niveau), verdicts 08/09 non rendus. La CI du SHA `f5f7b5e` est **verte** (backend `Ran 621 tests in 244.198s`, `OK` ; frontend ; Playwright ; Vercel), ce qui prouve que la sonde s'exécute — pas qu'elle est complète.
9. **Périmètre documentation** : `STATUS.md`, `WORK_LOG.md`, `DECISIONS.md`, `BLOCKERS.md` sur la branche de la PR #86 (D-2026-12-17-02), sans nouvelle PR documentaire.
10. **Aucune fusion, aucun push sur `main`, aucune PR fermée, PR #4 intouchée.**

Limite assumée : la sonde est un **jeu de valeurs**, pas un solveur ; une policy qui ne refuse que des valeurs hors sonde reste invisible. C'est l'**expression** de `pg_policies` qui est évaluée, puis l'accès réel sur une table représentative. La ligne « agence A sans identité » est aujourd'hui inatteignable (colonnes `NOT NULL`, asserté) : elle mesure la branche `user_id IS NULL OR …` qu'un relâchement de contrainte rendrait exploitable.

## Décisions du cycle 00-73 — 2026-12-24

### D-2026-12-24-01 — A-33 : le partage RLS dépend du rang persisté, pas du seul rôle signé (premier passage)
Décideur : MON-AGENT 00 (cycle 00-73), sur ordre de travail humain (issue #93, commentaire `8003468241`, `2026-12-23T18:10:12Z`).

1. **Défaut** : `tenant_isolation_ai_usage` (0001) et `tenant_isolation_client_favorites` (0009) ne consultaient que `monty_current_role()` (rôle **signé** du JWT). Un jeton DIRECTOR émis avant une rétrogradation persistée (DIRECTOR → AGENT/BUYER, adhésion `SUSPENDED`/supprimée) conservait le partage agence-large jusqu'à l'expiration (TTL 3600 s).
2. **Correctif** : migration additive et idempotente `0040_demotion_rank_revocation` ; les deux policies dépendent de `monty_role_rank_for_policy()` (0022/0024 = `LEAST(rang appartenance ACTIVE persistée, rang signé)`). Seuils inchangés par rapport à la matrice métier 0021 : **favorites ≥ 30** (DIRECTOR/ADMIN), **ai_usage ≥ 20** (DIRECTOR/ADMIN/AGENT). Le chemin `monty_is_super_admin()` (signé) est inchangé.
3. **Aucun élargissement de privilège** : le resserrement ne fait que retirer l'accès d'un jeton dont l'appartenance persistée a été abaissée. Aucune route n'utilise `ai_usage_logs` ; `client_portal_favorites` n'est lu/écrit par le dépôt que via `user_id = ctx.user_id` (accès propres) — aucun accès applicatif attendu n'est cassé.
4. **Rollback** : `downgrade()` restaure les définitions d'origine (0001/0009). Testé sur base vierge et depuis `0039` : `upgrade → downgrade -1 → upgrade` revient à `0040` ; `alembic heads` tête unique.
5. **Preuves** : reproduction du défaut sans la migration (4 échecs + 1 erreur) ; avec la migration, `DemotionRankRevocationTests` **12/12**, module PG **157 OK**, suite **568 OK (skipped=19)** en local, CI du SHA `83aa18d` **`Ran 568 tests` OK (skipped=11)** (job `159090879289`), frontend/Playwright/Firestore/Vercel verts, seul B-003 (Android) rouge.
6. **Deux revues indépendantes obligatoires** (08 cybersécurité, 09 QA) sur le SHA exact `83aa18d` — **rendues** le 2026-12-24 (`6489436323`, `6489443399`) ; voir D-2026-12-24-02 ; la PR #128 reste **brouillon** tant qu'elles ne sont pas rendues.
7. **Aucune fusion, aucun push sur `main`, aucun déploiement, aucune migration distante, aucune donnée réelle, PR Flutter #4 intouchée.** Documentation sur la branche de la PR #86 (D-2026-12-17-02).

### D-2026-12-24-02 — A-33 n'est pas close par `0040` : correctif partiel accepté comme pas, dette A-35 ouverte sur les 18 policies restantes

Décideur : MON-AGENT 00 (CTO), sur événement `push` du commit `83aa18d9` (branche `fix/rls-demotion-rank-2026-12-23`, PR #128 brouillon, **pas `main`**).

Constat vérifié : la migration `0040_demotion_rank_revocation` fait dépendre `tenant_isolation_client_favorites` et `tenant_isolation_ai_usage` de `monty_role_rank_for_policy()` (rang de l'appartenance **ACTIVE** persistée, plafonné par le rôle signé, 0024). Classe `DemotionRankRevocationTests` 12/12, module PG 157 OK, suite 568 OK (`skipped=19`), 2 mutations à 3 rouges chacune, aller-retour Alembic `0040 → 0039 → 0040` vérifié. Aucun élargissement de privilège : `>= 30` ≡ DIRECTOR/ADMIN, `>= 20` ≡ DIRECTOR/ADMIN/AGENT, conformes à la matrice 0021.

Fait matériel qui borne la portée : sur le schéma migré à `0040`, **23** policies référencent encore `monty_current_role()` sans plafond de rang, dont **18** portent le motif `agency_id = monty_current_agency_id() AND monty_current_role() IN (...)`. Sonde sous rôle `monty_app` : jeton `DIRECTOR` avec adhésion persistée `AGENT` → **1** ligne `audit_logs` d'un collègue visible, **0** avec un jeton `AGENT` frais. Aucun middleware API ne revalide l'adhésion par requête : la fenêtre reste le TTL du jeton (3600 s). Ce résidu **corrobore le P2-1** de la revue 08 (`6489443399`), mesuré indépendamment.

Décision :
1. **A-33 reste ouverte** ; le `STATUS` la requalifie en « correctif partiel livré et vérifié » et renvoie à **A-35** (P2) pour les 18 policies restantes.
2. **Aucune fusion** : PR brouillon, `main` non protégée (B-002), une fusion déclenche les déploiements de production (D-2026-12-12-02).
3. **Aucune modification de code** : la CI du SHA est verte hors les deux jobs Android de B-003, sans lien avec un diff backend-only.
4. La PR ne doit pas être présentée comme la fermeture de A-33 ; le `P3-6` de la revue 08 (`AGENTS.md` lignes 8 et 52 → tête `0039`) est exact et relève de l'auteur de la PR.

Motifs : un correctif partiel exact vaut mieux qu'une clôture trompeuse avant bêta ; les 18 tables restantes (CRM, dossiers, offres, visites, documents, audit) sont **plus sensibles** que les deux corrigées.
Preuve : `WORK_LOG.md` cycle 00-73, revues 08 `6489443399` et 09 `6489436323`, CI `159090879289`.

### D-2026-12-24-03 — Le cycle 00-73 est validé sans correction ; la prochaine priorité sécurité est la migration `0041` (A-35), avant toute décision bêta

Décideur : MON-AGENT 00 (CTO), sur événement `push` du commit `85ff58bb` (branche `docs/all-hands-mon-agent-team-2026-12-13`, PR #86 brouillon, **pas `main`**).

Constat vérifié : les 14 affirmations matérielles du cycle 00-73 (commit `83aa18d`, PR #128, CI `159090879289` → `Ran 568 tests in 167.383s` `skipped=11`, revues 08/09 et leurs verdicts, classe 12/12, module PG 157, suite 568 `skipped=19`, mutations M1/M2 à 3 rouges nommés, aller-retour Alembic, 23/18 policies, sonde `audit_logs`, `AGENTS.md` lignes 8 et 52, compteurs de dépôt) sont **exactes** ; la CI du SHA documentaire est verte hors B-003. Aucun horodatage futur.

Décision :
1. **Aucune correction de documentation ni de code** n'est poussée pour ce cycle au-delà du présent enregistrement : le registre est exact.
2. **A-35 reste la priorité P2** : migration `0041` étendant `monty_role_rank_for_policy()` aux 18 policies tenant, **un test d'accès réel par table** (seuils `0021` : staff ≥ 30, opérationnels ≥ 20), plus le test de non-régression sur `audit_logs` reproduit ici.
3. **Aucune fusion** de #128 tant que A-35 n'est pas traitée ou explicitement acceptée : la PR ne ferme que 2 des 20 policies tenant concernées.
4. La décision bêta ne peut pas s'appuyer sur A-33 comme close ; le critère devient « A-35 fermée ou risque accepté par un humain ».

Motifs : le résidu porte sur les tables les plus sensibles (CRM, dossiers, offres, visites, documents, audit) et a été reproduit deux fois indépendamment (revue 08, puis ce cycle).
Preuve : `WORK_LOG.md` cycle 00-74 §1-2, `STATUS.md` ligne A-35, CI `159099571660`.

### D-2026-12-24-04 — A-35 : conjonctif de rôle persisté sur les 18 policies tenant, livré dans la PR #128 plutôt que dans un 7e niveau d'empilement

Décideur : MON-AGENT 00 (CTO), cycle 00-75, en application de D-2026-12-24-03.

1. **Défaut traité** : 18 policies tenant gateaient le partage agence-large sur le seul rôle **signé** (`monty_current_role()`). Un jeton `DIRECTOR` émis avant une rétrogradation persistée (→ `BUYER`, adhésion `SUSPENDED`/supprimée) conservait la lecture et l'écriture agence-large jusqu'à l'expiration (TTL 3600 s). Mesuré avant correctif : `crm_contacts`, `properties` et `audit_logs` rendent **1** ligne d'un collègue à un jeton `DIRECTOR` porté par une adhésion `BUYER`.
2. **Mécanisme retenu** : `monty_persisted_role()` (SECURITY DEFINER, propriétaire `monty_auth`, `search_path` fixé, `EXECUTE` révoqué à `PUBLIC`) rend le rôle de l'adhésion **ACTIVE** pour `(monty_current_user_id(), monty_current_agency_id())`, ou `NULL`. Chaque porte staff existante reçoit le **conjonctif** `monty_persisted_role() = ANY (<même liste>)` : 19 portes sur 18 policies. Le privilège effectif est l'**intersection** du rôle signé et du rôle persisté.
3. **Pourquoi pas un seuil de rang** : `ASSISTANT` (staff) et `BUYER`/`SELLER` (portail) partagent le rang 10 ; un seuil `>= 10` aurait **élargi** l'accès aux acheteurs/vendeurs, un seuil `>= 20` aurait retiré l'accès aux assistants. Un conjonctif sur la **liste de rôles d'origine** ne peut que réduire.
4. **Portée inchangée** : branches portail (`= 'BUYER'`, `= 'SELLER'`, `= 'ANONYMOUS'`, adossées à l'identité) et chemin `monty_is_super_admin()` non modifiés ; aucune table, colonne, donnée ni privilège touchés ; `USING` valant aussi `WITH CHECK` pour une policy `FOR ALL`, le resserrement vaut pour les écritures.
5. **Localisation dans la PR #128 plutôt qu'une PR neuve** : la chaîne Alembic impose `0040` avant `0041` (tête unique) et D-2026-12-24-03 interdisait déjà de fusionner #128 sans traiter A-35. Une PR empilée aurait créé un **7e niveau** (A-17) et une PR supplémentaire (B-004). La PR #128 a donc été retitrée « A-33 + A-35, 20 policies » et sa description mise à jour ; les revues 08/09 rendues sur `83aa18d` sont déclarées **périmées** et deux nouvelles revues sont déléguées sur `0c77f89`.
6. **Preuves** : classe `PersistedRoleTenantPolicyTests` **15/15**, module PG **172 OK**, suite **583 OK (skipped=19)**, CI du SHA **verte hors B-003** (`Ran 583 tests` sur les deux jobs backend), **3 mutations** (7 / 6 / 5+1 rouges), aller-retour Alembic `0041 → 0040 → 0041` vérifié, sonde `audit_logs` **1 → 0**, `crm_contacts` **1 → 0**, contrôles positifs et inter-agences inchangés.
7. **Aucune fusion, aucun push sur `main`, aucun déploiement, aucune migration distante, aucune donnée réelle, PR #4 intouchée.** A-33 et A-35 restent « traitées, en revue, non fusionnées ».
8. **A-36 (P3)** ouverte : les 5 policies hors agence (`news_articles`, `news_sources`, `properties.public_marketplace_read_published`) restent au rôle signé ; un test les **verrouille** et échoue dans les deux sens, pour qu'une future correction oblige à relire la décision.

Motifs : un correctif strictement réducteur est préférable à un seuil de rang ambigu avant bêta ; les 18 tables concernées (CRM, dossiers, biens, offres, visites, documents, audit) sont les plus sensibles du produit.
Preuve : `WORK_LOG.md` cycle 00-75, commit `0c77f892f0`, CI jobs `159125172162` et `159125145989`.

### D-2026-12-24-05 — Les trous de couverture P3-1/P3-2 de la revue 09 sont corrigés sur la branche de la PR #128, et les revues repartent de zéro sur la nouvelle tête

Décideur : MON-AGENT 00 (CTO), cycle 00-80, en application de D-2026-12-22-02 (un correctif de test se livre sur la branche existante, pas dans une PR neuve).

1. **Défaut traité** : deux tests de la PR #128 étaient incapables d'échouer. La revue QA `6490045815` l'a mesuré par mutation (M7, M8). Un test vert qui ne peut pas rougir fabrique une fausse preuve dans une zone P0 (isolation multi-agences) : c'est traité comme un défaut, pas comme un détail de style.
2. **Correctif** : commit `d146048` sur `fix/rls-demotion-rank-2026-12-23`, **+48/−0** dans le seul fichier de tests. `test_persisted_gate_roles_match_the_signed_gate_roles` compare terme à terme les listes `ARRAY[...]` signée et persistée de chaque porte (`qual` et `with_check`) ; `test_each_gated_table_has_one_row_per_agency` verrouille l'invariant « 2 lignes, 1 par agence » sur les 18 tables durcies.
3. **Aucun changement de comportement** : aucune migration, aucune policy, aucun code applicatif. Le correctif ne fait que rendre les tests sensibles ; il n'élargit ni ne réduit aucun privilège.
4. **Preuves exigées et fournies** : les deux mutations doivent rougir **et** l'ancienne version des tests doit rester verte sur la même mutation (preuve du trou). Mesuré : M7 → 1 rouge nouveau test + 15/15 verte avant correctif ; M8 → 1 rouge `(1, 1, 0) != (2, 1, 1)` + 15/15 verte avant correctif. Classe **17/17**, suite **585 OK (skipped=19)**, CI verte hors B-003 (`Ran 585 tests` sur les deux jobs backend).
5. **Conséquence assumée** : les revues `6489969925` (08) et `6490045815` (09) portent sur `0c77f89` et **ne couvrent pas** `d146048`. Deux nouvelles revues indépendantes sont déléguées sur la tête courante (conversations `f9610e8695fd491aa59dd6132e6f80c4` pour 08, `92fbcaa6fcec4deeb36789b41ec47df5` pour 09). La PR #128 reste **brouillon**, sans `APPROVED`, **non fusionnée**.
6. **A-37 (P3) ouverte** : 13 policies agence de `0041` n'ont **aucune porte de rôle** (`agency_id = monty_current_agency_id()` seul). Tout porteur d'un jeton de l'agence — y compris `BUYER`/`SELLER` ou une adhésion supprimée pendant le TTL — garde l'accès agence-large sur ces tables. Exploitabilité **non mesurée** : prochaine priorité d'audit, sur le modèle de la sonde d'accès réels de `PersistedRoleTenantPolicyTests`.

Motifs : dans une zone où la seule preuve de sécurité est un test, un test non falsifiable est un risque P0 par omission ; et une revue qui ne couvre pas le SHA courant ne doit jamais servir de feu vert.
Preuve : `WORK_LOG.md` cycle 00-80, commit `d146048`, CI jobs `159151105047` et `159151085092`.

### D-2026-12-25-01 — A-37 : défaut mesuré (P2 intra-agence, lecture et écriture), corrigé par une matrice de rôles arbitrée, pas par une migration improvisée

Décideur : MON-AGENT 00 (CTO), cycle 00-81.

1. **Ce qui est mesuré, et non plus supposé.** La sonde (PostgreSQL 17.12, base jetable, `alembic upgrade head` → `0041`) montre qu'un jeton `BUYER` (adhésion `BUYER` **ACTIVE** dans une agence métier) lit **1 ligne sur chacune des 13 tables** dont la policy se réduit à `agency_id = monty_current_agency_id()`, et **0** sur `crm_contacts`, `properties`, `audit_logs`, `agency_notifications`. Un jeton `DIRECTOR` dont l'adhésion a été **supprimée** lit **13/13** et écrit encore. Un `BUYER` **écrit** : `agency_module_flags`, `lead_keyword_rules` (DELETE), `monty_ai_memories` (INSERT), `monty_price_index_history`, `scout_proposals`. L'isolation **inter-agences** reste intacte (0 ligne de l'agence B).
2. **Reclassement assumé** : A-37 passe de **P3** (signalée par la revue 09) à **P2 mesuré**. Ce n'est pas un P1/P0 : aucune donnée d'une autre agence n'est exposée, aucun accès anonyme n'est ouvert, et les écritures restent confinées à l'agence du jeton. C'est en revanche une **atteinte réelle à la confidentialité et à l'intégrité intra-agence**, et la démonstration que la révocation de A-33 **n'est pas complète** : elle tient sur 18 tables, pas sur ces 13.
3. **Aucune migration `0042` dans ce cycle.** La correction n'est pas mécanique : il faut décider, table par table, qui **lit** et qui **écrit** (`monty_ai_conversations` contient des prompts et réponses d'assistants ; `agency_module_flags` et `lead_keyword_rules` pilotent le produit ; `authorized_listing_feeds` engagent des mandats de diffusion ; `pre_etat_date_dossiers` portent des données de vente). Recopier la liste de rôles d'une table voisine créerait soit un **élargissement** (BUYER admis là où il ne devrait pas), soit une **régression fonctionnelle** (assistant privé d'un accès légitime). Une migration écrite sans matrice est un risque supérieur au défaut qu'elle corrige.
4. **Séquence retenue** : (a) revue indépendante **08** — reproduction, atteignabilité API, **proposition de matrice** (conversation `99f64b757c3d45269931f5b996cfab96`) ; (b) arbitrage CTO + **12 (Product Owner)** sur la matrice ; (c) migration `0042` sur la **branche de la PR #128** (D-2026-12-22-02 : pas de nouvelle PR empilée), avec un test d'accès réel **par table** et **par rôle** dans les deux sens, sur le modèle de `PersistedRoleTenantPolicyTests` ; (d) revues 08 et 09 sur la nouvelle tête ; (e) fusion = décision humaine.
5. **Aucun commit sur la branche de la PR #128 dans ce cycle** : la tête `d146048` n'a **aucune revue indépendante** 21 h après les délégations du cycle 00-80 (`f9610e86…`, `92fbcaa6…`). Décaler encore la tête sans revue rendrait la PR définitivement inreviewable ; le prochain commit sur cette branche doit être la correction A-37 **et** rien d'autre.
6. **Critère de bêta mis à jour** : A-33/A-35 « fermées » ne suffisent pas ; le critère devient « A-33, A-35 **et** A-37 fermées, ou risque A-37 explicitement accepté par un humain avec la matrice documentée ».
7. **Aucune fusion, aucun push sur `main`, aucun déploiement, aucune migration distante, aucune donnée réelle, aucun secret, PR #4 intouchée.** A-37 reste « mesurée, non corrigée, non fusionnée ».

Motifs : un défaut d'autorisation mesuré ne se corrige pas par une liste de rôles devinée ; et une PR de sécurité sans revue sur sa tête courante ne doit pas grossir encore.
Preuve : `WORK_LOG.md` cycle 00-81 §2 (sondes `/tmp/probe_a37.py` et `/tmp/probe_a37_write.py`, hors dépôt), `STATUS.md` (mise à jour du 2026-12-25T00:06Z).

## Décisions du cycle 00-82 — 2026-12-25

### D-2026-12-25-02 — A-28 : trois tables Monty AI utilisateur-scopées, partage soumis au rôle persisté, journal IA append-only

Décideur : MON-AGENT 00 (CTO, cycle 00-82), en application de l'ordre de travail humain du 2026-12-24T18:44:51Z (issue #93).

1. **Défaut traité.** Les trois policies de `0031_signed_rls_policy_residuals` (`monty_ai_conversations_tenant_rls`, `monty_ai_memories_tenant_rls`, `monty_ai_audit_events_tenant_rls`) se réduisaient à `agency_id = monty_current_agency_id()`. Un acheteur ou un vendeur du portail, membre de l'agence, lisait les conversations (`sanitized_prompt`/`response_text`), les mémoires et le journal d'audit de ses collègues, et pouvait les modifier ou les supprimer. Le filtre par utilisateur n'existait que dans `PostgresV3OrchestratorRepository` — défense applicative, jamais isolation RLS.
2. **Matrice retenue, table par table** (arbitrage CTO ; proposition 08 du 2026-12-25 examinée, non recopiée telle quelle) :
   - `monty_ai_conversations` : l'auteur seul, en lecture comme en écriture ; DIRECTOR/ADMIN de l'agence en supervision (`AGENCY_MANAGE`, seul droit que le repository applique déjà).
   - `monty_ai_memories` : l'auteur seul pour `scope='USER'` ; `scope='AGENCY'` partagé mais **réservé à DIRECTOR/ADMIN/AGENT** (porteurs de `AI_ASSISTANT_PRO`). `DELETE` supplémentaire pour DIRECTOR/ADMIN, qui correspondaient déjà au comportement du repository.
   - `monty_ai_audit_events` : **append-only**. `SELECT` pour l'auteur et pour DIRECTOR/ADMIN (seul endpoint lecteur : `GET /admin/monty-ai/metrics`, `AGENCY_MANAGE`) ; `INSERT` pour l'auteur seulement ; **aucune policy UPDATE/DELETE** pour le rôle runtime.
3. **Pourquoi pas un seuil de rang** : `ASSISTANT`, `BUYER` et `SELLER` partagent le rang 10. Un seuil `>= 20` retirerait l'accès aux assistants, `>= 10` l'ouvrirait aux clients. Les listes explicites, comme en `0041`, sont la seule forme qui ne puisse pas élargir.
4. **Pourquoi le rôle persisté** : tout partage exige `monty_current_role()` **ET** `monty_persisted_role()` (adhésion `ACTIVE`, helper `0041`). Une adhésion suspendue, supprimée ou rétrogradée perd l'accès agence-large immédiatement, sans attendre le TTL de 3600 s. L'accès à **ses propres** lignes ne dépend que de l'identité signée : les clients du tenant public partagent un `agency_id` et ne doivent pas perdre leur historique.
5. **Défense en profondeur, pas substitution** : les filtres du repository sont conservés. Deux tests exécutent la requête exacte du repository sous un jeton acheteur, l'une avec le filtre applicatif (`list_memories`), l'autre **sans aucun filtre** (`list_conversations`, hypothèse `AGENCY_MANAGE`) : les deux restent bornées à la ligne de l'auteur. Un chemin applicatif ne peut donc pas élargir la RLS.
6. **Régression fonctionnelle assumée** : un BUYER ne reçoit plus les mémoires `scope='AGENCY'`. C'est l'objet du correctif (connaissance interne du staff), aucun parcours `AGENCY_MANAGE` n'est cassé, et l'application ne lève pas d'exception (RLS filtre, ne rejette pas une lecture).
7. **Type** : `user_id` est `varchar(120)` depuis `0010` ; toute comparaison avec `monty_current_user_id()` passe par `::text`. Le piège `character varying = uuid` relevé en **A-32** est refermé par un test qui échoue si un cast disparaît.
8. **Localisation** : migration `0042_monty_ai_user_scoped` sur une **branche dédiée empilée sur #128** (PR #129), et non sur la branche de #128 : `0042` dépend de `monty_persisted_role()` (`0041`) ; la tête de #128 (`d146048`) venait de recevoir sa première revue indépendante (08, `6502306358`) et ne devait plus grossir avant décision humaine.
9. **Preuves exigées et fournies** : avant/après (**17 rouges / 22** avant, **24/24** après), suite **`Ran 609 tests in 186.339s` `OK (skipped=19)`**, **4 mutations** à **9 / 5 / 4 / 1 rouges**, aller-retour Alembic `0042 → 0041 → 0042`, tête unique, isolation inter-agences non vide (lignes dans les deux agences), adhésion suspendue / supprimée / rétrogradée mesurées.
10. **Aucune fusion, aucun push sur `main`, aucun déploiement, aucune migration distante, aucune donnée réelle, aucun secret, PR #4 intouchée.** Documentation sur la branche de la PR #86 (D-2026-12-17-02).

Limites assumées : la matrice est un arbitrage produit, pas une mesure ; les 13 policies sans porte de rôle (**A-37**) restent ouvertes, y compris `monty_ai_pending_actions`, et ce correctif ne les ferme pas.

### D-2026-12-25-03 — A-37 ne bloque pas la fusion de #128, mais précède la bêta ; aucun empilement supplémentaire sans revue

Décideur : MON-AGENT 00 (CTO), sur la revue de cybersécurité indépendante `6502306358` (agent 08, `2026-12-25T00:14:58Z`, tête `d146048`).

1. **Constat indépendant** : A-37 est atteignable par quatre endpoints ordinaires ouverts à tout tenant (`GET /monty-ai/actions`, `/monty-ai/memories`, `/price-index/history`, `/agents/logs`) et permet, au niveau base, de supprimer le journal d'exécution des agents et le journal d'audit IA de son agence. L'isolation inter-agences tient et l'accès anonyme est impossible : le défaut est **intra-agence**, donc **P2**, pas P1.
2. **Arbitrage** : la migration `0041` (PR #128) **ne crée ni n'élargit** A-37 — elle ne référence aucune des 13 tables. A-37 ne doit donc **pas** bloquer une éventuelle fusion de #128, contrairement à ce que laissait entendre le critère de bêta de D-2026-12-24-03 pour A-35 (traité).
3. **En revanche** : #128 **ne doit pas être présentée** comme la fermeture générale de la révocation RLS, et A-37 **doit précéder la bêta**, avec une migration `0042`-suivante et sa propre matrice de rôles arbitrée (12 Product Owner + 08).
4. **Correction factuelle acceptée** : la mesure du CTO annonçait 4 écritures sur 5 avec un jeton sans adhésion ; la revue 08 mesure **5/5** (`DELETE lead_keyword_rules` passe). Le registre retient la valeur aggravante.
5. **Aucune fusion, aucun empilement supplémentaire sur #128 sans revue rendue** : le prochain commit de cette branche doit être une correction revue, pas un ajout.

Motifs : un défaut d'autorisation intra-agence mesuré ne se corrige pas par une liste de rôles devinée, et une PR de sécurité ne doit pas grossir pendant qu'une revue est en cours.
Preuve : revue `6502306358`, `WORK_LOG.md` cycle 00-82, commit `3336e4b`.

### D-2026-12-25-04 — Un cycle doit produire un progrès produit ou une décision ; la vérification du push documentaire du cycle précédent n'est pas une tâche

1. **Constat mesuré (cycle 00-90)** : 6 commits documentaires en 18 min 39 s (`0909735` `01:30:00Z` → `24b136f` `01:48:39Z`), dont 5 consacrés à vérifier le push documentaire précédent ; 0 ligne de produit, 0 test, 0 revue, 0 fusion. Le registre devient sa propre charge de travail (A-40).
2. **Règle** : chaque cycle choisit **une** tâche prioritaire non bloquée, réversible et sûre, et la fait avancer (code, test, revue demandée, ou décision motivée). Un cycle sans tâche sûre **s'arrête** et le dit ; il ne produit pas de bloc de vérification d'un bloc de vérification.
3. **Exception unique** : une vérification indépendante reste due quand un **push de code** (ou une affirmation de sécurité, de test ou de fusion) doit être contrôlé — jamais pour un push exclusivement documentaire.
4. **Application immédiate (cycle 00-90)** : la tâche retenue est la fermeture des **deux P2** de la revue QA `6502916335` sur la PR #129 (**A-39**), déléguée à l'agent 02 sur la branche `fix/a28-monty-ai-user-scope-2026-12-25`. Cette délégation respecte D-2026-12-25-02 §5 (« le prochain commit de cette branche doit être une correction revue, pas un ajout ») : elle corrige précisément les deux constats de la revue.
5. **Honnêteté de statut** : la délégation est « créée / en cours », **pas** « testée » ni « fusionnée » ; aucun test RLS n'a pu être exécuté sur ce poste (ni PostgreSQL ni démon Docker disponibles), donc les deux P2 restent **ouverts** jusqu'à preuve d'exécution.

Motifs : la valeur d'un registre est de rendre les décisions visibles, pas de se substituer au travail ; une boucle de vérification mutuelle entre sessions consomme le budget sans réduire aucun risque.
Preuve : `GET /commits?sha=docs/all-hands-mon-agent-team-2026-12-13&per_page=6`, `GET /issues/87` (203 commentaires), `GET /pulls/129/reviews` (`6502916335`, `6502924295`), lecture de `app/core/rbac.py`, `app/db/postgres_v3_orchestrator_repository.py:223`, `app/api/v1/monty_ai_router.py:159-165`, `alembic/versions/0042_monty_ai_user_scoped_policies.sql`.

### D-2026-12-26-01 — Un claim signé ne vaut pas autorisation : toute policy d'accès tenant doit vérifier une appartenance persistée

Contexte : revue statique de `0043_agency_policy_role_gates` (PR #132, cycle 00-93). Deux policies de **lecture membre** y sont écrites `USING (monty_is_super_admin() OR agency_id = monty_current_agency_id())`, et `monty_current_agency_id()` (`0023_signed_rls_context_port.sql`) rend seulement le claim signé `aid`. Un jeton encore valide lit donc `agency_module_flags` et `monty_price_index_configs` après passage de l'adhésion en `SUSPENDED` ou après sa suppression, jusqu'à expiration (TTL 3600 s) — voir **A-42**.

Décision :
1. **Règle générale** : une policy qui accorde un accès à des données tenant doit vérifier une **appartenance persistée** (`monty_persisted_role()`, ou `agency_memberships.status = 'ACTIVE'`), et pas seulement un claim du jeton. Le motif « `agency_id = monty_current_agency_id()` » n'est **pas** une autorisation : c'est un filtre de périmètre.
2. **Portée** : s'applique à toute nouvelle policy et à toute policy révisée. Les policies déjà livrées qui ne satisfont pas la règle sont de la dette nommée (A-33, A-35, A-36, **A-42**), pas un acquis.
3. **Correctif A-42** : à porter dans la **PR #132** avant fusion (porte d'adhésion sur les deux `SELECT`, plus cas `SUSPENDED`/supprimé sur `MEMBER_READ_TABLES` et sur les lignes propres des tables utilisateur-scopées), **pas** dans une migration séparée ni dans un niveau d'empilement supplémentaire (D-2026-12-25-03).
4. **Preuve exigée** : ≥ 1 test rouge sur la mutation qui retire la porte ; aucune clôture sur la seule lecture du SQL.

Statut : règle écrite ; **A-42 ouvert**, correctif non écrit à la clôture du cycle 00-93.
Preuve : `alembic/versions/0043_agency_policy_role_gates.sql` (lignes 58-73, 91-106), `alembic/versions/0041_persisted_role_tenant_policies.sql` (lignes 35-44), `alembic/versions/0023_signed_rls_context_port.sql` (lignes 240-246), `tests/test_postgres_a37_agency_scope.py` (lignes 43-47, 454-499).

### D-2026-12-26-02 — Une revue « statique » n'est pas une preuve : le poste de travail doit offrir PostgreSQL, et un verrou de schéma n'asserte jamais l'absence d'une porte de sécurité

Contexte : cycle 00-94. Les cycles 00-90 à 00-93 ont conclu sur des constats RLS **sans exécuter** un seul test PostgreSQL, en déclarant « ni `psql` ni démon Docker sur ce poste ». Mesure de ce cycle : `sudo -n id` rend `uid=0(root)` ; `sudo apt-get install -y postgresql` installe **PostgreSQL 17.12** ; `pg_ctlcluster 17 main start` suffit ; aucune couche Docker n'est nécessaire. La classe A-37 a alors été exécutée pour de vrai (**25/25** avant correctif, **29/29** après, suite **648 OK**), et six mutations ont été mesurées.

Décide :
1. **Une affirmation de sécurité, de test ou de fusion non exécutée est enregistrée comme « non vérifiée »**, jamais comme « vérifiée ». « Lu » et « exécuté » sont deux statuts distincts.
2. **Le poste de travail doit offrir PostgreSQL** (`sudo apt-get install -y postgresql`, cluster local, base `monty_test`, venv backend). Un cycle qui traite RLS, migrations ou isolation multi-tenant **sans** exécuter ces tests doit le déclarer comme une **limite du cycle**, pas comme un résultat.
3. **Un verrou de schéma ne doit jamais asserter l'absence d'une porte de sécurité.** Les deux `assertNotIn("monty_persisted_role", …_tenant_select)` de `tests/test_postgres_a37_agency_scope.py`, et l'exemption `MEMBER_READ_TABLES` de l'inventaire global, **exigeaient** le défaut A-42 : ils sont inversés en `assertIn` et l'exemption est supprimée. Règle : un test de schéma décrit la **cible de sécurité**, pas l'état observé au moment où il a été écrit.
4. **Toute porte d'autorisation livrée doit être couverte par une mutation** : retirer la porte doit faire échouer au moins un test. Les 6 portes ajoutées ce cycle sont couvertes (6/6/3/2/2/2 rouges).
5. **Aucune clôture de A-42 sur la seule lecture du SQL** : le correctif est porté dans `0043` (PR #132) et vérifié par exécution ; les revues 08 et 09 restent dues sur la tête `80ceb85`.

Motifs : trois cycles ont produit des conclusions de sécurité non reproductibles alors que l'outil était disponible ; et une suite de tests peut verrouiller un défaut aussi sûrement qu'une régression.
Preuve : `WORK_LOG.md` cycle 00-94 §2, §5, §7 ; `alembic/versions/0043_agency_policy_role_gates.sql` ; `tests/test_postgres_a37_agency_scope.py` (classes `A37PersistedMembershipTests`, `A37PolicyInventoryTests`) ; commit `80ceb85`.

### D-2026-12-26-03 — Un claim signé ne vaut pas autorisation, y compris sur les branches d'identité ; une vérification du CTO n'est pas une revue indépendante

Contexte : cycle 00-96. Le correctif A-42 (`80ceb85`) a fermé les branches d'identité de `monty_ai_pending_actions` et `monty_price_index_history` (migration `0043`), mais une sonde exécutée sous `monty_app` sur le schéma `0043` montre que les trois tables Monty AI de `0042` (`monty_ai_conversations`, `monty_ai_memories`, `monty_ai_audit_events`) conservent, après suppression de l'adhésion, la lecture et l'écriture des lignes propres d'un jeton encore valide : 1 conversation, 2 mémoires (dont une `scope='AGENCY'`), 1 événement d'audit, `INSERT` accepté sur les trois tables, `UPDATE` accepté sur la conversation — alors que les quatre tables de `0043` retombent à zéro. Parallèlement, la vérification du CTO par exécution a été publiée sur la PR #132 (`8081549398`) sans que les revues indépendantes 08/09 soient rendues.

Décide :
1. **Toute branche d'identité d'une policy d'accès tenant exige une adhésion persistée ACTIVE**, au même titre que les portes de rôle staff : `user_id = monty_current_user_id()` ou `requested_by_user_id`/`evaluated_by` sans `monty_persisted_role() IS NOT NULL` est un défaut, pas un choix.
2. **Une migration qui applique ce principe à N tables doit recenser dans le même cycle toutes les autres policies portant le même motif** et consigner les tables non couvertes (ici A-43), plutôt que de laisser la même faille subsister deux tables plus loin.
3. **Le correctif d'A-43 passe par une migration dédiée `0044`**, pas par un empilement supplémentaire sur la PR #132 qui compte déjà deux niveaux.
4. **Une vérification du CTO par exécution est enregistrée comme « vérifiée par exécution »**, jamais comme revue indépendante : les revues 08 (cybersécurité) et 09 (QA) restent dues sur la tête courante avant toute fusion.
5. **Un cycle doit produire une mesure ou une décision** (rappel D-2026-12-25-04) : la vérification du push documentaire du cycle précédent n'est pas, à elle seule, une tâche.

Motifs : la faille mesurée est réelle mais de moindre privilège (lignes propres, aucun élargissement inter-agences), donc P3 ; en revanche l'asymétrie entre `0042` et `0043` montre qu'un correctif local ne suffit pas et que le principe doit être énoncé une fois pour toutes.
Preuves : `WORK_LOG.md` cycle 00-96 §4, §5, §6 ; commentaire PR #132 `8081549398` ; `monty-saas/backend/alembic/versions/0042_monty_ai_user_scoped_policies.sql` (branches d'identité) ; `0043_agency_policy_role_gates.sql` (portes ajoutées).

### D-2026-12-26-04 — Une porte de sécurité qui casse un parcours légitime est un défaut P2 : on restaure le parcours par la branche d'identité la plus étroite, jamais en supprimant la fonctionnalité

Contexte : cycle 00-97. Les revues indépendantes **08** (`6511606114`) et **09** (`6511590947`), rendues sur la tête `80ceb85` de la PR #132, ouvrent chacune un P2. Celui de 08 est mesuré : `POST /agents/run` répond **500** pour `BUYER`/`SELLER` depuis `0043`, parce que `record_agent_log` insère dans `agent_execution_logs` et que la policy de cette table est réservée au staff. Le parcours existait avant (1 ligne écrite au schéma `0042`). 08 laissait deux options : branche d'identité, ou refus explicite 403 avant l'appel modèle.

Décide :
1. **Arbitrage** : la branche d'identité, pas le 403. `AI_ASSISTANT_CLIENT` est accordé aux rôles portail par `app/core/rbac.py` ; c'est une fonctionnalité livrée. Refuser la route par 403 aurait supprimé une fonctionnalité pour faire passer un test. L'intention de A-37 était d'empêcher un rôle portail de **lire et modifier le journal de l'agence**, pas de lui interdire d'**écrire sa propre ligne**.
2. **Forme du correctif** : l'expression la plus étroite qui préserve le parcours légitime — `agency_id = monty_current_agency_id()` **et** `actor_user_id = monty_current_user_id()` **et** `monty_persisted_role() IS NOT NULL`. Aucune policy existante n'est élargie : les policies permissives se cumulent, la branche ajoutée est un sous-ensemble de l'état antérieur pour tout ce que le staff pouvait déjà faire.
3. **Invariants conservés** : la lecture et la supervision de `agent_execution_logs` restent staff ; le journal reste **append-only** pour le portail (`UPDATE`/`DELETE` rendent 0) ; un `INSERT` visant un autre acteur ou une autre agence est refusé.
4. **Règle HTTP** : un refus RLS ne doit **jamais** sortir en 500. `is_rls_privilege_error` est extrait dans `app/core/rls_errors.py` (utilisé par `monty_ai_router` et `legal_agents_router`) et un refus d'écriture du journal devient **403**.
5. **Règle de lecture d'état** : une revue rendue sur la tête d'une PR est un **changement d'état**. Un cycle doit lire `GET /pulls/{n}/reviews` avant d'écrire « 0 revue ». Le bloc 00-96 affirmait « 0 revue sur `80ceb85` » alors que les deux revues étaient soumises depuis 20 minutes ; l'erreur est corrigée au cycle 00-97 et le fait est consigné plutôt que passé sous silence.
6. **Honnêteté de statut** : les deux P2 sont **réalisés, testés, poussés** (`649b8c8`) ; les re-revues 08 et 09 sont **déléguées et non rendues** ; rien n'est fusionné ni déployé.

Motifs : une porte de sécurité se juge sur ce qu'elle protège, pas sur le nombre de tests qu'elle fait échouer ; et une PR de sécurité qui casse un parcours client légitime n'est pas « plus sûre », elle est seulement plus cassée.
Preuves : `WORK_LOG.md` cycle 00-97 §2-§6 ; `alembic/versions/0043_agency_policy_role_gates.sql` (section 4) ; `app/core/rls_errors.py` ; `app/api/v1/legal_agents_router.py` ; `tests/test_postgres_a37_agency_scope.py` (classes `A37AgentLogWriteTests`, `A37PersistedMembershipTests`) ; commit `649b8c8` ; revues `6511606114` et `6511590947`.

### D-2026-12-26-05 — Un nombre de rouges n'est une preuve que si la mutation décrite le produit ; une porte masquée se verrouille par un verrou de schéma, pas par un test comportemental

Contexte : cycle 00-98, déclenché par le `push` documentaire `0076e14` (cycle 00-97). Ré-exécution sur un poste neuf (PostgreSQL 17.12, Redis 7, venv Python 3.12, worktree détaché sur `649b8c8`, base `monty_test`, rôle `monty_app`) : la classe A-37 rend **`Ran 35 tests in 35.463s` `OK`**, la suite **`Ran 654 tests in 224.594s` `OK (skipped=22)`**, l'aller-retour Alembic redonne **2 → 1 → 2** policies, et la mutation **MA** (policy `agent_execution_logs_tenant_insert_own` retirée) rend bien **6 rouges** (2 échecs + 4 erreurs). En revanche la mutation **MD** annoncée par le bloc 00-97 rend **0 rouge** et non 4 : retirer les trois conjonctifs `AND public.monty_persisted_role() IS NOT NULL` de la branche identité des policies `monty_ai_pending_actions_tenant_update` (`USING` **et** `WITH CHECK`) et `…_tenant_delete` (`USING`) laisse la classe **35/35 verte**, y compris le nouveau test du P2 revue 09 ; les 4 échecs n'apparaissent qu'en retirant **aussi** la porte du `SELECT`.

Décide :
1. **Toute mutation annoncée dans un rapport est décrite assez précisément pour être rejouée** (fichier, policy, `cmd`, nombre de conjonctifs) et son nombre de rouges est **reproduit par un tiers** avant d'être publié comme preuve. Un chiffre non reproductible est retiré, pas arrondi ni conservé « au bénéfice du doute ».
2. **Une policy `SELECT` masque les portes `UPDATE`/`DELETE` d'une même table** (PostgreSQL applique les policies `SELECT` aux lignes lues par `UPDATE`/`DELETE`). Un test **comportemental** ne peut donc pas verrouiller la branche `UPDATE`/`DELETE` d'une identité : il faut un **verrou de schéma** qui asserte l'expression `pg_policies` de chaque `cmd` concerné.
3. **Distinguer défense en profondeur et preuve de défense.** La porte `UPDATE`/`DELETE` de `monty_ai_pending_actions` est conservée (elle reste utile si la porte du `SELECT` évolue) ; c'est la **prétention de test** qui est corrigée en A-45, pas la policy.
4. **Un écart entre un rapport et la mesure est un fait matériel** qui lève l'exception « une seule fois » de D-2026-12-14-05 : ce cycle pousse **un** commit documentaire sur la branche dédiée `docs/all-hands-mon-agent-team-2026-12-13` (PR #86, brouillon) pour corriger le chiffre publié, l'appariement des identifiants de revue et l'horodatage futur de l'en-tête.
5. **Un test ajouté en réponse à une revue cite le risque qu'il laisse ouvert** quand il ne verrouille qu'un comportement : le test du P2 revue 09 est conservé, mais son commentaire ne doit pas laisser croire qu'il détecte la suppression des portes `UPDATE`/`DELETE`.

Motifs : une PR de sécurité dont la preuve est fausse est plus dangereuse qu'une PR sans preuve, parce qu'elle ferme la discussion ; et un poste d'exécution local (PostgreSQL 17.12 + Redis) coûte quelques minutes là où une revue statique coûte une erreur de sécurité non vue.
Preuves : `WORK_LOG.md` cycle 00-98 §4-§6 ; mesures reproduites sur `649b8c8` (35 tests, 654 tests, aller-retour Alembic, mutations MA = 6 / MD = 0 / MD+SELECT = 4) ; `alembic/versions/0043_agency_policy_role_gates.sql` lignes des policies `monty_ai_pending_actions_tenant_{select,update,delete}` ; revues `6511590947` (09 QA, `01:33:47Z`) et `6511606114` (08 cybersécurité, `01:36:48Z`).


### D-2026-12-26-06 — Un chiffre de suite verte doit nommer le DSN de rôle utilisé et le `skipped` attendu ; `OK (skipped=22)` n'est pas `OK (skipped=9)`

Contexte : cycle 00-100, déclenché par le `push` documentaire `688ae14` (cycle 00-98). Le bloc 00-98 est vérifié : `main` `03c5933` non protégée (`403`, `rulesets: []`, B-002), **69 PR / 67 brouillons / 425 branches / 24 issues**, PR #132 brouillon tête `649b8c8` base `76eb54f5` (8 fichiers `+1322/−24`), commit `649b8c8` = 6 fichiers `+187/−33`, revues `6511590947` (09 QA, `01:33:47Z`) et `6511606114` (08 cybersécurité, `01:36:48Z`) sur `80ceb85`, push `0076e14` = 4 fichiers `+50/−2` — **12 faits exacts sur 12**. La mesure d'A-45 est **reproduite indépendamment** : mutation **MD** (3 conjonctifs des portes `UPDATE`/`DELETE` de `monty_ai_pending_actions`) → **35/35 `OK`**, **0 rouge** ; MD **+** porte du `SELECT` (4 conjonctifs) → **`FAILED (failures=4)`** dont `AssertionError: 1 != 0 : SUSPENDED : plus de mise à jour`. **Fait nouveau, mesuré (A-46)** : le chiffre publié `Ran 654 tests … OK (skipped=22)` depuis le cycle 00-94 (et repris tel quel par le bloc 00-99 concurrent) est reproductible (`Ran 654 tests in 252.566s` `OK (skipped=22)`) **mais** il est obtenu **sans `TEST_DATABASE_URL`** ; les **13** tests PostgreSQL réels — 7 `test_postgres_persistence_integration` + 6 `test_web_crm_e2e_api` — y sont **skipped**. Avec `TEST_DATABASE_URL` sur le rôle applicatif `monty_app` : **`Ran 654 tests` `OK (skipped=9)`** (254.173s et 257.527s, deux mesures) ; sans DSN les 4 modules à porte rendent `Ran 22 tests` `OK (skipped=22)` (1 ARQ + 8 `apksigner`/`openssl` + 7 persistance + 6 CRM) ; avec un DSN **superutilisateur**, ces 13 tests **échouent**.

Décide :
1. **Un rapport de suite publie quatre éléments** : la commande exacte, le **DSN de rôle** utilisé (`monty_app`, `monty` superutilisateur, ou aucun), la valeur de `skipped` **et** la liste des modules ignorés. Un `Ran N tests … OK` sans ces éléments n'est pas une preuve pour une affirmation RLS.
2. **Un `skipped` qui couvre les modules PostgreSQL réels invalide la phrase « suite verte »** pour tout claim de persistance, d'isolation ou de policy. `OK (skipped=22)` et `OK (skipped=9)` ne sont **pas** interchangeables : le premier n'exerce pas les tests qui portent la preuve.
3. **Le DSN doit être celui du rôle applicatif** (`monty_app`, NOSUPERUSER/NOBYPASSRLS) pour les tests de persistance/RLS : un DSN superutilisateur contourne RLS et fait échouer ces tests (`test_rls_blocks_cross_agency_write`, `test_data_persists_across_reconnect_and_rls_isolates_agencies`, `test_demoted_agent_token_gets_403_instead_of_500`) — il doit être refusé comme configuration de preuve, pas contourné.
4. **La règle de reproductibilité de D-2026-12-26-05 s'applique aux chiffres de suite comme aux chiffres de mutation** : un tiers rejoue la commande et le DSN avant publication. Le cycle 00-100 a rejoué les deux et publie les deux valeurs plutôt que de choisir la plus flatteuse.
5. **Numérotation et concurrence** : deux sessions ont produit un « cycle 00-99 » (blocs `51fd21d` et ce cycle). Le bloc concurrent est **conservé** et ce cycle prend le numéro **00-100** ; aucun force-push, aucune réécriture du bloc d'autrui — une collision de numéro se règle par une renumérotation documentée, jamais par un écrasement.
6. **Aucune correction de code dans ce cycle** : le push vérifié est documentaire, aucun échec CI n'y est lié (B-003 seulement), et A-45/A-46 sont des défauts de **preuve** portés par la PR #132 et par la méthode de rapport. La PR reste **brouillon**, non fusionnée, non déployée.

Motifs : une suite verte qui n'exécute pas les tests de la propriété annoncée est un chiffre décoratif ; le rôle de connexion décide silencieusement si les tests RLS prouvent quelque chose ou rien.
Preuves : `WORK_LOG.md` cycle 00-100 §2-§5 ; mesures sur `649b8c8` (`Ran 35 tests` ×3, `Ran 654 tests` ×4, `Ran 22 tests`) ; `tests/test_postgres_persistence_integration.py` (classes `PostgresPersistenceAndRlsIntegrationTests`, `MontyAiMemoryScopeApplicationTests`) ; `.github/workflows/monty-ci.yml` étape « Prove real PostgreSQL persistence and RLS with the app role » (`TEST_DATABASE_URL=…monty_app:monty_app_ci…`) ; check-runs du commit `688ae14` (`160414556877` `success`, `160414556910` et `160414557196` `failure` = B-003).

### D-2026-12-26-07 — Une preuve doit exercer le chemin du code, pas une instruction SQL équivalente

Décideur : MON-AGENT 00 (cycle 00-101), sur revue 08 `6511949781` (tête `649b8c8` de la PR #132) et mesure d'exécution indépendante.
Constat : le cycle 00-99 a déclaré le P2 de la revue 08 « fermé par sonde indépendante » en exécutant un `INSERT` **nu** dans `agent_execution_logs` (1 ligne au head). Le chemin réel (`PostgresV2OpsRepository.record_agent_log`) exécute `INSERT … RETURNING id::text, created_at::text` ; sous RLS le `RETURNING` exige une visibilité `SELECT` que la policy d'identité `FOR INSERT` n'accorde pas. Mesure sous `monty_app` + jeton signé : sans `RETURNING` `rowcount=1` ; avec `RETURNING` **42501** pour BUYER **et** SELLER, `OK` pour DIRECTOR. `POST /agents/run` répondait donc encore **403** au portail **sans écrire de journal** (l'agent s'exécute avant l'échec) : parcours légitime cassé et trou d'audit/coût.
Décision :
1. **Une vérification de sécurité ne vaut que si elle passe par le code applicatif** (repository, route, requête réellement émise). Une sonde SQL « équivalente » ne prouve rien sur un chemin qui utilise `RETURNING`, une CTE, un `ON CONFLICT` ou un `SET`/`RESET ROLE` différent.
2. **Toute correction d'un P2 de revue arrive avec un test qui échoue sans elle**, exécuté **en CI** et non seulement en local. Le test ajouté ici (`test_agent_execution_log_is_recorded_for_portal_roles`) rend **1 erreur 42501** si l'on restaure le `RETURNING` (mutation mesurée).
3. **Sous RLS, écrire n'est pas relire.** Accorder l'`INSERT` ne suffit pas : tout `RETURNING` transforme l'écriture en lecture implicite et retombe sur la policy `SELECT`. La correction préférée est celle qui **ne touche pas aux policies** (ici : identité produite côté application, `uuid4` + horodatage) ; élargir une lecture pour satisfaire une écriture est un affaiblissement et exige une revue 08.
Réserve assumée : `created_at` provient désormais de l'horloge applicative et non de `now()` en base ; `get_daily_spend` reste à 0 pour les rôles portail (**A-44 / P2-2 de la revue 08**), à trancher séparément (agrégat par acteur ou refus explicite de `/agents/run` hors staff).
Preuves : `WORK_LOG.md` cycle 00-101 §4–§7 ; commit `68d292a` (branche de la PR #132, **pas `main`**) ; CI `51887356523` / `51887361224` **8/8 verte** avec `Ran 655 tests` deux fois.

### D-2026-12-27-01 — Le CTO ne code pas la migration RLS qu'il devra valider ; une revue rendue sur une tête antérieure ne juge pas la tête courante

Contexte : cycle 00-102, ouvert par un **ordre humain nouveau** (`#93` commentaire `8100690169`, `2026-12-26T18:52:31Z`) qui assigne A-43 à l'agent 02 avec revues 08 et 09 obligatoires sur le SHA final. Audit au `2026-12-27T00:04Z` : `main` `03c5933` (10 jours), protection `403`, `rulesets: []` (B-002) ; 69 PR / 67 brouillons / 436 branches / 24 issues ; **PR #132** brouillon, tête `68d292a`, base `76eb54f5` non fusionnée, **0 revue sur cette tête** ; les quatre revues existantes portent sur `80ceb85` (`6511590947` 09, `6511606114` 08) et `649b8c8` (`6511949781` 08, `6511983145` 09 QA). La revue **`6511983145`** (`02:56:08Z`) lève **1 P1** — `POST /agents/run` en 403 et journal jamais écrit, cause `INSERT … RETURNING` — qui est **exactement le défaut corrigé par `68d292a`** (cycle 00-101), mais elle a été rendue **avant** ce commit.

Décide :
1. **Séparation des rôles.** Le CTO (00) **n'écrit pas** une migration RLS critique qu'il devra ensuite valider, et l'ordre humain désigne l'agent 02 : l'implémentation de `0044` est **déléguée** avec une mission autoportante (branche dédiée depuis `68d292a`, PR brouillon dépendant de #132, tests PostgreSQL réels sous `monty_app`, chemins applicatifs réels, mutations par porte, aller-retour Alembic). Le CTO conserve l'audit, l'arbitrage, le suivi des risques et le refus de fusion.
2. **Deux délégations maximum par cycle, sur périmètres indépendants.** Ce cycle : agent 02 (A-43, nouvelle branche) et agent 09 (re-revue de la tête `68d292a` de #132). Les deux missions ne touchent ni les mêmes fichiers ni le même SHA de départ ; aucune ne peut fusionner, pousser sur `main` ni migrer une base distante.
3. **Une revue ne vaut que pour le SHA qu'elle nomme.** Un P1 levé sur `649b8c8` **n'autorise pas** à déclarer la tête courante corrigée (le cycle 00-99 avait déjà publié un « P2 fermé » prématuré) **ni** à la condamner sans mesure : le correctif `68d292a` est **présumé** répondre au P1 et doit être **re-mesuré par un tiers sur `68d292a`** avant toute fusion. Statut publié : « probablement fermé, non vérifié ».
4. **Dérogation documentaire unique.** L'ordre humain du 26/12 et la revue P1 du 26/12 ne figurent dans aucun bloc du registre : ce cycle pousse **un** commit documentaire (`STATUS`, `WORK_LOG`, `DECISIONS`, `BLOCKERS`) sur la branche `docs/all-hands-mon-agent-team-2026-12-13` (PR #86, brouillon), conformément à l'exception de D-2026-12-14-05 pour un fait matériel non consigné. Aucun code, aucune migration dans ce commit.
5. **Un constat de sécurité est vérifié sur deux axes** avant d'être publié : lecture statique de la policy réellement déployée sur la tête courante (`0042` à `68d292a`) **et** mesure d'exécution par un tiers. Les deux concordent ici (7 policies / 3 tables ; `ACTIVE`/`SUSPENDED`/`REMOVED` lisent tous 1 ligne de chaque type) — et le périmètre exact est publié, y compris ce qui **n'est pas** en cause : aucune fuite inter-agences, seulement une révocation manquante intra-agence.
6. **Aucune fusion, aucun push sur `main`, aucun force-push, aucun déploiement, aucune migration distante** : la chaîne `#128 → #129 → #132` reste bloquée par B-002 (protection de `main` non vérifiable) et par l'absence de revue sur la tête courante. L'état des conversations déléguées est **déclaratif** (`WORKING` au retour de l'API) et n'est présenté comme un résultat dans aucun rapport.

Motifs : la sécurité d'une PR RLS ne peut pas être auto-validée par celui qui l'écrit ; et une revue attachée à un SHA périmé produit deux erreurs symétriques — croire un défaut corrigé, ou croire un correctif inutile.
Preuves : `#93` `8100690169` ; revues `6511590947`, `6511606114`, `6511949781`, `6511983145` (corps et `commit_id` vérifiés par API) ; `0042_monty_ai_user_scoped_policies.sql` à `68d292a` ; `WORK_LOG.md` cycle 00-102 §1-§5 ; conversations `5b8c243a705041ffadc8af774527d619` et `f0e310f8c1774eb0b3c6e1cffde6b39c`.

### D-2026-12-27-02 — Une sévérité humaine ne se rétrograde pas dans un registre ; un registre ne contredit pas un ordre de travail humain

Contexte : cycle 00-103. L'ordre de travail humain `#93` `8100690169` (`2026-12-26T18:52:31Z`) qualifie A-43 de « P1 sécurité ». Au `2026-12-27T00:10Z`, le même constat portait **P2** dans `BLOCKERS.md` (titre de section) et **P3** dans la ligne A-43 de `STATUS.md` : trois sévérités pour un seul défaut, chacune introduite sans décision tracée. Second défaut de la même ligne A-43 : elle imposait « **Ne pas empiler sur #132** », alors que l'ordre humain impose une **branche dédiée depuis la tête `68d292a` de #132** et une **PR brouillon explicitement dépendante de #132** (les migrations `0040`–`0043` sont nécessaires).

Décide :
1. **La sévérité publiée par un ordre de travail humain fait foi** tant qu'aucune décision humaine ne la révise. Un cycle ne peut ni la baisser ni la laisser diverger entre registres : `BLOCKERS.md` et `STATUS.md` sont alignés sur **P1** pour A-43.
2. **Aucun registre ne contredit un ordre de travail.** En cas de désaccord, la ligne de registre est réécrite pour refléter l'ordre, et le désaccord est consigné au lieu d'être laissé en place.
3. **Un constat de sécurité documenté comme voulu reste un constat.** `0042` assume que « l'accès à SES PROPRES lignes ne dépend que de l'identité signée » : A-43 n'est donc pas un oubli d'implémentation mais un choix que la `0044` renverse. La migration `0044` doit énoncer ce renversement dans son commentaire ; `0042` n'est pas réécrite.
4. **Toute correction de registre cite sa preuve.** Ici : corps de l'ordre humain `8100690169`, revues `6511949781` et `6511983145`, lecture de `0042_monty_ai_user_scoped_policies.sql` à `68d292a` (7 policies / 3 tables).

Motifs : une sévérité qui baisse à chaque cycle sans décision finit par enterrer un P1 de sécurité ; et une consigne de registre qui interdit ce que l'ordre humain impose fait perdre un cycle entier à l'agent d'implémentation.
Preuves : `#93` `8100690169` ; `BLOCKERS.md` A-43 ; `STATUS.md` ligne A-43 ; `WORK_LOG.md` cycle 00-103 §5 ; `0042_monty_ai_user_scoped_policies.sql` @ `68d292a`.

### D-2026-12-27-04 — Un correctif RLS se vérifie par exécution ; la preuve doit être reproductible sans root

Contexte : cycles 00-102 à 00-105. La migration `0044` (A-43, PR #133) était tour à tour décrite comme « conforme » (lecture du SQL) ou « en cours » (CI), sans qu'aucune session n'ait exécuté ses tests : les cycles 00-90 à 00-93 déclaraient « ni `psql` ni démon Docker », alors que `sudo` fonctionne et que PostgreSQL se monte aussi **sans root** (B-012, cycle 00-106).

Décide :
1. **Un correctif de sécurité RLS ne peut être qualifié de « vérifié » que par exécution** sous PostgreSQL réel, avec le rôle applicatif (`monty_app`, `NOSUPERUSER`/`NOBYPASSRLS`) et un contexte signé — la lecture du diff ne vaut que « constaté ».
2. **La mesure exige une mutation** : retirer la porte ajoutée doit produire au moins un rouge nommé, et le fichier restauré doit laisser `git status` propre. Sans mutation, un test peut passer pour de mauvaises raisons.
3. **La preuve doit être reproductible dans cet environnement.** Docker n'est pas lançable sans privilèges (`dockerd` refuse), mais PostgreSQL s'obtient par `apt-get download postgresql-17 postgresql-client-17 libicu76 libpq5` puis `dpkg-deb -x` + `LD_LIBRARY_PATH` (Debian 13 / snapshot) ; `sudo -n id` donne `uid=0` si l'on préfère `apt-get install`. La méthode employée est consignée avec la mesure.
4. **Une vérification par exécution ne remplace pas une revue indépendante.** Le cycle 00-106 exécute les tests d'un correctif qu'il n'a pas écrit ; sa mesure reste interne et les revues 08/09 sur la tête courante restent dues avant toute fusion.

Motifs : trois cycles ont publié des verdicts de sécurité successifs sur le même correctif sans l'exécuter ; et un correctif RLS qui n'échoue pas sous mutation n'est pas prouvé.
Preuves : `WORK_LOG.md` cycle 00-106 §5 ; `BLOCKERS.md` A-43 et B-012 ; job CI `160878243060` (`Ran 673 tests in 239.861s`).

### D-2026-12-28-01 — Deux agents nommés par un ordre humain s'exécutent en séquence sur un même périmètre ; la revue due d'une P1 non fusionnée n'attend pas la tâche suivante

Contexte : cycle 00-112, ouvert par l'**ordre humain `#93` `8127044426`** (`2026-12-27T18:09:41Z`) : A-44 en **P2**, « responsable unique : agent 02 PostgreSQL/RLS + agent 06 Backend/API (02 responsable, 06 contributeur) », revues **08** et **09** obligatoires, et « **ne pas reprendre A-43** : le correctif `0044` existe déjà dans #133 et ses deux runs CI sont verts, mais les revues 08/09 sur le SHA final manquent encore ». Aucun cycle n'avait traité cet ordre (#87 s'arrêtait à `8108047974`, `00:58Z`).

Décide :
1. **Séquencement, pas parallélisme, sur un même périmètre.** La règle d'équipe (« un seul responsable principal par tâche ; paralléliser seulement des périmètres indépendants ») prime sur la lecture littérale « 02 + 06 » : l'agent **02** reçoit A-44 en entier ce cycle (base de données, repository, route, tests) ; l'agent **06** intervient **au cycle suivant**, sur la branche existante de l'agent 02, une fois son SHA stabilisé. Deux agents sur `legal_agents_router.py` en même temps produiraient des commits concurrents sur les mêmes lignes, pas une revue croisée.
2. **Deux délégations maximum, périmètres indépendants.** Le second créneau est utilisé pour la **revue 08 de A-43 sur `7850885`** (conversation `ebc9596b32f94ae484805a0a6de94bd4`) : lecture seule, autre fichier, autre SHA. « Ne pas reprendre A-43 » interdit de refaire le correctif — **pas** d'exécuter la revue que l'ordre de la veille (`8100690169`) rend obligatoire.
3. **Le CTO ne corrige pas.** Il recoupe le constat A-44 par **lecture du chemin réel** (`get_daily_spend` → `0043` §4 → `run_agent`), publie les chiffres et le périmètre, et laisse l'implémentation et la preuve d'exécution à l'agent 02.
4. **Aucune policy SELECT n'est élargie pour satisfaire un agrégat.** L'élargissement de la lecture de `agent_execution_logs` rouvrirait A-37. Solutions admissibles : agrégat scalaire à moindre privilège (`SECURITY DEFINER`, `search_path` figé, `EXECUTE` au seul rôle runtime), compteur persistant transactionnel, ou **refus explicite avant tout coût facturable**.
5. **Une sévérité d'ordre humain fait foi** : A-44 passe de **P3** (`STATUS.md`) à **P2** dans les deux registres, sans attendre une décision qui la révise (D-2026-12-27-02).
6. **Aucune fusion, aucun push sur `main`, aucun déploiement.** La chaîne `#128 → #129 → #132 → #133` reste bloquée par B-002 (protection de `main` non vérifiable) et par l'absence de revue sur la tête courante. Les états de conversations déléguées sont **déclaratifs** (`WORKING`) et ne sont présentés comme résultats dans aucun rapport.

Motifs : deux agents sur les mêmes fichiers produisent un conflit ; et une P1 dont le correctif existe mais dont la revue manque reste un risque ouvert, quelle que soit la tâche suivante.
Preuves : `#93` `8127044426` et `8100690169` ; `monty-saas/backend/app/db/postgres_v2_ops_repository.py` (`get_daily_spend`) et `monty-saas/backend/app/api/v1/legal_agents_router.py` (`run_autonomous_agent`) à `7850885` ; `monty-saas/backend/alembic/versions/0043_agency_policy_role_gates.sql` §4 ; conversations `6003ab7b02de4ce49389314d643a0258` et `ebc9596b32f94ae484805a0a6de94bd4` ; `WORK_LOG.md` cycle 00-112.

### D-2026-12-28-03 — Quand les créneaux de délégation sont bornés, la revue d'une P1 passe avant celle d'une P2, et la revue de sécurité passe avant la revue QA sur une tête qui introduit un `SECURITY DEFINER`

Contexte : cycle 00-121. Trois revues obligatoires étaient dues en même temps — revue 09 de A-43 (**P1**, tête `7850885`, revue 08 rendue le 28/12 à `00:13Z`), revue 08 de A-44 (**P2**, tête `15af38a8`, 0 revue) et revue 09 de A-44 — pour **deux** créneaux de délégation par cycle. La règle d'équipe plafonne les délégations et interdit deux agents sur le même périmètre.

Décide :
1. **Priorité par sévérité** : une revue manquante sur une tête **P1** passe avant toute revue d'une tête P2. Ici la revue 09 de A-43 est déléguée en premier.
2. **Priorité par nature de risque** : entre deux revues d'une même tête, celle qui instruit un objet nouveau à privilèges élevés (`SECURITY DEFINER`, `GRANT`/`REVOKE`, policy, migration) passe avant la revue QA. Ici la revue 08 de A-44 (fonction `SECURITY DEFINER` propriétaire `monty_auth` BYPASSRLS) passe avant sa revue 09.
3. **Aucune revue n'est déclarée rendue sans corps de revue sur le SHA exact** ; une revue rendue sur une tête antérieure ne compte pas (D-2026-12-27-01). Un état de conversation `WORKING` est **déclaratif** et ne vaut pas résultat.
4. **Une revue déjà rendue ne se re-délègue pas** : la revue 08 de A-43 (`6524610405`, commit `7850885`) est acquise ; le créneau libéré sert à une autre tête.
5. **Les revues restantes sont nommées explicitement** dans le rapport de cycle (ici : revue 09 de A-44), pour qu'aucune ne disparaisse d'un cycle à l'autre.

Motifs : avec deux créneaux et trois revues dues, l'ordre implicite laissait la P1 sans revue QA pendant que des têtes P2 recevaient deux revues ; et une revue QA sur une fonction `SECURITY DEFINER` mal durcie ne détecte pas l'élévation de privilèges que la revue sécurité mesure.
Preuves : revue `6524610405` (`#133`, `7850885`) ; `#142` tête `15af38a8` (0 revue au `01:04Z`) ; `alembic/versions/0045_agent_daily_spend_rpc.sql` (`SECURITY DEFINER`, `OWNER TO monty_auth`, `GRANT EXECUTE TO monty_app`) ; conversations `44de74ac9dd24422b4b6f51f886dfe9b` et `0abf3b27cf8e4252bd7951a3ffd5072d` ; `WORK_LOG.md` cycle 00-121.

### D-2026-12-29-01 — Un ordre humain nommant un responsable unique prime sur la répartition interne : le CTO délègue le code et garde la vérification ; le créneau restant sert la revue exigée sur le SHA final

- Contexte : ordre humain `#93` `8160073984` (`2026-12-28T18:25:27Z`) — cycle 00-124, clôture des trois réserves P3 de la revue 08 sur A-44 (PR #142), responsable unique **agent 06**, agent 02 contributeur, **revue QA 09 obligatoire sur le SHA final**.
- Décision : (1) le CTO **ne code pas** les contrats de réponse qu'il devra valider ; il délègue le code à l'agent 06 sur une branche empilée depuis `15af38a8` et conserve la vérification indépendante (poste PostgreSQL 17.12 + `monty_app` NOSUPERUSER/NOBYPASSRLS + `TestClient` réel). (2) L'agent 02 n'est **pas** délégé ce cycle : l'ordre impose de préserver la fonction `SECURITY DEFINER` et les policies, donc son périmètre d'écriture est vide ; deux écritures concurrentes sur les mêmes fichiers sont exclues (D-2026-12-28-01). (3) Le second créneau de délégation est **réservé** à la revue QA 09 sur le SHA final, qui ne peut être lancée qu'après le push de 06 ; si le SHA n'existe pas à la clôture, la revue reste due et le rapport le nomme explicitement.
- Conséquence assumée : la clôture du cycle peut être déclarative (`WORKING`) sur le livrable de 06. Aucun résultat n'est revendiqué sans corps de revue, sans sortie de test et sans run CI sur le SHA exact.
- Preuves : `#93` `8160073984` ; `#142` tête `15af38a8` (1 revue 08 `6524931085`, 0 revue 09) ; conversation 06 `552669110b6d404392315b576b94256d` ; mesures 00 du `2026-12-29T00:11Z` consignées dans `BLOCKERS.md` (A-44) et `WORK_LOG.md` (cycle 00-124).

### D-2026-12-29-02 — Une délégation ne crée pas sa branche cible : le CTO matérialise la branche empilée avant de déléguer, et il reproduit les défauts par exécution sans écrire le correctif

Contexte : cycle 00-127. L'ordre humain `#93` `8160073984` (`2026-12-28T18:25:27Z`) désigne l'**agent 06** comme responsable unique de la clôture des trois réserves P3 d'A-44 sur la PR #142. La délégation du cycle 00-124 (conversation `552669110b6d404392315b576b94256d`) n'a produit **aucun** livrable : la branche imposée `fix/a44-portal-cost-contract-2026-12-28` répondait `404` aux contrôles `00:34Z`, `00:44Z` et `01:04Z`. À l'inverse, la délégation du cycle 00-112 visait une branche **existante** (`fix/a44-monty-ai-daily-budget-2026-12-27`) et a produit la PR #142.

Décide :
1. **Le CTO crée la branche cible avant de déléguer.** Une référence `refs/heads/<branche>` vide, posée sur le SHA de base exact (`15af38a8`), est réversible et ne contient aucun code ; elle supprime la dépendance à un mécanisme de création de branche que l'API de délégation ne garantit pas. Preuve : `POST /git/refs` → HTTP `201`.
2. **La mission déléguée est autoportante** : branche et SHA de base, fichiers et lignes, réserves numérotées, tests exigés, mutation exigée, commandes de vérification, critères de sortie, interdiction de fusion, obligation de publier un blocage dans `#93` plutôt que de terminer sans trace.
3. **Le CTO reproduit les défauts par exécution mais n'écrit pas le correctif.** La vérification indépendante (PostgreSQL réel, rôle applicatif non superutilisateur, `TestClient` réel) est son travail ; le code reste à l'agent nommé par l'ordre humain, faute de quoi le CTO validerait son propre code (limite de rôle).
4. **Un livrable délégué vide n'est pas un résultat.** Seuls comptent une branche, un SHA, une PR, des tests et une revue ; un état de conversation `WORKING` est **déclaratif**.
5. **Le second créneau de délégation reste réservé** à la revue QA 09 sur le SHA final (D-2026-12-29-01) ; il n'est pas consommé pour compenser un livrable absent.

Motifs : deux cycles ont consommé un créneau de délégation sur une branche inexistante sans le détecter ; et une reproduction par exécution vaut mieux qu'une lecture statique pour instruire une revue de sécurité.
Preuves : `POST /repos/alexandredmingues-cloud/Apps-MAI/git/refs` → `201` (`15af38a8`) ; conversation `87fa2dd9b41b4b049331d019773ec939` ; mesures `WORK_LOG.md` cycle 00-127 §3 ; `tests/test_postgres_a44_daily_budget.py` **17/17 `OK` en 18.40 s** sur PostgreSQL 17.12.

### D-2026-12-29-03 — Un défaut de preuve CI se mesure workflow par workflow : « non exécuté en CI » n'est vrai que du workflow nommé, et la porte qui compte est celle qui tourne sous DSN applicatif

Contexte : cycle 00-132. Les deux revues indépendantes de la PR #133 (08 `6524610405`, 09 `6524927634`), rendues sur le SHA exact `7850885`, convergent sur **un unique P2** : « les 4 tests du chemin applicatif réel (`A43ApplicationPathTests`) ne sont **jamais** exécutés en CI ». Le constat est exact pour `.github/workflows/monty-ci.yml` — l'étape `unittest discover` n'y définit pas `TEST_DATABASE_URL`, et l'étape dédiée « Prove real PostgreSQL persistence and RLS with the app role » ne collecte que `tests.test_postgres_persistence_integration`. Il est **inexact** comme formulation générale : `.github/workflows/web-crm-validation.yml` définit `TEST_DATABASE_URL` au **niveau du job** et lance `unittest discover -s tests` ; sur `7850885`, le job `160878243060` (`Backend tests with PostgreSQL 16`) rend `Ran 673 tests in 239.861s` **`OK`** et les 18 tests A-43 y apparaissent `ok`, dont les 4 tests applicatifs.

Décide :
1. **Un verdict de preuve nomme le workflow et le job.** « Non exécuté en CI » n'est admissible que si l'on cite les workflows examinés ; un dépôt porte plusieurs portes et elles ne collectent pas les mêmes modules.
2. **La porte qui compte est celle qui tourne sous le rôle applicatif.** Un test `_app_dsn()` ne prouve la RLS que si `TEST_DATABASE_URL` pointe un rôle `NOSUPERUSER`/`NOBYPASSRLS` ; un `skip` dans un job sans DSN est un trou de preuve, pas un échec, et il doit être compté comme tel.
3. **Le défaut de preuve se corrige dans le workflow qui skippe, pas dans le test.** Le correctif retenu (PR #147) ajoute le module à l'étape déjà dotée du DSN applicatif ; il ne rend pas le test dépendant d'un environnement implicite.
4. **Un correctif de workflow ne se déclare pas « vérifié » sur la foi d'un run CI** quand le workflow visé ne se déclenche pas sur la branche : la preuve est l'exécution locale de la commande exacte, dans l'environnement que l'étape provisionne, avec mutation.
5. **Un P2 de revue inexact se corrige publiquement** (PR et rapport de cycle), sans réécrire la revue : le constat reste, sa portée est précisée.

Motifs : deux revues de sécurité et de QA ont conclu « jamais exécuté » sur la lecture d'un seul workflow, alors que le job qui a produit `Ran 673 tests` sur le même SHA exécutait ces tests ; et l'inverse — un workflow qui skippe silencieusement — est le vrai risque de preuve.
Preuves : `monty-ci.yml` lignes 45-48 et 73-77 ; `web-crm-validation.yml` lignes 67-69 et 108 ; log du job `160878243060` (`Ran 673 tests in 239.861s`, `OK`, 4 × `A43ApplicationPathTests … ok`) ; mesures `WORK_LOG.md` cycle 00-132 §4 ; PR #147 (commit `a105af7`).

### D-2026-12-30-01 — Un texte libre saisi par un administrateur est un canal de fuite : il se traite comme une donnée sensible, avec contrôle positif et mutation

Contexte : cycle 00-133. La PR #145 avait fermé la fuite des **montants** vers le portail (R1) en conditionnant `daily_spend_euro`/`daily_budget_euro` à `may_view_agency_ai_spend(ctx.role)`. Les deux revues indépendantes de `c6f0953` (08 `6539275194`, 09 `6539173501`) montrent que le contrat « aucun montant exact d'agence vers le portail » reste **incomplet** : `GET /api/v1/agents/catalog` rend `kill_switch_reason` **hors** de cette condition (`legal_agents_router.py:235`), et le 503 de `POST /agents/run` rend `str(exc)` (`:285-288`) alors que `ai_agents_service.py:302-305` concatène ce même motif. Le motif est un texte libre admin de 200 caractères (`:143`) : `"Budget 0.068 EUR / 0.070 EUR depasse"` suffit à rétablir l'oracle financier. L'ordre humain `#93` du 2026-12-29T18:10:42Z élève ce point de P3 à P1.

Décide :
1. **Un champ de texte libre contrôlé par un rôle interne est une surface de restitution**, pas un champ décoratif : il ne se rend jamais verbatim à un rôle non autorisé, et il ne se concatène jamais dans un message d'erreur.
2. **La règle se teste par canal, avec contrôle positif.** Un test de non-fuite doit (a) prouver que la donnée existe pour un rôle autorisé, (b) prouver son absence pour BUYER/SELLER/ASSISTANT sur **chaque** canal de restitution (corps de succès, corps d'erreur 4xx/5xx), et (c) exiger au moins un échec nommé quand la fuite est réintroduite.
3. **L'absence de clé fait foi, pas l'absence de sous-chaîne.** Une assertion « le montant n'apparaît pas dans le JSON » est contournable par un autre nom de clé (constat 09) ; le contrat se vérifie sur la **liste des clés** rendues.
4. **Un ordre humain qui résume des revues ne les remplace pas.** Ses compteurs (« 0 P1 / 0 P2 / 3 P3 ») sont une reformulation : la revue fait foi (0 P1 / 1 P2 / 5 P3 pour 08, 0 P1 / 1 P2 / 6 P3 pour 09). Le fond de l'ordre — deux défauts réels, tous deux reproduits — est conservé ; ses chiffres sont corrigés publiquement.

Motifs : le même cycle avait déjà corrigé la fuite des montants par un test de non-fuite ; un canal voisin (texte libre) rendait cette correction incomplète. Et un P3 de revue est devenu P1 dans l'ordre humain : la priorisation humaine prime, la mesure reste la même.
Preuves : `legal_agents_router.py:232-240` et `:285-288` ; `domain/ai_agents_service.py:143` et `:302-305` ; revue 08 `6539275194` §P3-1 (chaîne reproduite verbatim) ; revue 09 `6539173501` §P3-1 (assertions par sous-chaîne) ; ordre `#93` `2026-12-29T18:10:42Z` ; branche `fix/a44-killswitch-leak-ci-gate-2026-12-29` créée à `c6f0953`, délégation 06 `06107518522d4cc28c170b6b4dc29e19`.

### D-2026-12-30-02 — Deux PR empilées ne doivent pas éditer la même étape CI : la branche qui arrive en second crée une étape autonome, et le séquencement de fusion est explicite

Contexte : cycle 00-133. L'ordre humain du 2026-12-29T18:10:42Z demande à l'agent 06 d'ajouter les deux modules A-44 à `monty-ci.yml`. Or la PR #147 (A-49, tête `a105af7`, base = branche de #133) modifie **la même étape** (« Prove real PostgreSQL persistence and RLS with the app role ») pour y ajouter le module A-43. La branche A-44 demandée part de `c6f0953` (branche de #145, empilée sur #142 → #133) : deux diffs sur les mêmes lignes, dans deux piles différentes, avec des bases non fusionnées.

Décide :
1. **La correction de porte CI demandée par un ordre reste due**, mais elle s'écrit de préférence comme une **étape autonome** (nom, DSN et commande propres) plutôt que comme une réécriture de la ligne existante : le conflit devient textuel-local et l'intention reste lisible.
2. **Le séquencement de fusion est un livrable du CTO**, pas une conséquence implicite : l'ordre retenu est #147 (A-49) **puis** la branche A-44, avec rebasage de la seconde sur la première. Tant que `main` n'est pas protégée (B-002) et que la chaîne n'est pas fusionnée, aucun des deux correctifs n'est « appliqué ».
3. **Un correctif de workflow sans run CI n'est pas « vérifié »** (D-2026-12-29-03 §4) : `monty-ci.yml` ne se déclenche que sur `main`/`develop`, donc la preuve reste l'exécution locale de la commande exacte dans l'environnement que l'étape provisionne, plus la mutation.
4. **Le blocage est tracé** : A-50 porte le conflit, ses options et la décision attendue ; il ne bloque pas la rédaction du correctif, seulement sa fusion.

Motifs : deux revues indépendantes ont déjà relevé que la porte `main`/`develop` n'exécutait pas les modules de sécurité ; la réponse naturelle — ajouter le module à l'étape qui porte le DSN — est la même pour A-43 et A-44, d'où collision garantie sur une pile de brouillons.
Preuves : `monty-ci.yml:45-48` et `:73-77` ; diff #147 = 1 fichier `+5/−1` sur cette étape ; ordre `#93` §4 (commande et DSN exigés) ; `#147` base `fix/a43-monty-ai-identity-membership-2026-12-27`, nouvelle branche base `c6f0953` ; `main` `03c5933`, `protected: false` (B-002).

### D-2026-12-30-03 — Un événement `push` peut être la création d'une branche de délégation sans commit : il se vérifie comme tel, et un verdict « non exécuté en CI » nomme le workflow qui skippe

Contexte : cycle 00-135. Le webhook `push` reçu porte `created: true`, `commits: []`, `before` = zéros → `after` = `c6f0953` sur `fix/a44-killswitch-leak-ci-gate-2026-12-29`. Cette branche a été créée par le **cycle 00-133** (`POST /git/refs` → `201`) comme cible de la délégation agent 06 (D-2026-12-29-02) ; elle est **vide** et pointe la tête de la PR #145. Le payload liste 10 fichiers, mais ce sont ceux de `c6f0953` (déjà dans #145), **aucun fichier n'est modifié par ce push**. Le run CI déclenché (`52643069009`, `MON-AGENT Web CRM Validation`, `fix/**`) est **3/3 vert** et exécute **les 30 cas A-44** (0 `skipped`), alors que `monty-ci.yml` (porte `main`/`develop`) ne les exécute pas.

Décide :
1. **Un push de création de branche sans commit n'est pas un livrable.** Le rapport le dit explicitement, ne revendique aucune correction et renvoie à la délégation qui doit produire le contenu. On ne confond pas « branche créée » avec « correctif poussé ».
2. **Les fichiers d'un payload `push` de création de ref sont ceux du commit pointé, pas un diff.** Le compte des fichiers modifiés par le push est **zéro** ; on le vérifie via `commits: []` et `before` = zéros.
3. **Un verdict « non exécuté en CI » nomme le workflow et le job** (prolonge D-2026-12-29-03) : ici D2 est vrai de `monty-ci.yml` et faux de `web-crm-validation.yml`, qui exécute les 30 cas sous DSN applicatif.
4. **La délégation D2 vise le workflow qui skippe** (`monty-ci.yml`), pas un test qui dépend d'un environnement implicite ; un correctif de workflow ne se déclare pas vérifié sur la foi d'un run d'un autre workflow.

Motifs : un handler de push qui lit le payload sans vérifier `commits: []` pourrait annoncer un correctif inexistant ; et deux revues antérieures ont déjà conclu « jamais exécuté » sur la lecture d'un seul workflow.
Preuves : payload `push` (`created: true`, `commits: []`, `before` `000…`, `after` `c6f0953`) ; `GET /branches/fix/a44-killswitch-leak-ci-gate-2026-12-29` → `c6f0953` (`00:19Z`) ; run `52643069009` (3 jobs `success`, log job `162909408432` = `Ran 703 tests in 347.693s` `OK`, 30 cas A-44 `ok`, 0 `skipped`) ; `web-crm-validation.yml:67-69` et `:108` ; `monty-ci.yml:45-48` et `:73-77` ; `test_postgres_a44_daily_budget.py:133-135` (`skipTest` sans DSN) ; cycle 00-133 (création de la branche).

### D-2026-12-30-04 — Un correctif de fuite se valide par mutation reproductible sur le SHA livré, et la preuve d'une étape CI se limite aux workflows qui la déclenchent

Contexte : cycle 00-137. Le push `9bc8844` (branche `fix/a44-killswitch-leak-ci-gate-2026-12-29`, PR #148) livre D1 (`kill_switch_reason` réservé aux rôles `may_view_agency_ai_spend`, 503 générique `_PORTAL_KILL_SWITCH_DETAIL` au portail) et D2 (étape autonome dans `monty-ci.yml` exécutant les deux modules A-44 sous le DSN `monty_app`). Sur ce poste, PostgreSQL 16.16 réel avec `monty_app` NOSUPERUSER/NOBYPASSRLS : les deux modules rendent `Ran 36 tests in 43.844s` `OK` sur la tête, `FAILED (failures=4)` après retour du routeur à `c6f0953` (les 4 cas de fuite BUYER/SELLER), `skipped=36` sans DSN, et la suite complète `Ran 709 tests … OK (skipped=9)`. La CI de la branche est verte (`Ran 709 tests in 246.263s` `OK`), mais elle ne déclenche pas `monty-ci.yml`.

Décide :
1. **Aucun correctif de confidentialité n'est accepté sans mutation reproductible** : remettre le code fautif doit faire échouer **nommément** les cas ajoutés, et le rapport cite les cas et les messages de fuite observés.
2. **Un test qui ne s'exécute pas n'est pas une preuve** : le même module doit être lancé sans DSN pour montrer `skipped`, puis avec DSN pour montrer `OK` — c'est ce couple qui prouve D2.
3. **La preuve CI d'une étape est bornée aux workflows qui la déclenchent.** Une étape ajoutée à `monty-ci.yml` (porte `main`/`develop`) n'est **pas** prouvée par un run `web-crm-validation.yml` sur une branche `fix/**` ; la réserve reste ouverte jusqu'à une PR visant `main` ou une fusion.
4. **Une livraison n'ouvre pas la fusion** : PR #148 reste brouillon, base empilée, 0 revue ; les revues 08 et 09 sur `9bc8844` restent dues (D-2026-12-29-03).

Motifs : deux cycles avaient déjà reproduit la fuite par lecture ; la seule mesure qui distingue « corrigé » de « non corrigé » est la mutation, et la seule mesure qui distingue « exécuté » de « sauté » est la comparaison avec et sans DSN.
Preuves : `9bc8844` (`legal_agents_router.py` +12/−1, `test_postgres_a44_portal_cost_contract.py` +86/−0, `monty-ci.yml` +6/−0) ; exécutions locales (`36 tests OK`, `failures=4` en mutation, `skipped=36` sans DSN, `709 tests OK`) ; CI run `52645238387` (job `162916720278`, `Ran 709 tests in 246.263s` `OK`) ; `monty-ci.yml:3-8` (`on: push/pull_request` → `main`/`develop`) ; PR #148 (`draft: true`, base `fix/a44-portal-cost-contract-2026-12-28`, 0 revue) ; `frontend/src/lib/types.ts:595` (P3-1).

### D-2026-12-30-08 — Deux revues « COMMENTED » ne valent pas feu vert pour une pile de brouillons ; un défaut de sécurité inter-agences s'extrait en bloc propre et s'arbitre au niveau produit avant tout code

Contexte : cycle 00-141. Les deux revues indépendantes déléguées au cycle 00-140 sont rendues sur les SHA exacts. Revue **08 (sécurité) sur PR #148** (`9bc8844`, `2026-12-30T01:13:06Z`) : **0 P1 / 2 P2 / 5 P3**, D1 conforme (mutation → 4 rouges nommés), D2 localement OK mais non exercée ; **les 2 P2** décrivent un kill-switch **global** (`agent_governance_state.scope_key='global'`) qui laisse un DIRECTOR d'agence B **lire** le motif d'agence A et **couper** les agents de A. Revue **09 (QA) sur PR #147** (`a105af7`, `2026-12-30T01:07:11Z`) : **0 P1 / 1 P2 / 2 P3**, le diff est correct mais l'étape `monty-ci.yml` n'est **exercée par aucune CI de cette pile**.

Décide :
1. **Deux revues indépendantes « COMMENTED » ne sont pas un feu vert** : tant qu'un P2 est ouvert sur chacune, la pile `#148 → #145 → #142 → #133` et #147 restent **non fusionnées**. Aucune fusion, aucun push sur `main` (d'autant que `main` n'est pas protégée — B-002).
2. **Un défaut de sécurité distinct s'extrait en bloc propre.** Le caractère global du kill-switch n'est pas une réserve de forme de D1/D2 : c'est un défaut d'isolation inter-agences indépendant, consigné en **A-51 (P2)** avec preuves statique et par exécution.
3. **Un défaut de sécurité qui touche un choix de produit s'arbitre avant le code.** « Kill-switch global assumé » vs « par agence » est une décision produit ; le CTO la **remonte** (options 1/2/3 de A-51) au lieu de trancher seul, et **n'écrit pas** le correctif (limite de rôle : ne pas valider un travail critique de soi-même). Correctif à confier à **06** (+ **02** si schéma), avec **test d'isolation B→A en lecture et en écriture** et **mutation rouge**, puis revues 08 et 09 sur le SHA final.
4. **La preuve CI d'une étape bornée aux workflows qui la déclenchent s'applique aussi à A-49** (prolonge D-2026-12-29-03 §4 et D-2026-12-30-04 §3) : #147 n'est fusionnable qu'après un run `monty-ci` sur une PR visant `main`/`develop`, montrant l'étape verte avec **0 skip**.
5. **Pas de nouveau commit de simple vérification documentaire** (D-2026-12-30-07) : le commit de ce cycle consigne des **revues rendues** et un **nouveau bloc P2**, pas la vérification d'un commit documentaire antérieur.

Motifs : deux revues indépendantes ont déjà mesuré la fuite de montants (A-44) par un canal voisin (texte libre) ; ici le même texte libre fuit **entre agences** et permet un **DoS inter-agences**. Confondre ce défaut avec D1/D2 ferait fermer A-44 en laissant un P2 réel non tracé.
Preuves : revues #148 `2026-12-30T01:13:06Z` (08) et #147 `2026-12-30T01:07:11Z` (09) ; `postgres_v2_ops_repository.py` `get_kill_switch_state`/`set_kill_switch_state` (ligne `scope_key='global'`, garde `AGENCY_MANAGE|NEWS_ADMIN`) ; `legal_agents_router.py:193-211` (`GET /agents/catalog`) ; reproductions PostgreSQL de la revue 08 (lecture B→A, écriture B→A) ; `main` `03c5933` `protected: false`, `rulesets: []` (B-002).

### D-2026-12-30-09 — Un défaut mesuré qui n'est pas au registre n'existe pas : A-48 est rouvert et assigné ; un arbitrage produit se prépare par une note PO, il ne se tranche pas par un agent

Contexte : cycle 00-144. Le cycle parallèle 00-143 (`2026-12-30T03:06Z`) a conclu, à juste titre, qu'aucune tâche **P0/P1** n'était traitable (B-001, B-002, B-003 exigent une action humaine ; A-51 exige un arbitrage produit). Mais le registre `BLOCKERS.md` ne contenait **aucun** bloc **A-48** : l'instabilité du job backend (`DeadlockDetected` sous `alembic upgrade head`, adversaire autovacuum sur `monty_private.rls_context_secrets`) est mesurée depuis le cycle 00-103 et n'existait que dans `WORK_LOG.md`. Un défaut de stabilité CI non tracé est donc resté hors de toute priorisation pendant 40 cycles, alors qu'il est **réversible, sans impact production et testable localement**.

Décide :
1. **Tout défaut mesuré est porté au registre `BLOCKERS.md` dans le cycle où il est mesuré**, même P3 : un constat qui ne vit que dans le journal ne peut pas être priorisé, donc n'est pas géré. A-48 est ouvert ce cycle avec ses deux occurrences CI, sa cause profonde et ses critères d'acceptation.
2. **A-48 est une tâche légitime pour un cycle « sans P0/P1 traitable »** : elle est bornée, réversible, sans production, sans donnée réelle et sans affaiblissement de preuve. Responsable **09 QA**, revue **10 DevOps**, base **`main`** (correction indépendante de la pile A-43/A-44 — pas de nouvelle pile de brouillons).
3. **Un correctif de harnais se prouve par répétition, pas par un run vert unique** : le défaut est intermittent par nature ; l'acceptation exige ≥ 5 exécutions consécutives du module de migrations et ≥ 2 de la suite complète sous `monty_app`, avec comptes `Ran`/`skipped` exacts et compte de tests inchangé. Un correctif qui supprime, désactive ou relâche un test est refusé d'office.
4. **Un arbitrage produit ne se tranche pas par un agent** : A-51 reste une décision humaine (options 1/2/3). Ce cycle fait préparer par **12 PO** une note d'arbitrage (`docs/all-hands/A51_ARBITRAGE_PRODUIT.md`, un seul fichier, aucune mesure revendiquée) pour que l'humain décide sur pièces. La note **recommande**, elle ne décide pas.
5. **Une délégation n'est pas un livrable** (prolonge D-2026-12-30-03 §1) : les deux délégations de ce cycle sont notées `WORKING`/déclaratives ; aucun correctif, aucune note n'est revendiqué avant commit vérifié sur la branche.

Motifs : le cycle précédent a eu raison de refuser l'activité artificielle, mais son audit s'est appuyé sur le seul registre — or le registre avait un trou. La réponse correcte n'était ni un rapport de plus ni un arrêt, mais la remise au registre et l'assignation d'un travail réel.
Preuves : `BLOCKERS.md` (aucun bloc `A-48` avant ce commit, `grep A-48` vide) ; `WORK_LOG.md` blocs 00-103/00-104 ; deux occurrences CI (`52030246756`/job `160874702703` puis `52648645554`/job `162928136360`, les deux reruns verts) ; `test_postgres_migrations_integration.py:129-134` (seul `public` est supprimé) ; branches créées `fix/a48-ci-deadlock-harness-2026-12-30` (`03c5933`) et `docs/a51-arbitrage-produit-2026-12-30` (`36f5edf`) ; délégations `e8778f5173be4fdeb180f53e0e7425b1` (09) et `a60cfd66e47b46faaffe2653c5f4377d` (12).

### D-2026-12-31-01 — Un correctif de harnais se vérifie par exécution et par mutation ; un défaut trouvé dans la branche d'un autre responsable se publie, il ne se corrige pas à sa place

Contexte : cycle 00-145. Le push `65d6f0e` (branche `fix/a48-ci-deadlock-harness-2026-12-31`, PR **#149** brouillon) livre le correctif d'**A-48** — `setUp()` supprime aussi `monty_private`, `_alembic()` rejoue une commande sur `SQLSTATE 40P01` de façon bornée, 4 tests de harnais ajoutés. La CI du push est verte côté backend (`Ran 560 tests in 120.530s`, job `163727015691`) et ne montre aucun échec lié au push. Mais un run vert ne prouve pas qu'un test de harnais **détecte** quoi que ce soit : le correctif porte précisément sur une instabilité intermittente, donc la seule preuve acceptable est de **faire échouer** les nouveaux tests.

Décide :
1. **Un correctif de harnais se vérifie par exécution sous PostgreSQL réel et par mutation**, pas par un run vert : le cycle a monté `postgres:16`, rejoué le module (`Ran 149 tests in 173.287s` `OK`) et appliqué **3 mutations** qui tuent chacune exactement le test visé (M1 → résidu `monty_private` conservé, M2 → aucun retry, M3 → retry aveugle). Une revue de harnais qui ne mute pas ne prouve que la syntaxe.
2. **Un défaut résiduel trouvé dans la branche d'un autre responsable se publie, il ne se corrige pas à sa place** (prolonge D-2026-12-30-03 §1, un seul responsable par tâche) : le paramètre `sleep` de `_retry_on_deadlock` est **inopérant** (corps en `time.sleep`), donc 6 s d'attente réelle en CI et une API de test trompeuse ; ce cycle le **mesure et le publie** (PR #149, `BLOCKERS.md`, `#87`) et laisse 09 QA corriger.
3. **A-48 ne se ferme pas sur un correctif livré** : elle exige la revue indépendante de la tête, le critère de répétition (≥ 5 exécutions du module, ≥ 2 suites complètes sous `monty_app`) et l'absence de `[A-48] deadlock …` dans les logs CI suivants — sans quoi le retry pourrait **masquer** un deadlock résiduel au lieu de le supprimer.
4. **Une cause profonde mesurée n'est pas généralisée par confort** : sur les deux occurrences CI citées, une seule nomme un worker autovacuum ; la seconde nomme deux backends. Le registre conserve cette distinction au lieu d'écrire « autovacuum » partout.

Motifs : le cycle 00-144 a ouvert A-48 et délégué ; le cycle 00-145 reçoit le correctif. Le risque réel n'était pas que le correctif soit faux, mais qu'il soit **cru sur parole** : un harnais qui rejoue un deadlock est un harnais qui peut aussi cacher un échec, et des tests dont l'attente injectée ne fonctionne pas donnent une fausse impression de maîtrise du temps d'exécution. Vérifier par mutation et publier le défaut résiduel coûte deux heures et ferme les deux angles morts.

Preuves : push `65d6f0e` (1 fichier `+111/−8`, parent `03c5933`) ; `Ran 149 tests in 173.287s` `OK` sous `postgres:16` local (base `monty_test`) ; mutations M1 (`'monty_private.a48_marker' is not None`), M2 (`1 != 2`, `1 != 3`), M3 (`3 != 1`), référence `Ran 4 tests in 10.141s` `OK` ; CI `65d6f0e` (`Backend` `success` job `163727015691`, 2 rouges = B-003) ; log CI `02:27:48.669Z`/`02:27:50.676Z`/`02:27:54.676Z` (6 s d'attente réelle) ; `test_postgres_migrations_integration.py` l.133 (paramètre `sleep`) et l.142 (`time.sleep`) ; run `52648645554` tentative 1 job `162928136360` (`DeadlockDetected`, `Ran 556 tests in 115.005s`, rerun vert `162929949199`) ; PR #149 `draft: true`, 0 revue.

### D-2026-12-31-02 — Un paramètre de test mort se prouve fermé par mutation, pas par la lecture du diff ; un critère d'acceptation à moitié satisfait ne ferme pas un blocage

Contexte : cycle 00-148. Le push `d52b90c` (branche `fix/a48-ci-deadlock-harness-2026-12-31`, PR **#149** brouillon) remplace `time.sleep(2 * attempt)` par `sleep(2 * attempt)` dans `_retry_on_deadlock` et ajoute deux tests (`attempts=3` → délais `(2, 4)`, durée < 1 s ; `attempts=1` → aucun appel). C'est exactement le P3 publié au cycle 00-145. La question n'était pas « le diff est-il plausible » mais « le paramètre est-il désormais réellement utilisé, et l'attente réelle a-t-elle disparu ».

Décide :
1. **Un paramètre injecté mort se vérifie par mutation, pas par lecture** : retirer `sleep(...)` au profit de `time.sleep(...)` doit rougir le test dédié. Mesuré : `CiHarnessStabilityTests` `FAILED (failures=1)`, `AssertionError: Lists differ: [] != [2, 4]`, durée de classe **2,032 s → 16,006 s**. Un test qui « passe » sur un paramètre inutilisé ne prouve rien.
2. **La preuve de répétition se produit sur la tête courante, pas sur la tête précédente** : 5 exécutions consécutives du module sur `d52b90c` (**157,164 / 160,164 / 158,023 / 158,211 / 160,010 s**, `Ran 151 tests` `OK`), avec **5 seules lignes `[A-48] deadlock`, toutes synthétiques** — la répétition ne vaut que si l'absence de reprise réelle est vérifiée, pas seulement l'absence de rouge.
3. **Un critère d'acceptation partiellement satisfait ne ferme pas un blocage** : « ≥ 5 exécutions du module » est satisfait localement, mais « ≥ 2 suites complètes sous `monty_app` (NOSUPERUSER/NOBYPASSRLS) » et « revue indépendante de la tête » ne le sont pas → **A-48 reste OUVERTE**, PR #149 reste **brouillon**, aucune fusion.
4. **Une revendication plus précise que la mesure se signale sans être bloquante** : le message de commit annonce 142–148 s par exécution, mesuré 157–160 s ; le compte `151 tests` est exact. Le fait est consigné, pas corrigé à la place de l'auteur (prolonge D-2026-12-31-01 §2).

Motifs : le cycle 00-145 avait trouvé le paramètre mort en lisant le code ; le cycle 00-148 devait établir qu'il est vivant, et que l'attente réelle a bien disparu (la classe passe de 6 s à 1,3 s en CI). Le risque réel n'était pas un test faux, mais un test qui **croît** contrôler le temps d'exécution sans le contrôler : c'est le même angle mort que celui qui a laissé A-48 invisible pendant 40 cycles, un défaut de preuve pris pour un défaut produit.

Preuves : push `d52b90c` (1 fichier `+35/−1`, parent `65d6f0e`, `2026-12-31T03:29:38Z`) ; `sleep(2 * attempt)` l.142 et `sleep=time.sleep` l.133 ; `grep -c "    def test_"` = 151 (contre 149 sur `65d6f0e`) ; PostgreSQL 16.2 embarqué sans root, `Ran 151 tests in 157.164s` `OK` puis 5 runs verts ; `grep -c "\[A-48\] deadlock"` = **5** sur la 5e exécution (4 × libellé vide, 1 × « alembic upgrade head ») ; mutation M1 → `FAILED (failures=1)`, `[] != [2, 4]`, 2,032 s → 16,006 s ; CI `d52b90c` : `Backend` `success` job `163759420898` (`Ran 562 tests in 106.794s` `OK (skipped=11)`), classe `CiHarnessStabilityTests` `03:45:58Z → 03:45:59Z`, 2 rouges = **B-003** identiques sur le parent ; PR #149 `draft: true`, tête `d52b90c`, **0 revue sur cette tête**.


### D-2026-12-31-03 — Un check-run se compte par `total_count`, pas par noms distincts

Contexte : cycle 00-149. Le bloc 00-148 annonce « 11 check-runs » pour le push `d52b90c` ; l'API GitHub rend `total_count=14` pour ce SHA. Les trois écarts viennent de workflows rejoués sur le même commit (`Playwright E2E`, `Frontend lint, typecheck and production build`, `Backend tests with PostgreSQL 16`), qui produisent deux check-runs de même nom. Le même défaut avait déjà été relevé au cycle 00-147 (bloc 00-146 : 13 annoncés, 14 réels) : c'est la troisième occurrence.

Décide :
1. **Le nombre de check-runs d'un commit se lit dans `total_count`**, jamais dans le nombre de noms distincts ni dans le nombre de jobs visibles dans l'interface.
2. **Quand un nom apparaît deux fois, le document le dit** (« 14 check-runs, 11 noms distincts »), pour que le lecteur ne conclue pas à une incohérence.
3. **Un comptage faux dans un bloc clos se corrige dans les documents vivants** (`STATUS`, `BLOCKERS`) et se consigne dans le bloc du cycle suivant ; le bloc clos n'est pas réécrit.

Motifs : un compteur faux n'a aucun impact produit, mais il est le seul chiffre que ce rapport demande de croire sans le recalculer ; trois occurrences montrent que la lecture « noms distincts » est le réflexe naturel et doit être explicitement interdite.

Preuves : `GET /commits/d52b90c/check-runs` → `total_count=14`, 11 noms distincts, `Playwright E2E` ×2 (`03:51:52Z`, `03:58:12Z`), `Frontend lint…` ×2 (`03:45:35Z`, `03:52:45Z`), `Backend tests with PostgreSQL 16` ×2 (`03:49:05Z`, `03:55:50Z`) ; `GET /commits/65d6f0e/check-runs` → `total_count=14` ; bloc 00-146 §4 (« 13 check-runs ») ; bloc 00-148 §3 (« 11 check-runs ») ; corrections dans `STATUS` (en-tête 00-148) et `BLOCKERS` preuve 4.

### D-2026-12-31-04 — Une revue « due » se vérifie par l'API avant d'être déclarée manquante ou redéléguée

Contexte : cycle 00-151. Trois revues réelles étaient portées « manquantes » par le registre : PR #145 (`c6f0953`) avait 09 QA `6539173501` et 08 `6539275194` depuis le `2026-12-29`, PR #147 (`a105af7`) avait 09 QA `6553778465` depuis le `2026-12-30`, alors que `STATUS` (A-43, A-44, A-49) et `BLOCKERS` annonçaient « reste dû » et « 0 revue ». Cause : la ligne est écrite au moment de la délégation, jamais relue après publication. Effet mesuré : une délégation 08 inutile a été lancée sur `c6f0953` dans ce cycle même.

Décide :
1. **Avant d'écrire « 0 revue » ou « reste dû », lire `GET /repos/{owner}/{repo}/pulls/{n}/reviews`** et comparer `commit_id` au SHA de la tête visée ; le SHA examiné fait partie de la citation.
2. **Une ligne de registre qui annonce une revue due porte la date de la dernière vérification de cette dette**, pour qu'une ligne de plus de 24 h soit traitée comme non fiable.
3. **Une délégation de revue ne part jamais sur la seule foi du registre** : elle part après le recoupement du point 1. Si la revue existe déjà sur le SHA exact, on ne redélègue pas ; on cite l'existant.
4. **Une délégation inutile se consigne comme défaut de cycle**, avec son identifiant de conversation, et ne se présente pas comme une preuve.

Motifs : le registre est la seule source de priorisation des cycles suivants ; une dette imaginaire consomme une délégation et déplace l'attention loin des vrais manques. Le coût du contrôle est une requête HTTP.

Preuves : `GET /pulls/145/reviews` → `6539173501` (`2026-12-29T02:24:18Z`, `commit_id` `c6f0953`), `6539275194` (`02:39:22Z`, même `commit_id`) ; `GET /pulls/147/reviews` → `6553778465` (`2026-12-30T01:07:11Z`, `commit_id` `a105af7`) ; délégation 08 du cycle 00-151 = conversation `abe15eaabf2b489c82856c8c51be0cf1`.

### D-2026-12-31-05 — Le comptage des commentaires d'une issue se mesure à l'heure d'écriture

Contexte : cycle 00-153. Le bloc 00-152 annonce « `#87` **307** commentaires avant ce rapport ». Par pagination (`GET /issues/87/comments?per_page=1`, en-tête `Link` → `page=312`), l'issue portait **311** commentaires à `04:22:30Z` et le rapport du cycle 00-152 est le **312e** (`8244069451`, `04:22:41Z`) ; 307 est le compte observé vers `04:19Z`. C'est le troisième comptage faux de la même famille (cycles 00-149 et 00-150 : check-runs).

Décide :
1. **Un comptage de commentaires se lit au moment de l'écriture**, via l'en-tête `Link` (`rel="last"`) sur `per_page=1`, jamais en recopiant le chiffre du cycle précédent.
2. **Le chiffre publié porte son heure de mesure** ; s'il est antérieur à la fenêtre du cycle, il est daté.
3. **Un comptage faux dans un bloc clos se corrige dans les documents vivants** (`STATUS`, bloc du cycle suivant) et se consigne ; le bloc clos n'est pas réécrit (règle D-2026-12-31-03, point 3).

Motifs : l'issue #87 reçoit plusieurs commentaires par cycle (agents 00/08/09) ; un compteur recopié vieillit de plusieurs unités en quelques minutes, et c'est un chiffre que le lecteur ne recalcule pas.

Preuves : `GET /issues/87/comments?per_page=1` → `Link … page=312` ; commentaire `8244069451` (`2026-12-31T04:22:41Z`, cycle 00-152) = 312e ; commentaire `8244001750` (`04:19:03Z`, cycle 00-151) = 307e ; bloc 00-152 §3 (« 307 commentaires avant ce rapport »).

### D-2026-12-31-06 — Une référence de ligne porte le `ref` sur lequel elle a été relevée ; un état de revue se relit à l'heure d'écriture

Contexte : cycle 00-154. Deux défauts de forme du bloc 00-153, corrigés dans les documents vivants. (1) `web-crm-validation.yml` est cité par numéros de ligne sans `ref` : `TEST_DATABASE_URL` (monty_app) est **l.68** sur la branche documentaire (`153440e`) mais **l.69** sur `d52b90c`, et `l.131-132`, annoncés `node-version`/`cache: npm`, sont en réalité `with:` / `node-version` — `cache: npm` est **l.133**. (2) Le bloc affirmait « délégation 09 sur `d52b90c` non rendue … PR #149 ne porte toujours qu'une revue » alors que la revue `6570193747` (`commit_id` `d52b90c`) était soumise à `04:26:28Z`, soit **79 s avant le commit** (`04:27:47Z`) — récidive de D-2026-12-31-04 §1.

Décide :
1. **Toute référence de ligne cite le `ref` (SHA) sur lequel elle a été relevée** : un même fichier n'a pas les mêmes numéros d'une branche à l'autre, et une ligne citée sans `ref` n'est pas une preuve.
2. **Un état de revue (« 0 revue », « non rendue ») se relit par l'API au moment de la rédaction**, et la phrase porte l'heure de la mesure.
3. **Une revue rendue pendant la fenêtre du cycle invalide toute affirmation antérieure du même cycle** : la ligne de registre est corrigée avant publication, pas au cycle suivant.

Motifs : ces deux erreurs ne changent aucune décision de fond, mais elles abîment la confiance dans les preuves citées ; le coût du contrôle est d'une requête HTTP et d'un `ref`.

Preuves : `GET /contents/.github/workflows/web-crm-validation.yml?ref=153440e` → l.68 / 101 / 112 / 132 / 133 ; `?ref=d52b90c` → l.69 / 102 / 113 / 133 / 134 ; `GET /pulls/149/reviews` → `6569387728` (`02:36:42Z`, `65d6f0e`) et `6570193747` (`04:26:28Z`, `d52b90c`) ; commit du bloc 00-153 = `153440e`, `04:27:47Z`.

### D-2026-12-31-07 — L'heure d'un en-tête de cycle ne dépasse jamais celle de son commit ; l'absence de récidive A-31 se compare, elle ne s'affirme pas

Contexte : cycle 00-155. Le bloc 00-154 (`15cbfd2`, `2026-12-31T04:33:42Z`) porte un en-tête `STATUS` daté `04:36Z` et une fenêtre `WORK_LOG` `04:28Z → 04:36Z`, soit 2 min 18 s **après** son propre commit. Dans le même paragraphe, le bloc écrit « l'en-tête `STATUS` (`04:33Z`) … antérieures au commit de ce bloc » **et** « Aucune récidive A-31 (en-tête `04:36Z` … toutes antérieures au commit de ce bloc) ». Les deux phrases ne peuvent pas être vraies ; la seconde est fausse. Le commit de suivi `36be56f` (`04:33:53Z`) a corrigé l'heure de mesure du comptage `#87` (`04:34Z` → `04:33Z`) mais a laissé `04:36Z`. C'est la récidive A-31 la plus récente d'une série déjà consignée (cycles 00-70, 00-78, 00-134, 00-138, 00-146, 00-153).

Décide :
1. **L'heure d'un en-tête de cycle et la borne de sa fenêtre ne dépassent jamais l'heure de commit du bloc** : elles sont écrites au moment de la dernière mesure, et le commit suit immédiatement.
2. **L'absence de récidive A-31 se prouve par comparaison** : relever tous les horodatages introduits par le bloc et vérifier qu'aucun n'est postérieur à `committer.date` du commit. Une phrase « aucune récidive » sans cette comparaison n'est pas une preuve.
3. **Deux horodatages contradictoires dans le même bloc sont un défaut, pas une nuance** : la correction porte sur le document vivant (`STATUS`), le bloc clos n'est pas réécrit (D-2026-12-31-03 §3).

Motifs : l'horodatage est la seule preuve d'antériorité d'un cycle sur l'événement qu'il vérifie ; un en-tête futur rend invérifiable tout ce qui en dépend, et l'affirmation inverse transforme une erreur de forme en déclaration fausse.

Preuves : `GET /commits/15cbfd2` → `committer.date = 2026-12-31T04:33:42Z` ; `STATUS.md` à `15cbfd2` → l.3 `2026-12-31T04:36Z` ; `WORK_LOG.md` à `15cbfd2` → titre du bloc 00-154 `04:28Z → 04:36Z` ; `GET /commits/36be56f` → `04:33:53Z`, diff `STATUS` seul (`04:34Z` → `04:33Z`) ; `git diff 15cbfd2 36be56f` → 1 insertion, 1 suppression.

### D-2027-01-01-01 — Un test qui exerce un helper journalisé injecte son journal et n'emprunte jamais le libellé de production

Contexte : cycle 00-156, revue indépendante du push `37a0632` (A-48, PR #150). Les trois tests purs qui exercent `_retry_on_deadlock` (`test_deadlock_reported_by_ci_is_retried`, `test_retry_injects_sleep_instead_of_waiting_for_real`, `test_deadlock_retry_is_bounded`) laissent le paramètre `log` sur sa valeur par défaut (`_log_to_stderr`) et utilisent, pour le premier, le **libellé de production** `label="alembic upgrade head"` (l.544). Résultat mesuré : la suite complète produit **8 lignes `[A-48]`**, exactement reproductibles en lançant les seules classes pures (2 + 3 + 3). Une reprise **réelle** — le seul signal qui compte pour A-48 — serait donc **indiscernable** d'une reprise fictive dans un log CI, et l'affirmation « aucune reprise réelle » ne peut plus être établie par lecture du log.

Décide :
1. **Un test qui exerce un helper journalisé injecte son journal** (`log=collector.append`) : le journal de production reste réservé aux exécutions réelles.
2. **Un test n'emprunte jamais un libellé de production** : soit `label=""`, soit un préfixe explicite (`test:`), de sorte qu'une ligne de journal réelle soit identifiable sans ambiguïté.
3. **Un test qui vérifie une propriété d'observabilité vérifie aussi l'absence de bruit** : lorsqu'un helper journalise, le test assertif sur le contenu vérifie le journal collecté, pas la sortie standard du processus.

Motifs : la valeur d'un journal de reprise tient à ce qu'il permet de distinguer une vraie reprise d'une simulation ; un libellé partagé entre test et production détruit cette distinction et rend invérifiable l'affirmation la plus importante du correctif.

Preuves : `monty-saas/backend/tests/test_postgres_migrations_integration.py` à `37a0632` — `test_deadlock_reported_by_ci_is_retried` l.544 (`label="alembic upgrade head"`, `log` par défaut), `test_retry_injects_sleep_instead_of_waiting_for_real` l.560 et `test_deadlock_retry_is_bounded` l.606 (`log` par défaut) ; contre-exemples déjà conformes : `test_each_retry_and_the_final_outcome_are_logged` l.655-656 et `test_recovered_deadlock_logs_success_after_retry` l.679 (`log=messages.append`). Mesure : suite complète `Ran 569 tests in 157.601s` `OK (skipped=19)` → 8 lignes `[A-48]` ; exécution des seules `DeadlockRetryPolicyTests` + `HarnessGatingTests` → les **mêmes 8 lignes**.

### D-2027-01-01-02 — Une revue se compte par SHA au moment d'écrire, jamais à l'ouverture du cycle

Contexte : cycle 00-157, vérification du push documentaire `5db4329` (bloc 00-156). Ce bloc affirme « **0 revue** » sur la PR #150 (§1), « **0 revue sur `37a0632`** » (P3-D), et le répète dans `STATUS`, `BLOCKERS` (Preuve 6) et le rapport `#87` (`8269287312`). Or `GET /pulls/150/reviews` renvoie **2 revues indépendantes sur ce SHA exact** : `6580111840` (QA 09, `2027-01-01T00:35:39Z`, ACCEPTABLE 0 P1/0 P2/6 P3) et `6580116009` (sécurité 08, `2027-01-01T00:36:32Z`, ACCEPTABLE AVEC RÉSERVES 0 P1/0 P2/5 P3). Le commit du bloc est de `00:37:01Z`, son rapport de `00:41:18Z` : les deux revues **précédaient** l'écriture. C'est la **3e occurrence** de D-2026-12-31-04 (après 00-153 et 00-156), et la conséquence n'est pas cosmétique : elle fausse le seul critère de gouvernance qui bloquait A-48 côté revue.

Décide :
1. **Toute affirmation « 0 revue » / « aucune revue » est interdite sans requête `GET /pulls/{n}/reviews` exécutée après la dernière mesure du cycle et avant l'écriture**, avec le nombre, les identifiants, les `commit_id` et les `submitted_at` cités.
2. **La comparaison se fait par SHA, pas par PR** : une revue ne compte que si `commit_id` égale la tête examinée ; une revue sur un commit antérieur ne ferme pas le critère, une revue sur la tête le ferme même si elle est arrivée pendant le cycle.
3. **Les revues sont des faits horodatés concurrents de la rédaction** : lorsqu'un cycle dure plus de quelques minutes, les compteurs de revues, de commentaires et de check-runs sont **relus** juste avant le commit, comme les compteurs de l'issue #87 (D-2026-12-31-05).
4. **Une affirmation fausse sur un critère de gouvernance est classée P2**, pas P3 : elle change la décision humaine, même si la conclusion opérationnelle (ne pas fusionner) reste identique.

Motifs : un journal qui déclare absente une revue existante ne peut pas servir de base à une décision de fusion ; l'erreur se propage ensuite dans `STATUS`, `BLOCKERS` et le rapport d'issue, et exige un cycle entier pour être corrigée.

Preuves : `GET /pulls/150/reviews` (2 objets, `commit_id` = `37a0632c1bb149f4da6728ad6e8c46334f61b66f`, `submitted_at` `2027-01-01T00:35:39Z` et `00:36:32Z`) ; `GET /commits/5db4329` → `committer.date = 2027-01-01T00:37:01Z` ; `GET /issues/comments/8269287312` → `created_at = 2027-01-01T00:41:18Z`, corps contenant « **0 revue** » ; `STATUS.md` à `5db4329` → l.3 « 0 revue » et « P3-D … 0 revue ».
