# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-07 14:15 CET  
**SHA main de référence :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Agent :** Grok (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé.

## 1. État réel du projet

- **Plateforme tri-plateforme** : Android Kotlin (Jetpack Compose + Room + Firestore + App Check), Backend FastAPI + PostgreSQL 16 + RLS + Redis/ARQ, Frontend Next.js 15 + React 19.
- **Main** : CI Monty CI verte (SHA 2b982ec, merge PR #40). Migrations Alembic jusqu'à 0029 (45 versions).
- **Fonctionnalités principales inventoriées** :
  - CRM multi-agences (contacts, acquéreurs, vendeurs, matching, relances, historique) — partiellement fonctionnel (web avancé sur branches d'intégration, Android existant via Room/Firestore).
  - Estimation / DVF / DPE / Cadastre / Urbanisme — code présent (services Kotlin DvfValuationService, UrbanismCadastreService + backend), non pleinement vérifié end-to-end en prod.
  - IA multi-fournisseurs / chatbot / mémoire — architecture présente (MontyAiService, orchestrateur backend), statut partiel ; mobile contourne parfois via Firebase AI.
  - Paiements Stripe + webhooks (abonnements, Pack Vendeur, Pass RNIC) — implémenté, à auditer isolation et signatures.
  - Multi-agences + RLS — migrations 0001-0029, force RLS sur certaines tables, audits de sécurité en cours sur branches.
  - Android : compilation + unit tests en CI, release tests à finaliser. google-services.json gitignored (stub CI).
  - Flutter : PR #4 ouverte en draft (migration multiplateforme), non fusionnée, conflits notés ; parité métier à conserver. Contrainte absolue respectée.

**Statuts :** La plupart des fonctionnalités sont « non vérifiées » ou « partiellement fonctionnelles » tant que les preuves E2E multi-agences, charge, restauration sauvegardes et Android release ne sont pas complètes. Aucune déclaration 100 %.

## 2. Fonctionnalités vérifiées / manquantes / bugs

- **Vérifiées partiellement :** CI backend unit tests (sur branches récentes >400 tests), frontend typecheck/lint/build, Firestore rules tests (emulator), Android compile + unit.
- **Manquantes / à renforcer :** Tests E2E complets multi-agences en CI main, tests de charge, tests Android Release signés, audit complet Stripe webhooks, isolation multi-agences prouvée sur toutes routes, restauration backups, accessibilité Flutter.
- **Bugs ouverts / risques :** Échecs CI sur certaines branches d'intégration/identity, conflits sur Flutter, besoin de durcissement RLS résiduel, lint frontend potentiellement masqué dans anciennes configs.

## 3. Correctifs réalisés (ce cycle)

- Mise à jour de ce registre central avec état au 2026-12-07.
- Confirmation migrations jusqu'à 0029 (DVF geospatial cache etc.).
- Inventaire structure (59 py backend, 33 tsx frontend, 57 kt Android).
- PR #4 intacte.

## 4. Tests exécutés

- Aucun test local nouveau ce cycle (environnement sandbox sans secrets prod ni émulateurs complets).
- Référence CI main : success sur SHA 2b982ec.
- Sur branches d'intégration récentes : backend ~423-474 tests OK, Playwright E2E OK (références précédentes).

## 5. Résultats CI

- Main : verte.
- PR docs précédentes : vertes.
- Certaines branches work/identity : échecs (voir runs historiques).

## 6. PR et branches

- **PR #4** : open, draft, non fusionnée — **INTACTE**. Contrainte absolue respectée.
- Nombreuses PR draft ouvertes (audits, correctifs sécurité, CRM, infra, docs). Dernières : #80 (docs cycle 06/12), #79, etc.
- Branches dédiées pour chaque lot.

## 7. Risques de sécurité

- Isolation multi-agences : RLS présente mais audits résiduels nécessaires (BYPASSRLS, filtres explicites, Firebase claims).
- Firebase rules : complexes, testées via emulator en CI, à renforcer exhaustivement.
- Secrets : .env.example présent, google-services.json gitignored (stub CI avec clé factice).
- Stripe : à vérifier signatures webhooks et isolation.
- Dépendances : à scanner (pas de vulnérabilités inventées).
- Mobile IA hors gouvernance backend dans certains flux.

## 8. Prochaines priorités

1. Résoudre échecs CI sur branches d'intégration actives sans toucher main.
2. Auditer et renforcer isolation tenant (PostgreSQL RLS + Firebase rules).
3. Finaliser tests Android Release.
4. Vérifier persistance CRM et webhooks Stripe avec preuves reproductibles.
5. Scanner dépendances vulnérables (npm audit, pip-audit, etc.).
6. Continuer améliorations CRM / immobilier / IA sur branches dédiées.
7. Recherche OS pertinente (CRM immo, carto, docs, IA) — uniquement si bénéfice réel et licence OK.
8. Stratégie tests complète (unit, intégration, E2E, sécurité, multi-agences, charge).

## 9. Historique des notes

- 2026-12-06 15:10 CET : Cycle précédent (commit fd73d18 sur branches) — registre consolidé, inventaire initial, priorités sécurité.
- 2026-12-07 14:15 CET : Cycle actuel — mise à jour état, confirmation migrations 0029, structure, PR #4 intacte. Comparaison : main stable, CI verte, Flutter préservée. Aucun progrès « 100 % » déclaré.
- Cycles antérieurs (PRs #76, #79, #80) : mises à jour documentaires continues.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fonctionnalité déclarée opérationnelle sans tests reproductibles.*
