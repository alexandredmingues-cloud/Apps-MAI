# Audit de déploiement du site MON-AGENT — 2026-12-02

Périmètre : site web uniquement (frontend Next.js + backend FastAPI + PostgreSQL/
Supabase + Redis + Vercel + Render + CI/CD). Aucune action Android/Flutter.

Head audité : `2b301f5` sur `fix/site-completion-2026-12-02` (PR #64).
Aucun déploiement en production n'a été déclenché. Aucune donnée distante n'a
été modifiée ou supprimée.

## 1. Résultat par élément

| Élément | Statut | Preuve / limite |
| --- | --- | --- |
| Frontend Vercel `apps-mai` | **Vérifié (build, `dd92ac8`)** | Déploiement GitHub `Vercel – apps-mai` = `success`, preview `Ready` sur `https://apps-mai-git-fix-site-c-b0bb28-alexandredmingues-1744s-projects.vercel.app`. Le bot Vercel confirme `rootDirectory = monty-saas/frontend`. Le push suivant (`3e4e413`, docs) est de nouveau `rate limited` : quota free épuisé. Preview protégée par SSO et origine absente du CORS Render : runtime non testé. |
| Frontend Vercel `apps-monagent` | **Vérifié (build, `dd92ac8`)** | Déploiement `success`, preview `Ready` sur `https://apps-monagent-git-fix-s-a5f7d5-alexandredmingues-1744s-projects.vercel.app`. `rootDirectory = null` (racine du dépôt). Le push `3e4e413` est aussi `rate limited`. Preview protégée par SSO et origine absente du CORS Render : runtime non testé. |
| Backend Render | **Échec** | `GET https://monty-saas-api.onrender.com/api/v1/health` = 200, mais `database_configured=false`, `storage_mode=in_memory_fallback`, `redis_configured=false`, `stripe_configured=false`, `openai_configured=false`. Le dernier déploiement GitHub du service est `failure` (2026-11-30 19:36 UTC) ; le dernier succès est du 2026-11-27 09:55 UTC. |
| PostgreSQL distant | **Échec** | Le backend Render n'a aucune connexion configurée (`database_configured=false`). `supabase_list_projects` renvoie `{"projects":[]}` et `supabase_list_organizations` échoue faute de permission `organizations_read`. Aucun `DATABASE_URL` distant n'est disponible localement. La base n'a donc pas pu être auditée. |
| Redis | **Échec** | `redis_configured=false` sur le backend Render. Le blueprint ne crée aucun Redis ; `REDIS_URL` est `sync: false` et n'est pas renseigné. |
| Authentification | **Échec** | Dépend de PostgreSQL. Le backend déployé tourne sans base, donc les comptes ne peuvent pas être garantis persistants. Le code actuel refuse de démarrer en production sans `DATABASE_URL` (`assert_production_ready`), mais l'instance en ligne est antérieure à ce garde-fou. |
| CRM acquéreur | **Vérifié (local/CI)** | 7 tests Playwright passent, dont persistance acheteur après rechargement, déconnexion et modification. Non vérifié sur l'URL Render/Vercel à cause du blocage backend. |
| CRM vendeur | **Vérifié (local/CI)** | Test Playwright « création vendeur avec caractéristiques du bien persistées » vert. Non vérifié en déployé. |
| Isolation inter-agences | **Vérifié (local/CI)** | `test_web_crm_e2e_api.py` et `crm-tenant-isolation.spec.ts` couvrent lecture/écriture/notes/export RGPD inter-agences, avec réponses 403 sans révéler l'existence. |
| Build production frontend | **Vérifié** | `npm ci`, `npm run lint`, `npm run typecheck`, `npm run build` : succès, 0 vulnérabilité npm. CI `Frontend lint, typecheck and production build` verte. |
| CI/CD | **Vérifié** | `.github/workflows/web-crm-validation.yml` : backend PostgreSQL 16, frontend, Playwright. Checks GitHub du head `2b301f5` : backend, frontend et Playwright `success`. `Supabase Preview` = `skipped`. Aucun job de déploiement. |
| Domaines web | **Partiel** | `monty-site.onrender.com` : 9 routes publiques testées, toutes 200. `monty-saas-web.onrender.com` et `apps-mai-1.onrender.com` répondent aussi 200 avec le même titre : services frontend redondants. Les deux previews Vercel existent mais sont protégées par SSO ; aucun alias de production Vercel (`apps-mai.vercel.app` → 404). |

## 2. Preuves backend Render

### 2.1 Santé

```json
{
  "status": "ok",
  "version": "2.0.0",
  "service": "monty-saas-api",
  "environment": "production",
  "database_configured": false,
  "database_reachable": null,
  "storage_mode": "in_memory_fallback",
  "redis_configured": false,
  "openai_configured": false,
  "stripe_configured": false,
  "dev_auth_enabled": false
}
```

Le processus répond, mais il n'a ni base, ni Redis, ni stockage persistant. Les
routes publiques renvoient des données de démonstration en mémoire :

- `GET /api/v1/marketplace/listings?country_code=FR` → 200, `count=2` ;
- `GET /api/v1/public/news` → 200, `count=6` ;
- `GET /api/v1/module-flags/active` → 200, agence de démonstration.

Ces 200 ne prouvent pas la persistance des comptes ni du CRM.

### 2.2 Déploiement obsolète

- Déploiement GitHub `8176226812` (main) : `failure`, 2026-11-30 19:36 UTC.
- Dernier déploiement réussi : `8106804443`, 2026-11-27 09:55 UTC.
- Le garde-fou `assert_production_ready()` a été introduit par `1da8657` le
  2026-12-01 20:22 UTC, après ce dernier succès.

L'instance en ligne est donc antérieure au code actuel : elle ne peut pas
valider les migrations `0029` à `0031`, le fail-fast production, ni les
correctifs récents du CRM.

### 2.3 CORS

Origines testées sur `GET /api/v1/marketplace/listings?country_code=FR` :

| Origine | `Access-Control-Allow-Origin` |
| --- | --- |
| `https://monty-site.onrender.com` | présent |
| `https://apps-mai-1.onrender.com` | présent |
| `https://monty-saas-web.onrender.com` | **absent** |
| `https://apps-mai.vercel.app` | **absent** |
| `https://apps-mai-git-fix-site-c-b0bb28-alexandredmingues-1744s-projects.vercel.app` | **absent** |
| `https://apps-monagent-git-fix-s-a5f7d5-alexandredmingues-1744s-projects.vercel.app` | **absent** |

Préflight `OPTIONS` vers `/api/v1/auth/register` :

- origine `monty-site.onrender.com` → 200 avec ACAO ;
- origines preview Vercel `apps-mai` et `apps-monagent` → **400 sans ACAO**.

Les previews Vercel ne peuvent donc pas appeler l'API depuis le navigateur, même
quand `curl` renvoie 200. `ALLOWED_ORIGINS` doit recevoir le domaine Vercel
exact (ou un domaine de production stable) avant tout test navigateur.

## 3. Vercel : rôle de `apps-mai` et `apps-monagent`

Le quota Vercel a bloqué les builds pendant l'audit, puis les deux projets ont
redéployé le commit `dd92ac8` avec succès. Le push suivant (`3e4e413`, docs) a de
nouveau échoué avec `Deployment rate limited — retry in 24 hours` : le quota
free est épuisé. `ignoreCommand` a été ajouté à `vercel.json` pour éviter de
consommer un build quand le diff ne touche pas le frontend ; il ne pourra être
vérifié qu'après réinitialisation du quota.

Les métadonnées du bot Vercel sur la PR #64 donnent :

| Projet | Root Directory | Preview | État |
| --- | --- | --- | --- |
| `apps-mai` | `monty-saas/frontend` | `https://apps-mai-git-fix-site-c-b0bb28-alexandredmingues-1744s-projects.vercel.app` | `Ready` |
| `apps-monagent` | `null` (racine du dépôt) | `https://apps-monagent-git-fix-s-a5f7d5-alexandredmingues-1744s-projects.vercel.app` | `Ready` |

Les deux previews répondent 302 vers `vercel.com/sso-api` : la protection SSO
Vercel est active. Elles n'ont donc pas pu être ouvertes dans un navigateur ni
testées fonctionnellement. Les origines exactes de ces previews sont aussi
absentes de `ALLOWED_ORIGINS` côté Render, ce qui bloquerait leurs appels API
même après levée du SSO.

`https://apps-mai.vercel.app` et l'alias projet répondent 404
(`DEPLOYMENT_NOT_FOUND`) : aucun alias de production public n'est configuré.

Conclusion : `apps-mai` est le projet dont le Root Directory correspond au
frontend. `apps-monagent` construit depuis la racine du dépôt et produit aussi
une preview. Le rôle canonique (site web de production) doit être confirmé dans
le dashboard. **Ne pas supprimer ni renommer un projet avant confirmation.**

Aucun contournement du quota ou du SSO n'a été tenté.

## 4. PostgreSQL / Supabase

- Le jeton `SUPABASE_ACCESS_TOKEN` est présent mais limité : la liste des
  projets renvoie un tableau vide et l'accès aux organisations est refusé.
- Aucun projet Supabase, aucune migration distante, aucun rôle `monty_app` /
  `monty_service` n'a donc pu être vérifié.
- Le backend Render ne reçoit aucun `DATABASE_URL` : la connexion n'est pas
  établie.
- Localement, PostgreSQL 17.12 a été installé et une base de test dédiée a été
  créée. Les migrations `0001` → `0031` passent, y compris les tests de chemins
  de migration (base vide, `0004`, `0007`, `0012` courte, downgrade `0009`).
- **423 tests backend passent**, 8 ignorés uniquement faute d'`apksigner`/
  `openssl` pour les tests APK (hors périmètre site).

La base distante doit être considérée comme **non vérifiée et non connectée**,
pas comme validée.

## 5. Variables d'environnement

### Render — manquantes ou non prouvées

Le health check prouve que `DATABASE_URL`, `REDIS_URL` et le stockage objet ne
sont pas actifs. Les variables suivantes sont `sync: false` dans `render.yaml`
et doivent être renseignées dans le dashboard :

- `DATABASE_URL` (rôle `monty_app`, `NOSUPERUSER NOBYPASSRLS`) ;
- `DATABASE_URL_SYNC` (rôle propriétaire, migrations uniquement) ;
- `SERVICE_DATABASE_URL` (rôle `monty_service`) ;
- `RLS_CONTEXT_SECRET` (≥ 32 caractères, distinct de `JWT_SECRET`) ;
- `REDIS_URL` ;
- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` ou `S3_*` ;
- `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` ;
- `PLATFORM_ADMIN_USER_IDS` ;
- `FIREBASE_PROJECT_ID` si l'échange Firebase est utilisé.

Le blueprint ne définissait pas `STORAGE_LOCAL_ROOT` ni
`STORAGE_LOCAL_ROOT_PERSISTENT=true` alors qu'un disque Render est monté. Sans
ces deux variables, le code actuel refuse de démarrer en production même avec
`DATABASE_URL`. Elles ont été ajoutées dans ce commit.

### Vercel — non vérifiées

- `NEXT_PUBLIC_API_BASE_URL=https://monty-saas-api.onrender.com` doit être
  défini pour l'environnement Production **et** Preview. Le build Vercel est
  vert, mais la valeur effective n'a pas pu être inspectée sans dashboard.
- Le **Root Directory** de `apps-mai` est confirmé à `monty-saas/frontend` par
  les métadonnées du bot Vercel. `apps-monagent` a `rootDirectory = null`.
- `monty-saas/frontend/vercel.json` fixe désormais `npm ci` et
  `npm run build`.
- Aucun alias de production public (`apps-mai.vercel.app` → 404). Il faut
  attribuer un domaine de production ou utiliser les previews avec un accès
  SSO.

## 6. Domaines et services redondants

Trois domaines Render servent le même frontend :

- `monty-site.onrender.com` (défini dans `render.yaml`, canonique) ;
- `monty-saas-web.onrender.com` (non défini dans `render.yaml`) ;
- `apps-mai-1.onrender.com` (non défini dans `render.yaml`).

Ils répondent tous 200 avec le même titre. Cette redondance peut faire tester ou
annoncer le mauvais service. La cible documentée reste `monty-site.onrender.com`.
Ne pas supprimer les services legacy sans confirmation.

## 7. CI/CD

Workflow unique `.github/workflows/web-crm-validation.yml` :

- backend PostgreSQL 16 + rôle `monty_app` + 423 tests ;
- frontend `npm ci`, lint, typecheck, build ;
- Playwright CRM + site public.

Checks du head `dd92ac8` :

- `Backend tests with PostgreSQL 16` : success ;
- `Frontend lint, typecheck and production build` : success ;
- `Playwright E2E (CRM acquéreur/vendeur)` : success ;
- `Supabase Preview` : skipped ;
- `Vercel – apps-mai` / `apps-monagent` : success, previews `Ready`.

Checks du head `3e4e413` (documentation) :

- backend, frontend et Playwright : success ;
- `Supabase Preview` : skipped ;
- `Vercel – apps-mai` / `apps-monagent` : failure, quota free épuisé.

Les runs sont dupliqués quand un push de branche et l'événement `pull_request`
correspondent. Une règle `concurrency` annule désormais le run obsolète.

Le workflow ne contient aucun job de déploiement. Les déploiements Render et
Vercel sont pilotés par leurs intégrations Git. Si `autoDeploy` est actif sur
Render, une fusion vers `main` peut déployer le backend : à vérifier avant toute
fusion.

## 8. Vérifications locales exécutées sur le head

Les tests backend et Playwright locaux ont été exécutés sur le code de
`2b301f5`. Le commit `dd92ac8` n'ajoute que de la configuration et de la
documentation ; la CI a rejoué backend, frontend et Playwright sur `dd92ac8`
et les trois jobs sont verts.

- PostgreSQL 17.12, base dédiée `*_test`, rôle `monty_app`
  `NOSUPERUSER NOBYPASSRLS`.
- `alembic upgrade head` → `0031_signed_rls_policy_residuals`.
- `python -m unittest discover -s tests -v` → **423 tests OK**, 8 skipped
  (APK uniquement).
- `npx playwright test` → **7 passed** (CRM acquéreur/vendeur, isolation,
  site public).
- `npm ci` → 0 vulnérabilité ; lint, typecheck, build production → succès.
- Smoke Playwright sur `https://monty-site.onrender.com` :
  - `/site`, `/annonces`, `/simulateurs`, `/actualites`, `/mon-compte` → 200 ;
  - `/annonces` en `networkidle` : 0 requête échouée, contenu rendu.
- Previews Vercel `apps-mai` et `apps-monagent` : build `Ready`, mais 302 SSO ;
  aucun test navigateur possible sans accès.

## 9. PR ouvertes et dépendances

| PR | Base | Head | État | Conclusion |
| --- | --- | --- | --- | --- |
| #64 | `integration/pr54-pr56-2026-12-01` | `dd92ac8` | draft, `mergeable=true` | PR principale. Checks web verts ; Vercel `success` (previews `Ready`, SSO). Backend Render toujours non connecté. |
| #71 | `fix/site-completion-2026-12-02` (`44646881`) | `a3832982` | `mergeable=true`, `unstable` | Ajoute un test 403 sur `followups/{id}/complete`. PR #64 couvre déjà ce contrat dans `test_web_crm_e2e_api.py` (`test_unknown_followup_completion_returns_403`). **Superseded** ; fermer ou conserver comme documentation. |
| #72 | `fix/site-completion-2026-12-02` (`44646881`) | `634434a8` | `mergeable=true`, `unstable` | Ajoute un vrai test de redémarrage API + worker ARQ avec Redis et PostgreSQL. Non couvert par #64 (qui teste la reprise/idempotence en mémoire). **À rebaser après #64** si l'on veut cette preuve supplémentaire. |
| #73 | `fix/site-completion-2026-12-02` (`44646881`) | `3615198d` | `mergeable=false`, `dirty` | Ajoute `crm.spec.ts`, `playwright.config.ts` et modifie le workflow. #64 contient déjà `crm-buyer-seller.spec.ts`, `crm-tenant-isolation.spec.ts` et `playwright.config.ts`. **Conflit / superseded** ; ne pas fusionner en l'état. |

Les trois PR empilées pointent sur l'ancien head `44646881`. Elles ne doivent
pas être fusionnées avant #64, sinon elles réintroduisent des conflits ou des
doublons.

## 10. Actions nécessaires pour terminer le déploiement

Sans ces actions, le site ne peut pas être certifié « déployé et fonctionnel » :

1. **Vercel** — les builds ont été verts sur `dd92ac8`, mais le quota free est
   de nouveau épuisé sur `3e4e413`. Il reste à fournir un accès dashboard/SSO ou
   un domaine de production public, confirmer `NEXT_PUBLIC_API_BASE_URL` en
   Production et Preview, et décider du rôle canonique de `apps-mai` vs
   `apps-monagent`.
2. **Render** — renseigner `DATABASE_URL`, `DATABASE_URL_SYNC`,
   `SERVICE_DATABASE_URL`, `RLS_CONTEXT_SECRET`, `REDIS_URL` et le stockage
   (Supabase/S3 ou volume local désormais déclaré). Redéployer le backend et
   vérifier que le health check passe à `database_configured=true` et
   `redis_configured=true`.
3. **Supabase/PostgreSQL** — fournir un accès projet ou les DSN. Appliquer
   `alembic upgrade head` (0031) et provisionner les rôles `monty_app` /
   `monty_service` avec les bonnes options RLS.
4. **CORS** — ajouter les origines Vercel exactes (ou un domaine de production
   stable) à `ALLOWED_ORIGINS` sur Render, puis refaire le préflight.
5. **Tests déployés** — après 1–4 et avec un accès SSO/bypass, rejouer le smoke
   Playwright et le parcours CRM complet sur la preview, avec création,
   rechargement, déconnexion et reconnexion.
6. **PR** — merger #64 après résolution backend/CORS, puis rebaser #72 si sa
   preuve Redis est retenue ; fermer #71 et #73 comme superseded.

## 11. Modifications apportées par ce commit

- `render.yaml` : `npm ci` pour le frontend, health check `/`, ajout de
  `https://monty-saas-web.onrender.com` aux origines, ajout de
  `STORAGE_LOCAL_ROOT` + `STORAGE_LOCAL_ROOT_PERSISTENT=true`.
- `monty-saas/frontend/vercel.json` : `npm ci`, `npm run build`, et
  `ignoreCommand` pour éviter les builds sans changement frontend.
- `.github/workflows/web-crm-validation.yml` : `concurrency` pour annuler les
  runs dupliqués push/PR.
- `monty-saas/docs/DEPLOYMENT.md` : documentation alignée sur l'état réel
  (pas de PostgreSQL/Redis provisionnés par le blueprint, tête `0031`,
  variables obligatoires, CORS, checklist).
- Ce rapport.

Aucun secret, aucune donnée distante et aucun déploiement de production n'a été
touché.
