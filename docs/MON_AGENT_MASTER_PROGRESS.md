# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-18 ~17:00 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI 0.168.0 + Starlette 1.10.0 + PostgreSQL 16 + RLS + Redis + ARQ + Stripe + Monty AI Core + DPE ADEME + DVF + stockage objet. sentry-sdk[fastapi]==2.78.0 (B-008 corrigé).
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Conflits potentiels avec main.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à SHA `03c5933` (correctifs Sentry B-008, auth fail-closed, readiness, etc.). CI Monty CI sur main : **failure** (Android Kotlin unit job échoue sur injection google-services.json / verify_firebase_config.py — B-003 project_id mismatch, secrets présents mais config invalide pour CI). Backend, Frontend, Firestore, Release guard : success. Android instrumented workflow : failure récurrent. Nombreuses PRs draft ouvertes (auth #114, readiness #113, geo #90, etc.). Issue #74 (certification) et #93 (site web) ouvertes. PR #4 Flutter intacte.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » sans preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés reproductibles. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Fail-closed renforcé (PR #114 draft). Isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Persistance PostgreSQL démontrée sur branches. Relances / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | RLS + feeds. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core | Partiellement fonctionnel | Multi-fournisseurs. Mémoire / coûts / protection à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | PR #90 draft (IGN réel). |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Isolation tenant renforcée. |
| Documents / Copropriété / Espaces | Partiellement fonctionnel | Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase) | Partiellement fonctionnel / En renforcement | Migrations RLS, règles Firestore. Tests isolation incomplets. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft intacte. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unit job fail sur config Firebase CI. Instrumented rouge. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur CI backend. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci sur branches. |

## 3. API et routes principales (FastAPI v1)

Routes présentes : auth, crm, billing, marketplace, portfolio, monty-ai, notaries-rnic, news, price-index, mobile-releases, interconnect, legal-agents, geo (parcel-context sur branches), health/ready (readiness 503 en prod non prête — PR #113 draft).

Statut : code + tests unitaires/API partiels. Isolation multi-agences à confirmer par tests PostgreSQL réels.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations Alembic (tête sur main avancée ; branches jusqu'à 0039+). RLS FORCE, policies. 
- Firestore : règles détaillées + tests emulator verts en CI.
- Room Android : entities locales.
- Statut : migrations présentes. Certification base vierge + RLS role monty_app (issue #74). Production : database_configured=false observé (B-001).

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend (pro + public).
- Workflows : monty-ci.yml (backend PG + frontend + Android unit + Firestore), android-instrumented.yml, web-crm-validation.yml, etc.
- **Statut CI main (run 49939970671, SHA 03c5933) :** Backend success, Frontend success, Firestore success, Release guard success, **Android Kotlin unit failure** (step « Inject real google-services.json when available » → verify_firebase_config.py exit 4, project_id mismatch). Android instrumented : failure.

## 6. Dépendances

- Backend : FastAPI==0.168.0, Starlette==1.10.0, sentry-sdk[fastapi]==2.78.0, SQLAlchemy 2.0.36, etc.
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
- À auditer : pip-audit / npm audit (non bloquant dans certains workflows).

## 7. Branches et PRs

- Nombreuses PRs ouvertes (draft majoritaire). ~51 open selon relevé.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Branch migration/flutter-multiplatform-2026-11.
- Actives notables : #114 (auth fail-closed optional tenant), #113 (readiness 503), #90 (cadastre IGN), all-hands cycles docs, etc.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest sur CI (success sur main, 500+ tests avec skips).
- Frontend : lint + typecheck + build success.
- Firestore rules : success.
- Android unit : **failure** sur main (config Firebase CI).
- Android instrumented : failure récurrent.
- Playwright E2E : verts sur branches CRM récentes.
- Manquants : charge, sécurité multi-agences exhaustifs, restauration backups, Flutter parité, Android release signé complet, ARQ restart réel.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase + tenant context) — renforcement en cours, preuves incomplètes.
2. Configuration production (B-001 : DB/storage, readiness, secrets Render/Supabase).
3. CI Android Firebase (B-003) bloquant unit tests sur main.
4. Stripe webhooks (signature, idempotence).
5. Frontend 401 handling sur routes publiques (B-009).
6. Dépendances / CVE potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants CI excessifs potentiels (issue #74).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et config production.
3. Stabiliser CI Android (corriger B-003 ou rendre secret optionnel/conditionnel sans casser unit tests).
4. Corriger bugs ouverts avec tests reproductibles (auth #114, readiness #113, issue #74).
5. Compléter stratégie de tests (unitaires, intégration PG, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM et immobilier (estimation, DVF, DPE, documents, cadastre).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.

## 11. Historique des notes

- **2026-12-18 ~17:00 (ce cycle)** : Audit actualisé sur SHA main `03c5933`. CI Monty CI failure dû à Android unit (B-003 Firebase inject/verify). Backend/Frontend/Firestore verts. PR #4 vérifiée intacte (draft). Dépendances backend à jour (FastAPI 0.168, sentry 2.78). Nombreuses PRs draft sécurité/docs. Comparaison à 2026-12-11 : main avancée, CI Android dégradée. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. CI verte alors. 
- Cycles antérieurs : progression sur branches, main stable jusqu'aux correctifs récents.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
