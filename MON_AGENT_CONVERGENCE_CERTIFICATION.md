# MON-AGENT — Convergence et certification web

- Date : 2026-12-11
- Agent : BACKEND (OpenHands), pour Manus
- Branche candidate : `integration/web-candidate-2026-12-10`
- Périmètre : web uniquement. Aucun Android/Flutter/Firebase, aucune fusion dans `main`,
  aucun déploiement, aucune suppression de branche ou de données, aucune migration distante.

---

## 1. SHA

| Élément | SHA |
|---|---|
| SHA de départ (base de référence) | `44a1286` (`origin/main`, docs) |
| SHA de départ du candidat (tête de la pile) | `c6d496e` (PR #82) |
| SHA final du candidat | `317a56a` (`integration/web-candidate-2026-12-10`) |
| `main` pendant toute l'opération | `44a1286` — inchangée par moi |

Le candidat final = `c6d496e` + 2 fusions sans conflit :

```
317a56a merge: PR #64 (bdac600) dans le candidat web
f09e8b8 merge: main (44a1286) dans le candidat web
c6d496e test(migrations): assert migration 0039 as the new head
```

Les deux fusions n'apportent que de la documentation (`docs/MON_AGENT_MASTER_PROGRESS.md`,
`docs/agent-reports/BACKEND.md`) : **aucun conflit de code**, aucun fichier applicatif modifié
par la convergence.

## 2. Cartographie des PR (Étape 1)

42 PR sont ouvertes. Les cinq PR demandées forment une **pile linéaire** dont chaque étage
cible le précédent :

```
main (44a1286)
 └── #58  integration/pr54-pr56-2026-12-01       0acf5b4   136 commits au-dessus de main
      └── #64  fix/site-completion-2026-12-02    bdac600   +26 commits
           └── #75  infra/coolify-migration-2026-12-03   1d1ff33   +3 commits
                └── #81  fix/mon-agent-stabilization-2026-12-05  a02a3b6  +11 commits
                     └── #82  fix/public-lead-routing-security-2026-12-10  c6d496e  +12 commits
```

Vérification d'ascendance (`git merge-base --is-ancestor`) :

| Relation | Résultat |
|---|---|
| `#58` ⊂ `#64` | oui |
| `#64` ⊂ `#75` | **non** — `#75` est partie de `aa7e95a`, avant mon commit de documentation `bdac600` |
| `#75` ⊂ `#81` | oui |
| `#81` ⊂ `#82` | oui |
| `main` ⊂ `#58` | non — il manque `44a1286` (docs) |

Conséquence : `#82` contient **tout le travail de code** de la pile. Le seul écart est de la
documentation (`bdac600`, `44a1286`), d'où les deux fusions triviales du candidat.

### Autres PR examinées

| PR | Branche | Verdict |
|---|---|---|
| #63 | `fix/interconnections-tenant-isolation-2026-12-02-v2` | **doublon** de #81 (`b48274c`). Preuve : ses 7 tests de garde passent tels quels contre le candidat (§6). Non intégrée. |
| #69 | `docs/pr64-final-review-2026-12-02` | documentation seule (5 commits, aucun fichier applicatif). Non intégrée, sans impact. |
| #83 | `docs/master-progress-continuous-grok-2026-12-10-v1` | documentation seule. Sans impact. |
| #1, #2, #4, #5, #6, #11–#17, #19–#27, #30, #36, #39, #47–#52, #54, #56, #59, #60, #77, #78 | — | hors périmètre web (mobile/Firebase/gouvernance) ou déjà absorbées par la pile. |

### Doublons de développement détectés

1. **Isolation tenant des interconnexions** : #63 et #81 modifient le même fichier
   (`postgres_interconnections_repository.py`). La version du candidat est **plus stricte**
   (elle contrôle aussi `get_client_document` et `delete_client_document`).
2. **Durcissement RLS/contexte signé** : #11/#12/#13/#16/#17 sont des étages antérieurs du même
   chantier, déjà absorbés par la pile.
3. **Rapports de revue PR #64** : #69 et `docs/agent-reports/BACKEND.md` (§15-§17) couvrent le
   même terrain.

## 3. Branches et PR utilisées (Étape 2)

- Base : `origin/fix/public-lead-routing-security-2026-12-10` (`c6d496e`, PR #82).
- Fusion `origin/main` (`44a1286`) : OK, sans conflit.
- Fusion `origin/fix/site-completion-2026-12-02` (`bdac600`, PR #64) : OK, sans conflit.
- Aucune branche supprimée, aucune PR modifiée, `main` intacte.

Écart du candidat par rapport à la tête de #82 :

```
docs/MON_AGENT_MASTER_PROGRESS.md | 129 +++++
docs/agent-reports/BACKEND.md     | 109 +++++
2 files changed, 238 insertions(+)
```

## 4. Fichiers modifiés par la convergence

Aucun fichier applicatif. La convergence n'ajoute que les deux fichiers de documentation
ci-dessus.

Ampleur totale du candidat par rapport à `main` :

```
172 files changed, 13840 insertions(+), 1380 deletions(-)
190 commits
21 fichiers de migration
```

## 5. Migrations validées (Étape 3)

Base PostgreSQL 17 **vierge** (`monty_cert`), `alembic upgrade head` depuis zéro :

```
Running upgrade 0036_global_no_runtime_delete -> 0037_public_client_tenant
Running upgrade 0037_public_client_tenant -> 0038_public_lead_routing_opt_in
Running upgrade 0038_public_lead_routing_opt_in -> 0039_neutral_lead_assign
alembic current -> 0039_neutral_lead_assign (head)
```

| Contrôle | Résultat |
|---|---|
| Tête unique | oui, `0039_neutral_lead_assign` |
| Migrations SQL | 32 |
| Migrations Python | 33 |
| Tables `public` | 51 |
| Politiques RLS | 62 |
| Tables avec `rowsecurity` | 44 |

**Écart SQL/Python détecté** : `0015_harden_auth_and_lead_functions` existe uniquement en
Python (elle rejoue des fonctions SECURITY DEFINER définies dans des `.sql` antérieurs). C'est
intentionnel, mais son `down_revision` est **calculé à l'exécution** selon les fichiers présents
dans `alembic/versions/` — le graphe dépend donc du contenu du répertoire. Voir risques §9.

## 6. Tests et résultats exacts

Environnement : PostgreSQL 17 local, base `monty_cert_test` provisionnée **exactement comme la
CI** (schéma réinitialisé, `alembic upgrade head`, rôle `monty_app` `NOSUPERUSER`/`NOBYPASSRLS`,
`GRANT` tables/séquences/fonctions), Redis 7, `apksigner` + `openssl`.

### Backend

```
$ python -m compileall -q app tests
COMPILE_OK

$ python -m unittest discover -s tests -v
Ran 506 tests in 155.727s
OK
```

0 échec, 0 skip. Couvre notamment : migrations (montée depuis 0004 et depuis 0012 court),
RLS et isolation multi-agences, parcours CRM acquéreur/vendeur, biens, mandats, matching,
visites, offres, documents, formulaires publics, attribution des prospects, erreurs API,
persistance après reconnexion, rejeu idempotent des jobs ARQ, redémarrage réel API + worker
avec Redis.

### Frontend

```
$ npm run lint      -> exit 0
$ npm run build     -> exit 0 (Compiled successfully, 13 routes : 12 statiques + 1 dynamique)
```

### E2E navigateur (Playwright, Chromium)

Base `monty_e2e` provisionnée comme la CI (dont `monty_set_rls_context_secret`).

```
$ npx playwright test
21 passed (1.0m)
```

Six fichiers de spécifications : `public-site`, `crm-buyer-seller`, `crm-tenant-isolation`,
`business-journeys`, `beta-truthfulness`, `responsive` (Desktop Chrome + viewports mobiles,
contrôle de débordement horizontal).

### Sauvegarde / restauration

```
pg_dump -Fc monty_cert -> monty_cert.dump (280 Ko)
pg_restore -> base monty_restore

monty_cert    : tables=51 policies=62 version=0039_neutral_lead_assign
monty_restore : tables=51 policies=62 version=0039_neutral_lead_assign
```

Restauration identique à la source, politiques RLS comprises.

### CI GitHub sur le candidat

Workflow `MON-AGENT Web CRM Validation`, déclenché manuellement sur `f3bba73`
(run 48764799423) :

| Job | Résultat |
|---|---|
| Backend tests with PostgreSQL 16 | **success** |
| Frontend lint, typecheck and production build | **success** |
| Playwright E2E (CRM acquéreur/vendeur) | **success** |

Le SHA `f3bba73` est donc identique en local et en CI. Les commits suivants sur cette branche
ne touchent que de la documentation.

### Incident rencontré et expliqué

Premier passage : **1 erreur** sur `test_api_and_worker_restart_during_arq_import`
(`UndefinedFunctionError: monty_auth_email_exists(unknown) does not exist`). Cause : la base de
test existait mais n'avait pas été migrée ; le test lance un vrai processus API qui interroge
une base vide. La CI provisionne la base avant la suite (job « Reset database and provision
least-privilege app role »). Après provisionnement identique, 506/506. **Ce n'est pas un défaut
du code**, mais un piège de reproductibilité locale — voir §10, tâche 4.

### Vérification du doublon #63

Les 7 tests de `test_interconnections_tenant_sql_guards.py` de la PR #63, exécutés contre le
candidat : **OK**. #63 n'apporte rien de plus et n'est pas intégrée.

## 7. Anomalies corrigées

| # | Anomalie | État |
|---|---|---|
| 1 | Pile de PR non convergentes (`#75` sans `bdac600`, `main` sans `44a1286`) | **corrigé** : candidat unique `317a56a` |
| 2 | Doublon #63 sur l'isolation tenant des interconnexions | **identifié comme doublon**, prouvé par test ; pas d'intégration |
| 3 | Ambiguïté sur la base correcte (#58 est 136 commits au-dessus de `main`) | **levée** : base = tête de pile #82 + `main` |

Aucune correction de code applicatif n'a été nécessaire : le code de la pile était déjà cohérent
entre les étages.

## 8. Anomalies restantes

| # | Anomalie | Gravité | Périmètre |
|---|---|---|---|
| 1 | **File des prospects neutres sans interface** : `listNeutralPublicLeads` / `assignNeutralPublicLead` existent dans `src/lib/api-client.ts` mais aucun composant ne les appelle. L'API et ses tests d'autorisation existent ; un administrateur plateforme n'a pas d'écran pour attribuer une demande. | P1 | frontend (hors de mon périmètre d'édition) |
| 2 | **Projet Vercel `apps-mai` mal configuré** : `rootDirectory = monty-saas/backend` alors que le site est `monty-saas/frontend`. Le `vercel.json` ajouté côté frontend ne corrige pas le réglage projet. | P1 | hors dépôt (Vercel) |
| 3 | **Aucune validation Supabase distante** : `Supabase Preview` = `skipped`. Toutes les preuves PostgreSQL sont locales (PG 17) ou CI (PG 16). | P1 | accès externe |
| 4 | **`main` non protégée** : `GET /rulesets` → `[]` ; le jeton agent n'a pas `administration=write`. | P1 | droits GitHub |
| 5 | **`down_revision` dynamique de `0015`** : dépend du contenu du répertoire au moment de l'import. | P2 | backend |
| 6 | **Suite backend dépendante d'une base pré-provisionnée** : sans migration préalable, 1 test échoue au lieu d'être ignoré. | P2 | tests |
| 7 | PR #64, #75, #81, #82 toujours en **brouillon** ; base de #58 = `main` mais 136 commits d'avance. | P2 | gouvernance |

## 9. Risques

1. **Fusion en cascade** : `#58` porte 136 commits au-dessus de `main`. Une fusion PR par PR
   multiplierait les re-runs CI et les conflits. Le candidat unique est la voie la plus sûre,
   mais sa fusion dans `main` reste une décision humaine.
2. **Dérive du graphe Alembic** : si un fichier de migration est ajouté ou retiré, le parent de
   `0015` change. Toute base déjà estampillée `0015_harden_functions` reste cohérente, mais un
   outil qui reconstruit le graphe hors du répertoire complet peut diverger.
3. **Isolation non prouvée sur le Supabase réel** : les tests RLS s'exécutent sous `monty_app`
   `NOBYPASSRLS`, ce qui est le bon modèle, mais uniquement en local/CI.
4. **Fonctionnalité neutre inexploitable en l'état** : sans écran, la file reste un cul-de-sac
   opérationnel ; les demandes ne sont ni perdues ni mal routées, mais personne ne les traite.
5. **Quota Vercel** : les previews ont déjà été bloquées 24 h par le plan gratuit. La
   vérification visuelle de la bêta peut être impossible au moment voulu.

## 10. Preuves reproductibles

```bash
# 1. Candidat
git fetch origin
git checkout -b integration/web-candidate-2026-12-10 origin/fix/public-lead-routing-security-2026-12-10
git merge origin/main
git merge origin/fix/site-completion-2026-12-02
git log --oneline -3          # 317a56a / f09e8b8 / c6d496e

# 2. Base vierge + migrations
createdb monty_cert
cd monty-saas/backend
DATABASE_URL_SYNC=postgresql+psycopg://postgres:postgres@127.0.0.1:5432/monty_cert python -m alembic upgrade head
python -m alembic current      # 0039_neutral_lead_assign (head)

# 3. Base de test provisionnée comme la CI (voir .github/workflows/web-crm-validation.yml)
psql -d monty_cert_test -c 'DROP SCHEMA IF EXISTS public CASCADE; CREATE SCHEMA public;'
alembic upgrade head
psql -d monty_cert_test -c "GRANT USAGE ON SCHEMA public TO monty_app;
  GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO monty_app;
  GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO monty_app;
  GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO monty_app;"

# 4. Suite backend
python -m compileall -q app tests
python -m unittest discover -s tests -v      # Ran 506 tests ... OK

# 5. Frontend
cd ../frontend && npm ci && npm run lint && npm run build

# 6. E2E
npx playwright install chromium
DATABASE_URL=postgresql+asyncpg://monty_app:monty_app_test@127.0.0.1:5432/monty_e2e \
DATABASE_URL_SYNC=postgresql+psycopg://postgres:postgres@127.0.0.1:5432/monty_e2e \
RLS_CONTEXT_SECRET=monty-e2e-rls-secret-0123456789abcdef \
JWT_SECRET=monty-e2e-jwt-secret-0123456789abcdef \
ENVIRONMENT=development ENABLE_DEV_AUTH=true npx playwright test   # 21 passed

# 7. Sauvegarde / restauration
pg_dump -Fc monty_cert -f /tmp/monty_cert.dump
createdb monty_restore && pg_restore -d monty_restore --no-owner --no-privileges /tmp/monty_cert.dump
```

## 11. Décision

**NO-GO pour la production. GO pour une bêta contrôlée sur le candidat `317a56a`.**

Justification factuelle :

- 506 tests backend OK, 21 tests E2E OK, lint et build frontend OK, migrations depuis zéro OK,
  sauvegarde/restauration vérifiée ;
- mais aucune exécution n'a eu lieu sur l'infrastructure cible (Vercel mal configuré, Supabase
  non validé, Coolify non déployé), la file de prospects neutres n'a pas d'interface, et
  `main` n'est pas protégée.

Une bêta sur ce candidat est défendable parce que le socle est prouvé. Une mise en production
ne l'est pas : elle reposerait sur des environnements non testés.

## 12. Prochaines tâches prioritaires

1. **Interface d'attribution des demandes neutres** (frontend) : écran admin consommant
   `GET /api/v1/crm/public-leads/neutral` et `POST /api/v1/crm/public-leads/{id}/assign`,
   avec état vide explicite. Sans cela, la fonctionnalité reste inexploitable.
2. **Corriger le projet Vercel** : `Root Directory = monty-saas/frontend` pour `apps-mai`,
   puis vérifier une preview sur `317a56a`.
3. **Valider Supabase en environnement de test** : projet miroir, `alembic upgrade head`,
   suite RLS sous un rôle `NOBYPASSRLS`, sans toucher aux données de production.
4. **Rendre la suite backend auto-provisionnante** : ignorer explicitement le test ARQ quand la
   base n'est pas migrée, ou migrer automatiquement dans `setUpModule`.
5. **Figer le parent de `0015`** : remplacer la résolution dynamique par une constante.
6. **Protéger `main`** (ruleset fourni dans `docs/agent-reports/BACKEND.md` §16.1).
7. **Décider du mode de fusion** : le candidat unique plutôt qu'une fusion PR par PR.
8. **Ne pas démarrer l'agrégateur immobilier** tant que les points 1 à 3 ne sont pas clos.

## 13. Limites explicites de cette certification

- Aucun test sur l'infrastructure réelle (Vercel, Supabase, Coolify, Render) : les
  configurations ont été lues, pas exercées.
- Le test « mobile » est un viewport Playwright, pas un appareil physique.
- Les services externes (DVF, ADEME, IA/Ollama) sont testés avec des contrats et des réponses
  simulées ; aucun appel réel à un service tiers payant n'a été effectué.
- Aucun test de charge ni de montée en charge.
- Aucune fusion, aucun déploiement, aucune migration distante n'a été effectué.
