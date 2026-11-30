# MON-AGENT MASTER PROGRESS

**Date de l'audit :** 2026-11-30 09:07 CET  
**SHA de base (main) :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd`  
**Branche de travail :** `docs/master-progress-init-grok-2026-11-30`  
**Statut global :** En audit initial – nombreux travaux en branches/PRs draft non intégrés. CI majoritairement en échec sur les PRs.

## État réel du projet

Plateforme immobilière multi-pays (FR active, PT isolé) tri-plateforme :
- **Android (app/)** : Kotlin + Jetpack Compose, Room, Firebase Auth/Firestore/App Check/AI Logic. Fonctionnalités CRM, estimation DVF, cartographie, espaces conseiller/vendeur/acheteur présentes dans le code. Tests unitaires JVM présents. **Non vérifié en runtime complet** (pas d'APK release signé cryptographiquement validé de manière fiable).
- **Backend SaaS (monty-saas/backend/)** : FastAPI + PostgreSQL 16 + RLS (migrations 0001 à 0012+ visibles), Redis, Stripe, stockage objet. Isolation multi-agence via RLS en cours de durcissement (plusieurs PRs sécurité ouvertes).
- **Frontend Web (monty-saas/frontend/)** : Next.js 15 + React 19, i18n. Typecheck + build dans CI ; lint masqué par `|| true` (violation des règles).
- **Flutter** : Migration préparée dans PR #4 (draft, ouverte, non fusionnée – à conserver ainsi). Squelette + CI Flutter verte sur certaines runs. Parité métier non démontrée.

**Aucune déclaration de 100 %.** Beaucoup de fonctionnalités existent en code mais ne sont pas prouvées opérationnelles de bout en bout.

## Fonctionnalités vérifiées (existence de code + docs)

| Domaine | Statut | Notes |
|---------|--------|-------|
| CRM Contacts / Acquéreurs / Vendeurs | Partiellement fonctionnelle (Android + backend) | Modèles, repos, UI Compose présents. Persistance PostgreSQL en cours de fiabilisation (PR #25). |
| Matching acquéreurs/biens | Présent (déterministe) | À fiabiliser (PR #25). |
| Estimation DVF | Partielle / défectueuse | Cache mémoire vs PostgreSQL non consommé correctement (Issue #46). |
| Kanban / Pipeline | Présent en migrations | Non vérifié E2E. |
| IA multi-fournisseurs / Chatbot | Partiel | Audit en cours (PR #36). Firebase AI + backend. |
| Stripe / Webhooks | Présent | À auditer (plusieurs PRs). |
| Isolation multi-agences RLS | En durcissement | PRs #11, #12, #23, #24, etc. Contexte signé critique. |
| Documents / Coffre vendeur | Local Android + S3 prévu | Pas de stockage multi-poste complet. |
| Flutter Android/iOS/Web | Squelette + CI | PR #4 draft. Ne pas fusionner. |
| Tests unitaires backend/frontend/Android | Présents | CI en échec sur la plupart des PRs récentes. |

## Fonctionnalités manquantes ou non vérifiées

- Relances automatiques complètes.
- Gestion visites/offres E2E prouvée.
- DPE / diagnostics complets.
- Cadastre / urbanisme live fiable.
- Espace vendeur/acquéreur multi-plateforme paritaire.
- Chatbot contextuel avec mémoire contrôlée et réponses vérifiables.
- Tests E2E, de charge, de restauration backup.
- Vérification cryptographique réelle des APK (Issue #45).

## Bugs / Problèmes ouverts

- CI Monty CI — Tri-Platform Verification en échec sur de nombreuses PRs (voir Actions).
- `npm run lint || true` dans `.github/workflows/monty-ci.yml` (masque les erreurs – interdit).
- Estimation DVF non basée sur les données PostgreSQL persistées (Issue #46).
- Vérification signature APK non cryptographique (Issue #45).
- Nombreux PRs draft non intégrés (sécurité RLS, CRM, backend, QA).
- Issue #42 : Mission prioritaire de convergence (ne pas fusionner à l'aveugle).

## Correctifs réalisés (cette session)

- Création de ce registre initial.
- Audit de structure, branches, PRs, migrations, workflows.
- Aucune modification de code fonctionnel pour l'instant (priorité audit + documentation).

## Tests exécutés

- Aucun test lancé localement (environnement sandbox sans stack complète).
- Inspection des workflows CI et résultats publics (nombreux échecs).
- Lecture des docs PHASE_0_AUDIT.md, SECURITY.md, README.

## Résultats CI (snapshot)

- Workflow principal : `Monty CI — Tri-Platform Verification` (backend tests, frontend typecheck/lint/build, Android unit tests).
- Nombreux runs failed sur PRs récentes (ex. #23, #24, #25, #26, #36).
- Flutter CI plus verte sur PR #4 / #27.

## PR et branches

**PRs ouvertes majeures (toutes draft sauf exceptions) :**
- #4 : Flutter multiplatform (draft, conserver ouverte non fusionnée).
- #5, #11-#17, #20-#27, #36, #39, #40 : sécurité RLS, CRM, backend, QA, etc.
- #1 : Stabilisation CI / production readiness.

**Branches actives :** nombreuses `agent/*`, `fix/*`, `docs/master-progress-*`, `migration/flutter-multiplatform-2026-11`.

## Risques de sécurité

- Isolation multi-agence : RLS en cours de correction (GUCs forgeables remplacés par contexte signé dans branches).
- Stripe webhooks et validation paiements.
- Firebase rules / claims (staff, advisor).
- SSRF sur LLM locaux.
- Secrets : google-services.json gitignored (bon), mais clés publiques dans APK à restreindre.
- APK signature verification insuffisante.

## Prochaines priorités (ordre)

1. Corriger le masquage lint (`|| true`) dans CI + faire passer typecheck/lint strict.
2. Audit et correction des échecs CI sur les PRs prioritaires (backend migrations, RLS).
3. Fiabiliser estimation DVF (Issue #46).
4. Sécuriser vérification APK (Issue #45).
5. Continuer durcissement RLS / isolation multi-agences.
6. Maintenir PR #4 Flutter ouverte en draft.
7. Stratégie de tests reproductibles (unitaires + intégration PostgreSQL).
8. Mise à jour continue de ce registre.

## Historique des notes

- 2026-11-30 : Création initiale du registre après audit structurel complet. Aucune fusion, aucun déploiement. PR #4 préservée.

---

*Document maintenu par l'agent technique. Comparer systématiquement aux audits précédents. Ne jamais déclarer une fonctionnalité opérationnelle sans preuve de test.*
