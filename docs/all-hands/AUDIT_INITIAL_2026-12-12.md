# Audit initial en lecture seule — 2026-12-12 23:50 UTC

Auteur : MON-AGENT 00 (directeur technique). Contenu généré par un agent IA (OpenHands) pour le compte de alexandredmingues-cloud.
Méthode : API REST GitHub (gh non authentifié dans l'environnement), aucune écriture sur le dépôt distant, aucune fusion, aucune fermeture de PR.
Portée : état de `main`, CI, déploiements, PR, branches, issues. Android/Flutter inspecté uniquement pour expliquer la CI, sans modification.

## 1. Dépôt et branche principale

| Élément | Valeur vérifiée |
|---|---|
| Dépôt | `alexandredmingues-cloud/Apps-MAI`, public, non archivé |
| Branche par défaut | `main` |
| HEAD `main` | `09770f588a72093a0914ce1dffc3ea4078099ea1` — 2026-12-12T23:47:56Z |
| Dernier commit (à l'audit) | `Merge PR #88 — intégration finale web (#81 + #82 + #85)` |
| HEAD `main` en fin de cycle | `f623fbc492` — 2026-12-12T23:55:37Z, commit documentaire d'un agent (`docs: rapport de convergence bêta et état validé du tip main`), parent `09770f588a` ; aucun nouveau déploiement observé |

Fusions dans `main` le 2026-12-12 entre 23:25Z et 23:48Z : #58 (`bff78cc1fe`), #63 (`1301408761`), #64 (`1ac6f52b9c`), #75 (`0ebfdd1079`), #60 (`8341224a90`), #81 (`653cebca84`), #82 (`73faa406e6`), #88 (`09770f588a`). Ces fusions sont antérieures à ce cycle ; elles n'ont pas été faites par cet agent.

## 2. CI sur `main`

Run `49042122113` (Monty CI — Tri-Platform Verification), HEAD `09770f588a` :

| Job | Résultat |
|---|---|
| Firestore Security Rules | success |
| Frontend Next.js Typecheck & Build | success |
| Android Release — Firebase stub & signing guard | success |
| Backend FastAPI & PostgreSQL Tests | success (vérifié après la fin du run) |
| Android Kotlin Unit Tests & Firebase Config Check | **failure** |

Cause du job Android en échec (log du job `150848920744`) : l'étape « Inject real google-services.json when available » exécute `printf '%s' "$GOOGLE_SERVICES_JSON_BASE64" | base64 -d > app/google-services.json` et sort en code 4. Le secret existe donc mais son contenu décodable est vide ou invalide. L'étape est conditionnée par `env.GOOGLE_SERVICES_JSON_BASE64 != ''`, ce qui confirme que la variable est définie mais non exploitable.
Le run `49042122092` (Android Instrumented Tests) est également en `failure` sur le même HEAD.

Historique utile : le job « Backend FastAPI & PostgreSQL Tests » était en échec sur `1ac6f52b9c` et `8341224a90`, puis vert sur `653cebca84` et sur le HEAD `09770f588a`. Le correctif est donc arrivé avec #81 et tient sur le HEAD.
Résultat final du run `49042122113` : `failure` global, uniquement à cause du job Android Kotlin.

## 3. Déploiements (Render, `production_environment: true`)

`main` déclenche automatiquement trois déploiements de production à chaque push.

| Date UTC | Environnement | SHA | Statut |
|---|---|---|---|
| 2026-12-12T23:47:58 | monty-saas-web | 09770f588a | success |
| 2026-12-12T23:47:58 | monty-site | 09770f588a | success |
| 2026-12-12T23:47:59 | monty-saas-api | 09770f588a | **failure** |
| 2026-12-12T23:46:05 | monty-saas-api | 73faa406e6 | **failure** |
| 2026-12-12T23:41:43 | monty-saas-api | 653cebca84 | **failure** |
| 2026-12-12T23:35:56 | monty-saas-api | 8341224a90 | **failure** |
| 2026-12-12T23:32:45 | monty-saas-api | 1ac6f52b9c | **failure** |
| 2026-12-12T23:27:58 | monty-saas-api | 1301408761 | **failure** |
| 2026-12-12T23:25:44 | monty-saas-api | bff78cc1fe | **failure** |
| 2026-11-30T19:34:47 | monty-saas-api | 2b982ecc70 | **failure** |

Dernier déploiement **réussi** de `monty-saas-api` : `341a4816e8`, 2026-11-27T09:54:20Z. Soit 9 échecs consécutifs sur 13 jours. Le frontend (`monty-saas-web`, `monty-site`) se déploie correctement.
Conséquence factuelle : le code de `main` n'est pas celui qui sert l'API de production ; l'écart est de 15 jours de commits.
Cause non vérifiée : les logs Render sont accessibles uniquement via le dashboard (`https://dashboard.render.com/web/srv-dc2rbo6k1f9s738stfj0/deploys/dep-dcetqbnlk1mc73a3d3j0`), hors périmètre de ce cycle et nécessitant un accès humain. Aucune reproduction locale possible (démon Docker indisponible dans cet environnement).

## 4. Protections de branche

- `GET /repos/.../branches/main/protection` renvoie **HTTP 403** « Resource not accessible by integration » avec le jeton disponible.
- `GET /repos/.../rulesets` renvoie une liste **vide**.

Conclusion prudente : aucune règle de protection n'est visible par ce jeton ; l'existence d'une protection classique n'est **pas vérifiée**. Les fusions récentes dans `main` n'ont donc pas de preuve de passage par une revue obligatoire ni par une CI obligatoire. L'issue #66 (« Activer la protection GitHub de main ») reste ouverte.

## 5. Pull requests

- 38 PR ouvertes, dont 36 en brouillon ; 24 ciblent `main`.
- 34 PR n'ont plus bougé depuis avant le 2026-12-10 (dette de backlog).
- PR créées pendant ce cycle par des sessions parallèles, non touchées par cet agent : #89 (montée de version FastAPI/Starlette/python-multipart, 3 fichiers), #90 (cadastre/urbanisme IGN, 11 fichiers), #91 (fiabilisation données DVF, 31 fichiers).
- PR #4 (`migration/flutter-multiplatform-2026-11`) : `open`, `draft=true`, `merged=false`, tête `aed6a5501b` inchangée depuis le 2026-11-29. Conforme à la consigne de non-intervention.
- PR #1 (`audit/production-readiness-2026-11`) est la seule PR non brouillon ciblant `main`.

## 6. Branches

257 branches au total, dont 155 préfixées `docs/master-progress-*`. Aucune suppression effectuée (action non autorisée sans validation humaine).

## 7. Constats classés

| ID | Gravité | Constat | Preuve | Statut |
|---|---|---|---|---|
| A-01 | P0 | Déploiement production de l'API en échec depuis le 2026-11-30 | 9 statuts `failure` consécutifs, dernier succès `341a4816e8` | Non vérifié (logs Render inaccessibles) |
| A-02 | P0 | Protection de `main` non vérifiable ; aucun ruleset | HTTP 403 + liste rulesets vide | Non vérifié |
| A-03 | P0 | Toute fusion dans `main` déploie en production automatiquement | `production_environment: true`, 3 déploiements par push | Vérifié |
| A-04 | P1 | Job CI Android « Inject real google-services.json » en échec | Log job `150848920744`, `base64 -d` exit 4 | Vérifié |
| A-05 | P2 | Dette de backlog : 38 PR ouvertes, 34 inactives, 257 branches | API GitHub | Vérifié |
| A-06 | P2 | Registres `docs/all-hands` antérieurs décrivaient un état périmé | Comparaison STATUS.md / réalité | Corrigé par ce cycle |
| A-07 | P1 | PR #89 (montée de version FastAPI/Starlette) provoque un crash au démarrage si `SENTRY_DSN` est défini | Revue indépendante agent 08, commentaire du 2026-12-12T23:57:41Z sur #89, reproduction `ImportError: jinja2 must be installed` | Vérifié (revue indépendante) |

## 8. Non vérifié dans ce cycle

- Contenu des logs Render (accès dashboard requis).
- Existence réelle d'une protection de branche (jeton insuffisant).
- Comportement de l'API de production (aucun appel réseau vers la production effectué).
- Qualité des données DVF/cadastre introduites par #89/#90/#91 (revues en cours par d'autres sessions).

## 9. Prochaines actions proposées

1. Humain : fournir les logs du déploiement Render `dep-dcetqbnlk1mc73a3d3j0` et autoriser un diagnostic production (P0 A-01).
2. Humain : confirmer la protection de `main` (règles, revue obligatoire, CI obligatoire) ou l'activer (P0 A-02, issue #66).
3. Humain : corriger ou retirer le secret `GOOGLE_SERVICES_JSON_BASE64` pour rendre la CI `main` verte (P1 A-04).
4. Agent 10 (DevOps) : documenter la chaîne de déploiement Render et un environnement de préproduction séparé (A-03).
5. Agent 09 (QA) : revue indépendante de #89, #90, #91 avant toute fusion.
