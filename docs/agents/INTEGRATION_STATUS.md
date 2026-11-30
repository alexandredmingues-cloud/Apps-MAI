# État d'intégration — 2026-11-30

Branche de travail : `integration/firebase-rls-2026-11-29` (PR #40)
Base : `main` (lecture seule)

## PR #40 — `integration/firebase-rls-2026-11-29`

| Contrôle CI | État |
|---|---|
| Backend FastAPI & Domain Tests | success |
| Frontend Next.js Typecheck & Build | success |
| Android Kotlin Compile & Unit Tests | success |
| Firestore Security Rules | success |
| Vercel Preview Comments | success |

HEAD de code vérifié : `5bd2442` — tous les jobs au vert ; HEAD final (documentation incluse) également au vert.

## Issues traitées

| Issue | Sujet | État | Preuve |
|---|---|---|---|
| #45 | Vérification cryptographique de la signature APK + découplage release/signature | Corrigé | `tests.test_mobile_releases_and_apk` : 8 OK avec apksigner réel |
| #46 | Comparables DVF géolocalisés, provenance et fraîcheur | Corrigé | `tests.test_monty_price_index` : 8 OK ; migration PostgreSQL 0029 : 1 OK |

## Fichiers de coordination

- Rapport de preuves : `docs/agent-reports/INTEGRATION.md`
- Modèle : `docs/agents/RAPPORT_PREUVES_TEMPLATE.md`

## Points ouverts pour Manus

- Renseigner `APK_SIGNING_CERT_SHA256` dans Render (sinon uploads APK refusés, fail-closed).
- Valider le `buildCommand` Render qui installe `apksigner` via `apt-get`.
- Décider de la fusion de PR #40 ; aucune fusion ni déploiement effectués par INTEGRATION.
