# Gestion des secrets — MON-AGENT

Document de référence pour stocker, injecter et faire tourner les secrets **sans les committer**.

## Principes absolus

1. **Aucun secret dans Git** (code, issues, PR, logs CI, captures d’écran).
2. **Aucun secret dans le client** (APK, bundle Next.js, variables `NEXT_PUBLIC_*` sauf clés *publiques* prévues).
3. **Un secret = un usage** ; rotation possible sans redéployer tout le système.
4. **Prod ≠ staging ≠ CI** : valeurs distinctes, comptes distincts (Stripe, DB, S3).
5. En cas d’exposition : **révoquer / rotation immédiate**, puis post-mortem.

Les fichiers `*.env.example` listent les *noms* de variables. Les valeurs réelles vivent hors dépôt.

## Où vivent les secrets

| Environnement | Stockage recommandé | Injection |
|---|---|---|
| Local développeur | `.env` local (gitignored) ou gestionnaire personnel | shell / IDE |
| Production / staging | Secrets Render (ou équivalent) — `sync: false` dans `render.yaml` | variables d’environnement process |
| CI GitHub Actions | GitHub Actions Secrets / Variables | `${{ secrets.* }}` |
| PostgreSQL rôles | `ALTER ROLE … PASSWORD` hors dépôt | `DATABASE_URL` |
| Android release Play | Keystore + mots de passe hors CI jetable | CI release ou store secrets |
| Firebase | Console Firebase + `google-services.json` local non versionné si sensible | build Android |

## Classification

### Critiques (compromission = incident majeur)

| Variable | Usage |
|---|---|
| `DATABASE_URL` | Connexion Postgres (idéalement rôle `monty_app`) |
| `JWT_SECRET` | Signature des jetons API |
| `STRIPE_SECRET_KEY` | API Stripe serveur |
| `STRIPE_WEBHOOK_SECRET` | Vérification signature webhooks |
| `SUPABASE_SERVICE_ROLE_KEY` | Bypass RLS Storage / admin Supabase |
| `S3_SECRET_KEY` / `S3_ACCESS_KEY` | Objets privés |
| `WHATSAPP_ACCESS_TOKEN` / `WHATSAPP_APP_SECRET` | Messagerie |
| `TURNSTILE_SECRET_KEY` | Vérification anti-bot **côté API uniquement** |
| Mots de passe rôles `monty_app` / `monty_migrator` | Accès base |

### Élevées (IA, e-mail, observabilité)

| Variable | Usage |
|---|---|
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY(S)`, `GEMINI_API_KEY`, `MISTRAL_API_KEY`, `DEEPSEEK_API_KEY` | Fournisseurs LLM |
| `RESEND_API_KEY` / `SMTP_PASSWORD` | E-mail transactionnel |
| `SENTRY_DSN` | Télémétrie (souvent semi-public mais à contrôler) |
| `SLACK_WEBHOOK_URL` | Alertes CI (si configuré) |

### Publiques ou non secrètes (OK navigateur / APK avec prudence)

| Variable | Notes |
|---|---|
| `NEXT_PUBLIC_TURNSTILE_SITE_KEY` | Clé **site** Turnstile uniquement |
| `ALLOWED_ORIGINS` | Liste d’origines CORS (pas un secret) |
| `FIREBASE_PROJECT_ID` | Identifiant projet |
| Prix / budgets (`SELLER_PACK_PRICE_EURO`, …) | Configuration métier |

**Interdit dans le client :** clé Gemini « API key » brute, `SUPABASE_SERVICE_ROLE_KEY`, secrets Stripe, `JWT_SECRET`, mots de passe DB. Les appels Gemini côté mobile passent par **Firebase AI Logic + App Check** (voir `.env.example` racine).

## Cartographie par composant

### Backend FastAPI (`monty-saas/backend`)

Référence : `monty-saas/backend/.env.example` + `app/core/config.py`.

Groupes :

- **Core** : `ENVIRONMENT`, `DATABASE_URL`, `JWT_SECRET`, `ALLOWED_ORIGINS`, `ENABLE_DEV_AUTH`
- **Paiements** : `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`
- **Stockage** : `S3_*`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET`
- **IA** : clés fournisseurs + budgets
- **Messaging** : WhatsApp
- **Anti-abus** : `TURNSTILE_SECRET_KEY`, `TURNSTILE_ALLOWED_HOSTNAMES`
- **Pool DB** : `DB_POOL_*` (non secrets)

En production : `ENABLE_DEV_AUTH=false`. Ne jamais générer un `JWT_SECRET` faible ou partagé entre environnements.

### Frontend Next.js

Référence : `monty-saas/frontend/.env.example`.

- Seulement `NEXT_PUBLIC_*` côté navigateur.
- Toute validation Turnstile sensible utilise le **secret** côté API.

### Android

- Pas de clé LLM dans l’APK.
- `google-services.json` : gérer selon politique équipe (souvent gitignored ou restreint).
- Signature **release Play** : keystore réel hors CI ; la CI utilise uniquement des keystores **jetables** (`ci-release-ci-only`) pour compiler, pas pour publier.

### PostgreSQL

Voir `OPS_RBAC_POSTGRES.md` :

- Rôles `monty_app`, `monty_readonly`, `monty_migrator` sans mot de passe dans Git.
- `DATABASE_URL` prod = compte `monty_app`, pas superuser.

### CI (`monty-ci.yml`)

- Postgres de service : mot de passe **éphémère** documenté dans le workflow (base jetable CI uniquement).
- Keystores Android générés à la volée dans le job.
- Secret optionnel : `SLACK_WEBHOOK_URL` pour le job d’alerte d’échec.
- Ne pas logger `env:` contenant des secrets ; éviter `echo` de valeurs.

### Render

`render.yaml` marque les variables sensibles avec `sync: false` : elles doivent être saisies dans le tableau de bord Render, pas recopiées dans le manifeste.

## Procédures

### Ajouter un secret

1. Ajouter le *nom* dans le `.env.example` concerné (valeur vide).
2. Lire la valeur dans `config.py` (backend) ou doc frontend.
3. Renseigner la valeur dans Render / GitHub Secrets / `.env` local.
4. Documenter l’usage ici si le secret est critique.
5. Ne jamais coller la valeur dans une PR.

### Rotation

| Secret | Action typique |
|---|---|
| `JWT_SECRET` | Nouveau secret → redéploiement API → sessions existantes invalidées |
| Stripe | Nouveau secret / webhook endpoint dans le dashboard Stripe |
| `DATABASE_URL` | `ALTER ROLE … PASSWORD` → maj Render → redémarrage |
| Supabase service role | Régénérer dans Supabase → maj env → redéploiement |
| Keystore Play | Procédure Google Play App Signing (ne pas « régénérer » à la légère) |

### Fuite suspectée

1. Révoquer le secret chez le fournisseur.
2. Déployer la nouvelle valeur.
3. Vérifier les logs d’accès (Stripe, DB, Supabase).
4. Ouvrir un incident interne (sans republier le secret).

## Checklist revue PR

- [ ] Pas de `.env`, keystore, `google-services.json` sensible, ni dump SQL avec secrets
- [ ] Pas de `sk_live`, `whsec_`, `eyJ…` JWT service, ni clé `service_role` dans le diff
- [ ] Nouveaux secrets nommés dans `*.env.example` uniquement
- [ ] Pas de contournement CI du type masquage d’échec pour cacher une erreur liée aux secrets

## Références croisées

- Rôles Postgres : `monty-saas/backend/OPS_RBAC_POSTGRES.md`
- RLS / DEFINER : `monty-saas/backend/OPS_RLS_0015_0018.md`
- Cloud Functions : `OPS_CLOUD_FUNCTIONS.md` (pas de secret Stripe dans Functions)
- Émulateur Firebase : `OPS_FIREBASE_EMULATOR.md` (`demo-no-project`, sans secrets prod)
