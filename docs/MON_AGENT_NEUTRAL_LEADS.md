# MON-AGENT — file des demandes publiques neutres

## Pourquoi cette file existe

Depuis la migration `0038_public_lead_routing_opt_in`, une demande envoyée depuis le
site public n'est **jamais** routée implicitement vers une agence. Si aucune agence
n'a explicitement activé `accepts_public_leads`, la demande est conservée avec
`agency_id = NULL`. Elle n'est visible ni par les agences, ni par les particuliers.

Cette file évite deux erreurs :

- perdre silencieusement une demande réelle ;
- l'attribuer à une agence qui n'a pas consenti à recevoir des prospects publics.

## Attribution explicite (migration `0039_neutral_lead_assign`)

Un administrateur plateforme peut attribuer une demande neutre à une agence
habilitée. L'opération est transactionnelle dans
`public.monty_assign_neutral_public_lead(...)` :

1. verrouille la demande et refuse toute réattribution ;
2. vérifie que l'agence existe, n'est pas le tenant public, a
   `accepts_public_leads = true` et n'est pas résiliée ;
3. choisit un membre actif de l'agence ;
4. crée le contact CRM, la tâche de suivi et la notification d'agence ;
5. écrit une ligne d'audit `PUBLIC_LEAD_ASSIGNED` ;
6. renseigne `agency_id` et `crm_contact_id` sur la demande.

Les erreurs sont renvoyées en `409` sans détail SQL. Une demande déjà attribuée
reste inaccessible à toute nouvelle attribution.

## API

Réservé aux utilisateurs listés dans `PLATFORM_ADMIN_USER_IDS` **et** disposant de
`AGENCY_MANAGE` ou `PLATFORM_ADMIN`.

- `GET /api/v1/crm/public-leads/neutral` : demandes neutres + agences habilitées.
- `POST /api/v1/crm/public-leads/{lead_id}/assign` : corps
  `{"agency_id": "<uuid>"}`.

Un directeur d'agence standard reçoit `403`. Sans PostgreSQL, la route renvoie
`503` explicitement au lieu de simuler un succès.

## Interface

`NeutralPublicLeadsPanel` est affiché dans la console SaaS. Il liste les demandes
neutres, propose uniquement les agences ayant activé l'opt-in et affiche un message
clair si l'utilisateur n'est pas administrateur plateforme. Aucun faux succès n'est
affiché en cas d'échec.

## Preuves exécutées

- `tests/test_neutral_public_leads_authorization.py` : 3 tests verts (403 directeur,
  403 attribution, 503 admin sans PostgreSQL).
- Test manuel PostgreSQL réel : demande neutre créée, listée, attribuée ; contact
  CRM, tâche `HIGH/OPEN`, notification et audit vérifiés en base ; seconde
  attribution refusée en `409`.
- `e2e/beta-truthfulness.spec.ts` : 3 tests verts (échec concierge sans fausse
  confirmation, visite non routée honnête, inscription/déconnexion/reconnexion
  particulier).
- `e2e/public-site.spec.ts` : 3 tests verts après alignement du secret RLS local.

## Limites connues

- L'attribution est manuelle ; il n'existe ni affectation automatique, ni SLA, ni
  relance e-mail.
- Le panneau n'affiche pas l'historique des attributions ; l'audit reste consultable
  en base.
- La file est plafonnée à 200 demandes par lecture.
- Le routage automatique vers une agence opt-in reste volontairement désactivé tant
  qu'une règle métier explicite (zone, spécialité, capacité) n'est pas validée.
