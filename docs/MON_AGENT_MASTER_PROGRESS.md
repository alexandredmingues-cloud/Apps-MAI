# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-09 11:05 CET  
**SHA main de référence :** `44a1286d020ec2e699366ec5687126d5311b35b8`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (conflits notés, mergeable_state: dirty), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à au moins 0029 sur main ; jusqu'à 0037 sur branche de stabilisation PR #81) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut : conflits avec main (mergeable_state: dirty).

**Évolution depuis audit précédent (2026-12-06 17:07 CET, SHA main alors 2b982ec) :** Main avancé à 44a1286 avec CI Monty CI verte (run 47930174121). Nouvelle PR #81 (draft) de stabilisation web empilée sur Coolify : correctifs RLS multi-agences, matching CRM, 3 parcours Playwright (12/12), 496 tests backend (488 OK), migrations base vierge 0037 (51 tables), dump/restore PostgreSQL OK. Nombreuses PRs draft ouvertes (~40). PR #4 Flutter intacte avec conflits. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » sur main. Preuves fortes sur branches de stabilisation (E2E multi-agences, persistance, restauration). Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Code + tests unitaires ; isolation tenant renforcée sur PRs. E2E multi-agences démontré sur PR #81. |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Critères persistés, matching corrigé. Playwright 12/12 sur #81 (bien → matching → visite → offre, recherche, isolation). Persistance documentaire OK. Kanban/relances automatiques non exhaustifs. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. Parcours E2E partiel sur #81. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | Feeds autorisés + RLS. |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature, idempotence, isolation à confirmer par tests reproductibles dédiés. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Multi-moteurs. IA locale testée sur #81 (qwen2.5, montants exacts). Mémoire/coûts à durcir. |
| DVF / Estimation / Price Index | Partiellement fonctionnel | Cache + services. Fiabilité estimation à valider. |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | Connecteur présent. |
| Cadastre / Urbanisme | Partiellement fonctionnel | Services présents. |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | Isolation tenant renforcée (PRs #63+). |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | Persistance coffre vérifiée sur #81. |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | Correctifs sur #81. Tests isolation OK. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft (conflits). Parité non démontrée. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts. Instrumented à finaliser. |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | Démontrée fortement sur #81 + branches précédentes. |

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

Statut : code présent, tests renforcés sur branches stabilisation. Isolation multi-agences améliorée.

## 4. Modèles de données & Migrations

- PostgreSQL : migrations jusqu'à ~0029 sur main ; 0037_public_client_tenant sur PR #81 (51 tables, preflight OK, dump/restore OK).
- Firestore : règles complexes + tests emulator.
- Room Android : entities locales.
- Statut : validées sur base vierge pour branches récentes. Certification production-like en cours (issue #74).

## 5. Interfaces & Workflows

- Android Compose UI (advisor, buyer, seller, auth, map, etc.).
- Next.js frontend (pro + public).
- Workflows : monty-ci.yml (verte sur main), web-crm-validation, android-instrumented, flutter-multiplatform, monty-audit.
- Statut CI main : verte. Android instrumented souvent rouge. Vercel quota limité.

## 6. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis, Stripe, OpenAI, etc.
- Frontend : Next 15.5+, React 19, Tailwind, ESLint.
- Android : Compose, Room, Firebase.
- À auditer : vulnérabilités (pip-audit, npm audit, Dependabot). Aucune inventée.

## 7. Branches et PRs

- ~40 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**. Conflits (dirty).
- Notables : #81 (stabilisation web + E2E + RLS + dump/restore, draft), #75 (Coolify prep), #64 (CRM), #63 (isolation), #77/#78 (identité UX/CI), etc.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : verts sur main et branches (jusqu'à 496 tests sur #81, 0 échec).
- Frontend : typecheck + lint + build verts.
- Firestore rules : verts.
- Android unit : verts. Instrumented : à surveiller.
- Playwright E2E : 12/12 sur #81 (parcours métier + isolation).
- Restauration : dump/restore OK sur #81 (51 tables).
- Manquants / partiels : tests de charge, Android release signé, Flutter parité, non-régression exhaustive sur main.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase + tenant) — renforcée mais à certifier sur main.
2. Stripe webhooks (signature, idempotence, isolation).
3. Secrets / config production / Supabase RLS.
4. Échecs CI Android instrumented.
5. Conflits PR #4 Flutter.
6. Dépendances vulnérables potentielles.
7. Protection données IA / mémoire / coûts.
8. Grants CI (issue #74).

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences et Stripe.
3. Stabiliser CI (Android instrumented, branches d'intégration).
4. Intégrer preuves de #81 de manière réversible (sans fusion automatique).
5. Corriger bugs avec tests reproductibles.
6. Compléter tests (charge, release Android, Flutter, restauration).
7. Améliorer CRM et immobilier.
8. Recherche open-source si bénéfice réel.
9. Maintenir ce registre.
10. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-09 11:05 (ce cycle)** : Audit actualisé. Main à 44a1286, CI verte. PR #81 apporte preuves solides (496 tests, 12 Playwright, migrations 0037, dump/restore). PR #4 intacte avec conflits. Comparaison à 2026-12-06. Document mis à jour. Aucune modification métier.
- **2026-12-06 17:07** : Audit précédent. Migrations 0029, CI verte.
- Cycles antérieurs : progression continue sur branches, main stable. Flutter #4 préservée. Aucun 100 % déclaré.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
