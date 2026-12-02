# Revue finale indépendante — PR #64 MON-AGENT / Apps-MAI

Date : 2026-12-02
Périmètre : web uniquement (FastAPI + Next.js). Android, Firebase et signature sont hors périmètre de cette revue.
PR auditée : https://github.com/alexandredmingues-cloud/Apps-MAI/pull/64
Branche auditée : `fix/site-completion-2026-12-02`
Base de la PR : `integration/pr54-pr56-2026-12-01` (`0acf5b41624c9df797661d30ca54662eb5d6d3e2`)

## 1. Verdict

**NEEDS_FIXES — ne pas fusionner en l'état.**

La CI et les deux checks Vercel sont verts sur le SHA exact, et aucun défaut d'isolation multi-agence exploitable n'a été trouvé. Deux défauts de code réels subsistent néanmoins :

1. un test de sécurité ajouté par la PR n'est pas collecté par `unittest discover`, et il échouerait s'il l'était ;
2. le fallback mémoire renvoie 400 pour une tâche de suivi inconnue, alors que PostgreSQL renvoie 403.

Un risque de configuration reste également ouvert : `apps-mai` déploie bien `monty-saas/frontend`, mais `apps-monagent` a un `rootDirectory` nul (racine du dépôt). Son check vert ne prouve donc pas qu'il sert la bonne application. Le détail et les limites sont en §2.1 et F8.

Ces deux défauts de code sont corrigés dans une PR séparée, en brouillon, ciblant la branche de la PR #64 :
https://github.com/alexandredmingues-cloud/Apps-MAI/pull/68
SHA de la PR de correction : `4464688138a932aed2722ceadf3c61269a693d13`

Après fusion de #68 dans la branche de #64, avec CI verte, la PR #64 pourra passer en revue humaine. Aucune fusion, aucun déploiement production et aucune modification de `main` n'ont été effectués.

## 2. SHA et contrôles vérifiés

Tête exacte observée : `c3f2b1fec32c1cedd291ff471fee11bbb1a3c2a5`
Titre du commit : `docs(backend): CI verte vérifiée sur eab5c76`

| Contrôle | État | Horodatage UTC | Preuve |
|---|---|---|---|
| GitHub Actions — backend PostgreSQL 16 (PR) | succès | 12:55:51 → 12:58:36 | https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/46886087217/job/143477511154 |
| GitHub Actions — frontend lint/typecheck/build (PR) | succès | 12:55:52 → 12:56:41 | https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/46886087217/job/143477511733 |
| GitHub Actions — backend PostgreSQL 16 (push) | succès | 12:55:49 → 12:58:33 | https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/46886077191/job/143477477800 |
| GitHub Actions — frontend lint/typecheck/build (push) | succès | 12:55:48 → 12:56:25 | https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/46886077191/job/143477477247 |
| Vercel — `apps-mai` | succès | 12:56:39 | https://vercel.com/alexandredmingues-1744s-projects/apps-mai/6i42cBnsjf6LeUPjbMpVTRARvXSU |
| Vercel — `apps-monagent` | succès | 12:56:43 | https://vercel.com/alexandredmingues-1744s-projects/apps-monagent/8eDfLqGKqYp1kbdzMQvur1A2rqsB |
| Vercel Preview Comments | succès | 12:56:45 | https://vercel.com/github |
| Supabase Preview | ignoré | 12:55:44 | https://supabase.com/dashboard/project/bhqkwbkcshdwvhbhaect/branches |

État GitHub de la PR : `mergeable = MERGEABLE`, `mergeStateStatus = CLEAN`, brouillon (`isDraft = true`).
Le run backend de la PR a exécuté **416 tests, OK, 0 échec, 0 skip** en **116,010 s**.
Le run frontend a exécuté `npm run lint`, `npm run typecheck` et `npm run build` avec succès.

Preuves brutes dans les logs GitHub Actions : `Ran 416 tests in 116.010s` puis `OK` pour le backend ; `eslint . --max-warnings 0`, `tsc --noEmit`, `next build` avec `✓ Generating static pages (13/13)` pour le frontend.

Les deux checks Vercel sont donc verts sur le SHA exact. L'ancien message « Deployment rate limited » ne concerne plus la tête `c3f2b1f` ; il réapparaît sur la PR de correction #68, ce qui est un quota de déploiement et non un échec de code.

### 2.1 Configuration effective des projets Vercel

La vérification ne repose pas sur le seul statut vert. Le commentaire du bot Vercel attaché à la PR #64 contient un payload encodé, décodé depuis `gh pr view 64 --json comments`, qui décrit les deux projets du HEAD exact :

| Projet | `rootDirectory` effectif | Déploiement | URL de preview |
|---|---|---|---|
| `apps-mai` | `monty-saas/frontend` | `6i42cBnsjf6LeUPjbMpVTRARvXSU` | `https://apps-mai-git-fix-site-c-b0bb28-alexandredmingues-1744s-projects.vercel.app` |
| `apps-monagent` | `null` (racine du dépôt) | `8eDfLqGKqYp1kbdzMQvur1A2rqsB` | `https://apps-monagent-git-fix-s-a5f7d5-alexandredmingues-1744s-projects.vercel.app` |

- `apps-mai` est donc correctement pointé vers le frontend Next.js. L'ancienne anomalie `rootDirectory = monty-saas/backend` n'est plus présente dans les métadonnées du HEAD.
- `apps-monagent` a `rootDirectory = null`. La racine du dépôt ne contient pas l'application Next.js : elle contient notamment le package Firebase de tests, Android/Gradle, `render.yaml` et `monty-saas/`. Un check vert sur ce projet ne prouve donc pas qu'il sert le site ; il peut s'agir d'un projet legacy ou mal configuré.
- Le backend est défini séparément dans `render.yaml` (`monty-saas-api`, `rootDir: monty-saas/backend`). Aucun élément du dépôt n'attribue donc à `apps-monagent` le rôle de frontend ou de backend ; son rôle applicatif reste indéterminé sans le dashboard Vercel.
- Les deux URLs de preview répondent `302` vers l'authentification Vercel (`vercel.com/sso-api`) : leur HTML et leur runtime ne sont pas accessibles sans session/token Vercel. Aucun réglage Vercel n'a été modifié.
- Le payload du bot est une preuve de configuration liée au HEAD, pas un log de build complet. Le dashboard Vercel et les logs détaillés restent inaccessibles avec les droits disponibles ; cette limite est explicite.

## 3. Audit du diff

Le diff PR #64 contient 19 fichiers :

```text
.github/workflows/web-crm-validation.yml
docs/agent-reports/BACKEND.md
docs/agent-reports/PR64_AUDIT_2026-12-02.md
docs/agent-reports/SITE_COMPLETUDE_2026-12-02.md
monty-saas/backend/app/api/v1/crm_router.py
monty-saas/backend/app/api/v1/router.py
monty-saas/backend/app/db/postgres_portfolio_leads_repository.py
monty-saas/backend/app/db/postgres_repositories.py
monty-saas/backend/app/domain/crm_service.py
monty-saas/backend/app/domain/portfolio_and_leads_service.py
monty-saas/backend/app/domain/real_estate_engines.py
monty-saas/backend/tests/test_api_error_resistance.py
monty-saas/backend/tests/test_phase2_crm_marketplace.py
monty-saas/backend/tests/test_portfolio_and_public_leads.py
monty-saas/backend/tests/test_postgres_persistence_integration.py
monty-saas/backend/tests/test_v2_security_persistence.py
monty-saas/backend/tests/test_web_crm_e2e_api.py
monty-saas/frontend/src/components/crm/CrmCockpitPanel.tsx
monty-saas/frontend/src/lib/types.ts
```

Aucun fichier de migration, aucun secret, aucune configuration de production et aucune modification Android n'est inclus.

### 3.1 Contrat HTTP et validation

- `PATCH /crm/contacts/{id}/search-criteria` renvoie désormais 403 pour un contact inconnu ou hors agence, au lieu de 400. Cela aligne le contrat avec les notes privées, les échanges, les rappels et l'export RGPD, sans révéler l'existence du contact.
- Les critères sont validés et normalisés côté service : types numériques, valeurs finies, listes de textes bornées, rôle acheteur/vendeur.
- `MatchingRequest` accepte les nouveaux champs optionnels `buyer_budget_min`, `buyer_min_bedrooms` et `buyer_max_bedrooms`, sans `agency_id` contrôlable par le client.
- La route de complétion de tâche mappe `PermissionError` en 403 et `ValueError` en 400. PostgreSQL lève déjà `PermissionError` pour une tâche inconnue ; le fallback mémoire ne le faisait pas (voir F2).

### 3.2 Isolation multi-agence et RLS

Vérifications effectuées :

- `list_contacts` filtre explicitement `agency_id = :tenant_agency_id`, en plus de la RLS. Le commentaire indique que ce filtre protège même si le rôle PostgreSQL contourne la RLS.
- `_get_scoped_contact` et `update_contact_search_criteria` vérifient l'agence et renvoient 403 pour un contact inconnu ou hors agence.
- `list_private_notes` vérifie d'abord le contact dans l'agence, puis applique la RLS `tenant_isolation_private_notes` et le contrôle `ctx.can_read_private_note`. Un ASSISTANT ne peut pas lire les notes privées ; un AGENT ne voit que les siennes ; DIRECTOR/ADMIN voient celles de l'agence.
- L'export RGPD part d'un contact explicitement scopé. Les échanges et tâches liés sont ensuite lus par `contact_id` ; la RLS filtre l'agence.
- `complete_task` PostgreSQL filtre `agency_id` ; le fallback mémoire vérifie l'agence.
- `update_public_lead_status` filtre `agency_id` en PostgreSQL ; en mémoire, `assert_same_agency` renvoie 403 pour une autre agence.
- Les notifications de matching utilisent les critères du contact et les biens de l'agence ; aucune valeur d'agence ne vient du corps de requête.
- Le frontend n'envoie pas d'`agencyId` choisi par l'utilisateur et ne contient aucun secret.

Aucune fuite inter-agence exploitable n'a été démontrée. Deux requêtes de détail (notes privées et export RGPD) s'appuient sur la RLS sans répéter `agency_id` ; c'est signalé en F4 comme défense en profondeur, pas comme vulnérabilité prouvée.

### 3.3 Frontend

`CrmCockpitPanel.tsx` :

- charge contacts et tâches en parallèle ;
- en cas d'échec API, vide la liste des contacts et n'affiche des tâches locales qu'en mode développement ; pas de faux succès en production ;
- envoie les critères acheteur/vendeur et les champs de matching ;
- les types `CrmSearchCriteria` incluent `min_bedrooms` et `max_bedrooms`.

Vérifications locales sur `c3f2b1f` :

```text
npm run typecheck                  OK
npm run lint                       OK, 0 warning
NODE_ENV=production npm run build  OK, 13 pages
```

Test de fumée HTTP avec `npm start` sur le build de production :

```text
/            200
/site        200
/annonces    200
/simulateurs 200
/mon-compte  200
/actualites  200
```

Ces vérifications ne remplacent pas un test navigateur Playwright/Cypress : aucun test de ce type n'existe dans la PR.

## 4. Audit des tests

### 4.1 Tests réellement exécutés

| Commande | Résultat | Portée |
|---|---|---|
| CI `python -m unittest discover -s tests -v` sur `c3f2b1f` | **416 tests OK**, 116,010 s | Suite backend complète avec PostgreSQL 16 |
| CI frontend `lint`, `typecheck`, `build` sur `c3f2b1f` | succès | Build Next.js |
| `python -m unittest tests.test_phase2_crm_marketplace -v` sur `c3f2b1f` | **15 tests OK** | CRM/RGPD en mémoire |
| `python -m unittest tests.test_v2_security_persistence.V2AuthAndInvitesTests -v` sur `c3f2b1f` | **1 test OK** | Le test d'invitation n'est pas collecté (F1) |
| `python -m unittest tests.test_v2_security_persistence.test_register_login_and_team_invites -v` sur `c3f2b1f` | **1 ERROR** | `TypeError: missing 1 required positional argument: 'self'` (F1) |
| `npm run typecheck`, `npm run lint`, `npm run build` sur `c3f2b1f` | succès | Frontend |
| Fumée HTTP sur 6 routes | 6 × 200 | Serveur Next.js de production |
| CI PR #68 sur `4464688` | **418 tests OK**, 108,805 s | Correction des deux défauts |

Le test `test_register_login_and_team_invites` apparaît maintenant dans le log CI de #68 et passe. Le test `test_unknown_followup_task_is_not_found_or_forbidden` apparaît aussi et passe.

### 4.2 Tests non exécutés ou non probants

- **Aucun test navigateur réel** (Playwright/Cypress). `monty-saas/frontend/package.json` n'a ni dépendance ni script Playwright/Cypress ; `@playwright/test` n'apparaît que comme peer optionnelle de `next` dans `package-lock.json` ; aucun `playwright.config.*`, dossier `e2e/` ou test de navigation n'existe. Les parcours sont couverts par des tests HTTP FastAPI, pas par un navigateur. C'est une mission frontend séparée, non implémentée ici.
- **Aucun test Android, émulateur ou appareil physique** : hors périmètre web de cette PR.
- **Aucun redémarrage réel API/worker ARQ** : `test_redis_worker_tasks_real_execution` (`tests/test_v2_security_persistence.py:270`) et `test_worker_jobs_are_idempotent_when_replayed` (`:312`) appellent directement `run_csv_excel_import_job` / `run_rgpd_retention_sweep` avec `{"crm_service": CrmService()}`. Ils ne démarrent ni Redis, ni un worker ARQ, ni un processus API, et ne couvrent pas la reprise après arrêt brutal. Le nom du premier test et le commentaire « ARQ rejoue un job après un crash » surévaluent la preuve.
- **Aucun test contre Supabase distant** : la CI utilise PostgreSQL 16 local au runner.
- **Aucun déploiement production** et aucune fusion.
- **Vercel de la PR #68** : échec par quota (`Deployment rate limited — retry in 24 hours`), pas par code. Les Vercel de la PR #64, eux, sont verts, avec la réserve de configuration `apps-monagent` décrite en §2.1.

### 4.3 Tentative locale de suite complète

Une suite complète locale a été tentée sur `c3f2b1f`. PostgreSQL n'est pas installé dans cet environnement : 411 tests ont été chargés, 114 ignorés et 3 classes d'intégration PostgreSQL ont échoué en `setUpClass` (connexion refusée sur 127.0.0.1:5432). Ce n'est pas un échec de code. La référence valide pour la suite complète est le run CI PostgreSQL 16 à 416 tests OK.

## 5. Constats

| ID | Sévérité | Constat | Preuve | Action |
|---|---|---|---|---|
| F1 | **Moyenne** | `test_register_login_and_team_invites` est défini au niveau module, donc non collecté par `unittest discover`. Il est appelé sans `self` et l'argument `email` de `claim_invite` manque. | `tests/test_v2_security_persistence.py:106` ; CI `c3f2b1f` = 416 tests sans ce nom ; invocation explicite = `TypeError`. | Corrigé dans PR #68 ; CI #68 = 418 tests OK. |
| F2 | **Faible** | En mémoire, `complete_task` lève `ValueError` pour une tâche inconnue, donc 400, alors que PostgreSQL lève `PermissionError`, donc 403. | `app/domain/crm_service.py:487-495` ; `app/api/v1/crm_router.py:329-344`. | Corrigé dans PR #68 + test service dédié ; le 403 HTTP est mappé mais pas directement asserté par un test d'endpoint. |
| F3 | **Faible** | Les tests « worker Redis/ARQ » sont des tests de fonctions en mémoire, pas des tests de redémarrage de worker. Le nom et le commentaire surévaluent la preuve. | `tests/test_v2_security_persistence.py:270` et `:312`. | À renommer ou compléter par un test Redis/ARQ réel dans un ticket séparé. Ne pas présenter comme preuve de redémarrage. |
| F4 | **Info** | `list_private_notes` et l'export RGPD lisent les lignes liées par `contact_id` sans répéter `agency_id`, en s'appuyant sur la RLS. Le contact parent est bien scopé. | `app/db/postgres_repositories.py:835-847` et `:1128-1152`. | Ajouter `agency_id = :aid` en défense en profondeur si souhaité ; pas de vulnérabilité démontrée. |
| F5 | **Info** | La PR #64 contient des commits de la mission #65/#66 (tests de sécurité V2, doc BACKEND) sans rapport direct avec le CRM web. | Commit `eab5c76` et fichiers `docs/agent-reports/BACKEND.md`, `tests/test_v2_security_persistence.py`. | Séparer lors d'une prochaine PR ; aucun impact fonctionnel constaté. |
| F6 | **Info** | `git diff --check` signale des espaces de fin de ligne dans la documentation. | `docs/agent-reports/PR64_AUDIT_2026-12-02.md:3-7`. | Nettoyage cosmétique. |
| F7 | **Info** | La description de la PR #64 contient encore des informations périmées et contradictoires : ancien SHA, Vercel rouge, `rootDirectory = monty-saas/backend` alors que les métadonnées du HEAD indiquent `monty-saas/frontend`. | Corps de la PR #64 ; payload Vercel du HEAD (§2.1). | Mettre à jour la description avant la revue humaine ; ne pas s'y fier pour l'état courant. |
| F8 | **Moyenne** | `apps-monagent` a `rootDirectory = null` (racine du dépôt), qui ne contient pas l'application Next.js. Le check est vert, mais ne prouve pas que le bon projet sert le site. | Payload Vercel du HEAD ; `package.json` racine = tests Firebase ; frontend réel dans `monty-saas/frontend`. | Faire confirmer par le propriétaire Vercel si ce projet est legacy ou s'il doit pointer vers le frontend ; ne modifier aucun réglage dans cette mission. |
| F9 | **Info** | Aucun test Playwright/Cypress, aucun dossier `e2e/`, aucun script navigateur. | `monty-saas/frontend/package.json` ; `package-lock.json` (peer optionnelle seulement). | Ticket frontend séparé pour les parcours acquéreur/vendeur ; ne pas présenter les tests HTTP comme E2E. |

### 5.1 Préparation de l'intégration de #68

- `#68` est un **descendant direct** de `c3f2b1f` : son parent est exactement le HEAD de #64.
- Un seul commit : `4464688138a932aed2722ceadf3c61269a693d13` (`test(crm): collect invite test and align follow-up 403 contract`).
- Diff : 3 fichiers, 13 insertions, 3 suppressions, **aucune migration**, aucun changement frontend.
- `git merge-tree --write-tree c3f2b1f 4464688` retourne le code 0 : **aucun conflit**.
- L'intégration autorisée serait donc un fast-forward, sans commit de merge :
  ```text
  git checkout fix/site-completion-2026-12-02
  git merge --ff-only 4464688138a932aed2722ceadf3c61269a693d13
  git push origin fix/site-completion-2026-12-02
  ```
  Ces commandes ne sont **pas exécutées** : aucune autorisation explicite n'a été donnée.
- Couverture des deux corrections :
  - **F1** : le test est maintenant dans `V2AuthAndInvitesTests` et apparaît dans le log CI #68 : `test_register_login_and_team_invites ... ok`. En local : `V2AuthAndInvitesTests` = **2 tests OK**.
  - **F2** : `test_unknown_followup_task_is_not_found_or_forbidden` apparaît dans le log CI #68 et passe ; en local, `test_phase2_crm_marketplace` = **16 tests OK**. Le test vérifie le type d'exception `PermissionError`. Le mapping HTTP `PermissionError → 403` existe dans `crm_router.py:340-341`, mais aucun nouveau test n'appelle directement l'endpoint pour asserter le code 403 : couverture service acquise, couverture HTTP indirecte.
- CI #68 : **418 tests backend OK** (`Ran 418 tests in 108.805s`) et frontend OK. Aucun test de régression supplémentaire n'a été observé.
- Les checks Vercel de #68 sont en échec par quota, pas par code ; il ne faut pas relancer les déploiements en boucle.

### 5.2 Rôle de `apps-monagent`

Les éléments disponibles ne permettent pas de lui attribuer un rôle applicatif :

- `apps-mai` est le seul projet dont le `rootDirectory` pointe vers `monty-saas/frontend`.
- `apps-monagent` a `rootDirectory = null` ; la racine du dépôt ne contient ni l'application Next.js ni le backend FastAPI.
- Le backend est défini dans `render.yaml` avec `rootDir: monty-saas/backend` ; ce n'est pas `apps-monagent`.
- Les previews des deux projets sont protégées par l'authentification Vercel ; le dashboard et les logs ne sont pas accessibles avec les droits disponibles.

Conclusion : `apps-monagent` est **probablement un projet legacy ou un projet générique**, mais son rôle ne peut pas être prouvé sans confirmation du propriétaire Vercel ou accès au dashboard. Aucun réglage n'a été modifié. Ce point empêche de considérer son check vert comme une validation fonctionnelle du site.

## 6. Décision argumentée

La PR #64 est techniquement solide sur le périmètre web : le SHA exact est vert sur GitHub Actions, le build frontend est reproductible localement, les parcours HTTP répondent, et l'isolation multi-agence n'a pas montré de faille exploitable. `apps-mai` pointe bien vers `monty-saas/frontend`.

Elle ne doit cependant pas être déclarée prête sur la seule base de la CI verte, car F1 montre qu'un test de sécurité ajouté par la PR n'était pas exécuté et aurait échoué, et F2 montre une divergence de contrat entre le fallback mémoire et PostgreSQL. Ces deux défauts sont corrigés dans la PR #68, séparée et en brouillon. F8 ajoute une réserve de déploiement : le check `apps-monagent` est vert, mais son `rootDirectory` nul ne démontre pas qu'il sert le site. La couverture HTTP directe du 403 reste indirecte (le test de #68 couvre le service, pas l'endpoint).

**Décision : NEEDS_FIXES.**
L'intégration de #68 n'est **pas autorisée à ce stade** : elle n'a pas été fusionnée. Après autorisation explicite, fast-forward de #68 dans la branche de #64, nouvelle CI verte, vérification du 403 HTTP et clarification du rôle de `apps-monagent`, la décision pourra devenir **READY_FOR_HUMAN_REVIEW**. En aucun cas cette revue n'autorise une fusion automatique ou un déploiement production.

## 7. Livrables

- Branche de revue : `docs/pr64-final-review-2026-12-02`
- PR de rapport : #69, brouillon, cible `integration/pr54-pr56-2026-12-01`
- PR de correction : #68, brouillon, cible `fix/site-completion-2026-12-02`
- SHA de correction : `4464688138a932aed2722ceadf3c61269a693d13`
- État de l'intégration : **non fusionnée**, en attente d'autorisation explicite ; fast-forward possible sans conflit.
- `apps-monagent` : rôle non clarifié, aucun réglage Vercel modifié.
- Fichier modifié par la PR de rapport :
  - `docs/agent-reports/PR64_FINAL_REVIEW_2026-12-02.md`
- Fichiers modifiés par la PR de correction :
  - `monty-saas/backend/app/domain/crm_service.py`
  - `monty-saas/backend/tests/test_phase2_crm_marketplace.py`
  - `monty-saas/backend/tests/test_v2_security_persistence.py`
- Aucun secret réel dans les commits ou les logs ; les identifiants PostgreSQL des tests sont synthétiques et limités au runner.
