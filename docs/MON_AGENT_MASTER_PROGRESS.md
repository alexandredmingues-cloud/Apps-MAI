# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-19 22:15 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à **0039** sur main) + Redis + Stripe + Monty AI Core + DPE ADEME + DVF + stockage objet. sentry-sdk==2.78.0.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public. Lint : `eslint . --max-warnings 0`.
- **Flutter** : PR #4 ouverte, draft, non fusionnée, CONFLICTING. Branch `migration/flutter-multiplatform-2026-11`. Kotlin/Firebase/Room conservés.

**Évolution depuis cycle 2026-12-19 09:15 :** CI Monty CI et Android Instrumented **confirmées en échec** sur main (runs 49939970671 et 49939970449, exit code 4). Cause : step "Inject real google-services.json when available" → `python3 scripts/verify_firebase_config.py` retourne 4 (mismatch `project_id` ou SHA-1 vs secrets `FIREBASE_EXPECTED_PROJECT_ID` / `FIREBASE_EXPECTED_SHA1`). 58 PRs ouvertes. Security fixes (Sentry B-008, session revalidation, role caps) intégrés. PR #4 intacte.

**Statuts globaux :** Fonctionnalités majoritairement partiellement fonctionnelles ou non vérifiées. CI rouge empêche certification continue. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Isolation tenant renforcée. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Persistance PostgreSQL démontrée. Relances / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core | Partiellement fonctionnel | Multi-fournisseurs. Garde-fous à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Issue #46 ouverte. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Isolation en cours. |
| Documents / Copropriété / Espaces | Partiellement fonctionnel | Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase) | Partiellement fonctionnel / En renforcement | Migrations à 0039. Security fixes récents. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft CONFLICTING. |
| Tests Android Release / Instrumented | Défectueux récurrents | CI exit 4 sur Firebase verification. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée. |
| Public leads / Neutral queue | Partiellement fonctionnel | Migrations 0038/0039. |

## 3. API et routes principales (FastAPI v1)

Routes `/api/v1/{auth,crm,billing,marketplace,portfolio,monty-ai,notaries-rnic,news,price-index,mobile-releases,interconnect,legal-agents}/*` présentes. Tests partiels. Isolation multi-agences à confirmer. CI backend non re-validée récemment (CI rouge).

## 4. Modèles de données & Migrations

Migrations jusqu'à 0039 (neutral public lead assignment). Firestore rules + tests. Room Android. Issue #74 (certification) ouverte.

## 5. Interfaces & Workflows

Workflows : `monty-ci.yml`, `android-instrumented.yml`, `web-crm-validation.yml`.  
**CI main : rouge** depuis 2026-12-15 au moins. Blocage principal : verification Firebase config (exit 4).

## 6. Dépendances

Backend upgradé (FastAPI 0.168.0, sentry-sdk 2.78.0). Audits vulnérabilités à re-exécuter.

## 7. Branches et PRs

58 PRs ouvertes (drafts). PR #4 Flutter : OPEN, DRAFT, CONFLICTING, non fusionnée.  

## 8. Tests et résultats

CI rouge sur Android unit + instrumented (exit 4). Backend/frontend verts historiquement. Manquants : charge, restauration, E2E multi-agences complets, Flutter.

## 9. Risques de sécurité prioritaires

1. Mismatch secrets Firebase bloquant CI (intervention humaine requise).
2. Isolation multi-agences.
3. Stripe webhooks.
4. Absence preuves non-régression / restauration.
5. Conflits PR #4.

## 10. Prochaines priorités

1. Préserver existant + PR #4 intacte.
2. **Débloquer CI** : human intervention to align `FIREBASE_EXPECTED_PROJECT_ID` / SHA1 secrets with injected google-services.json, or make verification non-blocking in a controlled way with documentation.
3. Sécuriser + stabiliser.
4. Compléter tests.
5. Améliorer produit.

## 11. Historique des notes

- **2026-12-19 22:15 (ce cycle)** : Confirmation CI rouge (Monty CI + Android Instrumented exit 4 sur `verify_firebase_config.py`). Cause documentée : mismatch secrets Firebase. SHA `03c5933`. 58 PRs. PR #4 intacte. Priorité absolue : déblocage CI via secrets. Aucune modification destructive.
- **2026-12-19 09:15** : Cycle précédent (migrations 0039, ~55 PRs).
- **2026-12-11** : Cycle antérieur (SHA 44a1286, CI verte).
