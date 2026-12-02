# MON-AGENT — Registre de Pilotage Centralisé

**Date de création :** 2026-12-02  
**Dernier audit :** 2026-12-02 (initial)  
**Commit de référence main :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Responsable :** Agent technique autonome (Grok)

## 1. État réel du projet

Plateforme immobilière multi-plateformes (Android Kotlin/Compose + Web Next.js + Backend FastAPI/PostgreSQL/Redis + Flutter en migration progressive + Firebase/Firestore).

- **main** : stable de référence, non modifié par les agents récents.
- Nombreuses branches d'audit et de correction ouvertes en draft (PR #4 Flutter obligatoire ouverte en brouillon, non fusionnée).
- CI active sur plusieurs workflows (Monty CI, Flutter, Web CRM, Android, audits).
- Migrations PostgreSQL jusqu'à ~0029 sur main, plus avancées sur branches de durcissement RLS.

**Statut global :** En stabilisation active, multi-agents, non encore commercialisable sans preuves end-to-end complètes. Pas 100 %.

## 2. Fonctionnalités vérifiées / inventaire préliminaire

| Domaine | Statut | Notes |
|---------|--------|-------|
| Backend FastAPI + PostgreSQL RLS | Partiellement fonctionnel / testé | Tests unitaires nombreux sur branches (400+), CI verte sur main pour compile + unittest. RLS multi-agences à confirmer exhaustivement. |
| Frontend Next.js CRM | Partiellement fonctionnel | Typecheck/lint/build OK en CI. Persistance et isolation multi-agences en cours d'audit (PR récentes #64+). |
| Android Kotlin/Compose + Room + Firebase | Fonctionnel de base | Compile + unit tests en CI. google-services.json stubbé. Release/instrumented en cours. |
| Flutter multiplateforme | En migration (squelette + premiers tests) | PR #4 draft ouverte. Ne pas fusionner. Parité métier non atteinte. |
| Firestore rules | Présentes et testées | firestore.test.js + émulateur en CI. Rules détaillées multi-tenant. |
| Stripe / Billing | Présent (code) | Webhooks et isolation à auditer. |
| IA multi-fournisseurs | Partiel | Monty AI Core documenté. |
| CRM (contacts, kanban, relances, visites) | Partiel | Modèles et écrans présents Android + Web. Persistance PostgreSQL en renforcement. |
| Estimation / DVF / DPE / Cadastre | Services présents | Android + backend. Fiabilité à prouver. |

**Légende statut :** Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

## 3. Bugs / risques ouverts prioritaires

1. Isolation multi-agences PostgreSQL et Firestore — à valider par tests d'intrusion/non-régression.
2. CI ESLint/TypeScript historiques (corrigés sur branches récentes ? à confirmer).
3. Tests Android Release / Instrumented incomplets.
4. Dépendances vulnérables à scanner (npm, pip, gradle).
5. Configuration production (CORS, secrets, RLS fail-fast) documentée mais à valider.
6. Flutter : ne pas avancer au détriment de Kotlin existant.

## 4. Correctifs réalisés (sur branches, non fusionnés)

- Nombreux audits agent (security, CRM, backend, QA, Flutter) en PR draft #48-à-#56 etc.
- Durcissement RLS, fail-fast Supabase, tests Android.
- Web CRM completion sur branche fix/site-completion-2026-12-02.

## 5. Tests exécutés

- Monty CI (main) : backend unittest, Firestore rules, frontend typecheck/lint/build, Android unit tests — historiquement verts.
- Sur branches récentes : suites backend 400+ tests OK, Playwright CRM e2e, ARQ restart, etc.
- **Non vérifié dans cet audit initial :** charge, restauration backup, Android release signé, Flutter end-to-end, multi-agences penetration.

## 6. Résultats CI récents

Workflows actifs : Monty CI, Android Beta APK, Android Instrumented, Flutter Multiplatform, Grok Code Audit, Monty Audit, Web CRM Validation.

Runs récents (ex. Web CRM) : success sur branches de completion.

## 7. PR et branches

- **PR #4** : Flutter multiplateforme — **ouverte, draft, NON FUSIONNER**.
- Nombreuses PR draft d'audit/correction (48-73+).
- Branches agent/* nombreuses.

## 8. Risques de sécurité

- RLS PostgreSQL et Firestore rules doivent être exhaustivement testés contre contournement multi-agences.
- Secrets (google-services, Stripe, Firebase) non versionnés (bon).
- App Check, rate limiting Redis présents.
- Audit dépendances et secrets scanning recommandé.

## 9. Prochaines priorités (ordre)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (tests + correctifs si besoin).
3. Stabiliser CI (ESLint, TypeScript, migrations).
4. Finaliser tests Android release / instrumented.
5. Scanner vulnérabilités dépendances.
6. Documenter et tester Stripe webhooks.
7. Améliorer CRM persistance et workflows.
8. Progression Flutter uniquement avec parité prouvée.

## 10. Historique des notes

- **2026-12-02** : Audit initial. Inventaire structure (Android app/, monty-saas/backend+frontend, Firestore rules, workflows). Création de ce registre. Aucune modification fonctionnelle. PR #4 confirmée ouverte draft.

---

*Ce document est mis à jour à chaque cycle AUDITER → PRIORISER → CORRIGER → TESTER. Comparer systématiquement aux audits précédents. Ne jamais déclarer 100 % sans preuves.*
