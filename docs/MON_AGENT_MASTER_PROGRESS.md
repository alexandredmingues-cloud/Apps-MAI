# MON-AGENT — Registre de Pilotage Central

**Date de création :** 2026-11-30  
**Dernière mise à jour :** 2026-11-30 14:15 CET  
**Commit de référence (main) :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd`  
**Branche de travail courante :** `docs/master-progress-update-grok-2026-11-30-v2`  
**Auteur :** Agent autonome senior (Grok)  
**Principe :** Code présent ≠ fonctionnalité opérationnelle et testée. Aucune réussite simulée. Aucune fusion. PR #4 Flutter reste ouverte, draft, non fusionnée.

---

## 1. État réel du projet (synthèse factuelle)

Plateforme immobilière multi-agences, multi-pays (France prioritaire, Portugal isolé & prêt), écosystème tri-plateforme + migration Flutter en cours.

| Couche | Technologie | Emplacement | Statut observé | Preuve |
|--------|-------------|-------------|----------------|--------|
| Mobile Android | Kotlin + Jetpack Compose + Room + Firestore + App Check + Firebase AI Logic | `app/` | Code riche et étendu (MainActivity ~32k lignes, ViewModels, services DVF, urbanisme, CRM, vendeur, acquéreur). | Code source présent. Non exécuté end-to-end en runtime dans cet audit. |
| Backend SaaS | FastAPI + SQLAlchemy + Alembic + PostgreSQL 16 + RLS + Redis/ARQ + Stripe | `monty-saas/backend/` | Architecture multi-tenant, migrations 0001–0012, routers nombreux. | Code + tests unitaires présents. Isolation RLS runtime non prouvée ici. |
| Frontend Web | Next.js 15 + React 19 + TypeScript | `monty-saas/frontend/` | Pages cockpit, annonces, copropriétés, mon-compte, simulateurs. | Code présent. Lint masqué en CI. |
| Firebase | Firestore Rules + tests émulateur | `firestore.rules`, `firestore.test.js` | Règles détaillées (multi-agence, claims staff/advisor, blocage écriture client PAID). | Règles + tests présents. |
| CI | GitHub Actions | `.github/workflows/monty-ci.yml` | Backend unittest + Android unit tests + frontend typecheck/build. **Lint masqué par `|| true`.** | Workflow lu. |
| Flutter | Migration multiplateforme | Branches `migration/flutter-multiplatform-2026-11` (PR #4), `agent/flutter-multiplatform` (PR #27) | Squelette + CRM de base. Parité métier incomplète. | PR #4 draft ouverte. |

**Aucun déploiement production effectué. Aucune donnée utilisateur réelle modifiée.**

---

## 2. Inventaire des branches et PR (état au 2026-11-30)

**Branches actives notables (extrait) :**
- `main` (référence)
- Nombreuses `agent/*`, `fix/*`, `docs/*`, `audit/*`, `security/*`, `integration/*`

**PR ouvertes importantes (la plupart draft) :**
- **#4** — feat(mobile): migration Flutter multiplateforme — **draft, ouverte, à conserver ainsi (ne pas fusionner)**
- #23, #24, #25, #26, #27, #30, #36, #40, #50, #51, #52 … (sécurité RLS, backend migrations, CRM, QA, Flutter consolidé, audits)

Aucune fusion, aucune suppression de branche, aucun push sur main.

---

## 3. Migrations PostgreSQL / Alembic

Présentes dans `monty-saas/backend/alembic/versions/` :
- 0001 initial multi-tenant RLS
- 0002 dual audience news hub
- 0003 multi-country jurisdiction
- 0004 CRM marketplace sync
- 0005 DVF cache
- 0006 authorized listing feeds
- 0007 dedup & kill switch
- 0008 portfolio pipeline & public leads
- 0009 notaries RNIC interconnections
- 0010 Monty AI & mobile releases
- 0011 Monty Price Index
- 0012 v3 orchestrator & seller orders

**Statut :** code et SQL présents. Application sur base vierge et tests d’isolation multi-agences non rejoués dans cet audit (nécessite environnement DB de test dédié).

---

## 4. API et routes principales (`/api/v1`)

Routers : news, crm, marketplace, billing, legal_agents, portfolio, notaries_rnic, interconnect, monty_ai, mobile_releases, price_index + router principal (auth, health, team, firebase-exchange, etc.).

**Statut :** code structuré (RBAC, rate limiting, JWT, Stripe signature, sanitizers). Non vérifié en runtime d’intégration complète.

---

## 5. Tests

- Backend : ~18 fichiers de tests dans `monty-saas/backend/tests/` (phase1, CRM, DVF, AI, security, RNIC, etc.).
- Firestore : `firestore.test.js` + commande npm test (émulateur).
- Android : `gradle :app:testDebugUnitTest` dans CI.
- Frontend : typecheck + build ; **lint masqué**.

**Résultats CI réels non rejoués ici.** Aucun résultat inventé. Nombreux runs CI en échec sur les PR ouvertes (selon historique GitHub Actions).

---

## 6. Risques et défauts prioritaires observés

1. **CI masque les erreurs ESLint** (`npm run lint || true` dans `.github/workflows/monty-ci.yml`) — violation explicite des règles. À corriger en priorité.
2. Isolation multi-agences (RLS PostgreSQL + rules Firestore) — code présent, preuve runtime inter-agences non démontrée dans cet audit.
3. Webhooks Stripe et flux paiement vendeur — code de vérification présent ; intégration live non vérifiée.
4. Convergence Android ↔ SaaS (firebase-exchange, claims) — code présent, fail-closed sur élévation de rôle.
5. **PR #4 Flutter doit rester ouverte, en brouillon et non fusionnée.**
6. Dépendances : à scanner pour vulnérabilités (non exécuté ici).
7. Configuration production (secrets, App Check, restriction clés Firebase) documentée mais non vérifiée en environnement réel.
8. Plusieurs audits précédents (QA, backend, Flutter, sécurité) signalent des P0/P1 (endpoint firebase-exchange, migrations Alembic, tests non hermétiques, etc.).

---

## 7. Fonctionnalités (statut initial — non vérifié = non déclaré opérationnel)

| Domaine | Statut | Notes |
|---------|--------|-------|
| CRM contacts / tâches / relances | Code présent (Android + backend) | Non vérifié |
| Matching acquéreurs / biens | Code déterministe présent | Non vérifié |
| Estimation DVF / délai de vente | Code Android + domain Python | Non vérifié live |
| Urbanisme / cadastre / BAN | Services présents | Non vérifié |
| Mandats / espace vendeur / documents | Code présent | Non vérifié |
| IA multi-fournisseurs / chatbot | Code présent | Non vérifié |
| Stripe Checkout & Webhooks | Code présent | Non vérifié live |
| Multi-agences isolation | Règles + RLS code | Preuve runtime absente |
| Flutter parité métier | Partielle (CRM base) | PR #4 draft |

---

## 8. Correctifs réalisés dans cette session

- Création / mise à jour de ce registre de pilotage.
- Aucune modification de code applicatif, aucune fusion, aucun déploiement.

---

## 9. Prochaines priorités (ordre strict)

1. Corriger le masquage ESLint dans CI (`|| true` → échec réel) + documenter le résultat.
2. Auditer et documenter les échecs CI actuels sur main / PRs prioritaires.
3. Vérifier migrations Alembic sur base vierge (si environnement disponible).
4. Continuer l’inventaire détaillé des fonctionnalités et des tests.
5. Préparer correctifs isolés sur branches dédiées (sécurité, CI, tests).

---

## 10. Historique des notes

- 2026-11-30 : Initialisation / mise à jour du registre par agent autonome. Audit basé sur clone main + exploration GitHub. PR #4 préservée. Aucun secret exposé.

---

**Rappel des règles absolues respectées :** pas de suppression de fonctionnalité, pas de maquette, pas de réussite simulée, pas de neutralisation de test, pas de masquage d’erreur, pas de fusion, pas de déploiement, pas de suppression de branche/données, pas d’exposition de secrets, pas de modification de données réelles.
