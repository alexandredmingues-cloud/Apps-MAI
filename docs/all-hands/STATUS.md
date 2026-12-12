# Tableau de bord All Hands — MON-AGENT

Dernier audit : 2026-12-12T23:50Z (cycle 00-1, lecture seule) — détail dans `AUDIT_INITIAL_2026-12-12.md`.
Exécution 24/7 : **non activée / non vérifiée**. Aucun scheduler ni déclencheur persistant n'a été configuré ou testé par ce cycle.

## État réel du produit (vérifié par API GitHub)

| Élément | État | Preuve |
|---|---|---|
| Branche par défaut | `main` | API `/repos` |
| HEAD `main` | `f623fbc492` (2026-12-12T23:55:37Z, documentaire) — audit fait sur `09770f588a` | API `/commits/main` |
| CI `main` — Frontend, Firestore, Release guard | verts | Run `49042122113` |
| CI `main` — Backend FastAPI/PostgreSQL | vert sur HEAD `09770f588a` | Run `49042122113` |
| CI `main` — Android Kotlin / google-services | **rouge** (seul job en échec) | Job `150848920744`, `base64 -d` exit 4 |
| Déploiement `monty-site` / `monty-saas-web` | verts sur HEAD | Déploiements `8504073356`, `8504073393` |
| Déploiement `monty-saas-api` | **rouge depuis 2026-11-30** | 9 échecs consécutifs, dernier succès `341a4816e8` |
| Protection de `main` | **non vérifiable** (HTTP 403), aucun ruleset | API protection/rulesets |
| PR ouvertes | 38 (36 brouillons, 24 vers `main`) | API `/pulls` |
| Branches | 257 (155 `docs/master-progress-*`) | API `/branches` |
| PR #4 (Flutter) | `open`, `draft`, non fusionnée, inchangée | API `/pulls/4` |

## Agents

| Agent | Mission | Statut |
|---|---|---|
| 00 | CTO / orchestration | Cycle 00-1 réalisé (audit + registres) |
| 01 | Architecture | À lancer |
| 02 | Supabase / PostgreSQL | À lancer |
| 03 | Sources officielles | À lancer |
| 04 | Pipelines data | À lancer |
| 05 | Estimation | À lancer |
| 06 | Backend / CRM | À lancer |
| 07 | Frontend / UX | À lancer |
| 08 | Cybersécurité | Délégation 00-1 : revue lecture seule PR #89 |
| 09 | QA | À lancer |
| 10 | DevOps | À lancer |
| 11 | IA | À lancer |
| 12 | Product Owner | À lancer |

Note : les PR #89, #90 et #91 ont été ouvertes le 2026-12-12 entre 23:48Z et 23:50Z par des sessions parallèles. Leur auteur ne peut pas être rattaché avec certitude à un profil de cette table.

## Priorités du prochain cycle

| ID | Priorité | Tâche | Responsable proposé | État |
|---|---|---|---|---|
| A-01 | P0 | Diagnostiquer l'échec de déploiement Render `monty-saas-api` | Humain (logs) puis 10 DevOps | Bloqué : accès dashboard |
| A-02 | P0 | Vérifier/activer la protection de `main` | Humain | Bloqué : droits |
| A-03 | P0 | Séparer fusion `main` et déploiement production | 10 DevOps | À lancer |
| A-04 | P1 | Rétablir le job CI Android (secret `GOOGLE_SERVICES_JSON_B64`) | Humain | Bloqué : secret |
| A-05 | P2 | Réduire la dette : 38 PR, 257 branches | 00 + 12 | À lancer |
| A-06 | P1 | Revue indépendante #89 / #90 / #91 | 08, 09 | #89 revue rendue : **réserves, ne pas fusionner** (régression Sentry) ; #90/#91 à faire |
| A-07 | P1 | Corriger la régression Sentry de #89 (sentry-sdk 2.78.0 ou jinja2 ou try/except) + test de non-régression | Auteur de #89 | À lancer |
