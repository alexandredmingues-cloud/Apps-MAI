# MON-AGENT MASTER PROGRESS

**Date de création :** 2026-12-02  
**Commit de référence (main) :** `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`  
**Statut :** Audit initial en cours — document centralisé de pilotage.

> Ce document est le registre unique de pilotage. Chaque audit doit être comparé au précédent.  
> Ne jamais déclarer une fonctionnalité 100 % opérationnelle sans preuve reproductible.

## 1. État réel du projet (2026-12-02)

### Architecture globale
- **Android** (`app/`) : Kotlin + Jetpack Compose + Room + Firebase (Firestore, Auth, App Check, AI Logic) + convergence SaaS via `MontySaasApiClient`.
- **Backend SaaS** (`monty-saas/backend/`) : FastAPI + PostgreSQL (Alembic 0001–0029) + RLS + Redis + Stripe + stockage objet (S3/R2/Supabase) + Monty AI Core.
- **Frontend Web** (`monty-saas/frontend/`) : Next.js 15 + React 19 + i18n (fr/pt/en).
- **Flutter** : PR #4 ouverte en brouillon (`migration/flutter-multiplatform-2026-11`). Doit rester ouverte, brouillon, non fusionnée.

### Branches et PR ouvertes (extrait)
- PR #4 : Flutter multiplateforme — **DRAFT, ouverte, non fusionnée** (obligatoire).
- PR #58 : Candidat d’intégration #54+#56 (garde-fous stockage/RLS + tenant/lint).
- PR #64 : Complétion CRM web (critères acquéreur/vendeur, persistance PostgreSQL) — CI verte sur backend/frontend, Vercel quota.
- PR #63, #60, #59, #56, etc. : nombreux correctifs sécurité / RLS / Firebase→Supabase.
- Nombreuses branches `agent/*`, `docs/*`, `fix/*`.

### Workflows CI
- `.github/workflows/monty-ci.yml` : Backend (PostgreSQL 16), Firestore rules, Frontend (typecheck/lint/build), Android unit tests.
- Autres workflows web CRM validation observés sur branches récentes.

## 2. Inventaire des fonctionnalités (statut initial — non vérifié exhaustivement)

| Domaine | Fonctionnalité | Statut | Notes |
|---------|-----------------|--------|-------|
| CRM | Contacts, acquéreurs, vendeurs, critères | Partiellement fonctionnelle | Travail actif sur PR #64 ; critères en cours de persistance. |
| CRM | Kanban commercial | Non vérifié | Code présent ? |
| CRM | Historique échanges / relances | Non vérifié | |
| Immobilier | Estimation / DVF | Partiellement fonctionnelle | Cache DVF + moteurs ; P1 ouvert pour géolocalisation réelle. |
| Immobilier | DPE / diagnostics | Non vérifié | ADEME Open Data mentionné. |
| Immobilier | Cadastre / urbanisme | Présent (Android) | `UrbanismCadastreService.kt` |
| Immobilier | Mandats / documents / copropriété | Non vérifié | |
| IA | Monty AI Core multi-fournisseurs | Partiellement fonctionnelle | Backend + Firebase AI Logic Android. |
| IA | Chatbot contextuel | Non vérifié / Partiel | Audit antérieur « Partiel ». |
| Sécurité | Isolation multi-agences (RLS) | En durcissement | Nombreuses migrations 0020–0029 + PR de correctifs. |
| Sécurité | Stripe webhooks | Non vérifié | Routes billing présentes. |
| Auth | Firebase + JWT SaaS | Fonctionnel (Android) | Migration Supabase planifiée (PR #59). |
| Apps | Android (Kotlin) | Fonctionnel (base) | Tests unitaires CI ; instrumentés à finaliser. |
| Apps | Flutter | Squelette / en migration | PR #4 draft. |
| Apps | Web Next.js | Partiellement fonctionnelle | CRM en cours de complétion. |

**Légende statut :** Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

## 3. Modèles de données & migrations
- Alembic : 0001_initial_multi_tenant_rls → 0029_dvf_geospatial_cache (et intermédiaires RLS hardening).
- Firestore : règles + tests `npm test`.
- Room (Android) : entités CRM locales.

## 4. APIs principales (`/api/v1`)
- Auth : `/auth/register`, `/auth/login`, `/auth/dev-session`, Firebase exchange, team invites.
- CRM, Marketplace, Billing (Stripe), Portfolio, Notaries/RNIC, Interconnect, Monty AI, Price Index, Mobile Releases, News, Legal Agents.
- Health check avec statut DB/Redis/Stripe/OpenAI.

## 5. Dépendances & sécurité
- À auditer : vulnérabilités (npm, pip, Gradle).
- Secrets : `.env.example` présent ; aucun secret en clair dans le dépôt observé.
- RLS : nombreuses migrations de durcissement ; risque résiduel BYPASSRLS / SUPERUSER (PR #63).

## 6. Tests
- Backend : `python -m unittest discover` (nombreux tests ; 383–406 OK rapportés sur branches récentes).
- Frontend : typecheck + lint + build production.
- Android : unit tests JVM ; instrumentés émulateur en échec de config Firebase sur certaines branches.
- Firestore rules : tests émulateur.
- **À faire :** tests E2E navigateur, charge, restauration sauvegardes, isolation multi-agences exhaustive.

## 7. Bugs ouverts / risques prioritaires
1. CI Android / Firebase project_id mismatch (secrets).
2. Isolation tenant stricte (requêtes ne dépendant que de RLS).
3. Persistance CRM critères (en cours PR #64).
4. Estimation DVF géolocalisée réelle (issue P1).
5. Migration Firebase → Supabase sans rupture.
6. Vercel quota / previews.

## 8. Correctifs réalisés (historique récent)
- Durcissement RLS, fail-fast stockage, lint bloquant, suppression données fictives (via PR #54/#56/#58).
- Nombreux audits agent (docs branches).

## 9. Prochaines priorités (ordre)
1. Préserver l’existant (Kotlin/Firebase/Room).
2. Sécuriser isolation multi-agences + RLS.
3. Stabiliser CI (Android secrets, PostgreSQL).
4. Finaliser CRM web persistant et testé.
5. Auditer Stripe + webhooks.
6. Tests Android Release.
7. Dépendances vulnérables.
8. Config production.

## 10. Historique des notes
- **2026-12-02** : Création du registre. Audit initial basé sur arborescence main, workflows, PR ouvertes et README. Comparaison aux audits précédents (branches docs/master-progress-*) à effectuer.

---

*Document maintenu par l’agent MON-AGENT. Toute mise à jour doit inclure preuves (commandes, SHA, résultats).*
