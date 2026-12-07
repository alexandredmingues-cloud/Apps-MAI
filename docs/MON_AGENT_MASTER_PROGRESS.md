# Registre de Pilotage MON-AGENT

**Cycle** : 2026-12-07 17:07 CET  
**SHA main** : 2b982ecc70a1844a4eb93dfc57726e9de31bc4ea  
**État global** : Partiellement fonctionnel, CI principale verte, nombreux modules non vérifiés end-to-end, Flutter en migration progressive (PR #4 ouverte draft).

## 1. État réel du projet

- **Android Kotlin/Compose** : Présent et complet dans `app/`. Room, Firestore, Firebase AI Logic, Google Sign-In. Non vérifié en release signée.
- **Backend FastAPI + PostgreSQL** : Migrations jusqu'à 0029 (RLS multi-agences, DVF, AI, Stripe, etc.). Tests unitaires dans CI.
- **Frontend Next.js** : Typecheck + build dans CI. Lint présent.
- **Flutter** : Socle dans PR #4 (draft, non fusionnée). Pas de parité métier complète. Contrainte absolue : rester ouverte, draft, non fusionnée.
- **Firebase** : Règles testées en CI (emulator). Claims advisor/staff documentés.
- **Stripe** : Webhooks et Checkout implémentés, paiement serveur pour Pack Vendeur.

## 2. Fonctionnalités (statut réel)

| Domaine | Statut | Notes |
|---------|--------|-------|
| CRM (contacts, acquéreurs, vendeurs) | Partiellement fonctionnelle | Code Kotlin + API backend présents. Persistance Room/Firestore. Tests unitaires limités. |
| Kanban commercial | Non vérifiée | Interfaces Compose existent. |
| Estimation / DVF | Partiellement fonctionnelle | Services DvfValuationService, cache geospatial (mig 0029). |
| DPE / diagnostics | Partiellement fonctionnelle | ADEME Open Data intégré. |
| Cadastre / urbanisme | Partiellement fonctionnelle | UrbanismCadastreService. |
| Mandats / espaces vendeur-acquéreur | Partiellement fonctionnelle | Modèles et écrans présents. |
| IA multi-fournisseurs | Partiellement fonctionnelle | Monty AI Core, orchestrateur. Garde-fous documentés. |
| Paiements Stripe | Partiellement fonctionnelle | Webhooks + règles Firestore bloquent écriture client PAID. |
| Multi-agences / RLS | Fonctionnelle (code) | Migrations 0001+, politiques RLS 0020-0025. Isolation non prouvée en charge. |
| Flutter multiplateforme | Absente / socle seulement | PR #4 draft. |

**Règle** : Existence de code ≠ fonctionnel et testé.

## 3. API et routes principales

- `/api/v1/crm/*` — CRM
- `/api/v1/billing/*` — Stripe, seller pack, webhook
- `/api/v1/marketplace/*`
- `/api/v1/monty-ai/*`
- `/api/v1/portfolio/*`
- `/api/v1/news/*`
- `/api/v1/notaries-rnic/*`
- `/api/v1/interconnect/*`
- `/api/v1/legal-agents/*`
- `/api/v1/mobile-releases/*`
- `/api/v1/price-index/*`

Tous sous authentification et RLS. Non audités exhaustivement pour autorisations.

## 4. Modèles de données & migrations

PostgreSQL : 0001 initial multi-tenant RLS → 0029 DVF geospatial cache.  
Firestore : Règles pour seller_dossiers, annonces, etc.  
Room Android : Entités Acquereur, etc.

## 5. Workflows GitHub

- `monty-ci.yml` : Backend (Postgres + unittest), Firestore rules, Frontend (typecheck/lint/build), Android unit tests.  
- Déclenchement sur push/PR vers main/develop.  
- **État** : Main verte sur SHA 2b982ec (selon audits précédents). Aucun `|| true` masquant erreurs dans le workflow principal.

## 6. Dépendances

- Backend : FastAPI 0.115.6, SQLAlchemy 2.0.36, asyncpg, psycopg, etc. (requirements.txt).
- Frontend : Next.js 15.5+, React 19.
- Android : Compose, Room, Firebase.
- Vulnérabilités : Non scannées exhaustivement dans ce cycle (priorité suivante).

## 7. Branches et PR ouvertes (extrait)

- **PR #4** : Flutter multiplateforme — **ouverte, draft, non fusionnée** (contrainte absolue respectée).
- PR #27, #51, etc. : Empilées sur Flutter.
- Nombreuses PR docs/CI/UX en draft.
- Aucune fusion effectuée par cet agent.

## 8. Tests et résultats

- CI principale : backend unittest + Firestore emulator + frontend typecheck/build + Android unit tests → verts sur main.
- Flutter : analyze + tests dans PR #4 (non fusionnée).
- E2E, charge, multi-agences isolation, restauration backups : Absents ou non vérifiés.
- Aucun test neutralisé pour CI verte.

## 9. Bugs ouverts / risques sécurité

- Isolation multi-agences : Code RLS présent, non prouvé en conditions réelles.
- Clé Firebase publique dans APK : Restriction manuelle requise (documentée).
- Secrets : Aucun exposé. google-services.json gitignored.
- Flutter : Parité métier absente, token storage Web à valider.
- ESLint frontend : À confirmer non interactif en CI.

## 10. Correctifs réalisés (ce cycle)

- Audit complet de l'arborescence, APIs, migrations, workflow CI.
- Création/mise à jour de ce registre (document vivant).
- Aucune modification métier, aucun secret, aucune fusion, aucun déploiement.

## 11. Prochaines priorités

1. Sécuriser : Audit RLS multi-agences + tests d'isolation.
2. Stabiliser : Vérifier lint frontend sans interaction, scan dépendances.
3. Corriger : Finaliser tests Android release si possible sans secrets.
4. Tester : Stratégie E2E / non-régression.
5. Documenter : Comparaison systématique aux cycles précédents.

## 12. Historique des notes

- 2026-12-06 17:07 CET : Cycle précédent (PR #80) — main stable, CI verte, migrations 0029.
- 2026-12-07 17:07 CET : Confirmation état, inventaire détaillé, registre centralisé créé sur branche dédiée.

**Comparaison** : Aucune régression majeure détectée. Progrès documentaire. Fonctionnalités restent non vérifiées E2E.

---
*Document maintenu de manière autonome. Aucune déclaration de 100 % sans preuves.*
