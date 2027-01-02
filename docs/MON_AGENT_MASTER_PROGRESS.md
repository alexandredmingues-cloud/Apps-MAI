# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2027-01-02 12:06 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0039 présentes sur main) + Redis + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Conflits potentiels avec main à surveiller.

**Évolution depuis audit précédent (PR #167 et cycles all-hands) :** Main stable à SHA `03c5933` (dernier push ~Dec 17, 2026). Activité intensive sur branches docs/all-hands et verify/* avec centaines de PRs draft d'audits continus (cycles 00-xxx). CI Monty CI verte sur main et nombreuses branches. Android unit/instrumented affectés par secrets Firebase manquants (B-003 connu). Migrations confirmées jusqu'à 0039_neutral_public_lead_assignment. PR #4 Flutter intacte. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » sans preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes et Android Release signés reproductibles. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests ; isolation tenant renforcée (migrations 0021+, PRs sécurité). Non vérifié E2E multi-agences complet. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères PostgreSQL, matching. Tests unitaires + API + Playwright sur branches. Persistance démontrée. Relances/Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code portfolio_router. Non vérifié E2E complet. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Architecture présente. Garde-fous à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Routers + isolation en cours. |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Code présent. Non vérifié bout-en-bout. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Migrations RLS jusqu'à 0039. Règles Firestore complexes + tests. PRs sécurité nombreuses. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft. Parité non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts avec stub. Secrets Firebase bloquants pour réel. Instrumented courts. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée (tests intégration CI). |
| Public leads / Neutral queue | Partiellement fonctionnel | Migrations 0038/0039 présentes. |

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

Statut : code + tests partiels, isolation multi-agences à confirmer par preuves reproductibles.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à 0039 sur main (0001 initial multi-tenant RLS → 0039 neutral lead assignment). Nombreux fichiers .py/.sql.
- Firestore : règles détaillées + firestore.test.js (emulator).
- Room Android : entities locales.
- Statut : migrations présentes et appliquées en CI (alembic upgrade head). Certification production-like (issue #74) en cours.

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows : monty-ci.yml (backend, frontend, android-unit, firestore), android-instrumented.yml, web-crm-validation.yml.
- Statut CI main : Monty CI success (dernier ~Dec 17). Android instrumented/unit impactés par secrets Firebase absents.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : pip-audit / npm audit / Dependabot. Aucune vulnérabilité inventée ici.

## 7. Branches et PRs

- Nombreuses PRs ouvertes (majoritairement draft, centaines de branches docs/all-hands, verify, agent/*).
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. 
- PR #167 (ce cycle précédent) ouverte en draft pour mise à jour progress.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : unittest sur CI (verts, centaines de tests).
- Frontend : lint/typecheck/build verts.
- Firestore rules : tests emulator verts.
- Android unit : verts avec stub CI. 
- Playwright E2E : verts sur branches concernées.
- Manquants : charge, sécurité multi-agences exhaustifs, restauration backups, Flutter, non-régression complète, Android release signé.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase + tenant context) — renforcements continus.
2. Stripe webhooks (signature, idempotence).
3. Secrets / config production / Supabase.
4. Échecs CI Android liés aux secrets Firebase (B-003).
5. Preuves de non-régression et restauration incomplètes.
6. Dépendances.
7. Protection données IA.
8. Conflits potentiels PR #4.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (secrets Android, instrumented).
4. Corriger bugs ouverts avec tests reproductibles.
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre à chaque cycle.
9. Surveiller PR #4 sans fusion.

## 11. Historique des notes

- **2027-01-02 12:06 (ce cycle)** : Audit actualisé. SHA main `03c5933`. Migrations à 0039 confirmées. CI main success sur Monty CI. Activité docs intensive. PR #4 intacte. Comparaison aux cycles précédents : progression documentaire et sécurité sur branches, main stable. Document mis à jour. Aucune modification métier.
- **2026-12-11** : Audit précédent (SHA alors `44a1286`).
- Cycles all-hands 00-xxx continus en décembre 2026 / janvier 2027.
- Comparaison : Main stable, audits continus, Flutter préservée. Aucun 100 % déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
