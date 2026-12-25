# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-25 12:10 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée, aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL + RLS (migrations avancées, tête main ~0039+, branches jusqu'à 0042) + Redis + Stripe + Monty AI Core multi-moteurs + DPE/DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n + espace pro + portail public.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Conflits potentiels notés.

**Évolution depuis audit précédent (2026-12-11) :** Main stable à SHA `03c5933`. Activité intense sur branches de sécurité RLS (PR #128 A-33/A-35, PR #129 A-28 isolation utilisateur Monty AI). ~66 PRs ouvertes (majoritairement draft). 24 issues ouvertes. Issue #74 (certification CI) toujours ouverte. CI : Monty CI et Web CRM Validation souvent verts sur branches récentes ; Android instrumented récurrents échecs (B-003 secret Firebase). Aucune fusion ni déploiement effectué.

**Statuts globaux :** Fonctionnalités majoritairement « partiellement fonctionnelles » ou « non vérifiées ». Isolation multi-agences renforcée sur branches mais non fusionnée. Aucune déclaration de 100 %.

## 2. Inventaire des fonctionnalités (statut vérifié par code + tests connus)

| Domaine | Statut | Notes / Preuves |
|---------|--------|-----------------|
| Auth multi-agences / JWT / Firebase exchange | Partiellement fonctionnel | Isolation tenant sous audit intensif (PRs #128/#129). |
| CRM (contacts, acquéreurs, vendeurs, matching, critères, Kanban, relances, historique) | Partiellement fonctionnel | Persistance PostgreSQL démontrée sur branches. Relances/Kanban E2E incomplets. |
| Portefeuille / Visites / Offres / Mandats | Partiellement fonctionnel | Code présent. |
| Marketplace / Annonces / Feeds | Partiellement fonctionnel | |
| Billing / Stripe Checkout + Webhooks | Partiellement fonctionnel / À auditer | Signature/idempotence à confirmer. |
| Monty AI Core (multi-fournisseurs, chatbot, mémoire, coûts) | Partiellement fonctionnel | Renforcement isolation utilisateur (A-28). |
| DVF / Estimation / Price Index | Partiellement fonctionnel | |
| DPE / Diagnostics ADEME | Partiellement fonctionnel | |
| Cadastre / Urbanisme | Partiellement fonctionnel | |
| Notaires / RNIC / Interconnexions | Partiellement fonctionnel | |
| Documents / Copropriété / Espace vendeur-acquéreur | Partiellement fonctionnel | |
| Multi-agences isolation (RLS + Firebase rules) | Partiellement fonctionnel / En renforcement | PRs #128/#129 actives. |
| Flutter Android/iOS/Web | Absente / En préparation | PR #4 draft intacte. |
| Tests Android Release / Instrumented | Partiellement fonctionnel / Défectueux récurrents | Unit verts. Instrumented échecs récurrents (B-003). |
| Persistance CRM PostgreSQL | Partiellement fonctionnel | |
| Public leads / Neutral queue | Partiellement fonctionnel (sur branches) | |

## 3. API et routes principales (FastAPI v1)

Inchangées. Statut : code présent, isolation sous audit.

## 4. Modèles de données & Migrations

- PostgreSQL : tête main avancée (au moins 0039). Branches actives jusqu'à 0042 (A-28).
- Firestore : règles + tests présents.
- Room Android : présent.
- Statut : migrations présentes. Issue #74 ouverte pour certification complète.

## 5. Interfaces & Workflows

Workflows : monty-ci.yml, android-instrumented.yml, web-crm-validation.yml, flutter-multiplatform.yml, etc.
Statut CI : verts sur certaines branches sécurité ; Android instrumented souvent rouge.

## 6. Dépendances

À auditer (pip-audit, npm audit). Aucune vulnérabilité inventée.

## 7. Branches et PRs

- ~66 PRs ouvertes, majoritairement draft.
- **PR #4 Flutter** : ouverte, draft, non fusionnée — **INTACTE**.
- Actives notables : #129 (A-28 Monty AI user scope), #128 (A-33/A-35 RLS demotion), #127/#126 (sondes RLS), #86 (docs all-hands), etc.
- Branches docs/master-progress-* multiples.
- Aucune fusion ni suppression effectuée.

## 8. Tests et résultats

- Backend : tests élevés sur branches (ex. 619 tests mentionnés).
- Frontend : typecheck/lint/build.
- Firestore : tests emulator.
- Android : unit verts, instrumented récurrents échecs.
- Playwright : verts sur branches CRM.
- Manquants : charge, restauration backups, Flutter complet, Android release signé, ARQ restart complet.

## 9. Risques de sécurité prioritaires

1. Isolation multi-agences (RLS + Firebase + tenant context) — renforcement actif sur branches.
2. Stripe webhooks.
3. Secrets / config production / Supabase.
4. Échecs CI Android instrumented (B-003).
5. Preuves non-régression et restauration incomplètes.
6. Dépendances.
7. Protection données IA.
8. Issue #74 certification.
9. Conflits potentiels PR #4.

## 10. Prochaines priorités (ordre strict)

1. Préserver l'existant (Kotlin, Firebase, Room, PR #4 intacte).
2. Sécuriser isolation multi-agences (fusionner uniquement après preuves, non effectué ici).
3. Stabiliser CI (Android instrumented).
4. Corriger bugs ouverts avec tests reproductibles (priorité #74).
5. Compléter stratégie de tests.
6. Améliorer CRM et immobilier.
7. Recherche open-source si bénéfice réel.
8. Maintenir ce registre.
9. Résoudre conflits PR #4 sans fusion.

## 11. Historique des notes

- **2026-12-25 12:10 (ce cycle)** : Audit actualisé. SHA main `03c5933`. ~66 PRs open (drafts). PR #128/#129 actives sur RLS A-28/A-33/A-35. CI partiellement verte (Web CRM OK, Android instrumented récurrents échecs). PR #4 vérifiée intacte (draft). Issue #74 ouverte. Comparaison à cycle 2026-12-11 : progression sécurité sur branches, main stable. Document mis à jour. Aucune modification métier destructive.
- **2026-12-11 14:15** : Audit précédent. SHA `44a1286`. 42 PRs.
- Cycles antérieurs : voir historique précédent.

---

*Document vivant. Chaque cycle compare à l'audit précédent. Preuves requises pour toute affirmation de fonctionnalité opérationnelle. Aucune fusion, déploiement production, suppression ou exposition de secrets.*
