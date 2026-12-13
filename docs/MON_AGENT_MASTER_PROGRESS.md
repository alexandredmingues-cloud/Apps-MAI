# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-13 23:10 CET  
**SHA main de référence :** `f623fbc492695126d31f04723c5c4bef33f515d2`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING/DIRTY), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0039 sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING. PR #27 empilée dessus.

**Évolution depuis audit précédent (soir 2026-12-13 / cycle matin) :** Main stable à SHA `f623fbc`. Migrations main jusqu'à 0039. CI Monty CI **rouge** sur tip main (job Android Kotlin Unit Tests : project_id mismatch `gen-lang-client-0330245181` vs secret FIREBASE_EXPECTED_PROJECT_ID ; Android Instrumented également rouge). Backend / Firestore / Frontend jobs verts. ~46 PRs ouvertes (majoritairement draft). PRs sécurité : #100 (cap Firebase staff privileges to persisted agency role) et #101 (fail-closed production session revalidation without PostgreSQL). Diagnostics CI : #98/#97. Autres : #96 (Sentry), #94, #92, #91, #90, #89. Issue #74 et #93 ouvertes. PR #4 Flutter intacte avec conflits. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés ne sont pas démontrés de manière reproductible. CI main non verte. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit. PRs #100/#101 renforcent fail-closed et role cap. Non vérifié E2E multi-agences complet. CI Android Firebase injection défaillante. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer par tests reproductibles. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. PR #91 ouverte. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. PR #90 ouverte pour IGN réel. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. Isolation tenant en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS jusqu'à 0039. PRs sécurité #100/#101 ouvertes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit tests verts sur branches. Instrumented et Firebase config check rouges sur main. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (opt-in, file neutre, rate limit). Migration 0039. |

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

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer. Backend job CI vert.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL jusqu'à 0039 sur main (0039_neutral_public_lead_assignment).
- Firestore : règles complexes + tests (firestore.test.js).
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. CI backend vert (persistence + RLS avec rôle app). Non toutes validées sur base vierge + production-like complète. Issue #74 cible certification.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend.
- Workflows GitHub : `monty-ci.yml`, `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : **rouge** (Android Kotlin Unit / Firebase inject + Instrumented). Backend/Firestore/Frontend jobs verts dans Monty CI.

## 6. Dépendances

- Backend : FastAPI 0.115.6, etc. (requirements.txt). PR #89 propose upgrades sécurité (starlette, python-multipart). PR #96 fixe compat Sentry.
- Frontend : Next 15.5+, React 19.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit). 

## 7. Branches et PRs

- ~46 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable: CONFLICTING, mergeStateStatus: DIRTY. Branch: migration/flutter-multiplatform-2026-11.
- Actives notables récentes : #101 (fail-closed session revalidation), #100 (Firebase role cap), #99 (registre précédent), #98/#97 (CI Firebase diagnostics), #96 (Sentry), #94, #92 (backup tests), #91 (DVF), #90 (cadastre), #89 (deps).
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest verts sur CI main (persistence + RLS).
- Frontend : typecheck + build verts.
- Firestore rules : tests emulator verts.
- Android unit : échec sur main (Firebase project_id mismatch dans inject step). Instrumented rouge.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups (PR #92), Flutter, non-régression exhaustive, Android release, ARQ restart réel complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours (#100).
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Firebase google-services.json mismatch en CI (action humaine requise sur secrets).
4. Échecs CI Android instrumented et unit Firebase récurrents sur main.
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles (PR #89).
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter (à résoudre sans fusion).
10. Fail-closed session revalidation (#101).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (surtout Android unit Firebase inject + instrumented) — diagnostics dans #97/#98 ; action humaine sur FIREBASE_EXPECTED_PROJECT_ID.
4. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification, #93 plan site).
5. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
6. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents).
7. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
8. Maintenir ce registre à chaque cycle.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-13 23:10 (ce cycle nuit)** : Actualisation. Confirmation SHA main `f623fbc`, migrations 0039, CI Android rouge (mismatch project_id `gen-lang-client-0330245181`), PRs #100/#101 sécurité. ~46 PRs draft. PR #4 intacte. Comparaison au cycle soir : stable, focus sur blocage CI secrets. Document mis à jour. Aucune modification métier destructive.
- **2026-12-13 22:05** : Actualisation. Ajout PRs #100 et #101. Confirmation CI toujours rouge sur Android. SHA main inchangé. PR #4 intacte. Comparaison au cycle matin : progression sur correctifs sécurité en draft. Document mis à jour. Aucune modification métier destructive.
- **2026-12-13 10:07** : Audit complet actualisé. SHA main `f623fbc`. CI main rouge (Android Firebase project_id mismatch + Instrumented). Migrations à 0039. PR #4 vérifiée intacte (CONFLICTING). Nombreuses PRs draft récentes pour CI, DVF, cadastre, deps, backups. Comparaison à cycle 2026-12-11 : progression migrations et docs, mais CI dégradée sur tip. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit complet actualisé. SHA main `44a1286`. CI verte confirmée. 42 PRs open (drafts). PR #82 et #81 intègrent durcissement leads publics, tests Playwright et backend élevés. Migrations main à 0029 (branches à 0039). PR #4 vérifiée intacte (CONFLICTING). Issue #74 ouverte. Comparaison à cycle 2026-12-10 / 2026-12-06 : progression sur branches, main stable. Document mis à jour. Aucune modification métier destructive.
- Cycles antérieurs : voir historique précédent.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
