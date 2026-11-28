# Cloud Functions Firebase — MON-AGENT

## Décision d’architecture

| Composant | Responsabilité |
|---|---|
| **FastAPI** (`monty-saas/backend`) | API métier, CRM, billing, webhooks Stripe, RLS Postgres |
| **Cloud Functions** (`functions/`) | Compléments Firebase (hooks Auth/Firestore, sondes) |

Les webhooks Stripe et la logique multi-tenant **restent sur FastAPI**.  
Ne pas dupliquer le billing dans les Cloud Functions.

## Structure

```
functions/
  index.js          # exports.health (HTTP v2, europe-west1)
  package.json      # Node 20, firebase-functions v6
  test/health.test.js
```

## Émulateur local

```bash
# racine du dépôt
npm ci                          # règles Firestore
cd functions && npm install
cd ..
firebase emulators:start --only functions,firestore --project demo-no-project
```

- Functions : `http://127.0.0.1:5001/<project>/europe-west1/health`
- Firestore : `127.0.0.1:8085`
- UI : `http://127.0.0.1:4000`

Test unitaire léger (sans émulateur) :

```bash
cd functions && npm test
```

## Déploiement

Non automatisé dans cette branche. Déploiement manuel uniquement après revue :

```bash
firebase deploy --only functions --project <projet-staging>
```

Aucun secret de production ne doit être commité. Utiliser Secret Manager / paramètres Firebase.

## CI

La CI actuelle (`monty-ci.yml`) valide les **règles Firestore** à la racine.  
Les Cloud Functions ne sont pas encore un job bloquant ; le smoke `npm test` dans `functions/` peut être ajouté ultérieurement.
