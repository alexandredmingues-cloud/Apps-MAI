# MON-AGENT MASTER PROGRESS

**Document de pilotage centralisé**  
**Dernière mise à jour** : 2026-11-28 23:07 CET  
**Branche de référence analysée** : `main` (commit `341a4816e8fde1bc9e481758b6adf59f0b288ddd`) + branches de fix actives  
**Auditeur** : Grok 4.7 (audit autonome continu)

> Ce document est maintenu de manière continue. Chaque audit est comparé au précédent.  
> Aucune fonctionnalité n'est considérée opérationnelle sans preuve de tests et de fonctionnement réel.

## Comparaison avec l'audit précédent (21:10 UTC)

- L'audit initial a correctement identifié le masquage du lint (`|| true`) sur main.
- Une branche `fix/ci-eslint-strict-2026-11-28` existe déjà avec un workflow CI étendu (PostgreSQL service, migrations, backup/restore smoke, ESLint strict via install à la volée, Firestore tests, Android release build).
- Nombreuses branches de durcissement (RLS signé, Stripe, Postgres roles, etc.) et PRs draft.
- PR #4 Flutter reste ouverte, en brouillon, non fusionnée (confirmé).
- Issue #7 ouverte pour échec CI sur une branche de fix.

## 1. État réel du projet

MON-AGENT (ex-Monty Immobilier) est une plateforme immobilière multi-pays (France active, Portugal préparé) composée de :

- **Application Android** (`app/`) : Kotlin + Jetpack Compose, Room, Firebase Auth/Firestore/App Check, Google Sign-In, services DVF, urbanisme, IA Firebase, espaces Conseiller / Vendeur / Acquéreur.
- **Backend SaaS** (`monty-saas/backend/`) : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0012 sur main ; jusqu'à 0021+ sur branches), Redis, Stripe, stockage objet, AI multi-fournisseurs.
- **Frontend Web** (`monty-saas/frontend/`) : Next.js 15 + React 19, i18n, espace pro + portail public.
- **Flutter** : migration préparée sur branche `migration/flutter-multiplatform-2026-11` (PR #4 **brouillon ouvert**, à conserver non fusionnée).

**Statut global** : Prototype avancé / pré-production. Durcissement intensif en cours sur branches dédiées. CI sur `main` encore avec lint masqué. Isolation multi-agences renforcée sur branches (RLS signé, FORCE RLS) mais non mergée.

## 2. Inventaire des fonctionnalités

| Domaine | Fonctionnalité | Statut | Preuves / Notes |
|---------|----------------|--------|-----------------|
| Auth | Google Sign-In + Firebase Auth + échange JWT SaaS | Partiellement fonctionnelle | Code présent (Android + backend), tests unitaires backend limités, non vérifié E2E |
| Auth | Claims custom `staff` / `advisor` | Partiellement fonctionnelle | Règles Firestore + documentation, tests firestore.test.js |
| CRM | Contacts, acquéreurs, vendeurs, Kanban | Partiellement fonctionnelle | Room local + Firestore + modèles SaaS, pas de preuve de persistance multi-agences complète |
| CRM | Historique échanges, relances, visites, offres | Partiellement fonctionnelle / Non vérifiée | Modèles et UI présents, logique métier dans ViewModels |
| Immobilier | Estimation DVF, DPE, cadastre, urbanisme | Partiellement fonctionnelle | Services Android + backend (DVF cache, ADEME), Open Data connectés |
| Immobilier | Mandats, espace vendeur/acquéreur, documents | Partiellement fonctionnelle | UI et modèles présents, paiement Stripe pour Pack Vendeur |
| IA | Copilote, chatbot, scoring, multi-fournisseurs | Partiellement fonctionnelle | MontyAiService Android + backend AI router, cache, garde-fous documentés |
| Paiements | Stripe Checkout + Webhooks (abonnements, RNIC, Pack Vendeur) | Partiellement fonctionnelle | Code et tests présents, durcissement en cours (PR #5 et branches Stripe) |
| Multi-agences | Isolation RLS PostgreSQL + règles Firestore | Partiellement fonctionnelle | Migrations 0001+, FORCE RLS et contexte signé HMAC sur branches (PR #11), non mergé |
| Mobile | Parité métier Android (Kotlin) | Partiellement fonctionnelle | Application Compose complète, tests unitaires JVM |
| Mobile | Flutter Android/iOS/Web | Absente (squelette) | PR #4 brouillon : squelette + CI Flutter, pas de portage métier |
| Web | Espace pro SaaS + portail public | Partiellement fonctionnelle | Next.js, typecheck/build OK en CI, lint strict sur branche fix |
| Sécurité | App Check, RLS, rate limiting, anti-SSRF | Partiellement fonctionnelle | Documenté, implémenté partiellement, audits en cours |

**Légende** : Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

## 3. API et routes principales (Backend FastAPI)

Préfixe `/api/v1/` :

- auth / firebase-exchange
- crm (contacts, acquéreurs, etc.)
- billing (Stripe checkout, webhook)
- marketplace / listings
- portfolio
- notaries_rnic
- monty_ai
- mobile_releases (APK)
- news
- price_index
- legal_agents
- interconnect

Toutes les routes sont présentes dans le code. Couverture de tests unitaires partielle (dossier `tests/`).

## 4. Modèles de données & Migrations

**PostgreSQL (Alembic)** : 0001 à 0012 sur `main`. Branches de fix contiennent jusqu'à 0021 (contexte RLS signé, etc.).

**Firestore** : collections `properties`, `seller_dossiers`, etc. Règles dans `firestore.rules` (963 lignes). Tests dans `firestore.test.js`.

**Room (Android)** : `MontyLocalDatabase`, `AcquereurEntity`, etc.

## 5. Interfaces & Workflows

- **CI main** : `.github/workflows/monty-ci.yml` (backend tests, frontend typecheck/build + lint masqué `|| true`, Android unit tests). Déclenché uniquement sur main/develop.
- **CI branches fix** : workflow étendu sur `fix/ci-eslint-strict-2026-11-28` avec Postgres, migrations, backup/restore, ESLint strict, Firestore emulator, Android assembleRelease.
- Pas de workflow Flutter sur `main` (présent sur branche de migration).

## 6. Dépendances

- **Backend** : FastAPI 0.115.6, SQLAlchemy 2.0.36, Stripe 11.4.1, etc.
- **Frontend** : Next.js 15.5+, React 19, Tailwind 3.4.
- **Android** : Jetpack Compose, Firebase, Room.
- Vulnérabilités : non auditiées complètement (recommandé : npm audit, pip-audit, Dependabot).

## 7. Branches & Pull Requests

**PRs ouvertes** (au 28/11/2026 23:00 CET) :
- #1 Stabiliser CI (non draft)
- #2 Identité MON-AGENT (non draft)
- #3 Fix Supabase pooler (draft)
- #4 Migration Flutter (draft) — **à conserver ouverte et non fusionnée**
- #5 Durcissement sécurité/paiements (draft)
- #6 Grok code audit automation (draft)
- #11 RLS contexte signé HMAC (draft)

Nombreuses branches `fix/*`, `docs/*`, `audit/*`.

## 8. Tests & Résultats

- Backend : unittest / pytest sur branches.
- Frontend : typecheck + build OK, lint strict sur branche dédiée.
- Android : unit tests + assembleRelease sur CI étendue.
- Firestore : émulateur.
- Backup/restore smoke présent sur CI étendue.
- Aucun test E2E ou de charge documenté comme réussi de manière reproductible sur main.

## 9. Modules Flutter & Kotlin

- **Kotlin** : conservé intégralement.
- **Flutter** : squelette uniquement sur branche dédiée. Pas de remplacement fonctionnel démontré.

## 10. Bugs ouverts / Risques prioritaires

1. **CI lint masqué** sur main (`|| true`) — correction déjà préparée sur branche.
2. Isolation multi-agences : contexte RLS signé prêt (PR #11) mais non mergé ; secret RLS_CONTEXT_SECRET à provisionner.
3. Persistance CRM : mode démo locale à clarifier vs persistance réelle.
4. Stockage objet et distribution APK : durcissement en cours, validation bucket réel manquante.
5. Issue #7 : échec CI sur branche de fix (backend + firestore).
6. Package Android source (`com.example`) vs applicationId — à clarifier.

## 11. Correctifs réalisés (historique)

- Durcissement sessions, RLS, Stripe webhooks, stockage objet, unicité versions APK, contexte RLS signé, etc. (branches et PR #5/#11).
- Aucun merge sur main des correctifs majeurs.

## 12. Résultats CI

- Main : lint non bloquant.
- Branches : CI étendue présente ; certains runs en échec ou annulés (issue #7).

## 13. Risques de sécurité

- RLS et règles Firestore critiques pour isolation.
- Webhooks Stripe : vérification signature et montants à confirmer en recette.
- Clés Firebase dans APK — restriction recommandée.
- Pas de secrets exposés dans le dépôt.

## 14. Prochaines priorités (ordre de la mission)

1. Rendre le lint bloquant sur main (merge sélectif de la branche CI stricte après validation).
2. Auditer et renforcer l'isolation multi-agences (RLS signé + tests négatifs).
3. Vérifier la persistance réelle du CRM.
4. Finaliser tests Android Release.
5. Auditer dépendances vulnérables.
6. Créer tests de non-régression et multi-agences.
7. Mettre à jour ce document après chaque correction.

## 15. Historique des notes

- **2026-11-28 21:10 UTC** : Audit initial complet sur main. Création du document. Priorité lint.
- **2026-11-28 23:07 CET** : Audit de suivi. Confirmation de l'activité sur branches de fix. Mise à jour comparative. PR #4 toujours ouverte et brouillon. Issue #7 notée.

---

*Document généré et maintenu dans le cadre de la mission autonome permanente MON-AGENT.*
