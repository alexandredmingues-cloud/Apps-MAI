# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-26  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL + RLS (migrations 0001 à **0039** sur main) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11)** : SHA main `03c5933`. Migrations main à 0039. CI Monty CI rouge sur job Android Kotlin (injection google-services.json). Backend, frontend et Firestore verts. Nombreuses PRs draft RLS (#128/#129/#132 et empilements) avec tests PostgreSQL réels et mutations. Issue #74 (certification CI) toujours ouverte. PR #4 Flutter intacte. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation sous audit (PRs RLS). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés, matching amélioré. Tests API + Playwright sur branches. Kanban/relances E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. À durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité (issue #46) à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation en cours. |
| Documents / Copropriété / Espaces vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations jusqu’à 0039 + PRs 0040+ draft avec tests exhaustifs. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft. Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit impacté par secrets Firebase. Instrumented en échec. Release skipped. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches et CI. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (migrations 0038/0039). |

## 3. API et routes principales (FastAPI v1)

- `/api/v1/auth/*`
- `/api/v1/crm/*`
- `/api/v1/billing/*`
- `/api/v1/marketplace/*`
- `/api/v1/portfolio/*`
- `/api/v1/monty-ai/*`
- `/api/v1/notaries-rnic/*`
- `/api/v1/news/*`
- `/api/v1/price-index/*`
- `/api/v1/mobile-releases/*`
- `/api/v1/interconnect/*`
- `/api/v1/legal-agents/*`

Statut : code présent, tests partiels, isolation à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu’à **0039** sur main. Branches sécurité : 0040+.
- Firestore : règles complexes + tests verts.
- Room Android : entities locales.
- Statut : présentes. Certification (issue #74) en cours.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend.
- Workflows : monty-ci.yml, android-instrumented.yml, web-crm-validation.yml, Flutter, etc.
- **Statut CI main (run 49939970671, SHA 03c5933)** : Backend success, Frontend success, Firestore success, Android unit **failure** (injection google-services.json), Release guard success mais builds skipped, Instrumented failure.

## 6. Dépendances

Backend, frontend, Android. À auditer (pip-audit, npm audit, Dependabot). Aucune vulnérabilité inventée.

## 7. Branches et PRs

Nombreuses PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**.
- Notables : #132 (A-37 RLS portes de rôle), #129 (A-28 isolation Monty AI), #128 (A-33/A-35 révocation), PRs docs et CI Firebase.
- Aucune fusion ni suppression.

## 8. Tests et résultats

- Backend : verts en CI et sur branches sécurité (tests PostgreSQL réels + mutations).
- Frontend : verts.
- Firestore : verts.
- Android : unit bloqué par Firebase secrets ; instrumented en échec.
- Manquants : charge, sécurité multi-agences exhaustive, restauration, Flutter parité, release signé.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase) — renforcement actif.
2. Stripe webhooks.
3. Secrets / configuration production / Firebase CI.
4. Échecs CI Android récurrents.
5. Preuves de non-régression et restauration incomplètes.
6. Protection données IA / coûts.
7. Grants excessifs (issue #74).

## 10. Prochaines priorités (ordre strict)

1. Préserver l’existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (Firebase injection + instrumented).
4. Corriger bugs ouverts avec tests reproductibles (priorité #74).
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source uniquement si bénéfice réel.
8. Maintenir ce registre.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-26 (ce cycle)** : Audit actualisé. SHA `03c5933`. Migrations 0039. CI rouge Android Firebase confirmée. PRs RLS draft avancées. PR #4 intacte. Comparaison à 2026-12-11 : progression sécurité sur branches, CI Android bloquée. Aucune modification destructive.
- Cycles antérieurs : voir historique précédent.

---

*Document vivant. Chaque cycle compare à l’audit précédent. Preuves requises pour toute affirmation opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
