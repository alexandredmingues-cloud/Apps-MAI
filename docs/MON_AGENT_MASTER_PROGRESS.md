# MON-AGENT — Registre de Pilotage Master Progress

**Date de l'audit :** 2026-11-30  
**SHA main de référence :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd`  
**Auditeur :** Agent technique senior (Grok)  
**Statut global :** Partiellement fonctionnel — nombreuses PRs d'audit ouvertes, CI verte partielle, fonctionnalités métier critiques non démontrées en production.

> Ce document est le registre central. Chaque audit suivant doit le comparer à la version précédente et mettre à jour les preuves.

---

## 1. État réel du projet

| Composant | Statut | Preuve / Limite |
|-----------|--------|-----------------|
| Android Kotlin (Jetpack Compose + Room + Firestore) | Présent et compilable | CI unit tests passent (Gradle). google-services.json absent du repo (gitignored). |
| Backend FastAPI + PostgreSQL + Alembic | Code présent, migrations 0001-0012 | CI actuelle ne démarre pas de Postgres service → tests majoritairement en mode mémoire. PRs ouvertes corrigent l'isolation et les migrations. |
| Frontend Next.js 15 / React 19 | Compilable | `npm run lint || true` dans le workflow CI (masquage interdit). |
| Flutter multiplateforme | En migration (PR #4) | **Doit rester ouverte, brouillon, non fusionnée.** Pas de sources Flutter sur main. |
| Multi-agences / RLS | Partiel | RLS définie, mais contournable par superuser. PRs récentes ajoutent filtres explicites `agency_id`. |
| CRM (contacts, acquéreurs, vendeurs) | Partiel | CRUD basique présent. Critères détaillés manquants (issue #55). Données fictives retirées dans certaines PRs. |
| Estimation / DVF | Partiel / simulé | Moteur existe mais n'utilise pas toujours le cache PostgreSQL réel (issue #46). |
| Stripe / Webhooks | Code présent | Non vérifié end-to-end en CI. |
| IA multi-fournisseurs | Code présent | Statut « Partiel » signalé dans audits. |
| Tests Android instrumentés | Partiels | Nouveaux tests dans PRs, nécessitent secrets Firebase. |

**Règle absolue respectée :** PR #4 Flutter reste ouverte en brouillon. Kotlin / Firebase / Firestore / Room conservés.

---

## 2. Fonctionnalités inventoriées

### 2.1 Backend API (routes principales)
- `/api/v1/health`
- Auth : `/auth/register`, `/auth/login`, `/auth/firebase-exchange`, `/auth/dev-session` (dev only)
- CRM : `/crm/*` (contacts, etc.)
- Portfolio, Price Index, Billing/Stripe, News, Notaries/RNIC, Marketplace, Interconnect, Mobile Releases, Monty AI

**Statut :** Code présent. Isolation multi-tenant et persistance PostgreSQL réelle à confirmer après merge des PRs de durcissement.

### 2.2 Android
- Auth (Google Sign-In + Firebase)
- CRM / Acquéreurs / Conseiller workspace
- Buyer portal
- Cartographie / Urbanisme / Cadastre
- IA locale + SaaS
- Room offline

**Statut :** Fonctionnel en debug local (non vérifié release signée faute de keystore).

### 2.3 Web
- Espace pro SaaS + portail public
- CRM cockpit (données démo retirées dans PRs)
- i18n fr/pt/en

**Statut :** Build OK. Lint masqué. Critères CRM incomplets.

---

## 3. CI et tests

Workflow principal : `.github/workflows/monty-ci.yml`

| Job | État actuel (main) | Problème |
|-----|----------------------|----------|
| Backend | Passe (unittest) | Pas de service PostgreSQL → mode mémoire. |
| Frontend | typecheck + build OK | `npm run lint || true` → **masquage interdit**. |
| Android | Unit tests OK | Pas de tests instrumentés systématiques sur main. |

Nombreux runs sur branches d'audit (Flutter, backend hardening, etc.).

---

## 4. Branches et PR ouvertes (extrait)

- **PR #4** : Flutter multiplateforme — **BROUILLON, NE PAS FUSIONNER**.
- PR #40, #50, #56, #54, #51, etc. : audits sécurité, migrations, CRM, Firebase, Android.
- Nombreuses branches `docs/master-progress-*` et `agent/*`.

---

## 5. Risques de sécurité prioritaires

1. **RLS contournable** par rôle superuser / BYPASSRLS (documenté, correctifs en PR).
2. **Lint masqué** (`|| true`) dans CI.
3. Vérification signature APK non cryptographique (issue #45).
4. Secrets Firebase / keystore absents du CI → builds release et auth réelle non testés.
5. Critères CRM non persistés (issue #55).
6. Estimation DVF pouvant utiliser des données synthétiques (issue #46).

---

## 6. Correctifs déjà réalisés (dans des PRs non fusionnées)

- Élargissement `alembic_version.version_num`.
- Filtres `agency_id` explicites en plus de RLS.
- Suppression de données démo présentées comme réelles.
- Garde fail-fast production (DATABASE_URL obligatoire).
- Tests instrumentés Android (skipped sans secrets).

---

## 7. Prochaines priorités (ordre)

1. Corriger le masquage lint CI (`|| true` → échec réel).
2. Ajouter service PostgreSQL dans le job backend CI.
3. Finaliser et documenter isolation multi-agences avec preuves.
4. Implémenter critères CRM acquéreur/vendeur (issue #55) avec tests.
5. Brancher estimation sur cache DVF PostgreSQL réel.
6. Vérification cryptographique APK.
7. Continuer parité Flutter sans fusionner #4.

---

## 8. Historique des notes

- **2026-11-30** : Création du registre. État basé sur main + PRs ouvertes. Aucune fonctionnalité déclarée 100 % sans preuve end-to-end.

---

*Document maintenu par les agents techniques. Ne jamais déclarer 100 % sans preuves reproductibles.*
