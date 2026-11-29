# Rapport de preuves — agent

> **Version canonique 2026-11-29**, maintenue par INTEGRATION.
> Copier ce contenu dans `docs/agent-reports/<AGENT>.md` et le remplir.
> Ne pas versionner une copie de ce template dans une branche agent : il appartient à
> `docs/agents/RAPPORT_PREUVES_TEMPLATE.md` sur la branche d'intégration.
> Ne jamais modifier `main`, PR #4, ni fusionner ou déployer depuis une branche agent.

- Agent :
- Branche :
- Base (`main` ou branche empilée) :
- Date :
- Commit(s) :

## 1. État initial constaté

(décrire ce qui a été observé avant modification : branche, HEAD, arbre, tests, anomalies)

## 2. Baseline des tests

| Commande | Résultat | Détail |
|---|---|---|
| | | |

## 3. Modifications

`git diff --stat <base>...HEAD` (exclure le rapport lui-même si le stat doit rester stable) :

```
(coller la sortie)
```

- Fichiers propriétaires touchés :
- Fichiers hors périmètre évités :
- Aucun secret, aucune donnée personnelle, aucune migration en collision :

## 4. Commandes exécutées et preuves

```
(coller les commandes et sorties clés, y compris les échecs reproductibles avant correctif)
```

## 5. Tests finaux

| Commande | Résultat | Nombre OK/KO |
|---|---|---|
| | | |

## 6. Sécurité

- [ ] Aucun secret, jeton, clé ou donnée personnelle ajouté
- [ ] Aucune règle RLS/Firestore affaiblie (`USING (true)`, `verify=False`, etc.)
- [ ] Aucune révision Alembic en collision (une seule tête attendue)
- [ ] Aucun déploiement, aucune fusion, `main` et PR #4 intactes
- Points résiduels ou revue sécurité requise :

## 7. Risques et limites

-

## 8. BLOCAGES POUR MANUS

- [ ] Aucun blocage
- [ ] Blocage : (description précise, fichier, commande, erreur)

## 9. PR candidate

- Titre :
- Base :
- Dépend de :
- Doit passer avant / après :
- Corps prêt dans :
