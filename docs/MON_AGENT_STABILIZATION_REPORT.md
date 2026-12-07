# Rapport de stabilisation MON-AGENT — 5 décembre 2026

## 0. Périmètre, méthode et limites

- Dépôt de référence : `alexandredmingues-cloud/Apps-MAI`.
- Sous-projet applicatif : `monty-saas`.
- Aucune Pull Request n'a été fusionnée, fermée ou réécrite.
- Aucun déploiement production n'a été effectué.
- Aucune base distante, aucun secret de production et aucune donnée réelle n'ont été modifiés.
- Les tests PostgreSQL ont été exécutés sur la base locale de test `monty_test` (`127.0.0.1:5432`), pas sur Supabase ni sur une base de production.
- Une fonctionnalité n'est déclarée validée que si une preuve reproductible est citée. Les affirmations des descriptions de PR ne sont pas reprises comme des preuves.
- Les statuts utilisés sont exclusivement : `VALIDÉ`, `PARTIEL`, `SIMULÉ`, `NON TESTÉ`, `ÉCHEC`, `BLOQUÉ`.

## 1. Audit GitHub : branches et Pull Requests

42 Pull Requests étaient ouvertes au moment de l'audit final. Les PR citées par la mission et les PR directement liées sont résumées ci-dessous.

| PR | Branche source → cible | Dernier état | Apport principal | Tests / CI | Risque | Décision recommandée |
|---|---|---|---|---|---|---|
| #2 | `brand/mon-agent-identity-2026` → `audit/production-readiness-2026-11` | Draft, `MERGEABLE`, MAJ 2026-12-04, 100 commits, 86 fichiers | Identité et expérience produit | CI de la branche en échec (runs 46023587670 et 46023575407) | Moyen : branche empilée, cible intermédiaire | Conserver, corriger la CI, ne pas fusionner en l'état |
| #4 | `migration/flutter-multiplatform-2026-11` → `main` | Draft, `CONFLICTING`, MAJ 2026-11-29, 47 commits, 37 fichiers | Migration Flutter multiplateforme | CI Flutter/Tri-platform réussie le 2026-11-29 (runs 46248489892, 46248489815) | Élevé : conflits avec `main` | Conserver, résoudre les conflits sur branche dédiée |
| #64 | `fix/site-completion-2026-12-02` → `integration/pr54-pr56-2026-12-01` | Draft, `MERGEABLE`, MAJ 2026-12-03, 26 commits, 61 fichiers | CRM, critères acquéreur/vendeur, persistance PostgreSQL | Workflow « MON-AGENT Web CRM Validation » réussi (run 47073063198) | Moyen : cible intermédiaire, pas `main` | Conserver comme candidat d'intégration |
| #75 | `infra/coolify-migration-2026-12-03` → `fix/site-completion-2026-12-02` | Draft, `MERGEABLE`, MAJ 2026-12-03, 3 commits, 2 fichiers | Préparation Coolify | Aucun run CI distant sur cette branche ; stack locale testée antérieurement | Moyen : migration de données non faite | Conserver, compléter le plan de bascule |
| #79 | `docs/master-progress-continuous-grok-2026-12-04-v7` → `main` | Draft, `MERGEABLE`, 1 commit, 1 fichier | Registre de pilotage | Run CI 47404913255 réussi | Faible : documentation | Conserver |
| #80 | `docs/master-progress-continuous-grok-2026-12-06-v3` → `main` | Draft, `MERGEABLE`, 1 commit, 1 fichier | Registre de pilotage | Non vérifié dans cet audit | Faible : documentation | Conserver |
| #58 | `integration/pr54-pr56-2026-12-01` → `main` | Draft, `MERGEABLE`, 100 commits, 82 fichiers | Garde-fous stockage/RLS, corrections tenant/lint | CI à revalider | Moyen : agrégat de plusieurs lots | Conserver comme candidat d'intégration |
| #63 | `fix/interconnections-tenant-isolation-2026-12-02-v2` → `integration/pr54-pr56-2026-12-01` | Draft, `MERGEABLE`, 2 commits, 2 fichiers | Isolation tenant des interconnexions, documents, KPIs | Recoupe les corrections de ce rapport | Moyen : doublons possibles | Conserver, comparer avant intégration |
| #59 | `migration/supabase-only-2026-12-01` → `main` | Draft, `MERGEABLE` | Plan de retrait Firebase / migration Supabase | Aucun test Supabase distant réalisé | Élevé : migration de données non exécutée | Conserver, ne pas exécuter sans sauvegarde |
| #60 | `fix/supabase-rls-secret-provisioning-2026-12-01` → `main` | Draft, `MERGEABLE` | Provisionnement du secret RLS Supabase | Non testé sur Supabase distant | Moyen | Conserver |
| #1, #54, #50, #26, #25, #22, #21, #20, #19 | Diverses → `main` | Draft ou `CONFLICTING` | Audits et lots antérieurs | Conflits avec `main` | Élevé | Ne pas fusionner ; revue d'archivage |

Constats :

- Les PR #2, #4, #64, #75, #79 et #80 sont toutes en draft ; aucune n'est prête à une fusion automatique.
- #4 est explicitement en conflit avec `main`.
- #64 et #75 sont empilées sur des branches d'intégration, pas sur `main`.
- Plusieurs PR se recouvrent (isolation tenant, RLS, CRM). Une fusion en cascade créerait des doublons et des conflits ; aucune fusion n'a donc été tentée.
- La branche locale de stabilisation n'a pas été poussée ; elle n'a pas de run CI distant.

## 2. Version de référence

| Élément | Valeur |
|---|---|
| Branche stable de référence | `stabilization/reference-2026-12-05` |
| Commit de départ | `1d1ff331a6f1930926da57859e4c581f4751c190` |
| Branche de travail | `fix/mon-agent-stabilization-2026-12-05` |
| Commit correctifs infrastructure antérieurs | `366c60a` |
| Commit correctifs backend/tests antérieurs | `b48274c` |
| Commit final des correctifs de ce cycle | `e9447940cde065b7a81bfc83243105e808d97d7e` |
| État final | Branche locale dédiée, non poussée, non fusionnée ; rapport versionné dans le commit de documentation suivant |

Le commit de départ contient déjà les apports des lots d'infrastructure et de durcissement antérieurs. La version de référence n'a pas été reconstruite depuis zéro.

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
| AI Core : Ollama | NON TESTÉ | Aucun serveur Ollama installé ou joignable | Compatibilité réelle non prouvée ; seul le contrat HTTP a été simulé |
| Chatbot connecté aux fonctions autorisées | PARTIEL | Route `/api/v1/monty-ai/chat` câblée côté frontend ; 401 sans jeton | Pas de test d'un chat complet avec outil autorisé |
| Administration : agences, utilisateurs, permissions | PARTIEL | RBAC et isolation testés ; E2E multi-agences | Personnalisation visuelle des agences non testée |
| Notifications | PARTIEL | Notification de matching persistée en PostgreSQL | Affichage UI non testé |
| Flutter multiplateforme | PARTIEL | Preuve antérieure : 115 tests, `flutter analyze` 0 issue, build release réussi | Non réexécuté dans ce cycle ; APK non installé |
| Coolify | PARTIEL | `docker compose config` OK ; images backend/frontend construites ; conteneurs smoke healthy/200 | Stack 5 services non relancée ce cycle ; pas de déploiement production |
| Supabase distant | NON TESTÉ | `supabase_list_projects` retourne une liste vide pour ce compte | Migration et RLS Supabase non validées |

## 4. Audit fonctionnel et preuves

### 4.1 CRM

Preuves E2E finales (9 tests Playwright réussis, 26,6 s) :

- `persistance acquéreur après rechargement, déconnexion et modification` : OK.
- `création vendeur avec caractéristiques du bien persistées` : OK.
- `validation UI et contrôle d'accès du module CRM` : OK.
- `erreur API 503 et jeton invalide : pas de faux succès, session nettoyée` : OK.
- `une agence ne peut ni lire, ni modifier, ni annoter les contacts d'une autre` : OK.
- `le suivi d'une tâche inconnue renvoie 403 sans révéler son existence` : OK.

Ces tests utilisent l'API réelle et une base PostgreSQL réelle. Ils ne sont pas des mocks.

Un run intermédiaire a produit 8/9 après l'exécution de la suite backend : le secret RLS de la base avait été laissé à une valeur de test par `test_web_crm_e2e_api`. Le défaut d'isolation a été corrigé (`tearDownClass` restaure le secret précédent), puis deux exécutions finales consécutives ont donné 9/9.

### 4.2 Espace particulier

- Création de compte particulier : `POST /api/v1/auth/register-client` → 201.
- Favoris : `GET /api/v1/portal/favorites` → 200.
- Documents : `GET /api/v1/portal/documents` → 200, `POST /api/v1/portal/documents` → 201, upload de contenu → 200.
- Pages publiques : navigation réelle, recherche d'annonces, catalogue de démonstration signalé.
- Les nouveaux comptes particuliers sont rattachés à un tenant public explicite (`MON-AGENT Particuliers France` ou `Portugal`) et non à la première agence métier.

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
- 495 tests backend exécutés avec `TEST_DATABASE_URL` pointant sur `monty_app`, 0 échec, 0 test ignoré.
- 4 tests de persistance/isolation dans `test_postgres_persistence_integration.py` :
  - `test_data_persists_across_reconnect_and_rls_isolates_agencies` : OK.
  - `test_rls_blocks_cross_agency_write` : OK (l'écriture inter-agence lève bien une exception).
  - `test_rgpd_purge_is_tenant_scoped` : OK.
  - `test_buyer_creation_emits_match_notification_in_postgres` : OK.

Point méthodologique important : un test RLS exécuté avec le rôle `postgres` (superuser) est un faux positif, car PostgreSQL bypass les policies pour les superusers. Les tests ci-dessus ont été relancés avec le rôle runtime `monty_app`, qui est `NOBYPASSRLS`. C'est cette exécution qui constitue la preuve.

### 5.2 Isolation multi-agences et tenants publics

- Migration `0037_public_client_tenant` : ajout de `agencies.is_public_client_tenant`, création de deux tenants publics FR/PT, réécriture de `monty_auth_register_client` et `monty_auth_firebase_resolve_client`.
- Un compte particulier auto-inscrit ne rejoint plus la première agence métier. Test PostgreSQL : `test_client_signup_uses_public_tenant_without_joining_business_agency` OK ; test Portugal OK.
- Le RPC `monty_client_document_notify` vérifie désormais le contexte RLS signé (`monty_current_agency_id`, `monty_current_user_id`), l'appartenance active et la propriété du document. Tests : document d'un autre propriétaire refusé, paramètres inter-tenant refusés.
- Les leads publics refusent explicitement le tenant public comme agence cible (`test_public_lead_rejects_the_public_client_tenant`).
- Le worker ARQ exclut les tenants publics de la découverte d'agences (`is_public_client_tenant = false`).
- Test PostgreSQL : deux agences indépendantes, lecture croisée = 0 ligne, écriture croisée = exception.
- E2E : une agence ne peut ni lire, ni modifier, ni annoter les contacts d'une autre.
- E2E : une tâche inconnue renvoie 403 sans révéler son existence.

### 5.3 Sauvegarde et restauration

Test local réversible exécuté ce cycle :

- `pg_dump` de `monty_test` au format custom : 274 Ko, SHA-256 `c17d3ce31e09e02eca3f6c28e5be81db35ba3489c7880ae9a526bd91595c55f8`.
- Restauration dans `monty_restore_test` : OK.
- Comparaison : 51 tables dans les deux bases ; 2 agences dans les deux bases.
- Base de restauration et dump supprimés après le test.

### 5.4 Secrets

- Aucun fichier `.env` réel, `.pem`, `.key`, `.jks` ou `key.properties` suivi par Git.
- Les fichiers suivis sont des `.env.example`.
- Aucun motif de clé privée ou de jeton de production détecté dans les fichiers modifiés.
- Les secrets de test RLS/JWT sont des valeurs de test explicitement définies dans les modules de test.

## 6. Qualité et tests

| Contrôle | Résultat | Détail |
|---|---|---|
| Backend `unittest discover` | VALIDÉ | 495 tests exécutés, 495 réussis, 0 échec, 0 erreur, 0 ignoré (185,8 s) |
| Backend `compileall` | VALIDÉ | Aucune erreur de compilation |
| Migrations/RLS | VALIDÉ | Chaîne Alembic jusqu'à `0037_public_client_tenant`, tests d'intégration OK |
| Persistance/RLS runtime | VALIDÉ | 4 tests avec `monty_app` |
| ADEME DPE | VALIDÉ | 2 tests de contrat |
| Gardes SQL interconnexions | VALIDÉ | 7 tests |
| AI Core | VALIDÉ | 7 tests |
| Worker ARQ réel | VALIDÉ | 1 test avec Redis local (`test_arq_worker_restart`) |
| Vérification signature APK | VALIDÉ | 8 tests avec `apksigner` et `openssl` installés |
| Frontend lint | VALIDÉ | `eslint . --max-warnings 0` |
| Frontend typecheck | VALIDÉ | `tsc --noEmit` |
| Frontend build | VALIDÉ | `next build`, 12 routes générées |
| E2E Playwright | VALIDÉ | 9 tests réussis (26,6 s), deux exécutions finales consécutives |
| Firestore rules | VALIDÉ | 13 tests réussis (exécution antérieure) |
| Android Kotlin | VALIDÉ | 13 tests, build réussi (exécution antérieure) |
| Flutter | PARTIEL | 115 tests, `flutter analyze` 0 issue, build release réussi (exécution antérieure, non réexécutée) |
| APK release | PARTIEL | APK 50 Mo construit ; signature debug d'origine, re-signé avec une clé de test non-debug ; installation non testée |
| Coolify compose | VALIDÉ | `docker compose config -q` OK |
| Images Docker | VALIDÉ | backend et frontend construits |
| Smoke backend conteneur | VALIDÉ | conteneur `healthy`, `GET /api/v1/health` 200, `rls_enforced: true` |
| Smoke frontend conteneur | VALIDÉ | `GET /` 200, titre `MON-AGENT` |

Le total backend de 495 tests inclut les tests précédemment ignorés : le test ARQ a été exécuté avec Redis local, et les 8 tests APK avec `apksigner`/`openssl`. Aucun test n'a été remplacé par un mock pour obtenir un résultat vert.

### CI GitHub

| Run | Branche | Conclusion | Observation |
|---|---|---|---|
| [47404913255](https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/47404913255) | `docs/master-progress-continuous-grok-2026-12-04-v7` | Succès | Tri-platform |
| [47073063198](https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/47073063198) | `fix/site-completion-2026-12-02` | Succès | Web CRM Validation |
| [46248489892](https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/46248489892) | `migration/flutter-multiplatform-2026-11` | Succès | Flutter Multiplatform |
| [46248489815](https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/46248489815) | `migration/flutter-multiplatform-2026-11` | Succès | Tri-platform |
| [46023587670](https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/46023587670) | `brand/mon-agent-identity-2026` | Échec | Tri-platform |
| [46023575407](https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/46023575407) | `brand/mon-agent-identity-2026` | Échec | Tri-platform |

La branche locale `fix/mon-agent-stabilization-2026-12-05` n'a pas été poussée ; elle n'a donc pas de run CI distant. Les résultats ci-dessus sont ceux de l'environnement local.

## 7. Flutter et Android

- Tests Flutter : 115 réussis (exécution antérieure).
- `flutter analyze` : 0 issue (exécution antérieure).
- Build release : réussi en 4 min 35 s (exécution antérieure).
- APK produit : `app-release.apk`, 50 Mo, SHA-256 `0be43d3a8cee12e41c43ccfee2b63e4bba0761e9fc02097922d3357adf0370a7`.
- Signature d'origine : `CN=Android Debug` (empreinte SHA-256 `f6a7023b...`). Cet APK ne doit pas être présenté comme une release de production.
- Re-signature de contrôle avec une clé de test non-debug : `CN=MON-AGENT Test Release`, SHA-256 `3ee145e2...`, APK re-signé SHA-256 `653c7e3c...`. Cette clé est jetable et ne doit pas être utilisée en production.
- Installation et exécution sur appareil/émulateur : NON TESTÉ, aucun `adb` ni émulateur disponible.
- L'ancienne application Kotlin n'a pas été supprimée ; 13 tests Kotlin et le build Android restent valides.
- Ce cycle n'a pas réexécuté Flutter ; les preuves ci-dessus sont antérieures et doivent être rejouées avant une beta mobile.

## 8. IA et Ollama

- 7 tests AI Core réussis : routage local prioritaire Ollama, fallback externe puis outils hors ligne, blocage des fournisseurs externes en mode confidentiel, file de validation humaine, masquage strict des clés API, redaction PII/RGPD, garde anti-injection.
- Route `POST /api/v1/monty-ai/chat` : 401 sans jeton (`Authentification Bearer requise`), donc protection d'accès effective.
- Aucun serveur Ollama installé ou joignable (`127.0.0.1:11434` refuse la connexion).
- Aucune clé de fournisseur LLM configurée dans l'environnement de test (`openai_configured: false`).
- Un stub HTTP local a validé le contrat de transport Ollama : `POST /api/chat`, `model` transmis, `stream: false`, messages `system` + `user`, réponse `message.content` correctement extraite. Ce test est une simulation de protocole, pas une inférence réelle.
- Conclusion : le routage et les garde-fous sont testés ; l'inférence LLM réelle et la compatibilité Ollama réelle restent NON TESTÉES. Le chatbot ne peut pas être déclaré opérationnel de bout en bout.

## 9. Infrastructure Coolify

Preuves de ce cycle :

- `docker compose -f coolify.compose.yml config -q` : OK.
- Image backend `monty-backend-test:local` construite.
- Image frontend `monty-frontend-test:local` construite.
- Conteneur backend smoke : `Up (healthy)`, `GET /api/v1/health` → 200, `database_reachable: true`, `rls_enforced: true`, `storage_mode: postgresql_rls`.
- Conteneur frontend smoke : `GET /` → 200, HTML contenant `MON-AGENT — Système d'exploitation immobilier multi-agences`.
- Le worker ARQ a été validé séparément par `test_arq_worker_restart` avec Redis local.

Preuves antérieures (stack locale `monty-coolify-test-*`) :

| Service | État |
|---|---|
| backend | Up, healthy |
| worker ARQ | Up, healthy |
| frontend | Up, healthy |
| PostgreSQL | Up, healthy |
| Redis | Up, healthy |

Limites : ce déploiement est un environnement de test local. La stack complète 5 services n'a pas été relancée dans ce cycle. Aucune migration des données Supabase/stockage réel, aucun TLS public, aucune sauvegarde externe et aucun rollback réel n'ont été testés.

## 10. Corrections réalisées

1. Migration `0037_public_client_tenant` : tenants publics FR/PT explicites, inscription client et Firebase rattachées à ces tenants, plus jamais à la première agence métier.
2. `monty_client_document_notify` : vérification du contexte RLS signé, de l'appartenance active et de la propriété du document.
3. `monty_submit_public_lead` : refus explicite du tenant public comme agence cible.
4. `redis_tasks.py` : découverte d'agences limitée aux agences métier (`is_public_client_tenant = false`).
5. Tests : migration statique, inscription FR/PT, isolation documentaire, lead public, restauration de mot de passe de rôle et de secret RLS.
6. Branding frontend : remplacement des libellés utilisateur `Monty` par `MON-AGENT`, mise à jour du manifeste PWA et du titre global.
7. Message d'erreur API frontend : suppression de la mention trompeuse de « mode démonstration local sécurisé » ; le message indique désormais que les données temps réel ne sont pas chargées.
8. Installation locale de `apksigner` et `openssl` pour exécuter réellement les tests de signature APK.
9. Aucune PR fusionnée, aucune branche supprimée, aucune donnée de production modifiée.

## 11. Risques résiduels

| Risque | Niveau | Détail | Mitigation |
|---|---|---|---|
| APK release signé debug | Élevé | L'APK par défaut utilise `CN=Android Debug` | Fournir un keystore de production et une configuration Gradle de release |
| IA non opérationnelle de bout en bout | Élevé | Pas d'Ollama, pas de clé fournisseur | Installer Ollama ou configurer un fournisseur, puis tester un chat réel |
| Supabase non validé | Élevé | Aucun projet distant accessible | Créer un projet de test, appliquer les migrations, rejouer les tests RLS |
| PR #4 en conflit | Moyen | Migration Flutter non fusionnable | Résoudre les conflits sur branche dédiée, sans toucher à `main` |
| PR empilées (42 ouvertes) | Moyen | #64/#75/#63 dépendent de branches intermédiaires | Définir un ordre d'intégration et une branche d'intégration unique |
| APIs externes non testées | Moyen | ADEME/DVF/BAN/cadastre/PLU | Tests d'intégration réseau contrôlés |
| CI distante non exécutée sur la branche locale | Moyen | Pas de run GitHub pour `fix/mon-agent-stabilization-2026-12-05` | Pousser la branche et ouvrir une PR de validation (action humaine) |
| Flutter non réexécuté | Moyen | Preuves antérieures seulement | Rejouer `flutter analyze`, `flutter test`, build release |
| Sauvegarde/restauration seulement locale | Moyen | Pas de test sur la base de production | Répéter le test sur une copie de préproduction |
| Stack Coolify complète non relancée | Faible | Images et smoke tests OK, stack 5 services non relancée | Relancer la stack de test avant beta |
| 1 run E2E transitoire 8/9 | Faible | Pollution du secret RLS par un test backend | Corrigé par restauration du secret en `tearDownClass` ; 9/9 sur deux runs finaux |

## 12. Actions nécessitant une intervention humaine

1. Valider la création d'un keystore de release et l'ajout de la configuration Gradle signée (ne pas committer le keystore).
2. Installer Ollama ou fournir une clé de fournisseur LLM dans un environnement de test, puis exécuter un chat réel.
3. Créer un projet Supabase de test et rejouer les migrations + tests RLS avant toute migration de données.
4. Décider de l'ordre d'intégration des PR #2, #4, #58, #63, #64, #75, #79, #80 ; aucune fusion n'a été faite.
5. Autoriser le push de la branche `fix/mon-agent-stabilization-2026-12-05` et l'ouverture d'une PR de validation si souhaité.
6. Planifier un test de restauration sur une copie de préproduction.
7. Rejouer les tests Flutter et installer l'APK sur un appareil/émulateur avant toute beta mobile.

## 13. Commandes exécutées (extraits reproductibles)

```bash
# Backend : suite complète avec le rôle runtime, Redis et les outils APK
cd monty-saas/backend
export ENVIRONMENT=development ENABLE_DEV_AUTH=true
export MONTY_TEST_DATABASE_URL_SYNC=postgresql+psycopg://monty:<mot-de-passe-admin>@127.0.0.1:5432/monty_test
export TEST_DATABASE_URL=postgresql+asyncpg://monty_app:<mot-de-passe-app>@127.0.0.1:5432/monty_test
export TEST_DATABASE_URL_SYNC=postgresql+psycopg://monty:<mot-de-passe-admin>@127.0.0.1:5432/monty_test
export TEST_REDIS_URL=redis://127.0.0.1:6379/0
export MONTY_APP_PASSWORD=<mot-de-passe-app>
python -m unittest discover -s tests -v

# Frontend
cd monty-saas/frontend
npm run lint
npm run typecheck
npm run build
E2E_BACKEND_PORT=8100 E2E_FRONTEND_PORT=3100 npx playwright test --reporter=list

# Coolify
cd monty-saas
docker compose -f coolify.compose.yml config -q
docker build -t monty-backend-test:local ./backend
docker build -t monty-frontend-test:local ./frontend
docker run -d --name monty-backend-smoke --network host -e PORT=8200 ... monty-backend-test:local
curl http://127.0.0.1:8200/api/v1/health

# Sauvegarde/restauration locale
docker exec monty-pg pg_dump -U monty -d monty_test -Fc -f /tmp/monty_test_backup.dump
docker exec monty-pg psql -U monty -d postgres -c "CREATE DATABASE monty_restore_test"
docker exec monty-pg pg_restore -U monty -d monty_restore_test --no-owner /tmp/restore.dump
```

## 14. Synthèse finale

### 1. Ce qui fonctionne réellement

- Backend : 495 tests exécutés, 495 réussis, 0 échec, 0 ignoré.
- Frontend : lint, typecheck, build et 9 tests E2E réussis.
- CRM : création/modification de contacts acquéreurs et vendeurs, persistance, contrôle d'accès, isolation inter-agences.
- Espace particulier : inscription, favoris, documents, rattachement à un tenant public.
- RLS PostgreSQL : 44 tables protégées, rôle runtime `monty_app` sans bypass, écriture inter-agence bloquée.
- Coolify local : images construites, compose valide, backend healthy et frontend 200.
- Sauvegarde/restauration locale : 51 tables et comptages identiques.

### 2. Ce qui reste partiel ou simulé

- Matching CRM complet, Kanban, visites/offres, notifications UI, Deal Score.
- Connecteurs externes ADEME/DVF/BAN/cadastre/PLU (contrats unitaires, pas d'appels réels).
- IA : routage et garde-fous validés, inférence réelle non testée ; contrat Ollama simulé.
- Flutter : preuves antérieures, non réexécuté ce cycle ; APK non installé.
- Coolify : stack 5 services non relancée ce cycle.
- CI distante : pas de run sur la branche locale.

### 3. Ce qui ne fonctionne pas ou n'est pas prouvé

- Ollama : aucun serveur disponible, compatibilité réelle non prouvée.
- Supabase distant : aucun projet accessible, RLS Supabase non validée.
- APK release de production : signature debug par défaut, keystore de production absent.
- APIs externes réelles : non exécutées dans cet audit.
- Flutter : non réexécuté ce cycle.

### 4. Ce qui a été corrigé

- Isolation des comptes particuliers dans des tenants publics explicites.
- Vérification du contexte signé pour les notifications documentaires.
- Refus du tenant public dans le routage des leads publics.
- Exclusion des tenants publics de la découverte d'agences du worker.
- Tests de migration, d'isolation et de contrat.
- Isolation des tests (mot de passe de rôle et secret RLS restaurés).
- Branding frontend MON-AGENT et message d'erreur API non trompeur.

### 5. Preuves obtenues

- Logs backend : `Ran 495 tests ... OK`.
- E2E : `9 passed (26.6s)` sur deux exécutions finales.
- Frontend : `Compiled successfully`, 12 routes, lint/typecheck 0.
- Docker : images backend/frontend construites ; backend `healthy`, frontend 200.
- RLS : 44 tables, `monty_app` `rolsuper=false`/`rolbypassrls=false`, tests de persistance OK.
- Sauvegarde/restauration : 51 tables, 2 agences dans les deux bases.
- APK : 8 tests de signature OK avec `apksigner`/`openssl`.
- ARQ : 1 test réel OK avec Redis local.

### 6. Risques restants

- Signature APK de production absente.
- IA réelle non testée.
- Supabase distant non validé.
- PR #4 conflictuelle et 42 PR ouvertes.
- APIs externes non testées.
- Flutter non réexécuté.
- Pas de run CI distant sur la branche locale.

### 7. Trois prochaines actions prioritaires

1. Fournir un keystore de release (hors Git) et configurer la signature Gradle, puis reconstruire, vérifier et installer l'APK.
2. Installer Ollama ou configurer un fournisseur LLM de test et exécuter un chat réel avec un outil autorisé.
3. Créer un projet Supabase de test, appliquer les migrations et rejouer les tests RLS multi-agences avant toute migration de données.
