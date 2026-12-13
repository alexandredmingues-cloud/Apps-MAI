# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-13 12:06 CET  
**SHA main de référence :** `f623fbc492695126d31f04723c5c4bef33f515d2`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING/DIRTY), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0039 sur main, ~65 fichiers versions) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-13 10:07 / PR #99) :** Main stable à SHA `f623fbc`. CI main **rouge** (Android Kotlin Unit — project_id mismatch Firebase secrets + Instrumented). Backend / Firestore / Frontend jobs verts dans Monty CI. Nouvelles PRs draft sécurité : #100 (cap Firebase staff privileges), #101 (fail-closed session revalidation). PR #98 diagnostics CI Firebase. PR #4 Flutter **intact** (open, draft, CONFLICTING). Issue #74 certification ouverte. Aucune fusion ni déploiement.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Preuves E2E multi-agences complètes, charge, restauration sauvegardes et Android Release signés manquantes. CI main non verte. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation sous audit. PRs #100/#101 sécurité. Non E2E multi-agences complet. CI Android Firebase défaillante. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances / Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation multi-agences à confirmer par tests. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs. Mémoire contrôlée, protection données, coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité à valider (PR #91). |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services. PR #90 IGN. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers. Isolation en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore (993 lignes). Migrations RLS à 0039. PRs sécurité. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (CONFLICTING). Parité non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit échec sur main (Firebase inject). Instrumented rouge. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée. |
| Public leads / Neutral queue | Partiellement fonctionnel | Durci (opt-in, file neutre). |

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

Statut : code présent, tests partiels. Backend job CI vert.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à 0039 sur main (~65 fichiers).
- Firestore : règles complexes + tests emulator verts.
- Room Android : entities locales.
- Statut : présentes, fail-fast. CI backend vert (persistence + RLS rôle app). Issue #74 certification.

## 5. Interfaces & Workflows

- Android Compose UI.
- Next.js frontend.
- Workflows : `monty-ci.yml`, `android-instrumented.yml`, `web-crm-validation.yml`.
- CI main : **rouge** (Android unit Firebase + Instrumented). Autres jobs verts.

## 6. Dépendances

- Backend FastAPI etc. PR #89 upgrades sécurité.
- Frontend Next 15.5+, React 19.
- Android Compose/Room/Firebase.
- Audit vulnérabilités en cours.

## 7. Branches et PRs

- ~44 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. mergeable_state: dirty, CONFLICTING. Branch: migration/flutter-multiplatform-2026-11.
- Récentes : #101 (session fail-closed), #100 (Firebase privileges), #99 (progress), #98 (CI Firebase diagnostics), #96 (Sentry), etc.
- Aucune fusion ni suppression.

## 8. Tests et résultats

- Backend : unittest verts (persistence + RLS).
- Frontend : typecheck + build verts.
- Firestore rules : verts.
- Android unit : échec main (project_id mismatch secrets).
- Instrumented : rouge.
- Playwright : verts sur branches.
- Manquants : charge, sécurité multi-agences complets, restauration (PR #92), Flutter, Android release, ARQ complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase + tenant).
2. Stripe webhooks.
3. Secrets CI Firebase mismatch (human action required).
4. Échecs CI Android récurrents.
5. Preuves non-régression / restauration incomplètes.
6. Dépendances (PR #89).
7. Protection IA / mémoire / coûts.
8. Grants CI (issue #74).
9. Conflits PR #4 (résoudre sans fusion).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation + Stripe.
3. Stabiliser CI (Firebase secrets align + instrumented). Diagnostics #98.
4. Corriger bugs avec tests (issue #74, #93).
5. Compléter tests (E2E, charge, restauration, Android, Flutter).
6. Améliorer CRM + immobilier (estimation, DVF, DPE, documents).
7. Open-source si bénéfice réel + licence OK.
8. Maintenir registre.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-13 12:06 (ce cycle)** : Audit actualisé. SHA `f623fbc`. CI rouge Android. Migrations 0039. PR #4 intacte (CONFLICTING). Nouvelles PRs #100/#101 sécurité. Comparaison à 10:07 : confirmation état, PRs sécurité ajoutées. Document mis à jour. Aucune modification métier destructive.
- **2026-12-13 10:07** : Voir PR #99.
- **2026-12-11 14:15** : SHA `44a1286`, CI verte alors, migrations 0029.
- Cycles antérieurs dans historique.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
