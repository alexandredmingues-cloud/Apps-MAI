# Cloud Functions Firebase — MON-AGENT

## Décision d’architecture

| Composant | Responsabilité |
|---|---|
| **FastAPI** (`monty-saas/backend`) | API métier, CRM, billing, webhooks Stripe, RLS Postgres |
| **Cloud Functions** (`functions/`) | Compléments Firebase : health + **déclencheurs Firestore** (observabilité) |

Les webhooks Stripe et la logique multi-tenant **restent sur FastAPI**.

## Déclencheurs Firestore

| Export | Document | Événement |
|---|---|---|
| `onClientWritten` | `users/{userId}/clients/{clientId}` | write |
| `onPropertyWritten` | `users/{userId}/properties/{propertyId}` | write |
| `onVisitWritten` | `users/{userId}/visits/{visitId}` | write |
| `onOfferWritten` | `users/{userId}/offers/{offerId}` | write |
| `onSellerDossierWritten` | `users/{userId}/seller_dossiers/{dossierId}` | write |
| `onAgencyContactWritten` | `agencies/{agencyId}/contacts/{contactId}` | write |
| `onAgencyAuditLogCreated` | `agencies/{agencyId}/audit_logs/{logId}` | create |

Comportement actuel : **logs structurés uniquement** (`logger.info`).  
Pas d’écriture Firestore en retour (évite les boucles) et pas d’appel billing.

Région : `europe-west1` · `retry: false`

## Émulateur local

```bash
cd functions && npm install && cd ..
firebase emulators:start --only functions,firestore --project demo-no-project
```

Écrire un document client dans l’émulateur Firestore doit produire un log `firestore.client_written`.

Tests :

```bash
cd functions && npm test
```

## Déploiement

```bash
firebase deploy --only functions --project <staging>
```

Aucun secret de production dans le dépôt.
