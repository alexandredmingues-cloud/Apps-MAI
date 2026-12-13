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
