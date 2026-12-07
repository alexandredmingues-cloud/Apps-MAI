# Rapport de stabilisation MON-AGENT — validation réelle et préparation bêta

Date de référence : 5 décembre 2026 (exécution : 7 décembre 2026)
Dépôt : `alexandredmingues-cloud/Apps-MAI`
Sous-projet : `monty-saas` (FastAPI + PostgreSQL/Redis + Next.js)

## 0. Périmètre, méthode et limites

- Aucune Pull Request n'a été fusionnée, fermée ou réécrite.
- Aucun déploiement en production, aucune migration de données réelle, aucun secret de production modifié.
- Aucune base Supabase distante n'a été modifiée : le compte connecté ne retourne aucun projet accessible.
- Les tests PostgreSQL locaux ont été exécutés sur `monty_test` (`127.0.0.1:5432`), avec le rôle runtime `monty_app`.
- La pile Docker de test (`monty-saas-*`) utilise une base PostgreSQL et un Redis dédiés, distincts de la base locale de tests.
- Une fonctionnalité n'est déclarée validée que si une preuve reproductible est citée. Les descriptions de PR ne sont pas prises comme preuves.
- Statuts utilisés exclusivement : `VALIDÉ`, `PARTIEL`, `SIMULÉ`, `NON TESTÉ`, `ÉCHEC`, `BLOQUÉ`.

## 1. Audit GitHub : branches et Pull Requests

État au 7 décembre 2026 : **42 PR ouvertes**, dont **40 en draft** et **10 en conflit**. Aucune n'est prête à une fusion automatique.

| PR | Branche source → cible | État | Apport | CI / tests | Risque | Décision |
|---|---|---|---|---|---|---|
| #2 | `brand/mon-agent-identity-2026` → `audit/production-readiness-2026-11` | Draft, `MERGEABLE`, 100 commits, 86 fichiers | Identité et expérience produit | Frontend/Firestore/Android OK ; **Backend FastAPI en échec** ; Supabase Preview ignoré | Moyen (empilée) | Conserver ; corriger le backend ; ne pas fusionner en l'état |
| #4 | `migration/flutter-multiplatform-2026-11` → `main` | Draft, **`CONFLICTING`**, 47 commits, 37 fichiers | Migration Flutter multiplateforme | Flutter, backend, iOS, frontend et Kotlin OK au dernier run | Élevé (conflits avec `main`) | Conserver ; résoudre les conflits sur branche dédiée ; hors périmètre web |
| #64 | `fix/site-completion-2026-12-02` → `integration/pr54-pr56-2026-12-01` | Draft, `MERGEABLE`, 26 commits, 61 fichiers | CRM acquéreur/vendeur, persistance PostgreSQL | Backend, frontend et Playwright OK ; runs annulés à côté | Moyen (cible intermédiaire) | Conserver comme candidat d'intégration |
| #75 | `infra/coolify-migration-2026-12-03` → `fix/site-completion-2026-12-02` | Draft, `MERGEABLE`, 3 commits, 2 fichiers | Préparation Coolify | Pas de run backend dédié ; validation locale réalisée dans ce cycle | Moyen (pas de migration de données) | Conserver ; compléter par le runbook bêta |
| #79 | `docs/master-progress-continuous-grok-2026-12-04-v7` → `main` | Draft, `MERGEABLE`, 1 commit | Registre de pilotage | Backend, Firestore, frontend, Android OK | Faible | Conserver |
| #80 | `docs/master-progress-continuous-grok-2026-12-06-v3` → `main` | Draft, `MERGEABLE`, 1 commit | Registre de pilotage | Backend, Firestore, frontend, Android OK | Faible | Conserver |
| #58 | `integration/pr54-pr56-2026-12-01` → `main` | Draft, `MERGEABLE`, 100 commits, 82 fichiers | Garde-fous stockage/RLS, corrections tenant/lint | Backend, Firestore, frontend, release Android OK ; **émulateur et tests Kotlin en échec** | Moyen (agrégat) | Conserver comme candidat ; ne pas fusionner avant revue |
| #63 | `fix/interconnections-tenant-isolation-2026-12-02-v2` → `integration/pr54-pr56-2026-12-01` | Draft, `MERGEABLE`, 2 commits | Isolation tenant des interconnexions/documents/KPIs | Pas de run dédié | Moyen (recoupe #58/#64) | Comparer avant intégration |
| #1, #11, #12, #13, #15, #16, #17 | Chaîne RLS/sécurité → branches empilées | Drafts, majoritairement `MERGEABLE` | Contexte RLS signé, gardes de rôles, preuves runtime | Tests unitaires/statiques présents ; pas de validation Supabase distante | Élevé si fusion en cascade | Ne pas fusionner en l'état ; ordre d'intégration à définir |
| #19, #20, #21, #22, #25, #26, #50, #54, #56, #59, #60 | Diverses → `main` | Drafts ou `CONFLICTING` | Audits et lots antérieurs | Conflits ou CI partielle | Élevé | Ne pas fusionner ; revue d'archivage |

Constats :

- Les PR #2, #4, #64, #75, #79 et #80 sont toutes en draft.
- #4 est explicitement en conflit avec `main` ; #2, #64 et #75 sont empilées sur des branches intermédiaires.
- Plusieurs PR se recouvrent (RLS, isolation tenant, CRM). Une fusion en cascade créerait des doublons et des conflits ; aucune fusion n'a été tentée.
- La branche locale de stabilisation n'a pas été poussée ; elle n'a donc pas de run CI distant.

## 2. Version de référence

| Élément | Valeur |
|---|---|
| Branche stable de référence | `stabilization/reference-2026-12-05` |
| Commit de départ | `1d1ff331a6f1930926da57859e4c581f4751c190` |
| Branche de travail | `fix/mon-agent-stabilization-2026-12-05` |
| Commit correctifs IA/Coolify de ce cycle | `e468ef4` |
| Commit correctifs CRM/tests/pro de ce cycle | `f6ac314` |
| Commit de documentation | ce rapport (dernier commit de la branche) |
| État | Branche locale dédiée, non poussée, non fusionnée, non déployée |

La branche de travail est empilée sur `infra/coolify-migration-2026-12-03` (PR #75), elle-même empilée sur `fix/site-completion-2026-12-02` (PR #64). Ce n'est pas une branche basée directement sur `main` : c'est un candidat d'intégration, pas une version de production.

## 3. Registre fonctionnel de référence

| Domaine | État | Preuve | Problème / limite | Action |
|---|---|---|---|---|
| Authentification agence et particulier | VALIDÉ | Inscription agence et client réelles ; JWT ; E2E Playwright | Récupération de mot de passe non testée | Tester le reset avant bêta |
| CRM : contacts vendeurs/acquéreurs, création/modification | VALIDÉ | 9/9 E2E sur la pile Docker ; persistance après rechargement/déconnexion | Suppression massive non testée | Ajouter un test de suppression |
| CRM : critères de recherche acquéreur | VALIDÉ | E2E : secteurs, types, pièces, chambres, surface, budget | Recherche plein texte non testée | Ajouter un test |
| CRM : matching acquéreurs/biens | PARTIEL | `POST /calculators/matching` → score 99, critères conformes | Pas de parcours E2E complet du matching | Ajouter un E2E matching |
| CRM : Kanban / suivi commercial | NON TESTÉ | Onglets pipeline présents (`PortfolioMatchingPipelinePanel`) | Aucun composant Kanban explicite ni test dédié | Décider si le pipeline remplace le Kanban |
| CRM : historique des actions | PARTIEL | `audit_logs` scopés et gardes SQL testés | Affichage UI non testé | Ajouter un E2E d'historique |
| Espace particulier : inscription, connexion, espace personnel | VALIDÉ | E2E `public-site.spec.ts` ; `POST /auth/register-client` → 201 | — | — |
| Espace particulier : favoris | VALIDÉ | API Docker : 0 → ajout 201 → 1 favori | Pas d'E2E UI favoris | Ajouter un E2E favoris |
| Espace particulier : documents | VALIDÉ | E2E : upload réel PDF → 201 puis affichage | Antivirus non testé | Ajouter un scan antivirus |
| Espace particulier : demandes de renseignements / leads | VALIDÉ | `POST /marketplace/public-leads` → 201, `status=NEW`, contact CRM créé | Pas d'E2E UI du formulaire complet | Ajouter un E2E lead |
| Espace particulier : visites et offres | PARTIEL | Requêtes portfolio/agenda scopées et testées ; API antérieure | Pas de parcours E2E visites/offres | Ajouter un E2E |
| Fiches biens et annonces | PARTIEL | `/annonces` 200, catalogue de démonstration signalé | Aucune annonce publique réelle dans la base Docker | Créer un jeu de données de démo |
| Estimations et simulateurs | VALIDÉ | HCSF 200 ; matching 200 ; DVF 200 ; sale-timeline 200 | Pas d'E2E de chaque simulateur | Ajouter des E2E ciblés |
| DVF : calcul sur comparables fournis | VALIDÉ | `POST /calculators/dvf` → fourchette 344–404 k€, score 35 | Échantillon < 15 → « Données DVF insuffisantes » | Conserver l'avertissement |
| DVF : données live / cache | PARTIEL | `POST /price-index/evaluate` avec adresse → `DONNEES_INSUFFISANTES`, 0 comparable | Cache DVF non peuplé ; synchronisation non exécutée | Lancer le job de sync DVF avant bêta |
| BAN | VALIDÉ | Autocomplete et reverse réels → 200, coordonnées Montpellier | — | — |
| DPE / ADEME | VALIDÉ | Appel réel → `reachable:true`, 2 diagnostics Montpellier | Dépendance réseau externe | Surveiller la disponibilité |
| Cadastre / PLU | NON TESTÉ | Aucun endpoint cadastre/PLU trouvé ; BAN indique « requiert cadastre IGN » | Fonctionnalité absente ou non exposée | Cadrer avant de la déclarer disponible |
| Deal Score | PARTIEL | Price Index renvoie explicitement `DONNEES_INSUFFISANTES` quand l'échantillon manque | Pas de libellé « Deal Score » dans l'UI | Ajouter un libellé explicite et un test |
| AI Core : routage, fallback, PII, clés masquées | VALIDÉ | Tests AI Core + fallback `TOOL_ASSISTED_OFFLINE` observé | — | — |
| IA / Ollama réel | VALIDÉ | `POST /monty-ai/chat` → `LOCAL_OPEN_SOURCE`, « Paris », 5,6 s ; HCSF outil invoqué | Modèle 3b : fidélité insuffisante (a écrit 484 € au lieu de 350 484 €) | Utiliser `qwen2.5:7b-instruct` et ajouter une consigne de copie exacte |
| IA : gestion des fournisseurs/clés | PARTIEL | `admin/engines` OK ; configuration clé refusée 403 pour un DIRECTOR non platform-admin | `PLATFORM_ADMIN_USER_IDS` non configuré : personne ne peut configurer une clé | Configurer un platform admin de test |
| Administration : agences, utilisateurs, permissions | VALIDÉ | `/admin/overview` OK ; RBAC testé ; agent refusé sur `team:manage` | Personnalisation visuelle des agences non testée | Ajouter un test de personnalisation |
| Notifications | PARTIEL | Notification de matching persistée ; compteur non lu | Affichage UI non testé | Ajouter un E2E notifications |
| Flutter / Android | NON TESTÉ | Hors périmètre web de cette phase | Preuves antérieures seulement ; APK non réexécuté | Rejouer avant une bêta mobile |
| Supabase distant | BLOQUÉ | `supabase_list_projects` → `[]` | Aucun projet accessible ; RLS Supabase non validée | Créer un projet de test avec autorisation |
| Coolify | PARTIEL | Stack 6 services healthy ; frontend/back 200 ; compose valide | Pas de DNS/TLS public, pas de déploiement bêta réel | Déployer sur un hôte de test |

## 4. Sécurité et isolation multi-agences

### 4.1 Preuve SQL directe de la RLS

Base Docker de test, rôle runtime `monty_app` (`rolsuper=false`, `rolbypassrls=false`) :

- sans jeton de contexte : `SELECT count(*) FROM crm_contacts` → **0** ;
- avec jeton signé de l'agence A : **3** contacts visibles ;
- avec jeton signé de l'agence B : **0** contact visible ;
- avec jeton A falsifié (un caractère modifié) : **0** contact visible.

Après redémarrage du backend, l'API de l'agence A retourne **4** contacts (le 4e provient du lead public créé pendant les tests) ; l'agence B reste à 0. La RLS n'est donc pas seulement une garde applicative : elle est appliquée par PostgreSQL.

Autres contrôles :

- 51 tables `public`, dont **44 avec `relrowsecurity = true`**.
- `monty_app` : `rolsuper=false`, `rolbypassrls=false`, `rolcanlogin=true`.
- `monty_service` : `rolbypassrls=true` (rôle de service assumé, séparé).
- `monty_auth` : `rolbypassrls=true`, `rolcanlogin=false`.
- Cross-agency API : `PATCH` d'un contact de B avec le jeton A → **403**.
- E2E : lecture, modification et annotation inter-agences refusées ; tâche inconnue → 403 sans révélation.
- Tests PostgreSQL : persistance après reconnexion, écriture inter-agence bloquée, purge RGPD scopée.

### 4.2 Sauvegarde et restauration

Test local non destructif :

- `pg_dump` de `monty_saas` (base Docker de test) : **205 Ko**, sortie 0.
- Restauration dans `monty_restore_test` : sortie 0.
- Contrôles : **51 tables**, **7 contacts**, **12 agences**, **2 biens** dans la copie.
- La base de restauration est une base scratch créée pour le test ; aucune donnée de production n'a été touchée.

### 4.3 Secrets et sessions

- Aucun `.env`, `.pem`, `.key` ou keystore réel suivi par Git.
- `dev_auth_enabled: false` sur la pile Docker de test.
- `openai_configured: false` ; aucune clé fournisseur réelle dans l'environnement testé.
- Les secrets RLS/JWT de test sont des valeurs explicites de test, jamais des secrets de production.
- Les clés API sont masquées (`••••`) et la configuration est réservée aux platform admins.

## 5. Qualité et tests

| Contrôle | Résultat | Détail |
|---|---|---|
| Backend, commande CI exacte (`unittest discover`, sans `TEST_DATABASE_URL`) | **VALIDÉ** | **496 exécutés, 478 réussis, 0 échec, 18 ignorés** en 4 min 45 s |
| Backend, suite complète avec ARQ + persistance + web CRM | **VALIDÉ** | **496 exécutés, 488 réussis, 0 échec, 8 ignorés** (APK uniquement) |
| Test ARQ réel | **VALIDÉ** | 1/1 réussi (16,6 s) avec Redis local et `DATABASE_URL` dérivé de `TEST_DATABASE_URL` |
| Persistance PostgreSQL + RLS avec rôle `monty_app` | **VALIDÉ** | 4/4 réussis : reconnexion, écriture inter-agence bloquée, purge RGPD scopée, notification matching |
| Tests ignorés | 8 | Uniquement les tests APK (`apksigner` absent) ; plus aucun test ARQ/persistance masqué |
| Frontend lint | **VALIDÉ** | `eslint . --max-warnings 0`, sortie 0 |
| Frontend typecheck | **VALIDÉ** | `tsc --noEmit`, sortie 0 |
| Frontend build | **VALIDÉ** | `next build` production, sortie 0 ; route `/pro` compilée |
| E2E Playwright (dev servers 3100/8100) | **VALIDÉ** | **9/9 réussis en 34,9 s**, dont redirection `/pro` → `/pro/actualites` |
| Compose Coolify | **VALIDÉ** | `docker compose config -q` avec l'override de test, sortie 0 |
| Santé des 6 services | **VALIDÉ** | backend, frontend, worker, PostgreSQL, Redis, Ollama : healthy |
| Persistance après redémarrage | **VALIDÉ** | contacts API : 4 avant → 4 après redémarrage backend |
| ADEME réel | **VALIDÉ** | HTTP 200, `reachable:true`, 2 enregistrements |
| BAN réel | **VALIDÉ** | autocomplete et reverse 200 |
| DVF live | **PARTIEL** | 0 comparable en cache → `DONNEES_INSUFFISANTES` explicite |
| Supabase distant | **BLOQUÉ** | aucun projet accessible |
| APK / Flutter | **NON TESTÉ** | hors périmètre web ; outils de signature absents |

Aucun test n'a été remplacé par un mock pour obtenir un résultat vert. Les 18 ignorés de la commande CI exacte correspondent aux 8 tests APK, aux 4 tests de persistance, au test ARQ et aux 5 tests web CRM qui exigent une base/Redis explicites ; ces mêmes tests sont exécutés dans la suite complète (8 ignorés restants = APK). Un défaut de garde a été trouvé et corrigé : `PostgresBuyerMatchNotificationTests` s'exécutait sans DSN et échouait avec `sqlalchemy.dialects:driver`.

## 6. Infrastructure Coolify

Preuves de ce cycle :

- `docker compose -f coolify.compose.yml -f /tmp/monty-compose-test.override.yml config -q` : OK.
- 6 conteneurs `healthy` : `monty-saas-backend-1`, `monty-saas-frontend-1`, `monty-saas-worker-1`, `monty-saas-postgres-1`, `monty-saas-redis-1`, `ollama-test`.
- Backend : `GET /api/v1/health` → 200, `version 2.0.0`, `environment production`, `database_reachable true`, `rls_enforced true`, `storage_mode postgresql_rls`, `storage_persistent true`, `redis_reachable true`, `dev_auth_enabled false`.
- Frontend : `/`, `/site`, `/annonces`, `/mon-compte`, `/simulateurs`, `/actualites`, `/coproprietes`, `/publier`, `/telecharger`, `/pro/actualites` → 200 sur la pile Docker validée avant l'ajout de la route `/pro`. La redirection `/pro` → `/pro/actualites` est prouvée par le build de production et l'E2E dev ; la pile Docker n'a pas été reconstruite après cet ajout.
- Worker ARQ : 7 fonctions enregistrées ; logs de démarrage Redis OK ; test ARQ de redémarrage API/worker réussi.
- Ollama : `qwen2.5:3b` disponible ; backend configuré via `OLLAMA_BASE_URL=http://host.docker.internal:11434` et `LOCAL_LLM_ALLOW_PRIVATE_HOSTS=true` dans l'override de test uniquement.

Limites : cette pile est un environnement de test local. Aucun DNS public, TLS Coolify, déploiement sur VPS, sauvegarde externe ou rollback réel n'a été testé. Aucune donnée Supabase/stockage réel n'a été migrée.

## 7. Corrections réalisées dans ce cycle

1. `monty_ai_core.py` : le modèle Ollama configuré (`LOCAL_LLM_MODEL`) est désormais appliqué au moteur local avant l'appel ; sans cela, le modèle par défaut du registre pouvait différer du modèle réellement installé.
2. Test `test_local_llm_model_setting_is_sent_to_ollama` : vérifie que `qwen2.5:0.5b` est bien transmis dans le payload Ollama.
3. `coolify.compose.yml` : ajout de `OLLAMA_BASE_URL`, `LOCAL_LLM_BASE_URL`, `LOCAL_LLM_MODEL` et `LOCAL_LLM_ALLOW_PRIVATE_HOSTS` au backend et au worker.
4. Documentation de déploiement complétée par un runbook bêta et les variables LLM.
5. `PortfolioMatchingPipelinePanel.tsx` : le payload de matching transmet désormais `buyer_budget_min`, `buyer_min_bedrooms`, `buyer_max_bedrooms` et `buyer_essential_criteria` ; l'interface affiche pièces/chambres et ne prétend plus que les pièces ne sont pas comparées.
6. `api-client.ts` : types du payload matching alignés sur le backend.
7. `frontend/src/app/pro/page.tsx` : `/pro` redirige vers `/pro/actualites` au lieu de renvoyer 404 ; test E2E ajouté.
8. `test_arq_worker_restart.py` : le test dérive `DATABASE_URL` de `TEST_DATABASE_URL` et restaure l'environnement, au lieu d'utiliser un port 1 implicite.
9. `test_postgres_persistence_integration.py` : `PostgresBuyerMatchNotificationTests` est correctement ignoré sans `TEST_DATABASE_URL` ; la commande CI exacte ne produit plus d'erreur `sqlalchemy.dialects:driver`.
10. Aucune PR fusionnée, aucune branche supprimée, aucune donnée de production modifiée.

## 8. Fichiers modifiés

- `monty-saas/backend/app/domain/monty_ai_core.py`
- `monty-saas/backend/tests/test_monty_ai_core.py`
- `monty-saas/backend/tests/test_arq_worker_restart.py`
- `monty-saas/backend/tests/test_postgres_persistence_integration.py`
- `monty-saas/coolify.compose.yml`
- `monty-saas/backend/.env.example`
- `monty-saas/frontend/src/components/portfolio/PortfolioMatchingPipelinePanel.tsx`
- `monty-saas/frontend/src/lib/api-client.ts`
- `monty-saas/frontend/src/app/pro/page.tsx`
- `monty-saas/frontend/e2e/public-site.spec.ts`
- `docs/MON_AGENT_STABILIZATION_REPORT.md`
- `monty-saas/docs/COOLIFY_MIGRATION.md`
- `monty-saas/docs/BETA_RUNBOOK.md`

PR concernées et workflows :

- PR #2 : https://github.com/alexandredmingues-cloud/Apps-MAI/pull/2
- PR #4 : https://github.com/alexandredmingues-cloud/Apps-MAI/pull/4
- PR #64 : https://github.com/alexandredmingues-cloud/Apps-MAI/pull/64
- PR #75 : https://github.com/alexandredmingues-cloud/Apps-MAI/pull/75
- PR #79 : https://github.com/alexandredmingues-cloud/Apps-MAI/pull/79
- Workflows : https://github.com/alexandredmingues-cloud/Apps-MAI/actions
- La branche locale `fix/mon-agent-stabilization-2026-12-05` n'étant pas poussée, aucun workflow ne lui est associé à ce stade.

## 9. Commandes exécutées (reproductibles, secrets redactés)

```bash
# Commande CI exacte : sans TEST_DATABASE_URL, les tests DB réels sont ignorés
cd monty-saas/backend
ENVIRONMENT=development ENABLE_DEV_AUTH=true \
DATABASE_URL_SYNC='postgresql+psycopg://postgres:<password>@127.0.0.1:5432/monty_test' \
MONTY_TEST_DATABASE_URL_SYNC='postgresql+psycopg://postgres:<password>@127.0.0.1:5432/monty_test' \
python -m unittest discover -s tests -v

# Suite complète : ARQ, persistance PostgreSQL et web CRM réellement exécutés
ENVIRONMENT=development ENABLE_DEV_AUTH=true \
DATABASE_URL='postgresql+asyncpg://monty_app:<app-password>@127.0.0.1:5432/monty_test' \
DATABASE_URL_SYNC='postgresql+psycopg://postgres:<password>@127.0.0.1:5432/monty_test' \
MONTY_TEST_DATABASE_URL_SYNC='postgresql+psycopg://postgres:<password>@127.0.0.1:5432/monty_test' \
TEST_DATABASE_URL='postgresql+asyncpg://monty_app:<app-password>@127.0.0.1:5432/monty_test' \
TEST_DATABASE_URL_SYNC='postgresql+psycopg://postgres:<password>@127.0.0.1:5432/monty_test' \
TEST_REDIS_URL='redis://127.0.0.1:6379/0' \
JWT_SECRET='<test-jwt-secret>' RLS_CONTEXT_SECRET='<test-rls-secret>' \
python -m unittest discover -s tests -v

# Cibles séparées
python -m unittest tests.test_postgres_persistence_integration -v
python -m unittest tests.test_arq_worker_restart -v

# Frontend
cd ../frontend
npm run lint
npm run typecheck
NODE_ENV=production npm run build
E2E_RUN_MIGRATIONS=1 PYTHON_BIN=/tmp/venv/bin/python \
E2E_BACKEND_PORT=8100 E2E_FRONTEND_PORT=3100 npx playwright test

# Pile Docker de test
cd ..
docker compose --env-file /tmp/monty-coolify-test.env \
  -f coolify.compose.yml -f /tmp/monty-compose-test.override.yml config -q
curl http://127.0.0.1:8200/api/v1/health

# Sauvegarde/restauration scratch
docker exec monty-saas-postgres-1 pg_dump -U monty -d monty_saas --no-owner --no-privileges > /tmp/monty_backup_test.sql
docker exec monty-saas-postgres-1 createdb -U monty monty_restore_test
docker exec -i monty-saas-postgres-1 psql -U monty -d monty_restore_test < /tmp/monty_backup_test.sql
```

## 10. Risques résiduels

| Risque | Niveau | Détail | Mitigation |
|---|---|---|---|
| Supabase distant non validé | Élevé | Aucun projet accessible ; RLS Supabase non prouvée | Créer un projet de test et rejouer migrations + tests RLS |
| IA 3b peu fidèle | Élevé | Réponse HCSF a déformé 350 484 € en 484 € | Utiliser `qwen2.5:7b-instruct`, température basse, consigne de copie exacte, test de non-régression |
| DVF live vide | Moyen | 0 comparable en cache ; Price Index en `DONNEES_INSUFFISANTES` | Lancer `run_dvf_sync_job` avant bêta et vérifier le cache |
| Cadastre/PLU absents | Moyen | Pas d'endpoint exposé | Cadrer la fonctionnalité avant de la promettre |
| Pas de déploiement bêta réel | Élevé | Seulement une pile Docker locale | Déployer sur un hôte Coolify de test avec DNS/TLS |
| PR #4 en conflit | Moyen | Migration Flutter non fusionnable | Résoudre les conflits sur branche dédiée |
| 42 PR ouvertes / empilées | Moyen | Risque de doublons et conflits | Définir un ordre d'intégration unique |
| CI distante absente sur la branche locale | Moyen | Branche non poussée | Pousser et ouvrir une PR de validation (autorisation humaine) |
| APK non testé | Faible pour le web | `apksigner` absent ; hors périmètre web | Rejouer avant bêta mobile |

## 11. Actions nécessitant une intervention humaine

1. Autoriser et préparer un hôte Coolify de bêta (DNS, TLS, secrets, volume, sauvegarde externe), puis exécuter `monty-saas/docs/BETA_RUNBOOK.md`.
2. Créer un projet Supabase de test (coût/accès à valider) et rejouer les migrations + tests RLS, ou acter officiellement un déploiement PostgreSQL-only.
3. Décider de l'ordre d'intégration des PR #2, #4, #58, #63, #64, #75, #79, #80 ; aucune fusion n'a été faite.
4. Autoriser le push de `fix/mon-agent-stabilization-2026-12-05` et l'ouverture d'une PR de validation si souhaité.
5. Installer `qwen2.5:7b-instruct` sur l'Ollama de bêta et configurer `PLATFORM_ADMIN_USER_IDS` pour la gestion des clés.
6. Lancer le job de synchronisation DVF et vérifier le cache avant d'annoncer les estimations automatiques.

## 12. Synthèse finale

### Ce qui fonctionne réellement

- Backend : **496 tests exécutés, 488 réussis, 0 échec, 8 ignorés APK** avec la suite complète (ARQ, persistance et web CRM inclus). La commande CI exacte donne 496 exécutés, 478 réussis, 0 échec, 18 ignorés.
- Frontend : lint, typecheck, build de production et **9/9 E2E** sur les serveurs de test 3100/8100.
- CRM : contacts acquéreurs/vendeurs, persistance, contrôle d'accès, isolation inter-agences ; le matching transmet désormais budget minimum, chambres et critères essentiels.
- Portail : inscription, favoris, documents, lead public avec création de contact CRM.
- RLS PostgreSQL : preuve SQL directe, jeton falsifié rejeté, 44 tables protégées.
- Pile Docker/Coolify de test : 6 services healthy, redémarrage sans perte de données.
- IA locale : Ollama réel, chat et outil HCSF invoqués.
- APIs externes : BAN et ADEME réellement joignables.
- Sauvegarde/restauration PostgreSQL : test scratch réussi.

### Ce qui reste partiel ou simulé

- Matching E2E, Kanban, visites/offres, notifications UI, Deal Score.
- DVF live/cache, cadastre, PLU.
- Gestion des clés fournisseurs (platform admin non configuré).
- Flutter/APK (hors périmètre web, non réexécuté).
- Coolify : validation locale seulement, pas de bêta publique.

### Ce qui ne fonctionne pas ou n'est pas prouvé

- Supabase distant : aucun projet accessible.
- APK release de production : non réexécuté, outils absents.
- Cadastre/PLU : non exposés.
- Déploiement bêta réel : non réalisé.

### Preuves principales

- `Ran 496 tests ... OK (skipped=18)` pour la commande CI exacte.
- `Ran 496 tests ... OK (skipped=8)` pour la suite complète ; `Ran 4 tests ... OK` pour la persistance ; `Ran 1 test ... OK` pour ARQ.
- `9 passed (34.9s)` Playwright sur `127.0.0.1:3100` + `127.0.0.1:8100`.
- RLS SQL : A=3, B=0, aucun contexte=0, jeton falsifié=0.
- `/api/v1/health` : `rls_enforced:true`, `storage_persistent:true`, `dev_auth_enabled:false`.
- ADEME : HTTP 200, `reachable:true`.
- BAN : autocomplete et reverse 200.
- `POST /monty-ai/chat` : `LOCAL_OPEN_SOURCE`, outil `compute_hcsf_borrowing_capacity`.

### Trois prochaines actions prioritaires

1. Déployer la pile sur un Coolify de bêta avec DNS/TLS et exécuter le runbook, sans migrer les données réelles.
2. Installer `qwen2.5:7b-instruct`, configurer un platform admin et rejouer les tests IA + HCSF avec contrôle de fidélité.
3. Créer un projet Supabase de test et rejouer migrations/RLS, puis décider de l'ordre d'intégration des PR.
