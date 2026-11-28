# Stripe Webhooks — Intégration MON-AGENT

**Branche :** `fix/stripe-webhooks-integration-2026-11-28`  
**Endpoint :** `POST /api/v1/billing/webhooks/stripe`  
**Auth :** signature Stripe uniquement (`Stripe-Signature` + `STRIPE_WEBHOOK_SECRET`) — pas de JWT.

## Événements traités

| Type metadata | Événements | Effet |
|---|---|---|
| `order_type=SELLER_PACK` | `checkout.session.completed` | Marque la commande pack vendeur PAID **seulement si** `payment_status=paid`, mode payment, EUR, montant exact |
| `pass_type=RNIC_PARTICULIER` | `checkout.session.completed` | Émet un pass RNIC actif sous les mêmes contraintes de paiement |
| `agency_id` (SaaS) | `checkout.session.completed`, `invoice.payment_succeeded`, `invoice.payment_failed`, `customer.subscription.deleted/updated` | Met à jour `agencies.plan_code` / `subscription_status` |

## Idempotence

- Postgres : table `stripe_webhook_events` (`event_id` PK, `ON CONFLICT DO NOTHING`).
- Dev sans DB : set mémoire `_billing._processed_events`.

## Configuration Stripe Dashboard (mode test)

1. Developers → Webhooks → Add endpoint.
2. URL : `https://<backend>/api/v1/billing/webhooks/stripe`
3. Events : `checkout.session.completed`, `invoice.payment_succeeded`, `invoice.payment_failed`, `customer.subscription.deleted`, `customer.subscription.updated`
4. Copier le **Signing secret** (`whsec_…`) dans le secret GitHub / env `STRIPE_WEBHOOK_SECRET` (ne jamais committer).

## Preuve locale

```bash
cd monty-saas/backend
python -m pytest tests/test_stripe_webhook.py -q
```

## Non-objectifs de ce cycle

- Pas de fusion dans `main`.
- Pas de modification de la PR Flutter #4.
- Pas de déploiement production.
