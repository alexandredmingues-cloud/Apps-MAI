# Rapport de stabilisation MON-AGENT — validation réelle et préparation bêta

Date de référence : 5 décembre 2026 — exécution et validation : 8 décembre 2026
Dépôt : `alexandredmingues-cloud/Apps-MAI`
Sous-projet : `monty-saas` (FastAPI + PostgreSQL/Redis + Next.js)

## 0. Résumé exécutif

Le candidat web est désormais **publié, testé et traçable** :

- branche `fix/mon-agent-stabilization-2026-12-05` poussée sur GitHub ;
- commit audité `45e2735cb4fec9263e84e61a23c6508092c28a7b` ;
- PR **#81** ouverte en brouillon vers `infra/coolify-migration-2026-12-03` ;
- CI distante **verte** : frontend, backend PostgreSQL et Playwright ;
- suite backend complète : **496 exécutés, 488 réussis, 0 échec, 8 ignorés** (APK uniquement) ;
- E2E Playwright : **12/12 réussis**, dont matching, visite, offre/compromis, notification, isolation inter-agences et persistance documentaire ;
- IA locale réelle : `qwen2.5:7b-instruct`, outil HCSF invoqué, **montants exacts** recopiés ;
- migrations reproductibles sur base vierge : **0037_public_client_tenant**, **51 tables** ;
- sauvegarde/restauration PostgreSQL scratch : **réussie** ;
- Supabase distant : **BLOQUÉ**, aucun projet accessible avec le jeton fourni ;
- aucune PR fusionnée ou fermée, aucune branche supprimée, aucune donnée de production modifiée, aucun déploiement effectué.

## 1. Audit GitHub : branches et Pull Requests

État vérifié le 8 décembre 2026 via l'API GitHub : **40 PR ouvertes**, dont **38 en brouillon** et **10 en conflit**. Aucune n'a été fermée, fusionnée ou réécrite pendant cette mission.

Chaîne principale du candidat web :

`main` → PR #58 (`integration/pr54-pr56-2026-12-01`) → PR #64 (`fix/site-completion-2026-12-02`) → PR #75 (`infra/coolify-migration-2026-12-03`) → **PR #81** (`fix/mon-agent-stabilization-2026-12-05`).

| PR | Source → cible | État | Apport | Preuve / tests | Risque | Décision recommandée |
|---|---|---|---|---|---|---|
| **#81** | `fix/mon-agent-stabilization-2026-12-05` → `infra/coolify-migration-2026-12-03` | Brouillon, `MERGEABLE` / `clean` | Validation bêta web, E2E métier, preuves IA/RLS | CI verte ; 496 tests backend ; 12/12 E2E ; captures | Moyen (empilée) | **Conserver comme candidat bêta** ; revue humaine avant toute fusion |
| #75 | `infra/coolify-migration-2026-12-03` → `fix/site-completion-2026-12-02` | Brouillon, `MERGEABLE` / `clean` | Préparation Coolify | Compose valide ; validation locale ; pas de déploiement VPS | Moyen | Conserver ; tester sur hôte isolé |
| #64 | `fix/site-completion-2026-12-02` → `integration/pr54-pr56-2026-12-01` | Brouillon, `MERGEABLE` / `unstable` | CRM acquéreur/vendeur, persistance PostgreSQL | Backend/frontend/Playwright OK ; CI instable | Moyen | Conserver ; intégrer avant #75/#81 |
| #58 | `integration/pr54-pr56-2026-12-01` → `main` | Brouillon, `MERGEABLE` / `unstable` | Garde-fous stockage/RLS, corrections tenant | Backend/frontend OK ; quelques jobs instables | Moyen | Conserver comme base d'intégration |
| #2 | `brand/mon-agent-identity-2026` → `audit/production-readiness-2026-11` | Brouillon, `MERGEABLE` / `unstable` | Identité et expérience produit | CI partielle ; backend antérieur en échec | Moyen | Conserver ; hors chaîne bêta web |
| #4 | `migration/flutter-multiplatform-2026-11` → `main` | Brouillon, **conflit** | Migration Flutter | Conflits avec `main` ; hors périmètre web | Élevé | Conserver ; ne pas intégrer dans la bêta web |
| #1 | `audit/production-readiness-2026-11` → `main` | Ouverte, **conflit** | Ancien audit de production | Conflits ; contenu largement repris par les branches suivantes | Élevé | Ne pas fusionner ; revue d'archivage humaine |
| #11 → #12 → #13 → #15/#16/#17 | Chaîne RLS/sécurité empilée | Brouillons, majoritairement `MERGEABLE` | Contexte RLS signé, gardes de rôles | Tests présents ; pas de validation Supabase distante | Élevé en cascade | Conserver pour audit ; ne pas fusionner en l'état |
| #5, #77, #78 | Chaîne identité, empilée sur #2 | Brouillons | UX identité, CI identité | CI partielle | Moyen | Conserver ; hors bêta web |
| #27, #30, #51 | Chaîne Flutter, empilée sur #4 | Brouillons | Client Flutter, audit mobile | Conflits / hors périmètre | Élevé | Conserver ; hors bêta web |
| #19, #20, #21, #22, #23, #25, #26, #36, #39, #47, #48, #49, #50, #52, #54, #56, #59, #60, #63, #69 | Diverses → `main` ou branches d'intégration | Brouillons, plusieurs en conflit | Audits, lots APK/Firebase/Supabase, documentation | Preuves hétérogènes ; certaines branches anciennes | Moyen à élevé | Ne pas fusionner automatiquement ; revue d'archivage au cas par cas |

Constats :

- Aucune description de PR n'a été considérée comme une preuve.
- La chaîne bêta web est #58 → #64 → #75 → #81 ; une fusion en cascade reste une décision humaine.
- Les PR #1 et #4 sont en conflit ; #54, #50, #26, #25, #22, #21, #20, #19 sont également en conflit.
- Aucune PR n'a été fermée : aucune modification utile n'a été démontrée comme déjà préservée ailleurs.

## 2. Version de référence

| Élément | Valeur |
|---|---|
| Branche de référence stable | `stabilization/reference-2026-12-05` |
| Commit de départ | `1d1ff331a6f1930926da57859e4c581f4751c190` |
| Branche de travail | `fix/mon-agent-stabilization-2026-12-05` |
| Commit audité et poussé | `45e2735cb4fec9263e84e61a23c6508092c28a7b` |
| Dernier commit de code/tests de ce cycle | `95e7b524d7eb92cfb54d3139e258ca88ec69ea29` |
| PR de validation | [#81](https://github.com/alexandredmingues-cloud/Apps-MAI/pull/81) (brouillon) |
| CI du SHA audité | [run 48042477956](https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/48042477956) — **succès** |
| État | Branche poussée, non fusionnée, non déployée |

La branche est empilée sur `infra/coolify-migration-2026-12-03` (PR #75), elle-même empilée sur #64 puis #58. Ce n'est pas une branche basée directement sur `main` : c'est un **candidat d'intégration bêta**, pas une version de production.

## 3. Registre fonctionnel de référence

| Domaine | État | Preuve | Problème / limite | Action |
|---|---|---|---|---|
| Backend FastAPI | VALIDÉ | 496 tests, 488 réussis, 0 échec, 8 ignorés ; CI verte | 8 tests APK non exécutés faute d'outils | Rejouer les tests APK sur un runner équipé |
| Frontend Next.js | VALIDÉ | CI lint + typecheck + build ; build local ; 12/12 E2E | E2E exécutés en mode développement local | Rejouer les E2E sur l'URL bêta HTTPS |
| CRM : contacts vendeurs/acquéreurs | VALIDÉ | E2E création, modification, rechargement, déconnexion | Suppression massive non testée | Ajouter un test de suppression |
| CRM : fiches détaillées | PARTIEL | Fiche contact et critères affichés ; capture matching | Toutes les sections de la fiche ne sont pas couvertes | Compléter un E2E de fiche complète |
| CRM : Kanban / suivi commercial | PARTIEL | Pipeline transactions + agenda unifié ; étapes jusqu'à COMPROMIS | Pas de composant Kanban explicite ; pas de glisser-déposer testé | Décider si le pipeline remplace le Kanban |
| CRM : critères de recherche | VALIDÉ | E2E : recherche nom, budget, secteur, pièces, chambres affichés et persistés | Recherche multicritères combinée non testée | Ajouter des filtres combinés |
| CRM : matching acquéreurs/biens | VALIDÉ | E2E : score **99/100**, critères validés, points de vigilance | Score dépendant de la complétude des données | Ajouter des cas non compatibles |
| CRM : historique des actions | PARTIEL | Notifications, agenda, audit logs SQL testés | Aucun écran d'historique dédié testé | Ajouter un E2E d'historique |
| CRM : persistance PostgreSQL | VALIDÉ | E2E après `reload` ; tests de reconnexion | — | — |
| Espace particulier : inscription/connexion | VALIDÉ | E2E portail ; `POST /auth/register-client` → 201 | Reset mot de passe non testé | Tester le reset avant bêta |
| Espace particulier : espace personnel | VALIDÉ | E2E session, onglets, déconnexion | — | — |
| Espace particulier : recherche immobilière | PARTIEL | `/annonces` 200 ; catalogue de démonstration signalé | Aucune annonce publique réelle en base | Créer un jeu de données de démo |
| Espace particulier : favoris | PARTIEL | API testée antérieurement (0 → 1 favori) | Pas d'E2E UI favoris | Ajouter un E2E favoris |
| Espace particulier : demandes de renseignements | PARTIEL | `POST /marketplace/public-leads` → 201 ; E2E de véracité : un échec affiche une erreur, jamais une fausse confirmation | Pas d'E2E du parcours complet avec une agence opt-in | Ajouter un E2E lead routé |
| Demandes publiques neutres | VALIDÉ | Migration `0039` ; attribution explicite admin plateforme ; contact/tâche/notification/audit vérifiés en base ; 403/409/503 testés | Attribution manuelle, sans SLA ni e-mail | Voir `docs/MON_AGENT_NEUTRAL_LEADS.md` |
| Espace particulier : visites et offres | VALIDÉ | E2E : visite planifiée, offre 330 000 €, passage COMPROMIS, persistance après reload | Notifications e-mail/push non testées | Tester les canaux de notification |
| Espace particulier : documents | VALIDÉ | E2E : PDF réel uploadé, affiché, persisté après reload ; capture | Antivirus non testé | Ajouter un scan antivirus |
| Espace particulier : notifications | VALIDÉ | E2E : notification « Acquéreur compatible » visible après reload | Pas de test e-mail/SMS | Tester les intégrations externes |
| Immobilier : fiches biens | VALIDÉ | E2E création bien 72 m², 320 000 € ; affichage portefeuille | Mandat et diagnostics non couverts | Ajouter un E2E mandat/DPE |
| Immobilier : estimations et simulateurs | PARTIEL | HCSF 200, matching 200, DVF 200 ; IA HCSF exacte | Pas d'E2E de chaque simulateur UI | Ajouter des E2E ciblés |
| Immobilier : DVF | PARTIEL | `POST /calculators/dvf` → fourchette ; live → `DONNEES_INSUFFISANTES` | Cache DVF non peuplé | Lancer la synchronisation DVF |
| Immobilier : BAN | VALIDÉ | Autocomplete/reverse réels → 200 | Dépendance réseau | Surveiller la disponibilité |
| Immobilier : DPE / ADEME | VALIDÉ | Appel réel → `reachable:true`, 2 diagnostics | Dépendance réseau | Surveiller la disponibilité |
| Immobilier : cadastre / PLU | NON TESTÉ | Aucun endpoint cadastre/PLU exposé | Fonctionnalité absente ou non exposée | Cadrer avant de la déclarer disponible |
| Deal Score | PARTIEL | Price Index renvoie explicitement `DONNEES_INSUFFISANTES` | Pas de libellé « Deal Score » dans l'UI | Ajouter un libellé et un test |
| IA : AI Core, routage, fallback, PII | VALIDÉ | Tests AI Core ; fallback `TOOL_ASSISTED_OFFLINE` | — | — |
| IA : Ollama réel | VALIDÉ (local) | `qwen2.5:7b-instruct` ; `LOCAL_OPEN_SOURCE` ; outil HCSF ; 1 820 / 350 484 / 362 230 € exacts ; 17,9 s | Pas encore déployé sur le VPS bêta | Rejouer sur l'hôte bêta |
| IA : fournisseurs et clés | PARTIEL | Configuration réservée aux platform admins ; clés masquées | `PLATFORM_ADMIN_USER_IDS` non configuré en local | Configurer un admin plateforme de test |
| Administration : agences/utilisateurs | PARTIEL | `/admin/overview`, RBAC testés | Personnalisation visuelle des agences non testée | Ajouter un E2E d'administration |
| Sécurité multi-agences | VALIDÉ (local) | Tests RLS + E2E API/UI : A ne lit/modifie pas B | Supabase distant non testé | Rejouer sur la base bêta |
| Supabase distant | BLOQUÉ | API `GET /v1/projects` → `[]` ; organisations → permission refusée | Aucun projet `MON-AGENT-PROD` accessible avec le jeton | Fournir un projet de test ou un jeton autorisé |
| Flutter / Android | NON TESTÉ | Hors périmètre de la bêta web | Aucun APK Release produit dans ce cycle | Rejouer avant une bêta mobile |
| Coolify | PARTIEL | `docker compose config -q` → 0 ; 5 services définis | Pas de VPS, DNS, TLS ni déploiement réel | Déployer sur un hôte isolé |

## 4. Sécurité et isolation multi-agences

### 4.1 RLS PostgreSQL

Preuves locales avec le rôle runtime `monty_app` (`rolsuper=false`, `rolbypassrls=false`) :

- sans contexte signé : `crm_contacts` → **0 ligne** ;
- avec contexte agence A : contacts A visibles ;
- avec contexte agence B : **0 contact A** ;
- avec contexte A falsifié : **0 ligne** ;
- `PATCH` d'un contact de B avec le jeton A → **403** ;
- E2E UI : l'agence B neuve affiche « Aucun contact enregistré pour cette agence » et ne voit pas le contact de A ; l'agence A le retrouve après reload ;
- tests PostgreSQL : écriture inter-agence bloquée, purge RGPD scopée, persistance après reconnexion.

La RLS est appliquée par PostgreSQL, pas seulement par l'API. Les tests de la suite complète utilisent le vrai rôle runtime.

### 4.2 Migrations, sauvegarde et restauration

- Base vierge `monty_fresh` : `alembic upgrade head` → **sortie 0**, version **`0037_public_client_tenant`**, **51 tables**.
- `preflight_db_roles.sql` : échec attendu avant provisionnement du secret RLS, puis **succès** après `monty_set_rls_context_secret(...)`.
- `pg_dump -Fc` de `monty_fresh` → `pg_restore` dans `monty_restore` → **sortie 0**.
- Contrôles de la copie : **51 tables**, version Alembic **0037**, preflight **OK**.
- Aucune donnée de production n'a été touchée ; ces bases sont des bases scratch locales.

### 4.3 Secrets et sessions

- Aucun `.env`, `.pem`, `.key` ou keystore réel suivi par Git.
- `dev_auth_enabled: false` attendu en production ; `true` uniquement sur l'environnement de test local.
- Les secrets JWT/RLS utilisés localement sont des valeurs de test, jamais des secrets de production.
- Les clés fournisseur sont masquées et la configuration est réservée aux platform admins.
- Aucun secret n'a été ajouté aux captures ou au rapport.

## 5. Qualité et tests

| Contrôle | Résultat | Détail |
|---|---|---|
| Backend, commande CI exacte (sans `TEST_DATABASE_URL`) | **VALIDÉ** | **496 exécutés, 478 réussis, 0 échec, 18 ignorés** en 244,6 s |
| Backend, suite complète avec PostgreSQL + Redis | **VALIDÉ** | **496 exécutés, 488 réussis, 0 échec, 8 ignorés** en 185,9 s |
| Tests PostgreSQL réels | **VALIDÉ** | 4/4 : persistance, RLS inter-agences, purge RGPD, notification matching |
| Test ARQ réel | **VALIDÉ** | API + worker redémarrés avec Redis local |
| Tests APK | **NON TESTÉ** | 8 ignorés : `apksigner`/`openssl` absents |
| Frontend lint | **VALIDÉ** | `eslint . --max-warnings 0` → 0 |
| Frontend typecheck | **VALIDÉ** | `tsc --noEmit` → 0 |
| Frontend build production | **VALIDÉ** | Job CI et build local → succès |
| E2E Playwright | **VALIDÉ** | **12/12 réussis en 34,7 s** sur backend 8100 / frontend 3100 |
| E2E métier ajoutés | **VALIDÉ** | 3/3 : pipeline complet, recherche/critères, isolation UI |
| Compose Coolify | **VALIDÉ** | `docker compose config -q` → 0 ; services `postgres`, `redis`, `backend`, `frontend`, `worker` |
| Migrations base vierge | **VALIDÉ** | `0037`, 51 tables, preflight OK |
| Sauvegarde/restauration | **VALIDÉ** | dump/restore scratch, 51 tables, preflight OK |
| ADEME réel | **VALIDÉ** | HTTP 200, `reachable:true` |
| BAN réel | **VALIDÉ** | autocomplete/reverse 200 |
| DVF live | **PARTIEL** | `DONNEES_INSUFFISANTES` explicite, cache vide |
| Supabase distant | **BLOQUÉ** | aucun projet accessible |
| Flutter / APK | **NON TESTÉ** | hors périmètre web |

Les 18 ignorés de la commande CI exacte sont attendus : 8 tests APK, 4 tests de persistance, 1 test ARQ et 5 tests web CRM qui exigent une base/Redis explicites. La suite complète les exécute ; seuls les 8 tests APK restent ignorés. Aucun test n'a été remplacé par un mock pour obtenir un résultat vert.

Preuves visuelles (environnement local de test, données fictives) :

- [Matching CRM](../monty-saas/docs/evidence/crm-matching.png)
- [Pipeline transactions](../monty-saas/docs/evidence/transactions-pipeline.png)
- [Notifications et agenda](../monty-saas/docs/evidence/dashboard-notifications.png)
- [Coffre documentaire particulier](../monty-saas/docs/evidence/portal-document-vault.png)
- [Isolation agence B](../monty-saas/docs/evidence/crm-isolation-agency-b.png)

## 6. Intelligence artificielle / Ollama

Test réel effectué sur le backend local avec `OLLAMA_BASE_URL=http://127.0.0.1:11434`, `LOCAL_LLM_MODEL=qwen2.5:7b-instruct`, `LOCAL_LLM_ALLOW_PRIVATE_HOSTS=true` :

- réponse simple « capitale de la France ? » → **Paris**, 17,5 s ;
- `POST /api/v1/monty-ai/chat` → **200**, `execution_mode=LOCAL_OPEN_SOURCE`, `tools_invoked=["compute_hcsf_borrowing_capacity"]`, latence **17 915 ms** ;
- calcul HCSF direct : mensualité **1 820 €**, capital **350 484 €**, prix net **362 230 €** ;
- réponse IA : « Mensualité maximale : 1820 € — Capital empruntable : 350 484 € — Prix net maximum du bien : 362 230 € » ;
- les trois montants attendus sont présents **exactement** dans la réponse.

Conclusion : l'IA locale est **réellement opérationnelle en local** avec le modèle 7B et un outil déterministe. Elle n'est pas encore validée sur l'hôte bêta ni avec un fournisseur cloud. Le mode `TOOL_ASSISTED_OFFLINE` reste un mode dégradé, pas un succès IA.

## 7. Infrastructure Coolify

Preuves de ce cycle :

- `docker compose -f coolify.compose.yml config -q` avec variables factices → **0** ;
- services définis : `postgres`, `redis`, `backend`, `frontend`, `worker` ;
- aucun port PostgreSQL/Redis publié dans le Compose ;
- runbook : `monty-saas/docs/BETA_RUNBOOK.md` ;
- procédure de migration/rollback : `monty-saas/docs/COOLIFY_MIGRATION.md`.

Limites : aucun VPS, DNS, TLS Coolify, sauvegarde externe ou rollback réel n'a été testé. Le Compose n'a pas été déployé. Un VPS à **7 €/mois** (souvent 2 vCPU/4 Go) est généralement insuffisant pour builder Next.js, faire tourner PostgreSQL, Redis, l'API, le worker **et** un modèle 7B ; prévoir un hôte plus dimensionné ou un Ollama externe, et valider par un test de charge.

## 8. Corrections et ajouts de ce cycle

1. `monty-saas/frontend/e2e/business-journeys.spec.ts` : trois parcours E2E métier réels (bien → matching → visite → offre → compromis → notification ; recherche/critères ; isolation UI).
2. `monty-saas/frontend/e2e/public-site.spec.ts` : vérification de la persistance du document après rechargement.
3. Captures de preuve ajoutées sous `monty-saas/docs/evidence/`.
4. Rapport actualisé avec les résultats du SHA poussé, la CI, les tests complets, l'IA 7B et les limites Supabase/Coolify.
5. Les correctifs antérieurs (payload matching, modèle Ollama configuré, `/pro`, tests ARQ/persistance) restent inclus dans la branche.
6. Aucune PR fusionnée, aucune branche supprimée, aucune donnée de production modifiée, aucun déploiement.

## 9. Fichiers modifiés dans ce cycle

- `monty-saas/frontend/e2e/business-journeys.spec.ts` (nouveau)
- `monty-saas/frontend/e2e/public-site.spec.ts` (persistance documentaire + capture)
- `monty-saas/docs/evidence/crm-matching.png` (nouveau)
- `monty-saas/docs/evidence/transactions-pipeline.png` (nouveau)
- `monty-saas/docs/evidence/dashboard-notifications.png` (nouveau)
- `monty-saas/docs/evidence/portal-document-vault.png` (nouveau)
- `monty-saas/docs/evidence/crm-isolation-agency-b.png` (nouveau)
- `docs/MON_AGENT_STABILIZATION_REPORT.md`
- `monty-saas/docs/BETA_RUNBOOK.md`
- `monty-saas/docs/COOLIFY_MIGRATION.md`

## 10. Commandes exécutées (reproductibles, secrets redactés)

```bash
# 1. Suite CI exacte, sans base explicite : les tests DB sont ignorés
cd monty-saas/backend
ENVIRONMENT=development ENABLE_DEV_AUTH=true \
DATABASE_URL_SYNC='postgresql+psycopg://postgres:<password>@127.0.0.1:5432/monty_test' \
MONTY_TEST_DATABASE_URL_SYNC='postgresql+psycopg://postgres:<password>@127.0.0.1:5432/monty_test' \
python -m unittest discover -s tests -v

# 2. Suite complète avec PostgreSQL et Redis réels
ENVIRONMENT=development ENABLE_DEV_AUTH=true \
DATABASE_URL='postgresql+asyncpg://monty_app:<app-password>@127.0.0.1:5432/monty_test' \
DATABASE_URL_SYNC='postgresql+psycopg://postgres:<password>@127.0.0.1:5432/monty_test' \
TEST_DATABASE_URL='postgresql+asyncpg://monty_app:<app-password>@127.0.0.1:5432/monty_test' \
TEST_DATABASE_URL_SYNC='postgresql+psycopg://postgres:<password>@127.0.0.1:5432/monty_test' \
TEST_REDIS_URL='redis://127.0.0.1:6379/0' \
JWT_SECRET='<test-secret>' RLS_CONTEXT_SECRET='<test-secret>' \
MONTY_APP_PASSWORD='<test-password>' \
python -m unittest discover -s tests -v

# 3. E2E
cd ../frontend
E2E_BACKEND_PORT=8100 E2E_FRONTEND_PORT=3100 npx playwright test --reporter=list

# 4. Migrations sur base vierge
cd ../backend
DATABASE_URL_SYNC='postgresql+psycopg://postgres:<password>@127.0.0.1:5432/monty_fresh' \
python -m alembic upgrade head

# 5. Sauvegarde/restauration scratch
pg_dump -U postgres -Fc -d monty_fresh -f /tmp/monty_fresh.dump
pg_restore -U postgres -d monty_restore /tmp/monty_fresh.dump

# 6. Compose Coolify (variables factices, aucun déploiement)
docker compose -f coolify.compose.yml config -q
```

## 11. Risques résiduels

- **Supabase distant non validé** : impossible de prouver la RLS sur le vrai projet ; aucune migration distante n'a été tentée.
- **Coolify non déployé** : DNS, TLS, pare-feu, sauvegarde externe et rollback restent à tester sur un hôte réel.
- **Ollama non validé sur l'hôte bêta** : le 7B est prouvé en local ; le dimensionnement VPS et la latence réseau restent à mesurer.
- **Données DVF insuffisantes** : les estimations doivent continuer à afficher explicitement l'absence de données.
- **Cadastre/PLU absents** : ne pas les annoncer comme disponibles.
- **Notifications externes** (e-mail/SMS/push) non testées.
- **Flutter/APK** hors périmètre : aucune release mobile validée dans ce cycle.
- **PR empilées** : toute fusion en cascade doit être précédée d'une revue et d'un rebase, pas d'une fusion automatique.

## 12. Actions nécessitant une intervention humaine

1. Fournir un **projet Supabase de test** (ou un jeton autorisé) pour exécuter les migrations et les tests RLS distants.
2. Fournir un **hôte Coolify de test** (DNS, TLS, SSH) pour déployer le Compose et rejouer les 12 E2E sur HTTPS.
3. Décider de la **stratégie d'intégration** de la chaîne #58 → #64 → #75 → #81 (revue, rebase, ordre de fusion) ; aucune fusion n'a été faite.
4. Valider le **dimensionnement VPS** ; un 7 €/mois est a priori insuffisant pour la pile + Ollama 7B.
5. Planifier les tests APK sur un runner équipé d'`apksigner`/`openssl` si la bêta mobile revient dans le périmètre.

## 13. Synthèse finale

**Ce qui fonctionne réellement** : backend 496 tests, frontend build/lint/typecheck, 12 parcours E2E, CRM création/modification/recherche/matching, visites/offres/compromis, notifications, coffre documentaire persistant, isolation inter-agences locale, migrations et restauration PostgreSQL, IA locale 7B avec outil HCSF exact.

**Ce qui reste partiel ou simulé** : estimations/DVF live, favoris/leads UI, historique d'actions, administration avancée, notifications externes, déploiement Coolify réel, Supabase distant.

**Ce qui ne fonctionne pas ou n'est pas testé** : APK/Flutter, cadastre/PLU, Supabase distant, déploiement VPS réel.

**Ce qui a été corrigé** : ajout des E2E métier manquants, persistance documentaire vérifiée, preuves de matching/visite/offre/notification, rapport et runbook actualisés.

**Preuves** : CI [48042477956](https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/48042477956), PR [#81](https://github.com/alexandredmingues-cloud/Apps-MAI/pull/81), captures dans `monty-saas/docs/evidence/`, logs de tests et commandes ci-dessus.

**Trois prochaines actions prioritaires** :

1. Obtenir un projet Supabase de test et y rejouer migrations + RLS + E2E.
2. Déployer le Compose sur un hôte Coolify isolé et rejouer les 12 E2E sur HTTPS.
3. Faire revoir la chaîne #58 → #64 → #75 → #81 et décider de l'ordre d'intégration, sans fusion automatique.
