# Registre de pilotage MON-AGENT

**Dernière mise à jour :** 2026-11-28  
**Branche active :** `fix/stripe-webhooks-integration-2026-11-28` (HEAD `7f41942`)

## État réel

Plateforme multi-tenant (FastAPI + Postgres RLS + clients mobile/web).  
Webhooks Stripe **intégrés et durcis** sur branche dédiée (signature HMAC, anti-rejeu, idempotence, validation paiement unique).  
PR Flutter #4 : non touchée, non fusionnée.

## Fonctionnalités opérationnelles (avec code)

- Auth JWT HS256, RBAC, isolation agence (RLS + set_config).
- Billing : plans, checkout SaaS / RNIC / pack vendeur, webhook `POST /api/v1/billing/webhooks/stripe`.
- Helpers `app/services/stripe_webhook.py` + tests unitaires.
- Health `/api/v1/health`.

## Fonctionnalités partielles

- CI GitHub Actions sur la branche webhooks : run `46186883213` en file d’attente au moment de l’écriture.
- Cloud Functions / Firestore triggers (scaffolds branches Firebase).
- ESLint strict / alertes CI (branches fix/* historiques).

## Fonctionnalités absentes / non prouvées

- Signature électronique eIDAS.
- Matching IA production.
- Parité Flutter ↔ Kotlin (PR #4 ouverte).

## Corrections réalisées (cycle webhooks)

| Fichier | Changement |
|---|---|
| `app/services/stripe_webhook.py` | Nouveau — validation EUR paid, extract event, mapping statut |
| `app/api/v1/billing_router.py` | Handler webhook + `payment_not_confirmed` + metadata RNIC `amount_euro` |
| `tests/test_stripe_webhook.py` | 5 tests unitaires |
| `OPS_STRIPE_WEBHOOKS.md` | Procédure dashboard + endpoint |
| `REGISTRE_PILOTAGE.md` | Ce document |

## Preuves tests (local sandbox)

```
PYTHONPATH=. python3 -m pytest tests/test_stripe_webhook.py -q
.....                                                                    [100%]
5 passed in 0.02s
```

## CI GitHub

- Run : https://github.com/alexandredmingues-cloud/Apps-MAI/actions/runs/46186883213  
- Status au push : `queued` (non encore conclu — ne pas déclarer vert sans relecture).

## Prochaines priorités

1. Suivre conclusion CI run 46186883213 et corriger si échec.
2. Audit isolation multi-agences endpoints CRM.
3. Audit multiplateforme Flutter sans modifier l’état PR #4.
4. Vérifier tables RLS restantes.

## Risques

- Secrets Stripe absents en CI → pas de test live Stripe (normal).
- Idempotence mémoire insuffisante multi-workers sans Postgres.
- PR #4 : interdiction de merge automatique.

## Règles

- Pas de commit sur `main`.
- PR #4 préservée.
- Aucun secret dans le dépôt.
- Aucune réussite sans preuve.
