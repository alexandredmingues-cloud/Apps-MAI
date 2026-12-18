# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-18 16:07 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (dirty), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations jusqu'à 0039 sur branches, 0001-0039 présentes) + Redis + Stripe + Monty AI Core + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : dirty / conflits.

**Évolution depuis audit précédent (2026-12-11) :** Main avancée à `03c5933`. Nombreuses PRs draft de documentation all-hands (cycles 00-xx) et correctifs de sécurité (ex. #114 auth fail-closed pour get_optional_tenant, #113 readiness 503). Migrations à 0039 (neutral lead). CI web-crm-validation verte sur branches récentes. Android instrumented souvent rouge (B-003). Production sur Render avec DB non configurée (in_memory_fallback, B-001). Aucune fusion ni déploiement effectué dans ce cycle.

**Statuts globaux :** Fonctionnalités majoritairement partiellement fonctionnelles ou non vérifiées E2E multi-agences complet. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | get_optional_tenant sur main retombe en anonyme sur Bearer invalide (correctif fail-closed en PR #114 non fusionnée). Isolation tenant sous audit. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Relances/Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature HMAC, idempotence à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Garde-fous à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS jusqu'à 0039. Règles Firestore complexes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts. Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans migrations 0038/0039. |

## 3. API et routes principales (FastAPI v1)

Routes présentes : auth, crm, billing, marketplace, portfolio, monty-ai, notaries-rnic, price-index, interconnect, etc.
Statut : code + tests partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à 0039_neutral_public_lead_assignment.
- Firestore : règles détaillées + tests emulator.
- Room Android : entities locales.
- Statut : présentes, fail-fast renforcé. Certification en cours (issue #74).

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend.
- Workflows : monty-ci.yml, web-crm-validation.yml, android-instrumented.yml.
- Statut CI : web verts sur branches récentes ; Android instrumented souvent rouge.

## 6. Dépendances

À auditer régulièrement (pip-audit, npm audit). Sentry-sdk mis à jour sur main (B-008).

## 7. Branches et PRs

- ~55 PRs ouvertes, majoritairement draft (documentation all-hands intensive).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits notés.
- Correctifs notables non fusionnés : #114 (auth fail-closed), #113 (readiness 503).
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest OK (ex. 566 tests, skipped=164 sur branches).
- Frontend : typecheck/lint/build verts.
- Firestore rules : tests emulator verts.
- Playwright E2E : verts sur branches CRM.
- Manquants : tests de charge, sécurité multi-agences exhaustifs, restauration backups, Flutter, Android release complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase + tenant context) — renforcement en cours.
2. Auth downgrade silencieux sur get_optional_tenant (main) — correctif en PR #114.
3. Stripe webhooks (signature, idempotence).
4. Configuration production (B-001 : DB non configurée sur Render).
5. Échecs CI Android instrumented (B-003).
6. Absence de preuves complètes de non-régression et restauration.
7. Dépendances et secrets.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences, auth fail-closed, Stripe.
3. Stabiliser CI (Android instrumented).
4. Corriger bugs ouverts avec tests reproductibles (issues #74, #93).
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre à chaque cycle.

## 11. Historique des notes

- **2026-12-18 16:07 (ce cycle)** : Audit actualisé. SHA main `03c5933`. PR #4 vérifiée intacte (draft, dirty). Correctifs auth (#114) et readiness (#113) en PR draft. Migrations à 0039. Documentation all-hands intensive. Production B-001 notée. Comparaison à cycle 2026-12-11 : progression sur branches, main avancée, aucun merge. Document mis à jour sur branche dédiée.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. CI verte. 42 PRs.
- Cycles antérieurs : progression continue, Flutter #4 préservée.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
