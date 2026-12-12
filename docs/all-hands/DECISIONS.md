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
