# Émulateur Firebase / Firestore — MON-AGENT

## Fichiers

| Fichier | Rôle |
|---|---|
| `firebase.json` | Règles, index, ports émulateur |
| `.firebaserc` | Projet par défaut `demo-no-project` (local/CI) |
| `firestore.rules` | Règles de sécurité |
| `firestore.indexes.json` | Index (vide par défaut) |
| `firestore.test.js` | Suite de tests `@firebase/rules-unit-testing` |

Bases déclarées :

- `(default)` — tests unitaires / clients standard
- `ai-studio-android-montyimm-…` — alignement app Android AI Studio

## Démarrage local

```bash
# depuis la racine du dépôt
npm ci
npm run emulators:start
# UI : http://127.0.0.1:4000
# Firestore : 127.0.0.1:8085
```

Les tests injectent déjà `FIRESTORE_EMULATOR_HOST` via `firebase emulators:exec`.

## Exécuter les tests de règles

```bash
npm test
# équivalent
npm run test:rules
```

## CI

Le job `Firestore Security Rules Emulator Tests` de `monty-ci.yml` exécute `npm ci` puis `npm test` **à la racine** (pas dans `monty-saas/firebase`).

## Notes

- Projet `demo-no-project` : aucun secret Firebase requis pour l’émulateur.
- Ne pas pointer l’émulateur vers un projet de production.
- L’UI est activée en local ; `emulators:exec` (CI) n’en a pas besoin.
