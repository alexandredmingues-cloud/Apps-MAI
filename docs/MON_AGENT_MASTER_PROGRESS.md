# MON-AGENT — Registre de Pilotage Centralisé

**Date de l'audit :** 2026-12-02 (CET)
**Commit de référence (main) :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`
**Auditeur :** Grok (agent autonome)
**Statut global :** En cours de stabilisation — non commercialisable sans preuves additionnelles

## 1. État réel du projet

Plateforme immobilière multi-plateformes (Android Kotlin/Compose + Next.js + FastAPI/PostgreSQL) avec isolation multi-agences via RLS.

- **Branches actives :** >50 (principalement audits, docs/progress, fixes CRM/sécurité, Flutter).
- **PRs ouvertes :** ~35 (dont #4 Flutter draft obligatoire, #58 intégration, #64 CRM, #63 sécurité, etc.). Aucune fusion autorisée sans autorisation explicite.
- **CI principale (monty-ci.yml) :** Backend tests, Firestore rules, Frontend typecheck/lint/build, Android unit tests. Nombreux runs récents verts sur branches d'intégration.
- **Migrations PostgreSQL :** 0001 à ~0029 (RLS multi-tenant, CRM, DVF, AI, etc.).
- **Firebase :** Encore présent (Auth, Firestore, App Check, AI Logic) côté Android ; plan de migration vers Supabase en cours (PR #59).

## 2. Inventaire des fonctionnalités

### Backend FastAPI (`monty-saas/backend/`)
- Auth (register/login/dev-session/firebase-exchange) : **Partiellement fonctionnelle** (tests unitaires OK, isolation RLS en cours de durcissement).
- CRM (contacts, acquéreurs, vendeurs, matching, followups) : **Partiellement fonctionnelle** (PR #64 ajoute persistance critères + E2E Playwright ; isolation multi-agences à valider avec rôle BYPASSRLS).
- Calculators (HCSF, DVF, matching, sale-timeline) : **Fonctionnelle et testée** (domain tests).
- Billing/Stripe webhooks : **Non vérifiée** en production (code présent, webhooks à auditer).
- Price Index / DPE / ADEME : **Partiellement fonctionnelle**.
- Monty AI multi-providers : **Partiellement fonctionnelle** (architecture présente, coûts/mémoire à contrôler).
- Portfolio / Marketplace / Notaries / RNIC / Interconnect : **Partiellement fonctionnelle** (PR #63 durcit isolation).
- Mobile releases (APK SHA-256) : **Fonctionnelle** (tests signature en CI).

### Frontend Next.js (`monty-saas/frontend/`)
- Espace pro CRM, portail public, i18n : **Partiellement fonctionnelle** (build/lint/typecheck OK ; E2E Playwright ajoutés dans #64).
- Isolation tenant côté UI : **À renforcer**.

### Android Kotlin (`app/`)
- Jetpack Compose, Room offline, Firebase Auth/Firestore/AI, MontySaasApiClient : **Partiellement fonctionnelle** (unit tests Robolectric/JVM OK ; tests Release/Android instrumentés limités ; PR #4 Flutter draft).
- Fonctionnalités métier (DVF, urbanisme, vendeur, acquéreur, IA) : **Code présent, non entièrement vérifié end-to-end**.

### Flutter (PR #4)
- Squelette multiplateforme + CI : **Simulé / en préparation** (draft, non fusionné, parité métier non démontrée).

### Autres
- Firestore rules + tests : **Fonctionnelle et testée** (npm test en CI).
- Object Storage (S3/R2/Supabase) : **Partiellement fonctionnelle** (fail-fast en prod dans certaines branches).

## 3. Bugs / Risques ouverts

- Isolation multi-agences dépendante uniquement de RLS dans certains dépôts (corrigé partiellement en #63 ; validation BYPASSRLS requise).
- Migration Firebase → Supabase non finalisée (risque de régression si suppression prématurée).
- Stripe webhooks et persistance CRM à auditer en conditions réelles.
- Dépendances vulnérables : à scanner (pas d'alertes code scanning activées).
- Configuration production (secrets, CORS, Vercel/Render) : partiellement documentée, non auditée à 100 %.
- PR #4 Flutter doit rester ouverte/draft.

## 4. Correctifs réalisés (branches/PRs)

- Nombreux fixes CI/ESLint/TS, RLS, tenant isolation, CRM criteria (voir PRs #54, #56, #58, #63, #64).
- Tests E2E Playwright CRM ajoutés.
- Aucune fusion de ces correctifs sur main à ce stade.

## 5. Tests exécutés

- Backend : centaines de tests unitaires/intégration PostgreSQL OK sur branches récentes (ex. 423 tests).
- Frontend : typecheck/lint/build OK + Playwright E2E.
- Android : unit tests JVM OK ; Release/instrumented limités.
- Firestore rules : OK.
- Aucun test de charge, restauration backup, ou production réelle revendiqué.

## 6. Prochaines priorités (ordre)

1. Valider isolation multi-agences avec rôle BYPASSRLS (suite #63).
2. Auditer et sécuriser Stripe webhooks + persistance CRM.
3. Scanner dépendances vulnérables.
4. Finaliser tests Android Release.
5. Documenter configuration production sans exposer de secrets.
6. Continuer améliorations CRM/IA sans régression.
7. Recherche open-source pertinente (CRM, carto, signatures) uniquement si bénéfice réel et licence compatible.

## 7. Historique des notes

- 2026-12-02 : Audit initial complet sur main. Document créé. PR #4 Flutter confirmée ouverte/draft. Nombreuses branches docs/progress existantes — ce document est la source de vérité centralisée.

**Règle :** Ne jamais déclarer 100 % sans preuves reproductibles. Préserver l'existant. Aucune fusion/déploiement sans autorisation.
