# Pilotage qualité, sécurité et évolution — MON-AGENT

Ce dossier est le point d'entrée du pilotage technique continu. Il ne remplace pas les rapports d'audit détaillés : il fournit les registres vivants, les critères de passage et l'historique des décisions.

## Fichiers

| Fichier | Rôle |
|---|---|
| [`REGISTERS.md`](REGISTERS.md) | Registres des anomalies, vulnérabilités, fonctionnalités et corrections. |
| [`QUALITY.md`](QUALITY.md) | Suivi des tests, des performances et grille de notation honnête. |
| [`DECISIONS.md`](DECISIONS.md) | Journal des décisions techniques et des contraintes de gouvernance. |
| [`../audits/`](../audits/) | Rapports d'audit détaillés, avec preuves et commandes de reproduction. |

## Règles de tenue

1. Toute anomalie reçoit un identifiant stable (`AUD-NNN`) et une gravité P0 à P3.
2. Une anomalie n'est jamais marquée « corrigée » sans test de reproduction qui échoue avant le correctif et passe après.
3. Une fonctionnalité n'est jamais marquée « opérationnelle » sur la seule présence d'une interface : il faut un parcours API, une persistance et un test.
4. Les scores de `QUALITY.md` sont des constats datés, pas des objectifs déguisés.
5. Aucune fusion, aucun déploiement en production et aucune rotation de secret ne sont déclenchés par l'automatisation d'audit.

## Cadence

- À chaque PR : vérification statique, tests backend, tests RLS PostgreSQL, build frontend.
- Chaque nuit : audit borné en lecture seule, rapport archivé en artefact GitHub Actions.
- À chaque cycle majeur : mise à jour des registres et du journal des décisions.
