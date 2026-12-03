# MON-AGENT MASTER PROGRESS

**Date de création :** 2026-12-03
**Auteur :** Grok (agent autonome)
**Commit de référence (main) :** 2b982ecc70a1844a4eb93dfc57726e9de31bc4ea

## 1. État réel du projet

Plateforme immobilière multi-plateformes (Android Kotlin/Compose + Web Next.js + Backend FastAPI/PostgreSQL).
- Multi-agences avec isolation RLS PostgreSQL.
- Multi-pays (FR actif, PT prêt).
- IA multi-fournisseurs, Stripe, Firebase Auth/Firestore, Object Storage.

**PR #4 Flutter** : ouverte en brouillon, non fusionnée (migration/flutter-multiplatform-2026-11). Conserver Kotlin/Firebase/Room.

## 2. Inventaire des fonctionnalités (statut initial - non vérifié end-to-end)

| Fonctionnalité | Statut | Notes |
|------------------|--------|-------|
| CRM Contacts / Acquéreurs / Vendeurs | Partiellement fonctionnelle | Code présent (crm_router, Room, UI Compose/Web). Persistance PG/Firestore à auditer. |
| Kanban commercial | Non vérifiée | |
| Historique échanges / Relances | Non vérifiée | |
| Gestion visites / offres | Non vérifiée | |
| Estimation / DVF / Price Index | Partiellement fonctionnelle | Services Android + backend (price_index_router, DvfValuationService). |
| DPE / Diagnostics ADEME | Partiellement fonctionnelle | |
| Cadastre / Urbanisme | Partiellement fonctionnelle | UrbanismCadastreService. |
| Mandats / Espace vendeur-acquéreur | Partiellement fonctionnelle | Seller/Buyer screens. |
| Documents / Copropriété | Non vérifiée | |
| IA Chatbot contextuel / Multi-fournisseurs | Partiellement fonctionnelle | monty_ai_router, MontyAiService. |
| Stripe Billing / Webhooks | Partiellement fonctionnelle | billing_router, règles Firestore bloquent status PAID côté client. |
| Multi-agences isolation | Partiellement fonctionnelle | RLS migrations 0001-0012, claims Firebase. |
| Flutter multiplateforme | Absente / En préparation | Squelette dans PR #4 (draft). |
| Tests Android Release | Non vérifiée | Workflows CI présents. |

**Légende statut :** Fonctionnelle et testée | Partiellement fonctionnelle | Simulée | Absente | Défectueuse | Non vérifiée

## 3. API et routes principales

- Backend : `/api/v1/` (crm, billing, monty-ai, price-index, notaries, marketplace, portfolio, mobile/releases, news, interconnect, legal-agents)
- Auth : firebase-exchange
- Voir `monty-saas/backend/app/api/v1/`

## 4. Modèles de données & Migrations

- PostgreSQL Alembic : 0001 à 0012 (RLS multi-tenant, CRM, AI, seller packs, etc.)
- Firestore : properties, seller_dossiers, etc. (règles dans firestore.rules)
- Room Android : AcquereurEntity, etc.

## 5. Interfaces

- Android : Compose screens (AdvisorWorkspace, BuyerPortal, Acquereurs, etc.)
- Web : Next.js app router (pro, mon-compte, annonces, simulateurs, coproprietes, etc.)

## 6. Workflows GitHub Actions

- monty-ci.yml (Tri-Platform)
- web-crm-validation.yml
- android-beta-apk.yml
- android-instrumented.yml
- flutter-multiplatform.yml
- monty-audit.yml
- grok-code-audit.yml

## 7. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, etc. (requirements.txt)
- Frontend : Next.js 15.5+, React 19, Tailwind
- Android : Jetpack Compose, Firebase, Room, CredentialManager

## 8. Branches et PR (extrait)

Nombreuses branches docs/*, agent/*, fix/*, audit/*. PR #4 Flutter draft ouverte. Plusieurs PR ouvertes (CRM, sécurité, etc.).

## 9. Tests

- firestore.test.js
- Backend tests/ 
- CI workflows pour unit/integration/Android/Flutter
- **Aucun résultat end-to-end validé ici.**

## 10. Modules Flutter et Kotlin

- Kotlin : complet dans app/src/main/java/com/example/
- Flutter : préparé dans branche migration (PR #4)

## 11. Bugs ouverts / Risques sécurité

- Isolation multi-agences à auditer en profondeur (RLS + Firebase claims).
- Secrets : .env.example présent, google-services.json gitignored (bonne pratique).
- Vulnérabilités dépendances : à scanner (npm audit, pip-audit).
- Webhooks Stripe : à vérifier signature.

## 12. Correctifs réalisés

- Aucun dans cette initialisation. Audit documentaire uniquement.

## 13. Tests exécutés

- Clone local + lecture structure : OK.
- Aucun test runtime exécuté (pas de secrets, pas d'env complet).

## 14. Résultats CI

- Non consultés en détail ici. Workflows actifs.

## 15. Prochaines priorités

1. Résoudre échecs CI éventuels.
2. Corriger ESLint / TypeScript frontend.
3. Auditer migrations PG + RLS.
4. Auditer règles Firebase.
5. Sécuriser isolation multi-agences.
6. Auditer Stripe webhooks.
7. Vérifier persistance CRM.
8. Scanner dépendances vulnérables.
9. Documenter preuves de tests.

## 16. Historique des notes

- 2026-12-03 : Initialisation du registre par audit structurel (code présent ≠ fonctionnel). Aucune fonctionnalité déclarée 100%.

**Rappel :** Ne jamais déclarer 100% sans preuves reproductibles. Préserver l'existant. Pas de merge/deploy/destructif.
