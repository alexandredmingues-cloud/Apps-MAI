# Registre de Pilotage MON-AGENT

**Cycle** : 2026-12-07 20:05 CET  
**SHA main** : 2b982ecc70a1844a4eb93dfc57726e9de31bc4ea  
**État global** : Partiellement fonctionnel, CI principale verte sur main, nombreux modules non vérifiés end-to-end, Flutter en migration progressive (PR #4 ouverte draft, non fusionnée — contrainte absolue respectée).

## 1. État réel du projet

- **Android Kotlin/Compose** : Présent et complet dans `app/`. Room, Firestore, Firebase AI Logic, Google Sign-In. Non vérifié en release signée. CI unit tests OK.
- **Backend FastAPI + PostgreSQL** : Migrations documentées 0001-0012 (docs), références à 0029 dans audits précédents. RLS multi-agences, DVF, AI, Stripe. Tests unitaires dans CI.
- **Frontend Next.js** : Typecheck + build dans CI. Lint à confirmer non interactif.
- **Flutter** : Socle dans PR #4 (draft, non fusionnée). Pas de parité métier complète. Conserver Kotlin/Firebase/Room.
- **Firebase** : Règles testées en CI (emulator). Claims advisor/staff documentés. Paiement Pack Vendeur serveur-only.
- **Stripe** : Webhooks et Checkout implémentés.

### Comparaison aux audits précédents

- 2026-12-07 17:07 CET (version précédente sur cette branche) : inventaire détaillé, CI verte.
- 2026-12-06 17:07 CET (PR #80) : main stable, migrations 0029.
- Évolution : Mise à jour de l'horodatage et confirmation de l'état. Aucune régression sur main. Issues P0 persistent. Document vivant.

## 2. Fonctionnalités (statut réel)

| Domaine | Statut | Notes |
|---------|--------|-------|
| CRM (contacts, acquéreurs, vendeurs) | Partiellement fonctionnelle | Code Kotlin + API backend présents. Persistance Room/Firestore. Tests unitaires limités. Non vérifiée E2E. |
| Kanban commercial | Non vérifiée | Interfaces Compose existent. |
| Estimation / DVF | Partiellement fonctionnelle | Services DvfValuationService, cache geospatial. |
| DPE / diagnostics | Partiellement fonctionnelle | ADEME Open Data intégré. |
| Cadastre / urbanisme | Partiellement fonctionnelle | UrbanismCadastreService. |
| Mandats / espaces vendeur-acquéreur | Partiellement fonctionnelle | Modèles et écrans présents. |
| IA multi-fournisseurs | Partiellement fonctionnelle | Monty AI Core, orchestrateur. Garde-fous documentés. |
| Paiements Stripe | Partiellement fonctionnelle | Webhooks + règles Firestore bloquent écriture client PAID. |
| Multi-agences / RLS | Fonctionnelle (code) | Migrations + politiques RLS. Isolation non prouvée en conditions réelles. |
| Flutter multiplateforme | Absente / socle seulement | PR #4 draft. |

**Règle** : Existence de code ≠ fonctionnel et testé. Ne jamais simuler une réussite.

## 3. API et routes principales

- `/api/v1/auth/firebase-exchange`
- `/api/v1/crm/*` — CRM
- `/api/v1/billing/*` — Stripe, seller pack, webhook
- `/api/v1/marketplace/*`
- `/api/v1/monty-ai/*`
- `/api/v1/portfolio/*`
- `/api/v1/price-index/*`
- `/api/v1/mobile/releases/*`
- Autres : news, notaries-rnic, interconnect, legal-agents.

Tous sous authentification et RLS. Non audités exhaustivement pour autorisations et isolation.

## 4. Modèles de données & migrations

PostgreSQL : 0001 initial multi-tenant RLS → références 0029 DVF geospatial cache.  
Firestore : Règles pour seller_dossiers, annonces (claims), etc.  
Room Android : Entités Acquereur, etc.

## 5. Workflows GitHub

- `monty-ci.yml` : Backend (Postgres service + unittest), Firestore rules, Frontend (typecheck/lint/build), Android unit tests.  
- Déclenchement sur push/PR vers main/develop.  
- **État** : Main verte sur SHA 2b982ec (selon audits précédents). Aucun `|| true` masquant erreurs dans le workflow principal observé.

## 6. Dépendances

- Backend : FastAPI 0.115.6, SQLAlchemy 2.0.36, asyncpg, psycopg, Stripe 11.4.1, etc. (requirements.txt).
- Frontend : Next.js 15.5+, React 19.
- Android : Compose, Room, Firebase.
- Vulnérabilités : Non scannées exhaustivement dans ce cycle (code scanning 404 ; priorité suivante).

## 7. Branches et PR ouvertes (extrait)

- **PR #4** : Flutter multiplateforme — **ouverte, draft, non fusionnée** (contrainte absolue respectée).
- PR #27, #51, etc. : Empilées sur Flutter — draft.
- PR #77/#78 : UX identity / CI trigger — draft.
- PR #80/#79 : registres précédents — draft.
- Nombreuses issues P0 ouvertes (#74, #61, #57, etc.).
- Aucune fusion effectuée.

## 8. Tests et résultats

- CI principale : backend unittest + Firestore emulator + frontend typecheck/build + Android unit tests → verts sur main.
- Flutter : analyze + tests dans PR #4 (non fusionnée).
- E2E, charge, multi-agences isolation, restauration backups : Absents ou non vérifiés.
- Aucun test neutralisé pour CI verte. Aucun résultat inventé.

## 9. Bugs ouverts / risques sécurité

- Isolation multi-agences : Code RLS présent, non prouvé en conditions réelles (priorité sécurisation).
- Clé Firebase publique dans APK : Restriction manuelle requise (documentée dans README).
- Secrets : Aucun exposé. google-services.json gitignored. Stub CI non fonctionnel.
- Flutter : Parité métier absente, token storage Web à valider.
- ESLint frontend : À confirmer non interactif en CI.
- Dépendances : scan vulnérabilités manquant.

## 10. Correctifs réalisés (ce cycle)

- Audit structurel continu (arborescence, docs ARCHITECTURE/DATABASE, CI, PR #4, backend).
- Mise à jour de ce registre de pilotage sur branche dédiée `docs/mon-agent-progress-2026-12-07`.
- Aucune modification métier, aucun secret, aucune fusion, aucun déploiement, aucune suppression.

## 11. Prochaines priorités

1. **Sécuriser** : Audit RLS multi-agences + tests d'isolation reproductibles.
2. **Stabiliser** : Vérifier lint frontend sans interaction, scan dépendances, migrations actuelles.
3. **Corriger** : Issues P0 (CI, CRM E2E, etc.) sur branches dédiées.
4. **Tester** : Stratégie E2E / non-régression / multi-agences.
5. **Documenter** : Comparaison systématique aux cycles précédents. Maintenir ce document.
6. **Améliorer** : Uniquement après stabilisation (CRM, estimation, IA).

## 12. Historique des notes

- 2026-12-06 17:07 CET : Cycle précédent (PR #80) — main stable, CI verte, migrations 0029.
- 2026-12-07 17:07 CET : Confirmation état, inventaire détaillé, registre centralisé.
- 2026-12-07 20:05 CET : Mise à jour autonome. Confirmation PR #4 intacte. Priorités sécurisation maintenues.

**Comparaison** : Aucune régression majeure détectée. Progrès documentaire. Fonctionnalités restent non vérifiées E2E. Ne déclarer jamais 100 % sans preuves.

---
*Document maintenu de manière autonome. Mission continue. Règles absolues respectées.*
