# Registre de pilotage MON-AGENT

**Dernière mise à jour :** 2026-11-28  
**Branche active (cycle webhooks) :** `fix/stripe-webhooks-integration-2026-11-28`

## État réel

Plateforme multi-tenant (FastAPI + Postgres RLS + clients mobile/web). Facturation Stripe partielle : checkout sessions + webhook présent, durci sur branche dédiée. Flutter (PR #4) non fusionnée par règle métier.

## Fonctionnalités opérationnelles (avec code)

- Auth JWT HS256, RBAC permissions, isolation agence (RLS + set_config).
- CRM contacts/biens (API), billing plans + checkout SaaS / RNIC / pack vendeur.
- Webhook Stripe : signature HMAC, anti-rejeu, idempotence Postgres.
- Health `/api/v1/health`.

## Fonctionnalités partielles

- Webhooks Stripe : validation paiement unique ajoutée sur branche webhooks (à merger).
- Cloud Functions / Firestore triggers (scaffolds sur branches Firebase).
- CI ESLint strict, alertes CI (branches fix/*).

## Fonctionnalités simulées / absentes

- Signature électronique réelle (eIDAS) non intégrée.
- Matching IA avancé production non prouvé.
- App Flutter parité Kotlin non démontrée (PR #4 ouverte).

## Corrections cycle Stripe webhooks

- `app/services/stripe_webhook.py` : validation paiement EUR, extraction événement, mapping statut abo.
- `billing_router` : refus `payment_not_confirmed` avant mark paid ; détail erreur structuré.
- Tests unitaires signature + validation montant.
- Metadata `amount_euro` sur checkout RNIC.

## Tests

- Cible : `pytest tests/test_stripe_webhook.py` (à exécuter en CI / local backend).
- Preuve CI : à vérifier après push complet du handler.

## Prochaines priorités (ordre)

1. Finaliser handler webhook sur la branche + preuve pytest.
2. Valider CI monty-ci sur la branche.
3. Durcir endpoints CRM (isolation multi-agences) si écarts.
4. Audit Flutter vs Kotlin sans toucher à l’état de la PR #4.
5. Continuer RLS / rôles Postgres si tables restantes.

## Risques

- Secrets Stripe absents en CI → tests live Stripe non exécutables (normal).
- Idempotence mémoire insuffisante en multi-workers sans Postgres.
- PR #4 : ne jamais merger automatiquement.

## Règles permanentes

- Pas de travail direct sur `main`.
- PR #4 brouillon non fusionnée.
- Aucun secret dans le dépôt.
- Aucune réussite déclarée sans preuve.
