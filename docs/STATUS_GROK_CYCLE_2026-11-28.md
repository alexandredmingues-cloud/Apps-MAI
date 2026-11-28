# État réel — cycle Grok 2026-11-28

Démonstration de travail **réel** (commits + runs CI), pas de progrès fictif.

## Preuves CI

| Cible | Run | Résultat |
|---|---|---|
| ESLint strict + TS + build + smoke | [46181258468](https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/46181258468) job Frontend | **success** (Strict ESLint inclus) |
| Backend migrations + pytest + backup/restore + `/api/v1/health` | même run | **success** |
| Firestore emulator rules | même run | **success** |
| Android compile + unit tests + release APK | même run job Android | **success** (non annulé) |
| Alert job | même run | **skipped** (aucun échec) |

Branche de preuve CI : `fix/ci-failure-alerts-2026-11-28` @ `e92c345`.

## PostgreSQL / RLS / SECURITY DEFINER

| Élément | Branche / commit | Statut |
|---|---|---|
| FORCE RLS tables restantes (0019) | `fix/rls-policies-remaining-tables-2026-11-28` | code poussé ; CI verte sur cette lignée antérieure |
| REVOKE PUBLIC DEFINER + intégrité 0015–0018 (0020) | `fix/rls-security-definer-hardening-2026-11-28` @ `26d1ad2` | code + tests bypass multi-agences |
| Rôles `monty_app` / `readonly` / `migrator` | `fix/postgres-roles-config-2026-11-28` @ `c359508` | scripts ops idempotents |
| Exécution Postgres locale (hors CI) | cet environnement | **non disponible** (pas de Docker/psql) — preuve = job CI backend |

## Distribution APK — étapes 9 à 12

Portées principalement par la PR **#5** (draft) et migrations associées.

| Étape | Contenu | Preuve dans ce cycle |
|---|---|---|
| 9 | APK via stockage objet, téléchargement signé après publication | code PR #5 ; pas de test E2E bucket réel ici |
| 10 | Refus stockage local en prod | tests unitaires décrits PR #5 |
| 11 | Nettoyage orphelins / delete_object | code PR #5 |
| 12 | Unicité `version_code` (migration **0018**) | SQL + index ; validée en CI via `alembic upgrade head` sur runs verts |

Limitation : validation **bout-en-bout Supabase/S3** et publication réelle non exécutées depuis cet agent.

## Flutter

- PR **#4** : draft, **non modifiée**, **non fusionnée**.
- Tableau de parité : `docs/FLUTTER_KOTLIN_PARITY.md`.

## Stripe / multi-agences recette

| Sujet | Statut |
|---|---|
| Tests RLS 2 agences + spoofing GUC | code `test_rls_*` ; exécution CI backend |
| Stripe mode test / webhook réel recette | **non exécuté** ici (besoin secrets + environnement recette) |

## Secrets

- Doc : `OPS_SECRETS.md` (`docs/secrets-management-2026-11-28`).

## Garde-fous respectés

- Pas de merge `main`
- PR #4 intacte
- Pas de déploiement production
- Pas de secret exposé
