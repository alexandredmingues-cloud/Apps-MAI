# Convergence MON-AGENT — 2026-12-12

## Périmètre fusionné

| PR | Sujet | Commit de fusion |
|----|-------|------------------|
| #58 | Intégration #54+#56 (stockage, garde-fous RLS, isolation tenant) | `bff78cc` |
| #63 | Isolation tenant explicite des interconnexions | `1301408` |
| #64 | CRM web complet, persistance PostgreSQL, durcissement RLS | `1ac6f52` |
| #60 | Provisionnement RLS compatible rôle admin Supabase | `8341224` |
| #75 | Migration réversible vers Coolify | `0ebfdd1` (utilisateur) |
| #81 | Validation bêta web (tests, RLS, E2E, migration 0037) | `653cebc` |
| #82 | Routage sécurisé des prospects publics (opt-in + file neutre) | `73faa40` |
| #85 | Audit bêta : Deal Score, DVF honnête, sonde de disponibilité | `739128f` / #88 |
| #88 | Intégration finale web (#81 + #82 + #85) | `09770f5` (utilisateur) |

Tip validé : `09770f5` (`origin/main`).

## Preuves d'exécution (tip final)

- **Backend** : `533 tests OK`, 0 échec, 0 skip — PostgreSQL 17 réel + Redis 8 réel, rôle runtime `monty_app` (`NOSUPERUSER`, `NOBYPASSRLS`).
- **Frontend** : `tsc --noEmit` OK, `next lint` OK, `next build` production OK.
- **E2E Playwright** : `21/21` tests verts (CRM acquéreur/vendeur, isolation inter-agences, parcours métier, véracité bêta, responsive, site public).
- **Migrations** : `0037_public_client_tenant`, `0038_public_lead_routing_opt_in`, `0039_neutral_lead_assign` appliquées et testées ; tête `0039_neutral_lead_assign`.

## Contrôles de sécurité

- RLS jamais désactivée : `monty_app` reste `NOSUPERUSER` / `NOBYPASSRLS`.
- 23 filtres tenant explicites (`agency_id = CAST(:aid AS uuid)`) dans `postgres_interconnections_repository.py`, y compris `get_client_document` et `delete_client_document`.
- Tables paiement/RNIC (`seller_pack_orders`, `rnic_access_passes`) : RLS activée **et forcée**, politiques fondées sur le contexte signé (`monty_is_service_role()`, `monty_current_user_id()`, `monty_current_agency_id()`).
- Prospects publics : aucun routage implicite vers une agence ; file neutre + attribution explicite réservée aux administrateurs plateforme.
- DVF : comparables fictifs supprimés ; tout référentiel synthétique est étiqueté explicitement comme non-DVF.
- Aucun secret commité ; les secrets E2E proviennent uniquement de variables d'environnement.

## Statut explicite

- **Réalisé** : fusions #58, #63, #64, #60, #75, #81, #82, #85 (+ #88), résolution des conflits tenant/documents, durcissement RLS, file neutre des leads publics.
- **Testé** : 533 tests backend, frontend typecheck/lint/build, 21 E2E Playwright, migrations 0037–0039.
- **Fusionné** : oui, sur `main` (`09770f5`).
- **Déployé** : aucun déploiement production ni migration distante destructive (conformément à la consigne).
- **Non vérifié** : CI GitHub externe (secrets Firebase/Vercel non disponibles), notifications e-mail/SMS, antivirus du stockage, parcours mobile Flutter.
- **Bloqué** : #5 — migrations `0013`–`0018` incompatibles avec la chaîne actuelle (`0001`–`0039`) et thèmes déjà couverts par `0025`, `0026`, `0028`, `0020`–`0036` ; code basé sur une API antérieure. Nécessite rebase, renumérotation et revalidation avec Claude.
- **En attente** : #2 (identité, périmètre Claude), #4 (Flutter, brouillon, non fusionné).

## Décisions conservatoires

- #54, #56 et les autres brouillons hors périmètre prioritaire restent ouverts : travail potentiellement unique non vérifié.
- Aucune branche supprimée sans vérification d'intégration ; aucune donnée utilisateur touchée.
