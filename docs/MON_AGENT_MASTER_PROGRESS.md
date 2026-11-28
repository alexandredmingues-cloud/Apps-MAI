# MON-AGENT — Registre de pilotage maître

**Dernière mise à jour :** 2026-11-28  
**Règles :** pas de merge `main`, PR Flutter #4 préservée, pas de secrets, pas de déploiement prod.

## État réel

| Domaine | État | Preuve |
|---|---|---|
| Android Kotlin | Vert CI | Run 46186958727 |
| Frontend ESLint/TS/build | Vert CI | Même run |
| Firestore rules | Vert CI | Même run |
| Backend pytest | Rouge puis fix import en cours | ImportError `_is_paid_eur_checkout_session` |
| Webhooks Stripe | Branchés + tests unitaires locaux | `fix/stripe-webhooks-integration-2026-11-28` |
| CRM sécurité | Partiel | Router durci ; filtre SQL agency en cours |
| Flutter PR #4 | Ouverte non fusionnée | Règle métier |

## Priorités

1. CI backend verte (fix import billing).
2. Filtre agency SQL CRM + tests multi-agences.
3. Parité Flutter/Kotlin (sans merger PR #4).
4. Revue dépendances vulnérables.

## Historique session

- Webhooks Stripe durcis (signature, paiement confirmé, idempotence).
- Audit CRM : consentement, bases légales, CSV.
- Migrations 0001→0020 OK en CI Postgres 16.
