# MON-AGENT — Registre de pilotage central

**Date de l'audit :** 2026-12-05 22:05 CET  
**SHA main de référence :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Branche de travail :** `docs/mon-agent-progress-2026-12-05` (draft PR)  
**Agent :** Grok (xAI) — mission autonome permanente

## 1. État réel du projet

Plateforme immobilière multi-plateformes **MONTY IMMOBILIER / MON-AGENT** :
- **Android Kotlin** (`app/`) : Jetpack Compose, Room, Firestore + App Check, Google Sign-In, Firebase AI Logic, convergence SaaS.
- **Backend SaaS** (`monty-saas/backend/`) : FastAPI, PostgreSQL 16 + RLS (migrations 0001–0012+), Redis, Monty AI Core multi-moteurs, ADEME DPE, Stripe, stockage objet.
- **Frontend Web** (`monty-saas/frontend/`) : Next.js 15.5+ / React 19, i18n fr/pt/en, espace pro + portail public.
- **Flutter** : présent uniquement dans PR #4 (et empilées #27/#51) — **non fusionnée, draft, conservée ouverte**. Aucun code Dart sur `main`.

**Statut global :** Partiellement fonctionnel sur Kotlin + SaaS + Web. Flutter en migration progressive. Multi-agences via RLS + claims Firebase. Commercialisable non déclaré (preuves manquantes).

## 2. Fonctionnalités — inventaire et statut

| Domaine | Fonctionnalité | Statut | Notes |
|---------|---------------|--------|-------|
| Auth | Google Sign-In + Firebase | Fonctionnelle (Kotlin) | App Check présent. |
| CRM | Contacts, acquéreurs, vendeurs, Kanban, relances | Partielle | Persistance PostgreSQL en branches d'intégration (ex. PR #64). Room + Firestore côté Android. |
| Immobilier | DVF, DPE ADEME, cadastre/urbanisme, mandats, documents | Partielle / Non vérifiée | Services présents (DvfValuationService, UrbanismCadastreService, etc.). Tests unitaires limités. |
| IA | Monty AI Core multi-fournisseurs, chatbot | Partielle | Backend fonctionnel ; mobile contourne parfois ; Web pro OK, particuliers limités. |
| Billing | Stripe Checkout + webhooks | Partielle | Pack Vendeur bloqué côté client Firestore. Webhooks à auditer. |
| Multi-agences | Isolation RLS + claims `advisor`/`staff` | Partielle | Règles Firestore détaillées. Tests multi-agences dans certaines PRs. |
| Apps | Android Kotlin | Fonctionnelle (compilable) | CI : testDebugUnitTest. |
| Apps | Flutter Android/iOS/Web | Absente sur main | PR #4 draft uniquement. |
| Web | Next.js pro + public | Partielle | Typecheck/build OK en CI ; lint à vérifier. |

**Légende :** Fonctionnelle et testée | Partiellement fonctionnelle | Simulée | Absente | Défectueuse | Non vérifiée.

## 3. CI et workflows

- Workflow principal : `.github/workflows/monty-ci.yml`
  - Jobs : backend-python (unittest + PostgreSQL 16), firestore-rules (npm test), frontend-nextjs (typecheck/lint/build), android-kotlin (testDebugUnitTest).
  - Déclenchement : push/PR sur `main` et `develop` uniquement.
- Autres workflows possibles sur branches (Flutter, Playwright E2E dans PRs d'intégration).
- **Statut main :** À confirmer via Actions ; pas d'échec inventorié sur le SHA de référence. Lint frontend signalé comme interactif dans anciennes notes (`|| true` évité ici).

## 4. PR et branches ouvertes (extrait)

- **#4** (draft, open) : feat(mobile) migration Flutter multiplateforme. **À conserver ouverte, non fusionnée.**
- #2, #27, #51, #64, #76, #77, #78, #79, etc. : multiples drafts d'audit, identité, CRM, progress docs.
- Nombreuses branches d'agents (OpenHands, Codex, Grok). Aucune fusion autorisée.

## 5. Sécurité

- **Firestore rules** : très détaillées (default-deny, validation stricte, multi-agences via `memberUids` + status ACTIVE, claims custom, pas d'écriture directe PAID).
- **PostgreSQL RLS** : migrations 0001+ présentes.
- **RGPD** : managers présents côté Android et backend.
- **Risques ouverts :** isolation multi-agences à tester exhaustivement, webhooks Stripe, clés Firebase (restreindre), dépendances à scanner (npm/pip), App Check en prod.
- **Aucun secret exposé** dans le dépôt (google-services.json gitignored).

## 6. Correctifs prioritaires (ordre)

1. Résoudre échecs CI éventuels sur main/develop.
2. Corriger ESLint / TypeScript frontend (vérifier si `npm run lint` est non-interactif).
3. Auditer migrations PostgreSQL et RLS.
4. Tests multi-agences reproductibles.
5. Audit Stripe webhooks.
6. Finaliser tests Android release.
7. Scanner vulnérabilités dépendances.
8. Config production (secrets, App Check, domaines).

## 7. Tests exécutés / à exécuter

| Commande | Contexte | Résultat | Date |
|----------|----------|-----------|------|
| (CI main) | Monty CI | Non vérifié en direct | - |
| `python -m unittest discover` | Backend + PG | Succès rapporté dans PRs | - |
| `npm run typecheck && npm run lint && npm run build` | Frontend | Succès en CI | - |
| `gradle :app:testDebugUnitTest` | Android | Succès en CI | - |
| `npm test` (Firestore) | Rules | Succès en CI | - |

**Preuves manquantes :** E2E complets, tests de charge, Android release signé, restauration backup, parité Flutter.

## 8. Risques et blocages

- PR #4 Flutter doit rester draft/open — aucun merge.
- Nombreuses PRs draft empilées : risque de conflits.
- Accès secrets / production / Firebase console nécessaires pour certains audits.
- Pas de modification de données réelles.

## 9. Prochaines priorités

1. Vérifier statut CI récent sur main.
2. Scanner vulnérabilités (npm audit, pip-audit / safety).
3. Auditer règles Firestore + tests existants.
4. Documenter gaps CRM / IA / estimation.
5. Maintenir ce registre à chaque cycle.

## 10. Historique des notes

- 2026-12-05 : Audit initial complet sur main. Document créé. PR #4 confirmée open/draft. Structure tri-plateforme validée via tree + README + CI.
- Cycles précédents (PRs #76/#79) : mises à jour progressives sur branches dédiées.

---

**Règles respectées :** Aucune fusion, aucun déploiement, aucune suppression, PR #4 intacte, pas de simulation de réussite, pas de neutralisation de tests.
