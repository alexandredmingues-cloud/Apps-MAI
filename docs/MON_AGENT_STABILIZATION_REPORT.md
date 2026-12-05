# Rapport de stabilisation MON-AGENT — 5 décembre 2026

## 0. Périmètre, méthode et limites

- Dépôt de référence : `alexandredmingues-cloud/Apps-MAI`.
- Sous-projet applicatif : `monty-saas`.
- Aucune Pull Request n'a été fusionnée, fermée ou réécrite.
- Aucun déploiement production n'a été effectué.
- Aucune base distante, aucun secret de production et aucune donnée réelle n'ont été modifiés.
- Les tests PostgreSQL ont été exécutés sur les conteneurs locaux de test (`monty-pg`, `monty-coolify-test-*`), pas sur Supabase ni sur la base de production.
- Une fonctionnalité n'est déclarée validée que si une preuve reproductible est citée. Les affirmations des descriptions de PR ne sont pas reprises comme des preuves.

## 1. Audit GitHub : branches et Pull Requests

39 Pull Requests étaient ouvertes au moment de l'audit. Les PR citées par la mission et les PR directement liées sont résumées ci-dessous.

| PR | Branche source → cible | Dernier état | Apport principal | Tests / CI | Risque | Décision recommandée |
|---|---|---|---|---|---|---|
| #2 | `brand/mon-agent-identity-2026` → `audit/production-readiness-2026-11` | Draft, `MERGEABLE`, MAJ 2026-12-04 | Identité et expérience produit | CI non concluante sur cette branche | Moyen : branche empilée, pas sur `main` | Conserver, ne pas fusionner en l'état |
| #4 | `migration/flutter-multiplatform-2026-11` → `main` | Draft, `CONFLICTING`, MAJ 2026-11-29 | Migration Flutter multiplateforme | Build Flutter vérifié dans un worktree local ; PR non fusionnable | Élevé : conflits avec `main`, APK signé debug | Conserver, résoudre les conflits sur branche dédiée |
| #64 | `fix/site-completion-2026-12-02` → `integration/pr54-pr56-2026-12-01` | Draft, `MERGEABLE`, MAJ 2026-12-03 | CRM, critères acquéreur/vendeur, persistance PostgreSQL | Workflow « MON-AGENT Web CRM Validation » réussi (run 47073063198) | Moyen : cible intermédiaire, pas `main` | Conserver comme candidat d'intégration |
| #75 | `infra/coolify-migration-2026-12-03` → `fix/site-completion-2026-12-02` | Draft, `MERGEABLE`, MAJ 2026-12-03 | Préparation Coolify | Stack Coolify testée localement (5 services healthy) ; pas de déploiement réel | Moyen : migration de données non faite | Conserver, compléter le plan de bascule |
| #79 | `docs/master-progress-continuous-grok-2026-12-04-v7` → `main` | Draft, `MERGEABLE`, MAJ 2026-12-04 | Registre de pilotage | Run CI 47404913255 réussi | Faible : documentation | Conserver |
| #58 | `integration/pr54-pr56-2026-12-01` → `main` | Draft, `MERGEABLE` | Garde-fous stockage/RLS, corrections tenant/lint | CI à revalider | Moyen : agrégat de plusieurs lots | Conserver comme candidat d'intégration |
| #63 | `fix/interconnections-tenant-isolation-2026-12-02-v2` → `integration/pr54-pr56-2026-12-01` | Draft, `MERGEABLE` | Isolation tenant des interconnexions, documents, KPIs | Recoupe les corrections de ce rapport | Moyen : doublons possibles | Conserver, comparer avant intégration |
| #59 | `migration/supabase-only-2026-12-01` → `main` | Draft, `MERGEABLE` | Plan de retrait Firebase / migration Supabase | Aucun test Supabase distant réalisé | Élevé : migration de données non exécutée | Conserver, ne pas exécuter sans sauvegarde |
| #60 | `fix/supabase-rls-secret-provisioning-2026-12-01` → `main` | Draft, `MERGEABLE` | Provisionnement du secret RLS Supabase | Non testé sur Supabase distant | Moyen | Conserver |
| #1 | `audit/production-readiness-2026-11` → `main` | Ouverte, `CONFLICTING` | Stabilisation CI/déploiement initiale | Ancienne, conflits | Élevé | Ne pas fusionner ; archivage à décider |
| #54, #50, #26, #25, #22, #21, #20, #19 | Diverses → `main` | Draft, `CONFLICTING` | Audits et lots antérieurs | Conflits avec `main` | Élevé | Ne pas fusionner ; revue d'archivage |

Constats :

- Les PR #2, #4, #64, #75 et #79 sont toutes en draft ; aucune n'est prête à une fusion automatique.
- #4 est explicitement en conflit avec `main`.
- #64 et #75 sont empilées sur des branches d'intégration, pas sur `main`.
- Plusieurs PR se recouvrent (isolation tenant, RLS, CRM). Une fusion en cascade créerait des doublons et des conflits ; aucune fusion n'a donc été tentée.

## 2. Version de référence

| Élément | Valeur |
|---|---|
| Branche stable de référence | `stabilization/reference-2026-12-05` |
| Commit de départ | `1d1ff33` |
| Branche de travail créée | `fix/mon-agent-stabilization-2026-12-05` |
| Commit correctifs infrastructure | `366c60a` |
| Commit correctifs backend/tests | `b48274c` |
| État final | Branche locale dédiée, non poussée, non fusionnée |

Le commit `1d1ff33` contient déjà les apports des lots d'infrastructure et de durcissement antérieurs. La version de référence n'a pas été reconstruite depuis zéro.

## 3. Registre fonctionnel de référence

| Fonctionnalité | État | Preuve | Limite |
|---|---|---|---|
| Authentification agence / particulier | VALIDÉ | E2E Playwright : création d'agence, session JWT, création de compte particulier | Pas de test de récupération de mot de passe |
| CRM : création/modification de contacts acquéreurs et vendeurs | VALIDÉ | E2E `crm-buyer-seller.spec.ts` : persistance après rechargement/déconnexion, création vendeur avec caractéristiques | Pas de test de suppression massive |
| CRM : critères de recherche acquéreur | VALIDÉ | E2E : secteurs, types, pièces, chambres, surface, budget | Recherche plein texte non testée |
| CRM : matching acquéreurs/biens | PARTIEL | Test PostgreSQL `test_buyer_creation_emits_match_notification_in_postgres` OK | Pas de parcours E2E complet du matching |
| CRM : Kanban et suivi commercial | NON TESTÉ | Composants présents (`CrmCockpitPanel`) | Aucun test E2E dédié |
| CRM : historique des actions | PARTIEL | Requêtes `audit_logs` scopées et testées par les gardes SQL | Pas de test E2E d'affichage |
| Espace particulier : inscription, connexion, espace personnel | VALIDÉ | E2E `public-site.spec.ts` et création de compte particulier | — |
| Espace particulier : favoris | VALIDÉ | E2E : `GET /api/v1/portal/favorites` 200 après inscription | — |
| Espace particulier : documents | VALIDÉ | E2E : upload réel d'une pièce dans le coffre documentaire (201 puis 200) | Antivirus non testé |
| Espace particulier : visites et offres | PARTIEL | Requêtes agenda/offres scopées et testées par gardes SQL | Pas de parcours E2E visites/offres |
| Fiches biens et annonces | VALIDÉ | E2E pages publiques + API `marketplace/listings` 200 | — |
| Estimations et simulateurs | PARTIEL | Pages `/simulateurs` construites ; tests backend de domaines | Pas de test E2E de chaque simulateur |
| DVF, BAN, cadastre, PLU | PARTIEL | Connecteurs et tests unitaires présents | Appels externes réels non exécutés dans cet audit |
| DPE / ADEME | PARTIEL | Contrat ADEME réparé (`dpe03existant`), 2 tests de contrat OK | Appel HTTP réel ADEME non exécuté |
| Deal Score | NON TESTÉ | Code présent | Aucune preuve d'indication « données insuffisantes » en parcours réel |
| AI Core : routage, fallback, PII, clés masquées | PARTIEL | 7 tests `test_monty_ai_core.py` OK | Aucune inférence LLM réelle |
| AI Core : Ollama | NON TESTÉ | Aucun serveur Ollama installé ou joignable | Compatibilité réelle non prouvée |
| Chatbot connecté aux fonctions autorisées | PARTIEL | Route `/api/v1/monty-ai/chat` câblée côté frontend ; 401 sans jeton | Pas de test d'un chat complet avec outil autorisé |
| Administration : agences, utilisateurs, permissions | PARTIEL | RBAC et isolation testés ; E2E multi-agences | Personnalisation visuelle des agences non testée |
| Notifications | PARTIEL | Notification de matching persistée en PostgreSQL | Affichage UI non testé |
| Flutter multiplateforme | PARTIEL | 115 tests, `flutter analyze` 0 issue, build release réussi | APK signé avec une clé de test, pas installé |
| Coolify | VALIDÉ en local de test | 5 services healthy, health JSON `rls_enforced: true`, worker `arq --check` OK | Pas de déploiement production |
| Supabase distant | NON TESTÉ | Aucun projet Supabase accessible pour ce compte | Migration et RLS Supabase non validées |

## 4. Audit fonctionnel et preuves

### 4.1 CRM

Preuves E2E (9 tests Playwright réussis, 35,8 s) :

- `persistance acquéreur après rechargement, déconnexion et modification` : OK.
- `création vendeur avec caractéristiques du bien persistées` : OK.
- `validation UI et contrôle d'accès du module CRM` : OK.
- `erreur API 503 et jeton invalide : pas de faux succès, session nettoyée` : OK.
- `une agence ne peut ni lire, ni modifier, ni annoter les contacts d'une autre` : OK.
- `le suivi d'une tâche inconnue renvoie 403 sans révéler son existence` : OK.

Ces tests utilisent l'API réelle et une base PostgreSQL réelle. Ils ne sont pas des mocks.

### 4.2 Espace particulier

- Création de compte particulier : `POST /api/v1/auth/register-client` → 201.
- Favoris : `GET /api/v1/portal/favorites` → 200.
- Documents : `GET /api/v1/portal/documents` → 200, `POST /api/v1/portal/documents` → 201, upload de contenu → 200.
- Pages publiques : navigation réelle, recherche d'annonces, catalogue de démonstration signalé.

### 4.3 Immobilier et données

- ADEME : dataset corrigé de `dpe-v2-logements-existants` vers `dpe03existant`, champs `numero_dpe`, `etiquette_dpe`, `code_postal_ban`, etc. Deux tests de contrat couvrent le nouveau format et l'ancien format en repli.
- Les appels HTTP réels aux APIs externes (ADEME, DVF, BAN, cadastre, PLU) n'ont pas été exécutés dans cet audit ; ils restent à valider avec un environnement réseau autorisé.

## 5. Sécurité et base de données

### 5.1 RLS PostgreSQL

Preuves locales :

- 44 tables `public` avec `relrowsecurity = true`.
- `monty_app` : `rolsuper = false`, `rolbypassrls = false`, `rolcanlogin = true`.
- `monty_service` : `rolbypassrls = true` (rôle de service assumé).
- `monty_auth` : `rolbypassrls = true`, `rolcanlogin = false` (provisionnement hors ligne).
- 133 tests de migrations/RLS dans `test_postgres_migrations_integration.py`.
- 4 tests de persistance/isolation dans `test_postgres_persistence_integration.py`, exécutés avec `TEST_DATABASE_URL` pointant sur `monty_app` :
  - `test_data_persists_across_reconnect_and_rls_isolates_agencies` : OK.
  - `test_rls_blocks_cross_agency_write` : OK (l'écriture inter-agence lève bien une exception).
  - `test_rgpd_purge_is_tenant_scoped` : OK.
  - `test_buyer_creation_emits_match_notification_in_postgres` : OK.

Point méthodologique important : un test RLS exécuté avec le rôle `postgres` (superuser) est un faux positif, car PostgreSQL bypass les policies pour les superusers. Les tests ci-dessus ont été relancés avec le rôle runtime `monty_app`, qui est `NOBYPASSRLS`. C'est cette exécution qui constitue la preuve.

### 5.2 Isolation multi-agences

- Test PostgreSQL : deux agences indépendantes, lecture croisée = 0 ligne, écriture croisée = exception.
- E2E : une agence ne peut ni lire, ni modifier, ni annoter les contacts d'une autre.
- E2E : une tâche inconnue renvoie 403 sans révéler son existence.
- Les requêtes du dépôt `postgres_interconnections_repository.py` ont été complétées par des filtres `agency_id` et des gardes de permission (notifications, agenda, tâches, offres, favoris, documents, annonces, KPIs, logs d'audit).

### 5.3 Sauvegarde et restauration

Test local réversible :

- `pg_dump` de `monty_test` au format custom : 254 Ko, SHA-256 calculé.
- Restauration dans `monty_restore_test` : OK.
- Comparaison : 51 tables dans les deux bases ; 22 agences et 14 contacts dans les deux bases.
- Base de restauration et dump supprimés après le test.

### 5.4 Secrets

- Aucun fichier `.env` réel, `.pem`, `.key`, `.jks` ou `key.properties` suivi par Git.
- Les fichiers suivis sont des `.env.example`.
- Aucun motif de clé privée ou de jeton de production détecté dans les fichiers suivis.
- Les secrets de test RLS/JWT sont des valeurs de test explicitement définies dans les modules de test.

## 6. Qualité et tests

| Contrôle | Résultat | Détail |
|---|---|---|
| Backend `unittest discover` | OK | 483 tests découverts, 482 réussis, 0 échec, 0 erreur, 1 ignoré (162,5 s) |
| Backend `compileall` | OK | Aucune erreur de compilation |
| Migrations/RLS | OK | 133 tests |
| Persistance/RLS runtime | OK | 4 tests avec `monty_app` |
| ADEME DPE | OK | 2 tests de contrat |
| Gardes SQL interconnexions | OK | 7 tests |
| AI Core | OK | 7 tests |
| Frontend lint | OK | `eslint . --max-warnings 0` |
| Frontend typecheck | OK | `tsc --noEmit` |
| Frontend build | OK | `next build`, 13 pages statiques générées |
| E2E Playwright | OK | 9 tests réussis (35,8 s) |
| Firestore rules | OK | 13 tests réussis (exécution antérieure) |
| Android Kotlin | OK | 13 tests, build réussi |
| Flutter | OK | 115 tests, `flutter analyze` 0 issue, build release réussi |
| APK release | PARTIEL | APK 50 Mo construit ; signature debug d'origine, re-signé avec une clé de test non-debug ; installation non testée |

Le test ignoré est un test d'intégration optionnel dont la dépendance n'est pas fournie dans l'environnement local. Il n'est pas compté comme réussi.

### CI GitHub

| Run | Branche | Conclusion | Observation |
|---|---|---|---|
| [47404913255](https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/47404913255) | `docs/master-progress-continuous-grok-2026-12-04-v7` | Succès | Tri-platform |
| [47377289913](https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/47377289913) | `ci/enable-brand-pr-validation-2026-12-04` | Échec | `test_v2_production_completeness` : `https://apps-mai-1.onrender.com` absent du `render.yaml` de cette branche |
| [47073063198](https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/47073063198) | `fix/site-completion-2026-12-02` | Succès | Web CRM Validation |

La branche locale `fix/mon-agent-stabilization-2026-12-05` n'a pas été poussée ; elle n'a donc pas de run CI distant. Les résultats ci-dessus sont ceux de l'environnement local.

## 7. Flutter et Android

- Tests Flutter : 115 réussis.
- `flutter analyze` : 0 issue.
- Build release : réussi en 4 min 35 s.
- APK produit : `app-release.apk`, 50 Mo, SHA-256 `0be43d3a8cee12e41c43ccfee2b63e4bba0761e9fc02097922d3357adf0370a7`.
- Signature d'origine : `CN=Android Debug` (empreinte SHA-256 `f6a7023b...`). Cet APK ne doit pas être présenté comme une release de production.
- Re-signature de contrôle avec une clé de test non-debug : `CN=MON-AGENT Test Release`, SHA-256 `3ee145e2...`, APK re-signé SHA-256 `653c7e3c...`. Cette clé est jetable et ne doit pas être utilisée en production.
- Installation et exécution sur appareil/émulateur : NON TESTÉ, aucun `adb` ni émulateur disponible.
- L'ancienne application Kotlin n'a pas été supprimée ; 13 tests Kotlin et le build Android restent valides.

## 8. IA et Ollama

- 7 tests AI Core réussis : routage local prioritaire Ollama, fallback externe puis outils hors ligne, blocage des fournisseurs externes en mode confidentiel, file de validation humaine, masquage strict des clés API, redaction PII/RGPD, garde anti-injection.
- Route `POST /api/v1/monty-ai/chat` : 401 sans jeton (`Authentification Bearer requise`), donc protection d'accès effective.
- Aucun serveur Ollama installé ou joignable (`127.0.0.1:11434` refuse la connexion).
- Aucune clé de fournisseur LLM configurée dans l'environnement de test (`openai_configured: false`).
- Conclusion : le routage et les garde-fous sont testés ; l'inférence LLM réelle et la compatibilité Ollama réelle restent NON TESTÉES. Le chatbot ne peut pas être déclaré opérationnel de bout en bout.

## 9. Infrastructure Coolify

Stack locale de test (`monty-coolify-test-*`) :

| Service | État |
|---|---|
| backend | Up, healthy |
| worker ARQ | Up, healthy |
| frontend | Up, healthy |
| PostgreSQL | Up, healthy |
| Redis | Up, healthy |

Preuves :

- `GET /api/v1/health` renvoie `status: ok`, `environment: production`, `database_reachable: true`, `redis_reachable: true`, `rls_enforced: true`, `storage_persistent: true`.
- `arq --check app.workers.redis_tasks.WorkerSettings` : `Health check successful`.
- Le worker dispose d'un volume `monty_backend_storage:/app/storage` et d'un healthcheck ARQ dédié.
- Le Dockerfile backend installe `apksigner` et `openssl` pour la vérification APK fail-closed.

Limites : ce déploiement est un environnement de test local. Aucune migration des données Supabase/stockage réel, aucun TLS public, aucune sauvegarde externe et aucun rollback réel n'ont été testés.

## 10. Corrections réalisées

1. `postgres_interconnections_repository.py` : ajout de filtres `agency_id` et de gardes de permission sur les notifications, l'agenda, les tâches, les offres, les favoris, les documents client, les annonces, les KPIs et les logs d'audit.
2. `ademe_dpe_service.py` : passage au dataset `dpe03existant`, normalisation des champs et repli sur l'ancien format.
3. `test_ademe_dpe_contract.py` : nouveau test de contrat ADEME.
4. `test_interconnections_tenant_sql_guards.py` : nouveaux tests de garde SQL tenant.
5. Tests PostgreSQL : alignement des secrets RLS/JWT entre modules et exécution avec le rôle runtime `monty_app`.
6. Coolify : installation d'`apksigner`/`openssl`, volume de stockage worker, healthcheck ARQ, documentation des variables de stockage.
7. Aucune PR fusionnée, aucune branche supprimée, aucune donnée de production modifiée.

## 11. Risques résiduels

| Risque | Niveau | Détail | Mitigation |
|---|---|---|---|
| APK release signé debug | Élevé | L'APK par défaut utilise `CN=Android Debug` | Fournir un keystore de production et une configuration Gradle de release |
| IA non opérationnelle de bout en bout | Élevé | Pas d'Ollama, pas de clé fournisseur | Installer Ollama ou configurer un fournisseur, puis tester un chat réel |
| Supabase non validé | Élevé | Aucun projet distant accessible | Créer un projet de test, appliquer les migrations, rejouer les tests RLS |
| PR #4 en conflit | Moyen | Migration Flutter non fusionnable | Résoudre les conflits sur branche dédiée, sans toucher à `main` |
| PR empilées | Moyen | #64/#75/#63 dépendent de branches intermédiaires | Définir un ordre d'intégration et une branche d'intégration unique |
| APIs externes non testées | Moyen | ADEME/DVF/BAN/cadastre/PLU | Tests d'intégration réseau contrôlés |
| CI distante non exécutée sur la branche locale | Moyen | Pas de run GitHub pour `fix/mon-agent-stabilization-2026-12-05` | Pousser la branche et ouvrir une PR de validation (action humaine) |
| Sauvegarde/restauration seulement locale | Moyen | Pas de test sur la base de production | Répéter le test sur une copie de préproduction |
| 1 test backend ignoré | Faible | Dépendance optionnelle absente | Identifier et exécuter dans l'environnement prévu |

## 12. Actions nécessitant une intervention humaine

1. Valider la création d'un keystore de release et l'ajout de la configuration Gradle signée (ne pas committer le keystore).
2. Installer Ollama ou fournir une clé de fournisseur LLM dans un environnement de test, puis exécuter un chat réel.
3. Créer un projet Supabase de test et rejouer les migrations + tests RLS avant toute migration de données.
4. Décider de l'ordre d'intégration des PR #2, #4, #58, #63, #64, #75, #79 ; aucune fusion n'a été faite.
5. Autoriser le push de la branche `fix/mon-agent-stabilization-2026-12-05` et l'ouverture d'une PR de validation si souhaité.
6. Planifier un test de restauration sur une copie de préproduction.

## 13. Commandes exécutées (extraits reproductibles)

```bash
# Backend : suite complète avec le rôle runtime
cd monty-saas/backend
export ENVIRONMENT=development ENABLE_DEV_AUTH=true
export MONTY_TEST_DATABASE_URL_SYNC=postgresql+psycopg://postgres:postgres@127.0.0.1:5432/monty_test
export TEST_DATABASE_URL=postgresql://monty_app:<mot-de-passe-de-test>@127.0.0.1:5432/monty_test
export TEST_DATABASE_URL_SYNC=postgresql+psycopg://postgres:postgres@127.0.0.1:5432/monty_test
python -m unittest discover -s tests -t tests

# Frontend
cd monty-saas/frontend
npm run lint
npm run typecheck
npm run build
npx playwright test --workers=1

# Flutter
cd /tmp/flutter-wt/monty-saas/mobile
flutter analyze
flutter test
flutter build apk --release

# Vérification de signature APK
apksigner verify --print-certs build/app/outputs/flutter-apk/app-release.apk

# Coolify local
sudo docker ps --filter "name=monty-coolify-test"
curl http://127.0.0.1:8000/api/v1/health
sudo docker exec monty-coolify-test-worker-1 arq --check app.workers.redis_tasks.WorkerSettings
```

## 14. Synthèse finale

### 1. Ce qui fonctionne réellement

- Backend : 483 tests découverts, 482 réussis, 0 échec, 1 ignoré.
- Frontend : lint, typecheck, build et 9 tests E2E réussis.
- CRM : création/modification de contacts acquéreurs et vendeurs, persistance, contrôle d'accès, isolation inter-agences.
- Espace particulier : inscription, favoris, documents.
- RLS PostgreSQL : 44 tables protégées, rôle runtime `monty_app` sans bypass, écriture inter-agence bloquée.
- Coolify local : 5 services healthy, base et Redis joignables, worker ARQ healthy.
- Sauvegarde/restauration locale : 51 tables et comptages identiques.

### 2. Ce qui reste partiel ou simulé

- Matching CRM complet, Kanban, visites/offres, notifications UI, Deal Score.
- Connecteurs externes ADEME/DVF/BAN/cadastre/PLU (contrats unitaires, pas d'appels réels).
- IA : routage et garde-fous validés, inférence réelle non testée.
- Flutter : build et tests validés, APK non installé et signé avec une clé de test.
- CI distante : pas de run sur la branche locale.

### 3. Ce qui ne fonctionne pas ou n'est pas prouvé

- Ollama : aucun serveur disponible, compatibilité réelle non prouvée.
- Supabase distant : aucun projet accessible, RLS Supabase non validée.
- APK release de production : signature debug par défaut, keystore de production absent.
- APIs externes réelles : non exécutées dans cet audit.

### 4. Ce qui a été corrigé

- Isolation tenant des interconnexions (notifications, agenda, tâches, offres, favoris, documents, annonces, KPIs, audit).
- Contrat ADEME DPE (`dpe03existant`).
- Tests de garde SQL tenant et tests de contrat ADEME.
- Exécution réelle des tests RLS avec `monty_app` au lieu de `postgres`.
- Coolify : `apksigner`/`openssl`, stockage worker persistant, healthcheck ARQ.

### 5. Preuves obtenues

- Logs de tests backend : `Ran 483 tests ... OK (skipped=1)`.
- E2E : `9 passed (35.8s)`.
- Frontend : `Compiled successfully`, 13 pages statiques, lint/typecheck 0.
- Flutter : 115 tests, analyse 0 issue, build release réussi.
- Coolify : 5 services healthy, health JSON `rls_enforced: true`, worker `arq --check` OK.
- RLS : 44 tables, `monty_app` `rolsuper=false`/`rolbypassrls=false`, 4 tests de persistance OK.
- Sauvegarde/restauration : 51 tables, 22 agences, 14 contacts dans les deux bases.

### 6. Risques restants

- Signature APK de production absente.
- IA réelle non testée.
- Supabase distant non validé.
- PR #4 conflictuelle et PR empilées.
- APIs externes non testées.
- Pas de run CI distant sur la branche locale.

### 7. Trois prochaines actions prioritaires

1. Fournir un keystore de release (hors Git) et configurer la signature Gradle, puis reconstruire et vérifier l'APK.
2. Installer Ollama ou configurer un fournisseur LLM de test et exécuter un chat réel avec un outil autorisé.
3. Créer un projet Supabase de test, appliquer les migrations et rejouer les tests RLS multi-agences avant toute migration de données.
