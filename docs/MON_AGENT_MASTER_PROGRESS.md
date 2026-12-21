# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-21 15:30 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à **0039** sur main) + Redis + Stripe + Monty AI Core + DPE ADEME + DVF + stockage objet. sentry-sdk==2.78.0.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public. Lint : `eslint . --max-warnings 0`.
- **Flutter** : PR #4 ouverte, draft, non fusionnée, CONFLICTING. Branch `migration/flutter-multiplatform-2026-11`. Kotlin/Firebase/Room conservés. PR #27 empilée.

**Évolution depuis cycle 2026-12-19 :** CI Monty CI et Android Instrumented **toujours en échec** sur main et de nombreuses PRs (exit code 4 sur `python3 scripts/verify_firebase_config.py`). Cause documentée : mismatch entre le `project_id` / SHA-1 du `google-services.json` injecté depuis le secret `GOOGLE_SERVICES_JSON_BASE64` et les secrets `FIREBASE_EXPECTED_PROJECT_ID` / `FIREBASE_EXPECTED_SHA1`. ~60+ PRs ouvertes (majoritairement drafts). Security PRs ouvertes : #114 (auth Bearer invalide fail-closed), #113 (readiness 503), tests RLS (#119-124). PR #4 intacte.

**Statuts globaux :** Fonctionnalités majoritairement partiellement fonctionnelles ou non vérifiées. CI rouge bloque la certification continue. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Isolation tenant renforcée (PRs #114, #103). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Persistance PostgreSQL démontrée. Relances / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature HMAC, idempotence confirmées en code (audits précédents). Isolation à reconfirmer. |
| Monty AI Core | Partiellement fonctionnel | Multi-fournisseurs. Garde-fous à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Issue #46 ouverte. PR #91 ouverte. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | PR #90 ouverte (IGN). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | PR #125 ouverte (session retry). |
| Documents / Copropriété / Espaces | Partiellement fonctionnel | Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase) | Partiellement fonctionnel / En renforcement | Migrations à 0039. Tests RLS en cours (#119-124). |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft CONFLICTING. Parité non démontrée. |
| Tests Android Release / Instrumented | Défectueux récurrents | CI exit 4 sur Firebase verification. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée. |
| Public leads / Neutral queue | Partiellement fonctionnel | Migrations 0038/0039. |

## 3. API et routes principales (FastAPI v1)

Routes `/api/v1/{auth,crm,billing,marketplace,portfolio,monty-ai,notaries-rnic,news,price-index,mobile-releases,interconnect,legal-agents}/*` présentes. Tests partiels. Isolation multi-agences à confirmer. CI backend non re-validée récemment (CI rouge globale).

## 4. Modèles de données & Migrations

Migrations jusqu'à 0039 (neutral public lead assignment). Firestore rules + tests. Room Android. Issue #74 (certification CI PostgreSQL/RLS/ARQ/Firebase) ouverte.

## 5. Interfaces & Workflows

Workflows : `monty-ci.yml`, `android-instrumented.yml`, `web-crm-validation.yml`.  
**CI main : rouge** (Android unit + instrumented). Blocage principal : verification Firebase config (exit 4, mismatch secrets). Frontend lint/typecheck/build verts sur branches récentes. Web CRM validation verte sur certaines PRs.

## 6. Dépendances

Backend : FastAPI récent, sentry-sdk 2.78.0. Audits vulnérabilités (pip-audit, npm audit) à re-exécuter. Dependabot à surveiller.

## 7. Branches et PRs

~60+ PRs ouvertes (drafts). PR #4 Flutter : OPEN, DRAFT, CONFLICTING, non fusionnée.  
PRs notables ouvertes : #125 (RNIC public), #114 (auth fail-closed P0), #113 (API readiness), #98/#97 (diagnostic Firebase CI), #92 (backup/restore), #91 (DVF), #90 (urbanisme).

## 8. Tests et résultats

CI rouge sur Android (exit 4). Backend/frontend verts historiquement sur branches. Playwright E2E verts sur certaines branches CRM. Manquants : charge, restauration complète démontrée en CI, E2E multi-agences complets, Flutter, non-régression exhaustive.

## 9. Risques de sécurité prioritaires

1. **Mismatch secrets Firebase bloquant CI** (intervention humaine requise : aligner `FIREBASE_EXPECTED_PROJECT_ID` / `FIREBASE_EXPECTED_SHA1` avec le contenu du secret `GOOGLE_SERVICES_JSON_BASE64`, ou documenter le projet réel).
2. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours.
3. Stripe webhooks (signature, idempotence, isolation).
4. Absence de preuves complètes de non-régression et restauration.
5. Conflits sur PR #4 Flutter (résolution sans fusion).
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. **Débloquer CI** : intervention humaine pour aligner les secrets Firebase. Documenter le blocage précisément.
3. Sécuriser isolation multi-agences et Stripe.
4. Stabiliser + corriger avec tests reproductibles.
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM et immobilier.
7. Recherche open-source uniquement si bénéfice réel.
8. Maintenir ce registre à chaque cycle.

## 11. Historique des notes

- **2026-12-21 15:30 (ce cycle)** : Audit actualisé. SHA main `03c5933`. CI toujours rouge (Firebase exit 4). ~60+ PRs open. PR #4 vérifiée intacte (CONFLICTING). PRs sécurité #114/#113/#125 et tests RLS ouvertes. Blocage CI documenté (secrets). Comparaison à cycle 2026-12-19 : pas de progression sur CI, continuation des audits sécurité. Document mis à jour. Aucune modification métier destructive.
- **2026-12-19 22:15** : Confirmation CI rouge (exit 4). 58 PRs. PR #4 intacte.
- **2026-12-11** : Cycle antérieur (SHA 44a1286, CI verte).

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
