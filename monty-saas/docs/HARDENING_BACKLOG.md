# Backlog de durcissement — reprise de l'audit

Reprise prévue de la boucle AUDIT → DIAGNOSTIC → CORRECTION → TESTS → VALIDATION.
Chaque entrée est vérifiée dans le code actuel (pas une hypothèse) et porte ses
critères d'acceptation. Ordre = valeur décroissante.

## P1 — traité (vague 3)

### 1. ~~`put_bytes()` retombe silencieusement sur le disque local~~ — CORRIGÉ
`app/core/storage.py` : si l'upload distant échoue, l'APK/document est écrit en
local et la réponse reste 201. En production multi-répliques, le fichier est
introuvable ailleurs et le volume local grossit sans plafond.

- Critères : en environnement `production`, une erreur du backend distant doit
  lever (5xx explicite) au lieu d'écrire en local ; un test couvre les deux
  chemins.
- Commande : `pytest tests/test_storage_fail_fast.py` — 6 tests, verts.

### 2. ~~En-têtes de sécurité HTTP absents~~ — CORRIGÉ
`grep -rn "nosniff\|X-Frame-Options\|Strict-Transport-Security\|TrustedHost" monty-saas/backend/app`
ne renvoie rien : aucune réponse n'expose `X-Content-Type-Options`,
`X-Frame-Options`/`frame-ancestors`, `Referrer-Policy`, ni HSTS (pertinent dès
que l'API est servie en TLS). `TrustedHostMiddleware` absent → réponses à
n'importe quel `Host`.

- Critères : middleware unique ajoutant les en-têtes, `TrustedHostMiddleware`
  piloté par `ALLOWED_HOSTS` (liste vide = désactivé hors production), test
  vérifiant la présence sur `/health` et sur une route authentifiée.

### 3. ~~Couverture RLS non gardée par un test générique~~ — CORRIGÉ (garde statique)
`scripts/verify_rls_postgres.sql` vérifie des tables nommées à la main. Une
migration future qui ajoute une table avec `agency_id` sans politique repasserait
inaperçue.

- Livré : `tests/test_rls_migration_coverage.py` fait cette vérification sans base,
  en lisant les migrations ; un test échoue en nommant toute table non couverte.
  Reste à faire côté serveur : ajouter l'assertion équivalente dans
  `scripts/verify_rls_postgres.sql` (nécessite un PostgreSQL réel).
- Commande : `pytest tests/test_rls_migration_coverage.py`

## P2 — dette et angles morts (partiellement traité)

### 4. ~~`dangerouslySetInnerHTML` sur JSON-LD~~ — CORRIGÉ
Corrigé dans `actualites/[slug]/page.tsx` (échappement de `<`). Reste à vérifier
qu'aucune autre page n'injecte de JSON dans le HTML lors de l'ajout de pages
« annonces » dynamiques.

### 5. Dépendances obsolètes
Aucune tâche de fraîcheur en CI. À produire comme rapport, pas comme montée
automatique :

```bash
pip install -q pip-audit && pip-audit -r requirements.txt
npm audit --omit=dev --audit-level=moderate
./gradlew dependencyUpdates   # plugin ben-manes à ajouter, ou `gradle -q dependencies`
```

- Critère : rapport daté dans `docs/`, plus Dependabot (`.github/dependabot.yml`)
  pour pip/npm/gradle avec `open-pull-requests-limit: 5`.

### 6. ~~`monty-saas/frontend/tsconfig.tsbuildinfo` versionné~~ — CORRIGÉ
Bruit de diff à chaque `tsc`. `git rm --cached` + entrée `.gitignore`.

### 7. ~~Journalisation et PII (RGPD)~~ — VÉRIFIÉ, aucun PII dans les 12 appels `logger.*`
Vérifier qu'aucun `logger.*` ne reçoit e-mail, téléphone ou nom complet :
`grep -rn "logger\.\(info\|warning\|error\)" app | grep -iE "email|phone|nom|adresse"`.
Critère : les identifiants de corrélation (`agency_id`, `user_id`) sont loggés,
jamais les données personnelles ; test unitaire sur les formateurs de log.

### 8 bis. ~~Oracle temporel sur le login~~ — CORRIGÉ (vague 3, section 6 quinquies)

### 8. Révocation de session
`decode_access_token` vérifie signature, `alg` et `exp`. Il n'existe pas de
liste de révocation : un changement de rôle ou une désactivation de compte
n'invalide pas les jetons déjà émis (durée = `ttl_seconds`). À arbitrer :
`jti` en liste de révocation Redis, ou TTL court + refresh.

## P3 — hygiène

### 9. `usesCleartextTraffic=false` et `networkSecurityConfig` déjà en place
Vérifié dans `app/src/main/AndroidManifest.xml` : rien à faire. Reste à contrôler
le contenu de `res/xml/network_security_config.xml` (pas d'exception `cleartext`
par domaine).

### 10. Secrets dans les artefacts
`app/google-services.json` est ignoré par git (correct). Vérifier qu'aucun
`google-services.json`, `keystore` ou `.env` n'est présent dans un upload
d'artefact CI ou dans `storage/`.

## Commandes de vérification de référence

```bash
# Backend
cd monty-saas/backend && python -m pytest -q
ENVIRONMENT=development ENABLE_DEV_AUTH=true python -m unittest discover -s tests

# RLS sur base réelle (Docker)
docker run -d --name monty-pg -e POSTGRES_PASSWORD=test -e POSTGRES_DB=monty -p 55432:5432 postgres:16
cd monty-saas/backend && DATABASE_URL=postgresql+psycopg://postgres:test@127.0.0.1:55432/monty alembic upgrade head
psql postgresql://postgres:test@127.0.0.1:55432/monty -f scripts/verify_rls_postgres.sql

# Frontend / Android : la CI s'en charge (Java 21 requis pour Robolectric API 36)
```

## Règles de collaboration

- Vérifier `git log origin/main` avant de toucher `alembic/env.py`,
  `app/core/security.py`, `app/api/v1/deps.py` : points de passage partagés avec
  les autres agents.
- Une PR par thème ; ne pas fusionner ; ne pas déployer.
- Toute correction non triviale arrive avec son test.
