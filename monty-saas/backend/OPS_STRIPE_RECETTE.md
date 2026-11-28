# Stripe en recette (mode test) — MON-AGENT

Objectif : brancher **Stripe Test** sur un environnement de recette, sans clés live ni production.

## Principes

| Règle | Détail |
|---|---|
| Mode **test uniquement** | Clés `sk_test_…` / secrets webhook de endpoint test |
| Jamais dans Git | Valeurs uniquement dans Render / `.env` local / gestionnaire de secrets |
| Prod isolée | Compte ou clés `sk_live_` séparés ; ne pas réutiliser la recette |
| Montants serveur | Prix issus de `SELLER_PACK_PRICE_EURO`, `RNIC_PARTICULIER_PRICE_EURO`, plans SaaS — pas du client |

Voir aussi `OPS_SECRETS.md`.

## Variables d’environnement

| Variable | Exemple recette | Rôle |
|---|---|---|
| `STRIPE_SECRET_KEY` | `sk_test_…` | API Checkout / récupération session |
| `STRIPE_WEBHOOK_SECRET` | `whsec_…` | Vérification signature `Stripe-Signature` |
| `ENVIRONMENT` | `staging` ou `development` | Pas `production` tant que la recette n’est pas validée |
| `SELLER_PACK_PRICE_EURO` | `29` (défaut) | Pack vendeur |
| `RNIC_PARTICULIER_PRICE_EURO` | `19` (défaut) | Pass RNIC 30 jours |
| `DATABASE_URL` | Postgres recette | Obligatoire en staging/prod pour persister commandes / webhooks |

Référence code : `app/core/config.py`, routes `app/api/v1/billing_router.py`.

### Render (staging)

Dans le service API staging, renseigner (dashboard, **pas** dans `render.yaml` versionné) :

- `STRIPE_SECRET_KEY` = clé secrète **test**
- `STRIPE_WEBHOOK_SECRET` = signing secret de l’endpoint webhook **test**

`render.yaml` marque déjà ces clés avec `sync: false`.

## Configuration Dashboard Stripe (mode Test)

1. Activer le **mode Test** (interrupteur Dashboard).
2. **Developers → API keys** : copier la *Secret key* `sk_test_…`.
3. **Developers → Webhooks → Add endpoint** :
   - URL recette : `https://<api-recette>/api/v1/billing/webhooks/stripe`  
     (préfixe exact selon le montage du router `billing` — vérifier `/api/v1` dans `app/api/v1/router.py`).
   - Événements minimum :
     - `checkout.session.completed` (**requis** par le handler)
     - optionnel selon évolution : `checkout.session.expired`, `customer.subscription.updated`
4. Copier le **Signing secret** `whsec_…` → `STRIPE_WEBHOOK_SECRET`.
5. Cartes de test Stripe : `4242 4242 4242 4242`, date future, CVC quelconque.

## Flux couverts par l’API

| Flux | Endpoint principal | Comportement recette |
|---|---|---|
| Abonnement SaaS agence | `POST /api/v1/billing/checkout-session` | Session Checkout EUR récurrente |
| Pass RNIC particulier | `POST /api/v1/billing/rnic-pass` | Paiement one-shot + verify |
| Pack documents vendeur | `POST /api/v1/billing/seller-pack/checkout` | `order_id` serveur + webhook → PAID |
| Webhook | `POST /api/v1/billing/webhooks/stripe` | Signature obligatoire ; contrôle montant EUR / métadonnées |

Le handler refuse les sessions non payées, mauvaise devise, mauvais montant ou métadonnées de commande incohérentes (`order_mismatch` / `payment_not_confirmed`).

## Local (développeur)

```bash
# Terminal 1 — API avec .env local (gitignored)
export STRIPE_SECRET_KEY=sk_test_xxx
export STRIPE_WEBHOOK_SECRET=whsec_xxx   # fourni par stripe listen
export DATABASE_URL=postgresql://…

# Terminal 2 — forward webhooks
stripe listen --forward-to localhost:8000/api/v1/billing/webhooks/stripe
# Coller le whsec_ affiché dans STRIPE_WEBHOOK_SECRET et redémarrer l’API si besoin
```

Créer une session via l’API authentifiée, ouvrir `checkout_url`, payer avec `4242…`, vérifier :

- réponse webhook `status=processed` (ou `duplicate_ignored` au rejeu) ;
- ligne commande / pass en base (RLS : capacité `app.payment_processor` côté repo).

## Checklist d’acceptation recette

- [ ] `STRIPE_SECRET_KEY` commence par `sk_test_`
- [ ] Endpoint webhook joignable en HTTPS depuis Stripe
- [ ] Signature invalide → rejet (pas de traitement métier)
- [ ] Paiement `4242…` → `checkout.session.completed` traité
- [ ] Rejeu du même `event_id` → `duplicate_ignored`
- [ ] Montant altéré / devise non EUR → non confirmé
- [ ] Pack vendeur : `order_id` créé côté serveur avant paiement
- [ ] RNIC : pas de token d’accès utile avant statut payé
- [ ] Aucune clé `sk_live_` / `whsec` prod dans l’env de recette

## Tests automatisés (CI)

- `tests/test_billing_payment_security.py` : règles de session payée EUR, garde-fous prod.
- RLS paiement : migrations `0017`, tests `test_rls_*` (visibilité `seller_pack_orders` / `rnic_access_passes`).

Ces tests **ne remplacent pas** un parcours Checkout réel en mode test.

## Hors scope de ce document

- Activation des clés **live**
- Modification des secrets Render production
- Merge ou déploiement production
