# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-15 21:05 CET  
**SHA main de référence (approximatif / vérifié via tree) :** `898090c4970c2296a18ea937ad25c4f985e2c40b` (ou récent f623fbc selon PRs)  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à ~0029/0030+ sur main) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : CONFLICTING. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11) :** Main a avancé. Nombreuses PRs draft ouvertes (100+ branches agent/docs). CI Monty CI souvent verte pour backend/frontend/Firestore, mais **jobs Android (unit + instrumented) en échec récurrent** à cause de mismatch secret Firebase `project_id='gen-lang-client-0330245181'` vs `FIREBASE_EXPECTED_PROJECT_ID` (longueur 45 chars — invalide pour un project_id GCP max 30). PR #98 améliore le diagnostic sans pouvoir corriger le secret (action humaine). Issue #74 (certification) et #93 (site web) ouvertes. PR #4 Flutter intacte.

**Statuts globaux :** La plupart des fonctionnalités sont « partiellement fonctionnelles » ou « non vérifiées ». Aucune déclaration de 100 %. Blocage humain prioritaire : alignement des secrets GitHub Actions pour Firebase.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant sous audit. Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés PostgreSQL, matching amélioré sur branches. Tests unitaires + API + Playwright OK sur branches. Persistance démontrée. Relances automatiques / Kanban E2E navigateur non complets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Non vérifié E2E navigateur complet ni charge. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | billing_router.py présent. Signature webhook, idempotence, isolation multi-agences à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture multi-moteurs présente. Mémoire contrôlée, protection données, gestion coûts, réponses vérifiables à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache DVF + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel (sur PR #90) | Services IGN sur branche. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers présents. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code Android + backend. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Règles Firestore détaillées. Migrations RLS. PRs sécurité ouvertes. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits avec main). Parité métier non démontrée. |
| Tests Android Release / Instrumented | Défectueux récurrents | Unit tests verts quand secrets OK. Instrumented échoue sur injection Firebase. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée sur branches récentes. |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | Durci dans PRs récentes. |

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
- `/api/v1/geo/*` (sur branches)

Statut : code présent, tests unitaires/API partiels, isolation multi-agences à confirmer.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations SQL jusqu'à ~0029/0030 sur main. Sur branches : jusqu'à 0039 (neutral lead assign).
- Firestore : règles complexes + tests (firestore.test.js).
- Room Android : entities locales.
- Statut : migrations présentes, fail-fast renforcé. Issue #74 cible certification complète (vierge + upgrade + RLS).

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows GitHub : `monty-ci.yml` (backend, frontend, Android unit, Firestore), `android-instrumented.yml`, `web-crm-validation.yml`.
- Statut CI main : backend/frontend/Firestore souvent verts ; Android rouge à cause secret Firebase. Vercel / Render déploiements à surveiller (B-001 historique).

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot).

## 7. Branches et PRs

- Nombreuses PRs ouvertes (50+), majoritairement draft (agent/docs/fix/feat).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits avec main notés. Branch: migration/flutter-multiplatform-2026-11. PR #27 empilée.
- Actives notables : #98 (diagnostic CI Firebase), #90 (cadastre IGN), #86 (all-hands config), #93 (plan site web), #74 (certification P0).
- Branches docs/master-progress-* et agent/* multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest + pytest sur CI (verts).
- Frontend : typecheck + lint + build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts si secrets alignés ; actuellement sautés/en échec.
- Playwright E2E : verts sur branches CRM.
- Manquants / partiels : tests de charge, sécurité multi-agences complets, restauration backups, Flutter parité, non-régression exhaustive, Android release signé, ARQ restart réel.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS PostgreSQL + Firebase rules + tenant context) — renforcement en cours.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / configuration production / Supabase RLS provisioning.
4. Échecs CI Android récurrents (secret Firebase mismatch — blocage humain).
5. Absence de preuves complètes de non-régression et restauration.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants excessifs potentiels dans workflows CI (issue #74).
9. Conflits sur PR #4 Flutter ( à résoudre sans fusion).
10. Déploiement API production historique en échec (B-001).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. **Blocage humain : aligner secrets GitHub Actions FIREBASE_EXPECTED_PROJECT_ID sur gen-lang-client-0330245181 (ou fournir json correspondant). Longueur 45 chars actuelle invalide.**
3. Sécuriser isolation multi-agences et Stripe.
4. Stabiliser CI (surtout Android instrumented).
5. Corriger bugs ouverts avec tests reproductibles (priorité issue #74 pour certification).
6. Compléter stratégie de tests (unitaires, intégration, API, sécurité, E2E, Android, Flutter, restauration).
7. Améliorer CRM (Kanban, relances, historique) et immobilier (estimation, DVF, DPE, documents, cadastre).
8. Recherche open-source uniquement si bénéfice réel + licence OK + maintenance active.
9. Maintenir ce registre à chaque cycle.
10. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-15 21:05 (ce cycle)** : Audit actualisé. SHA main ~898090c / f623fbc. CI Android rouge sur mismatch secret Firebase (documenté en détail dans PR #98). PR #4 vérifiée intacte (draft, conflits). Nombreuses PRs draft. Comparaison à cycle 2026-12-11 : progression sur branches (cadastre #90, diagnostics CI, all-hands), main stable mais CI Android bloquée. Document mis à jour. Aucune modification métier destructive. Blocage humain explicité pour secrets.
- **2026-12-11 14:15** : Audit précédent. SHA 44a1286. CI verte à l'époque.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée. Aucun progrès « 100 % » déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*

**Blocage documenté pour poursuite :** Mise à jour manuelle des secrets GitHub Actions requise pour verdir la CI Android. Une fois fait, les tests unitaires Android reprendront et l'instrumentation pourra être finalisée.
