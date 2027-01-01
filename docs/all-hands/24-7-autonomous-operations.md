# Protocole de travail autonome continu 24/7

## Objectif
Permettre à l'équipe All Hands de progresser à toute heure où la plateforme autorise effectivement son exécution, sans attendre une instruction humaine pour chaque correction réversible.

## Limite à vérifier
Ce document décrit le comportement souhaité ; il ne maintient pas à lui seul un processus actif. Le directeur technique doit vérifier si All Hands fournit un runtime persistant, des tâches planifiées ou des déclencheurs. Ne jamais prétendre que le 24/7 est actif avant configuration et test effectifs.

## Configuration demandée
- déclenchement sur push, PR et échec CI ;
- reprise périodique toutes les 30 à 60 minutes si scheduler disponible ;
- reprise du backlog après chaque session ;
- limitation de concurrence selon les quotas ;
- respect des budgets et limites de plateforme ;
- aucune boucle infinie ou activité artificiellement coûteuse.

## Boucle de travail
1. Lire README.md, AGENTS.md, STATUS.md, DECISIONS.md, BLOCKERS.md et WORK_LOG.md.
2. Actualiser main, branches, PR, commits, issues et workflows.
3. Sélectionner la tâche prioritaire non bloquée.
4. Vérifier dépendances, permissions et conflits de fichiers.
5. Affecter un responsable unique.
6. Réaliser une tâche bornée.
7. Exécuter tests adaptés.
8. Publier commit/PR et preuves.
9. Demander revue indépendante pour sécurité, données, migrations et fonctions critiques.
10. Mettre à jour tableau de bord et journal.
11. Continuer une autre tâche indépendante.
12. En absence de tâche sûre, attendre le prochain déclencheur.

## Autorisations
Corrections réversibles, tests, documentation, branches et PR sont autonomes. Fusion seulement si protections, dépendances, CI et revues sont satisfaites. Production, migrations destructives, données utilisateurs, secrets, dépenses et abonnements restent soumis à autorisation explicite.

## Rapport par cycle
Enregistrer date/heure, agent, tâche, fichiers, branche, commit/PR, tests et résultat. Distinguer réalisé, testé, fusionné, déployé et non vérifié.

## Arrêt de sécurité
Suspendre uniquement l'action dangereuse en cas de suspicion de fuite, corruption, perte de données, secret compromis ou risque de production. Continuer les tâches indépendantes non affectées.
