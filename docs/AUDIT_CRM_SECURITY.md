# Audit sécurité — Endpoints CRM

**Date :** 2026-11-28  
**Branche :** `fix/crm-security-audit-2026-11-28`

## Contrôles en place

- Auth Bearer JWT sur toutes les routes CRM (`require_permission`).
- RBAC : CRM_READ / CRM_WRITE / CRM_DELETE_RGPD / PRIVATE_NOTES_*.
- BUYER / SELLER sans droits CRM.
- RLS FORCE sur `crm_contacts`, notes, échanges, tâches.
- `tenant_db_session` positionne les GUC agency/user/role.

## Correctifs livrés (router)

- `consent_granted` défaut **false** (plus de consentement implicite).
- Whitelist des bases légales RGPD.
- Import CSV plafonné à 200_000 caractères.

## Correctif repo (SQL)

- `list_contacts` : filtre SQL `agency_id` explicite (défense en profondeur) — à valider sur remote.
- `execute_rgpd_purge` : scope agency pour non SUPER_ADMIN.

## Ouvert

- Tests multi-agences E2E.
- Harmonisation 400/403 notes privées.
