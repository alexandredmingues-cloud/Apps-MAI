# MON-AGENT MASTER PROGRESS

**Dernière mise à jour :** 2026-11-29 (Audit initial autonome)

**Branche de référence auditée :** `main` (commit `341a481`)

**Statut global :** Partiellement fonctionnel — fondations solides, CI instable sur branches agent, PR #4 Flutter ouverte en brouillon.

---

## 1. État réel du projet

### Architecture
- **Android (Kotlin / Jetpack Compose)** : `app/` — Room offline, Firestore, Firebase AI Logic, Google Sign-In.
- **Backend SaaS (FastAPI + PostgreSQL 16 + RLS)** : `monty-saas/backend/` — migrations `0001` à `0012` sur main.
- **Frontend Web (Next.js 15+ / React 19)** : `monty-saas/frontend/` — espace pro + portail public.
- **Flutter** : PR #4 (`migration/flutter-multiplatform-2026-11`) et #27 empilée — **non fusionnées**, à conserver en brouillon.

### CI
- Workflow unique : `.github/workflows/monty-ci.yml` (backend tests, frontend typecheck/build, Android unit tests).
- Nombreux échecs sur branches agent (voir Actions).

---

## 2. Inventaire des fonctionnalités (statut vérifié sur main)

| Domaine              | Fonctionnalité                          | Statut                  | Preuves / Notes |
|----------------------|-----------------------------------------|-------------------------|-----------------|
| Auth                 | Firebase exchange + JWT                 | Partiellement fonctionnelle | Endpoint présent, P1 connu sur certaines branches |
| CRM                  | Contacts, matching acquéreurs/biens     | Partiellement fonctionnelle | Tests existants, fixes dans PR #25 |
| Marketplace          | Annonces, filtres                       | Partiellement fonctionnelle | Code + tests |
| AI Core              | Monty AI multi-providers                | Partiellement fonctionnelle | Backend OK, mobile contourne via Firebase AI |
| DVF / Estimation     | Prix, score                             | Partiellement fonctionnelle | Services présents |
| Stripe / Billing     | Checkout, webhooks                      | Non vérifiée            | Code présent, audit requis |
| Multi-agences RLS    | Isolation PostgreSQL                    | Partiellement fonctionnelle | Migrations 0001+, durcissement dans PR #24/#23 |
| Firestore rules      | Isolation multi-agences                 | Non vérifiée            | Règles étendues (963 lignes), tests `firestore.test.js` |
| Android Release      | Tests + APK                             | Non vérifiée            | google-services.json absent du dépôt |
| Flutter multiplatform| Android/iOS/Web                         | Absente sur main        | PR #4 draft uniquement |

**Légende :** Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

---

## 3. Bugs / Risques ouverts

- CI échoue sur plusieurs branches agent (backend, Android).
- P1 connu : rôle `ADMIN_STAFF` manquant provoquant 500 sur `/auth/firebase-exchange` (corrigé dans PR #24).
- Mobile IA hors gouvernance Monty AI Core (appels directs Firebase AI Logic).
- `google-services.json` non versionné → builds Android incomplets sur checkout propre.
- Migrations avancées (jusqu'à 0024) uniquement dans branches agent.

---

## 4. Correctifs réalisés (historiques)

- Voir PRs ouvertes : #23 (security), #24 (backend/migrations/RLS), #25 (CRM), #26 (QA), #27 (Flutter), #30/#36 (docs/audit chatbot).

---

## 5. Tests exécutés (baseline main)

- Backend : `python -m unittest discover -s tests` — à rejouer (nombreux tests présents).
- Frontend : typecheck + build OK selon PRs.
- Android unit tests : à vérifier en CI.
- Firestore rules : tests JS présents.

---

## 6. Prochaines priorités (ordre strict)

1. Stabiliser CI sur main et branches critiques.
2. Auditer et durcir isolation multi-agences (RLS + Firestore).
3. Vérifier Stripe webhooks et persistance CRM.
4. Finaliser tests Android Release.
5. Documenter et tester parité métier Flutter sans fusionner PR #4.
6. Améliorer estimation / DVF / DPE avec preuves.

---

## 7. Historique des notes

- **2026-11-29** : Audit initial autonome. Création de ce registre. Aucune modification de main ni de PR #4. Toutes actions futures sur branches dédiées + PRs auditables.

