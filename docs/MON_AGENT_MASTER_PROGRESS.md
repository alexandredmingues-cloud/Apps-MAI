# MON-AGENT MASTER PROGRESS

**Date de l'audit :** 2026-12-02  
**Branche de référence :** main @ 2b982ecc70a1844a4eb93dfc57726e9de31bc4ea  
**Auditeur :** Grok (agent autonome)  
**Statut global :** En audit continu — produit non déclaré commercialisable (preuves insuffisantes)

## 1. État réel du projet

### Architecture
- **Android Kotlin** : Présent sur main. Jetpack Compose, Room, Firebase Auth/Firestore/App Check, services DVF, IA, CRM agences, vendeur, etc. Fonctionnalités nombreuses mais non entièrement vérifiées en runtime.
- **Backend SaaS FastAPI** : Présent (`monty-saas/backend/`). PostgreSQL 16 + RLS (migrations 0001 à au moins 0010+), Redis/ARQ, Stripe, multi-fournisseurs IA, CRM, portfolio, price index, etc.
- **Frontend Web Next.js** : Présent (`monty-saas/frontend/`). Next.js 15+, React 19, CRM cockpit, i18n.
- **Flutter** : **Absent de main**. Uniquement dans PR #4 (draft, ouverte, non fusionnée) et PRs empilées (#27, #51). Socle de migration, parité métier incomplète.
- **Firebase** : Conservé (règles Firestore, App Check). Plan de migration vers Supabase en PR #59 (draft).

### Branches et PRs notables
- PR #4 : Flutter multiplateforme — **ouverte, draft, non fusionnée** (règle absolue respectée).
- PR #64 : Complétion CRM web — ouverte, draft.
- Nombreuses branches d'audit `docs/master-progress-*` et `agent/*`.
- CI principale : `.github/workflows/monty-ci.yml` (backend tests, Firestore rules, frontend typecheck/lint/build, Android unit tests).

## 2. Fonctionnalités vérifiées (sur main)

| Domaine              | Statut                  | Preuves |
|----------------------|-------------------------|---------|
| Backend unit tests   | Partiellement fonctionnel | CI monty-ci.yml exécute `unittest discover` |
| Firestore rules      | Partiellement fonctionnel | `npm test` avec émulateur |
| Frontend build       | Partiellement fonctionnel | typecheck + lint + build en CI |
| Android compile/unit | Partiellement fonctionnel | Gradle testDebugUnitTest |
| CRM web persistance  | En cours (PR #64)      | Tests E2E Playwright mentionnés dans PRs |
| Isolation multi-agences | En cours de durcissement | Plusieurs PRs de correctifs RLS/tenant |
| Flutter parité       | Absente sur main       | PR #4 draft uniquement |

## 3. Fonctionnalités manquantes / non vérifiées

- Parité complète Flutter vs Kotlin.
- Tests E2E Android/iOS physiques.
- Validation production Supabase/Vercel/Render (pas de déploiement effectué).
- Audit complet des dépendances vulnérables (npm audit, etc.).
- Tests de charge et de restauration sauvegardes.
- Signature release Android/iOS.
- Chatbot contextuel multi-fournisseurs pleinement testé.

## 4. Bugs ouverts / risques

- Isolation tenant : plusieurs correctifs en PR draft (ex. #63).
- Lint frontend : historique de `|| true` (à vérifier et supprimer).
- Firebase vs Supabase : coexistence, migration non finalisée.
- Pas de code scanning alerts (aucun scan trouvé).
- Nombreux PRs draft non fusionnés : risque de divergence.

## 5. Correctifs réalisés (historiques)

Voir PRs fusionnées (ex. #72 ARQ restart, #68 CRM 403). Main à jour jusqu'à merge #40.

## 6. Tests exécutés

- CI monty-ci.yml sur main : à confirmer via GitHub Actions (dernier run non listé ici).
- Tests locaux non exécutés dans cet environnement (pas de Postgres/Android SDK complet).

## 7. Résultats CI

À mettre à jour après vérification des runs GitHub Actions.

## 8. PR et branches

- PR #4 : **ouverte, draft, non fusionnée**.
- Autres drafts nombreuses.

## 9. Risques de sécurité

- Isolation multi-agences : en durcissement.
- Secrets : `.env.example` présent, google-services.json gitignored.
- Stripe webhooks : à auditer.
- Firebase rules : tests présents, à relire.

## 10. Prochaines priorités

1. Vérifier et corriger les échecs CI sur main et PRs actives.
2. Créer/maintenir ce registre et le synchroniser.
3. Auditer et sécuriser isolation multi-agences (RLS + filtres explicites).
4. Finaliser tests Android release.
5. Audit vulnérabilités dépendances.
6. Progresser sur CRM sans casser l'existant.
7. Documenter blocages (secrets, accès externes).

## 11. Historique des notes

- 2026-12-02 : Création initiale du registre par Grok. Audit structurel sur main. Flutter absent de main. PR #4 confirmée draft ouverte.

**Comparaison à l'audit précédent :** Premier registre centralisé sur cette branche. À comparer aux branches docs/* existantes.

---

*Document vivant. Ne déclare jamais 100 % sans preuves reproductibles. Respect strict des règles : pas de merge, pas de déploiement, pas de suppression.*
