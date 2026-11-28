# Audit sécurité CRM

Branche de référence : `fix/crm-security-audit-2026-11-28-v2`

## Forces

- JWT + RBAC sur toutes les routes
- RLS FORCE + tenant_db_session
- Notes privées cloisonnées

## Correctifs v2

- Consentement non implicite
- Bases légales whitelistées
- Tests multi-agences domaine (4 passed)

## Limite connue

Filtre SQL `agency_id` explicite prêt (`crm_queries.py`) mais pas encore branché dans `postgres_repositories.py` (contrainte de taille de push). La RLS reste le contrôle primaire.
