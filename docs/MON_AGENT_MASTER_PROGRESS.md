# MON-AGENT MASTER PROGRESS

**Dernière mise à jour :** 2026-12-01 10:06 CET  
**Commit audité :** 2b982ecc70a1844a4eb93dfc57726e9de31bc4ea (main — Merge PR #40: Firebase/RLS convergence hardening)  
**État global :** En cours de stabilisation. Nombreuses PRs ouvertes (draft) non fusionnées. CI instable sur branches feature.  

## 1. État réel du projet

Plateforme immobilière multi-pays (FR prioritaire, PT prêt) tri-plateforme :
- **Android (Kotlin / Jetpack Compose)** : App complète avec CRM, estimation DVF, cartographie, IA, espaces vendeur/acquéreur, Room offline, Firebase/Firestore + App Check. PR #4 Flutter (draft, ouverte, non fusionnée) en cours de migration progressive.
- **Backend SaaS (FastAPI + PostgreSQL 16 + RLS)** : Multi-tenant avec migrations 0001 à 0022+, Stripe, ADEME DPE, Monty AI Core multi-moteurs, Redis, ARQ.
- **Frontend Web (Next.js 15+ / React 19)** : Espace pro, portail public, i18n FR/PT/EN.
- **Firebase** : Firestore rules + tests, Auth claims (staff/advisor).

**Branches actives majeures :** main, migration/flutter-multiplatform-2026-11 (base PR #4), nombreuses branches agent/*, fix/*, docs/* (voir liste complète via `git branch -r`).

**PRs ouvertes (extrait, ~30) :** 
- #4 (draft) : Migration Flutter multiplateforme — **à conserver ouverte, non fusionnée**.
- #56, #50, #49, #48, etc. : Audits et correctifs récents (backend, CRM, security, QA).
- Nombreuses en draft, non fusionnées conformément aux règles.

## 2. Inventaire des fonctionnalités (statut vérifié sur main)

| Fonctionnalité | Statut | Notes / Preuves |
|---------------|--------|-----------------|
| Auth multi-tenant + RBAC + RLS | Partiellement fonctionnelle | Migrations 0020-0022, runtime_guard, tests existants. Isolation multi-agences à confirmer en conditions réelles. |
| CRM (contacts, acquéreurs, vendeurs, Kanban) | Partiellement fonctionnelle | Routers CRM, portfolio, tests phase2. Persistance Room + Postgres. Matching à durcir (voir PRs). |
| Estimation / DVF / Price Index | Partiellement fonctionnelle | DvfValuationService, monty_price_index, tests. Connecteur ADEME DPE présent. |
| Marketplace / Annonces | Partiellement fonctionnelle | marketplace_router, authorized feeds. |
| Billing / Stripe (Checkout, Webhooks, Packs) | Partiellement fonctionnelle | billing_router, tests. Webhooks à auditer en profondeur. |
| IA (Monty AI Core multi-fournisseurs) | Partiellement fonctionnelle | monty_ai_router, monty_ai_core, tests. Mémoire contrôlée et coûts à vérifier. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnelle | notaries_rnic_router, services. |
| News Hub / Dual audience | Fonctionnelle (tests présents) | news_router, tests. |
| Mobile releases / APK | Partiellement fonctionnelle | mobile_releases_router, CI Android beta partielle. |
| Frontend Web (espace pro + public) | Partiellement fonctionnelle | Next.js structure présente, typecheck/lint dans CI. Données fictives à éliminer. |
| Flutter multiplateforme | En cours / Non vérifiée | Squelette + CI sur branche PR #4. Parité métier à démontrer. Kotlin conservé. |
| Cartographie / Urbanisme / Cadastre | Partiellement fonctionnelle | UrbanismCadastreService, GeoCommuteService (Android). |
| Documents / Copropriété / Pre-état daté | Partiellement fonctionnelle | SellerDocumentVault, pre_etat_date, rnic_copro. |
| Tests unitaires / intégration | Partiellement fonctionnelle | ~28 fichiers tests backend, firestore.test.js, Android unit tests. CI échoue souvent sur branches. |
| Sécurité (Firestore rules, RLS, anti-SSRF, RGPD) | Partiellement fonctionnelle | Rules ~993 lignes, tests emulator. Nombreux correctifs en PRs. |

**Légende :** Fonctionnelle et testée = preuves de tests verts + usage réel. Partiellement = code + tests partiels, gaps connus. Simulée = mocks non remplacés. Absente = non implémentée. Défectueuse = bugs connus. Non vérifiée = code présent sans preuve d'exécution récente.

## 3. Bugs / Risques ouverts

- CI Monty CI échoue fréquemment sur PRs récentes (backend migrations, frontend lint/typecheck, Android).
- Isolation multi-agences (RLS + Firebase claims) nécessite preuves supplémentaires (PRs security/CRM).
- Migrations depuis base vierge (PR #50).
- Dépendances : à scanner pour vulnérabilités.
- Configuration production (secrets, hosts, Stripe live) non pleinement auditée.
- PR #4 Flutter : doit rester draft ouverte.

## 4. Correctifs réalisés (historique récent sur main)

- Merge PR #40 : Durcissement convergence Firebase/RLS.
- Multiples migrations RLS 0020-0022.
- Runtime role verification.
- Nombreux correctifs dans branches non fusionnées.

## 5. Tests exécutés

- CI main (post #40) : succès observés sur certains runs.
- Nombreux échecs sur branches audit 2026-11-30.
- Commandes type : `python -m unittest discover`, `npm test` (Firestore), `gradle :app:testDebugUnitTest`, `npm run typecheck && lint && build`.

## 6. Prochaines priorités (ordre strict)

1. Stabiliser CI sur main et branches critiques (migrations, ESLint/TS, Android).
2. Auditer et renforcer isolation multi-agences (RLS + Firebase).
3. Vérifier Stripe webhooks et persistance CRM.
4. Finaliser tests Android Release.
5. Scanner dépendances vulnérables.
6. Créer preuves de non-régression.
7. Améliorer parité Flutter (sans fusionner PR #4).
8. Documentation continue de ce registre.

## 7. Historique des notes

- 2026-12-01 : Audit initial complet sur commit main 2b982ec. Structure confirmée (Android + FastAPI + Next.js + Firebase). Nombreuses PRs draft. CI instable. Registre créé.
- (Mises à jour futures à appendre ici.)

---
*Ce document est maintenu de manière autonome. Comparer systématiquement aux audits précédents. Ne jamais déclarer 100% sans preuves.*
