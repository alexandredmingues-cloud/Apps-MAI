# Alignement versions & bases Firestore — MON-AGENT

## Conflits traités

| Conflit | Symptôme | Correction |
|---|---|---|
| Base `(default)` vs base Android nommée | Triggers / tests n’observent pas les écritures Android | Triggers enregistrés sur **les deux** bases |
| Versions flottantes `^` Functions | Builds non reproductibles | Pins exacts `firebase-admin@13.0.2`, `firebase-functions@6.3.0` |
| Versions flottantes tests règles | Drift CI | Pins `firebase@13.4.0`, `rules-unit-testing@6.0.0`, `firebase-tools@15.37.0` |

## Matrice des versions (cible)

| Surface | Artefact | Version |
|---|---|---|
| Android | `firebaseBom` (`gradle/libs.versions.toml`) | **35.1.0** |
| Tests règles (racine) | `firebase` | **13.4.0** |
| Tests règles | `@firebase/rules-unit-testing` | **6.0.0** |
| CLI | `firebase-tools` | **15.37.0** |
| Cloud Functions | `firebase-functions` | **6.3.0** |
| Cloud Functions | `firebase-admin` | **13.0.2** |
| Node Functions | `engines.node` | **20** |

Le frontend Next.js (`monty-saas/frontend`) **n’embarque pas** le SDK Firebase client.

## Bases Firestore

| ID | Usage |
|---|---|
| `(default)` | Outils / tests génériques |
| `ai-studio-android-montyimm-cd75241a-b5fc-44ff-a2a6-4ccc33fec8d3` | App Android (`R.string.firestore_database_id`) |

Les **mêmes** `firestore.rules` sont appliquées aux deux bases via `firebase.json`.

Constante partagée Functions : `functions/firestore_databases.js`  
Doit rester synchronisée avec `app/src/main/res/values/firebase_applet_config.xml`.

## Vérifications

```bash
cd functions && npm test
# inclut le test d'égalité database_id Android ↔ constante JS
npm test   # règles (racine)
```
