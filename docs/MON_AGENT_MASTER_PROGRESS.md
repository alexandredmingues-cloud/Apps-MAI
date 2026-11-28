# MON-AGENT MASTER PROGRESS

**Document de pilotage centralisé**  
**Dernière mise à jour** : 2026-11-28 21:10 UTC  
**Branche de référence analysée** : `main` (commit `341a4816e8fde1bc9e481758b6adf59f0b288ddd`)  
**Auditeur** : Grok 4.7 (audit autonome)

> Ce document est maintenu de manière continue. Chaque audit est comparé au précédent.  
> Aucune fonctionnalité n'est considérée opérationnelle sans preuve de tests et de fonctionnement réel.

## 1. État réel du projet

MON-AGENT (ex-Monty Immobilier) est une plateforme immobilière multi-pays (France active, Portugal préparé) composée de :

- **Application Android** (`app/`) : Kotlin + Jetpack Compose, Room, Firebase Auth/Firestore/App Check, Google Sign-In, services DVF, urbanisme, IA Firebase, espaces Conseiller / Vendeur / Acquéreur.
- **Backend SaaS** (`monty-saas/backend/`) : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0012 sur main), Redis, Stripe, stockage objet, AI multi-fournisseurs.
- **Frontend Web** (`monty-saas/frontend/`) : Next.js 15 + React 19, i18n, espace pro + portail public.
- **Flutter** : migration préparée sur branche `migration/flutter-multiplatform-2026-11` (PR #4 **brouillon ouvert**, à conserver non fusionnée).

**Statut global** : Prototype avancé / pré-production. Nombreuses PRs ouvertes de durcissement. CI sur `main` masque les erreurs de lint (`|| true`). Isolation multi-agences et persistance CRM partiellement implémentées mais non pleinement vérifiées en conditions réelles.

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
| Paiements | Stripe Checkout + Webhooks (abonnements, RNIC, Pack Vendeur) | Partiellement fonctionnelle | Code et tests présents, durcissement en cours (PR #5) |
| Multi-agences | Isolation RLS PostgreSQL + règles Firestore | Partiellement fonctionnelle | Migrations 0001+, FORCE RLS en branches de fix, non entièrement audité en prod |
| Mobile | Parité métier Android (Kotlin) | Partiellement fonctionnelle | Application Compose complète, tests unitaires JVM |
| Mobile | Flutter Android/iOS/Web | Absente (squelette) | PR #4 brouillon : squelette + CI Flutter, pas de portage métier |
| Web | Espace pro SaaS + portail public | Partiellement fonctionnelle | Next.js, typecheck/build OK en CI, lint masqué |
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

**PostgreSQL (Alembic)** : 0001 à 0012 sur `main`.  
Branches de fix contiennent jusqu'à 0018 (unicité versions Android, RLS supplémentaires, etc.).

**Firestore** : collections `properties`, `seller_dossiers`, etc. Règles dans `firestore.rules` (963 lignes). Tests dans `firestore.test.js`.

**Room (Android)** : `MontyLocalDatabase`, `AcquereurEntity`, etc.

## 5. Interfaces & Workflows

- **CI** : `.github/workflows/monty-ci.yml` (backend tests, frontend typecheck/build + lint masqué, Android unit tests).  
  Déclenché uniquement sur `main`/`develop` et PRs vers eux.  
  **Problème connu** : `npm run lint || true` (interdit par la mission).
- Nombreux workflows sur branches de fix (CI verte signalée dans descriptions de PR #5).
- Pas de workflow Flutter sur `main` (présent sur branche de migration).

## 6. Dépendances

- **Backend** : FastAPI 0.115.6, SQLAlchemy 2.0.36, Stripe 11.4.1, etc. (voir `requirements.txt`).
- **Frontend** : Next.js 15.5+, React 19, Tailwind 3.4.
- **Android** : Jetpack Compose, Firebase, Room.
- Vulnérabilités : non auditées complètement dans cette passe (à faire avec `npm audit`, Dependabot ou equivalent).

## 7. Branches & Pull Requests

**Branches actives** (extrait) :
- `main`
- `migration/flutter-multiplatform-2026-11` (PR #4 — **à conserver ouverte, brouillon, non fusionnée**)
- `fix/step2-production-hardening-2026-11-27` (PR #5 — durcissement sécurité, paiements, stockage)
- Nombreuses branches `fix/*`, `docs/*`, `audit/*`, `automation/grok-code-audit` (PR #6)

**PRs ouvertes** :
1. Stabiliser CI (non draft)
2. Identité MON-AGENT + benchmark
3. Fix Supabase pooler (draft)
4. Migration Flutter (draft) — **priorité de conservation**
5. Durcissement sécurité/paiements (draft)
6. Grok code audit automation (draft)

## 8. Tests & Résultats

- Backend : `python -m unittest discover` — présence de nombreux fichiers de tests.
- Frontend : typecheck + build OK, lint non bloquant.
- Android : `gradle :app:testDebugUnitTest`.
- Firestore : `firestore.test.js` avec émulateur.
- Aucun test E2E, de charge, ou de restauration de sauvegarde documenté comme réussi sur `main`.
- CI sur branches de fix signalée verte dans les descriptions de PR, mais non re-vérifiée ici.

## 9. Modules Flutter & Kotlin

- **Kotlin** : conservé intégralement (espaces advisor, buyer, seller, saas, finance, security, data services).
- **Flutter** : squelette uniquement sur branche dédiée. Pas de remplacement fonctionnel démontré.

## 10. Bugs ouverts / Risques prioritaires

1. **CI lint masqué** (`|| true`) — correction prioritaire.
2. Isolation multi-agences : FORCE RLS et rôles PostgreSQL runtime non pleinement validés en production.
3. Persistance CRM : mode "Démo locale · non persistée" mentionné ; vérifier la bascule réelle.
4. Stockage objet et distribution APK : durcissement en cours (PR #5), pas de validation bout-en-bout contre bucket réel.
5. Secrets et configuration production (DATABASE_URL, Stripe, Firebase, etc.) non présents dans le dépôt (correct), mais setup réel non vérifié.
6. Package Android source (`com.example`) vs `applicationId` (`com.aistudio.montyimmo.kxmpzq`) — à clarifier.

## 11. Correctifs réalisés (historique)

- Sur branches de fix : durcissement sessions, RLS, Stripe webhooks, stockage objet, unicité versions APK, etc. (détaillé dans PR #5).
- Aucun merge sur `main` depuis les dernières évolutions majeures selon les descriptions.

## 12. Résultats CI

- Workflow principal sur `main` : lint non bloquant.
- Branches de hardening : plusieurs runs signalés réussis (backend, frontend, Firestore, Android), certains jobs Android annulés par commits suivants.

## 13. Risques de sécurité

- Règles Firestore et RLS PostgreSQL critiques pour l'isolation multi-agences.
- Webhooks Stripe : vérification de signature et montants à confirmer.
- Clés Firebase dans APK (naturellement publiques) — restriction recommandée.
- Pas de secrets exposés dans le dépôt (vérifié sommairement).

## 14. Prochaines priorités (ordre de la mission)

1. Corriger le lint CI (supprimer `|| true`, rendre ESLint bloquant et reproductible).
2. Auditer et renforcer l'isolation multi-agences (RLS + tests).
3. Vérifier la persistance réelle du CRM.
4. Finaliser et documenter les tests Android Release.
5. Auditer dépendances vulnérables.
6. Créer des tests de non-régression et multi-agences.
7. Mettre à jour ce document après chaque correction.

## 15. Historique des notes

- **2026-11-28** : Audit initial complet sur `main`. Création de ce document. Identification du masquage de lint comme priorité #1. Confirmation que PR #4 Flutter doit rester ouverte et brouillon.

---

*Document généré et maintenu dans le cadre de la mission autonome permanente MON-AGENT.*
