# MON-AGENT — Registre de Pilotage Master Progress

**Date de création :** 2026-11-29  
**Commit de base (main) :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd`  
**Statut global :** En audit continu — produit partiellement fonctionnel, non commercialisable en l'état  
**Règle :** Ne jamais déclarer 100 % sans preuves reproductibles.

## 1. État réel du projet (audit 2026-11-29)

### Architecture actuelle (sur `main`)
- **Android** : Kotlin + Jetpack Compose + Room + Firebase (Firestore, Auth, AI Logic) dans `app/`.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + Alembic (migrations 0001–0012) + Redis + RLS dans `monty-saas/backend/`.
- **Frontend Web** : Next.js 15 + React 19 dans `monty-saas/frontend/`.
- **Firebase** : `firestore.rules` + tests `firestore.test.js`.
- **Flutter** : Absente sur `main`. Présente uniquement sur branche `migration/flutter-multiplatform-2026-11` (PR #4 ouverte, draft, non fusionnée — **doit le rester**).

### Fonctionnalités inventoriées (statut réel)

| Domaine | Fonctionnalité | Statut | Preuves / Notes |
|---------|-----------------|--------|-----------------|
| Auth | Register / Login / Dev-session / Firebase exchange | Partiellement fonctionnelle | Code présent ; P1 Firebase corrigé dans PR #24 (non mergée). Tests CI backend verts sur main (partiels). |
| CRM | Contacts, matching, marketplace, portefeuille | Partiellement fonctionnelle | Code + tests unitaires ; bugs matching corrigés dans PR #25 (draft). Persistance PostgreSQL + RLS. |
| IA | Monty AI Core multi-fournisseurs | Partielle | Backend fonctionnel ; mobile contourne via Firebase AI Logic (hors gouvernance). Audit PR #36. |
| Billing | Stripe Checkout + Webhooks | Non vérifiée en prod | Code présent ; audit requis (PR multiples). |
| Immobilier | DVF, DPE, estimation, prix index | Partielle | Moteurs présents ; données réelles non vérifiées. |
| Multi-agences | RLS PostgreSQL + isolation Firestore | Défectueuse / en cours | Migrations RLS en PR #24 (FAIL audit security) ; GUCs spoofables signalés. |
| Android | App Kotlin | Fonctionnelle (local) | CI Android présente ; `google-services.json` gitignoré. Tests unitaires. |
| Web | Next.js | Fonctionnelle (build) | Typecheck + build OK en CI ; lint masqué par `|| true`. |
| Flutter | Multiplateforme | Absente sur main | PR #4 draft ; tests Flutter 96+ OK sur branche. |
| Documents / Copro / Mandats | - | Absente ou partielle | Roadmap dans PR #30. |

**Aucun statut "fonctionnelle et testée" à 100 % sans environnement de production ou E2E complet.**

## 2. CI et Workflows
- Workflow principal : `.github/workflows/monty-ci.yml`
  - Backend : `unittest` (OK sur main selon rapports agents)
  - Frontend : typecheck + build OK ; **lint masqué** (`npm run lint || true`) → violation règle absolue.
  - Android : `gradle :app:testDebugUnitTest`
- Nombreux PR draft ouvertes (1, 2, 4, 5, 6, 11–17, 19–27, 30, 36...) sur branches agents/audits.
- **PR #4 (Flutter) : ouverte, draft, non fusionnée — à conserver ainsi.**

## 3. Bugs / Risques ouverts prioritaires (P0/P1)
1. **Lint CI masqué** : `|| true` dans monty-ci.yml.
2. **Isolation multi-agence** : RLS / GUC spoofables (PR #11, #23, #24) — audit security FAIL sur migration 0020.
3. **Firebase exchange** : élévation de rôle (corrigé dans branches, pas sur main).
4. **Mobile IA** : contourne backend Monty AI Core.
5. **Secrets / google-services.json** : correctement gitignoré, mais configuration prod à vérifier.
6. **Stripe webhooks** : non audités en profondeur.
7. **Dépendances** : audit vulnérabilités à faire.

## 4. Correctifs réalisés (cette session)
- Création de ce registre sur branche `docs/master-progress-continuous-2026-11-29-v3`.
- Aucune modification de main, aucune fusion, PR #4 intacte.

## 5. Tests exécutés
- Aucun test local exécuté dans cette session (environnement sandbox sans SDK Android/PostgreSQL runtime complet).
- Référence aux rapports d'agents dans les PR ouvertes (backend ~100+ tests, Flutter 96-112, etc.).

## 6. Prochaines priorités (ordre absolu)
1. Préserver l'existant (Kotlin, Firebase, Room, PR #4).
2. Sécuriser : retirer `|| true` du lint CI (branche dédiée), auditer/corriger RLS.
3. Stabiliser CI (ESLint strict, TypeScript, migrations).
4. Corriger bugs signalés dans PR #24/#25/#23 avec preuves.
5. Tests reproductibles pour chaque correctif.
6. Améliorer produit (CRM Kanban, estimation, etc.) uniquement après stabilisation.

## 7. Historique des notes
- **2026-11-29** : Audit initial via outils GitHub. Structure confirmée. Nombreuses branches agents actives. Registre initialisé. Mission autonome démarrée.

---
*Document vivant. Chaque mise à jour doit comparer à l'audit précédent et fournir commandes + résultats.*