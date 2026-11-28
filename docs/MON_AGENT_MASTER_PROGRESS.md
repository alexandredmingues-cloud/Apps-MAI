# MON-AGENT — Registre de pilotage maître

**Mise à jour :** 2026-11-28

## Branches de travail

| Branche | Usage |
|---|---|
| `fix/stripe-webhooks-integration-2026-11-28` | Webhooks Stripe + fix CI import |
| `fix/crm-security-audit-2026-11-28-v2` | **CRM sécurité (branche propre)** |
| `fix/crm-security-audit-2026-11-28` | **NE PAS UTILISER** — `postgres_repositories.py` corrompu (restauration partielle échouée) |

## Preuves locales

- Tests multi-agences CRM domaine : **4 passed**
- Helpers agency filter : **3 tests**
- Webhooks Stripe unitaires : **5–7 passed**

## CI

- Stripe branch run 46187818277 : à relire (fix import billing)
- Android / Frontend / Firestore : verts sur run précédent

## CRM sécurité livré (v2)

- consent_granted défaut false
- whitelist bases légales
- CSV max 200k
- tests isolation multi-agences
- helpers SQL agency (branchement list_contacts Postgres encore dépendant de RLS seule sur main)

## Ouvert

1. Branchement SQL `contact_list_agency_clause` dans `PostgresCrmRepository.list_contacts` (fichier 65k — push transport limité)
2. Conclusion CI backend post-fix import
3. Parité Flutter (sans toucher PR #4)

## Règles

Pas de merge main, PR #4 intacte, pas de secrets, pas de prod.
