# MON-AGENT — règles de travail Claude Code

## Mission
Faire progresser MON-AGENT vers une application immobilière fiable, multiplateforme et réellement exploitable. Préserver l'existant : pas de réécriture opportuniste.

## Économie de tokens
- Ne relis pas le contexte complet à chaque tâche. Utilise ce fichier et les briefs précédents.
- Commence par `git status --short`, la branche courante et un diff ciblé.
- Recherche d'abord avec `rg`/Glob; ouvre seulement les fichiers nécessaires et les lignes pertinentes.
- Ne colle jamais de gros fichiers dans le contexte. Résume les résultats et cite chemins/lignes.
- Une seule synthèse finale par tâche : verdict, fichiers, tests, risques, prochaine action.
- Utilise les sous-agents Haiku pour repérage, tri et QA mécanique; Sonnet pour sécurité et développement complexe.
- Lance des agents en parallèle uniquement sur des périmètres disjoints. Un seul agent modifie un même fichier à la fois.
- Ne demande pas à plusieurs agents de refaire le même audit. Transmets un brief court avec les chemins et preuves déjà collectés.
- Pas de boucle infinie, de polling ou de relance automatique coûteuse. Une itération = une tâche définie + vérification + compte rendu.

## Répartition des agents
- `repo-scout` : retrouver les fichiers et dépendances, lecture seule.
- `token-optimizer` : optimiser le coût et fusionner les tâches redondantes, lecture seule.
- `security-auditor` : audit sécurité indépendant, lecture seule.
- `flutter-migrator` : modifications Flutter limitées au ticket assigné.
- `qa-regression` : tests et contrôle du diff, lecture seule.

## Garde-fous Git
- Travailler uniquement sur la branche de migration explicitement validée.
- Ne jamais pousser sur `main`, fusionner une PR, modifier les secrets ou déployer sans autorisation explicite.
- Ne jamais contourner un contrôle CI ou désactiver un test pour obtenir du vert.
- Avant tout commit : vérifier `git diff --check`, le diff complet et les tests pertinents.
- Ne pas supprimer l'application Kotlin ou des données tant que la migration Flutter n'a pas passé une validation d'équivalence documentée.

## Format obligatoire du compte rendu
1. Verdict : PASS / PARTIAL / FAIL / BLOCKED
2. Changements : chemins précis
3. Preuves : commandes et résultats réellement obtenus
4. Risques / éléments non vérifiés
5. Prochaine action unique

En cas d'incertitude, ne suppose pas. Signale le blocage et propose l'action minimale.
