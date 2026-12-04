# MON-AGENT — Registre de pilotage central

**Date de mise à jour :** 2026-12-04 19:05 CET  
**SHA main de référence :** 2b982ecc70a1844a4eb93dfc57726e9de31bc4ea  
**Agent :** Grok (cycle autonome continu)  
**Règles respectées :** PR #4 (`migration/flutter-multiplatform-2026-11`) reste ouverte, brouillon, non fusionnée. Aucune fusion, aucun déploiement, aucun secret exposé, aucune suppression de fonctionnalité existante.

## 1. État réel du projet

Plateforme immobilière multi-plateformes **MONTY IMMOBILIER / MON-AGENT** :
- **Android Kotlin** (`app/`) : Jetpack Compose, Room, Firebase/Firestore + App Check, Google Sign-In, services DVF, urbanisme, IA, CRM local. **Présent et fonctionnel sur main.**
- **Backend SaaS** (`monty-saas/backend/`) : FastAPI, PostgreSQL 16 + RLS (migrations 0001–0029), Redis, Stripe, ARQ, multi-moteurs IA, ADEME DPE, Monty Price Index. **Présent sur main.**
- **Frontend Web** (`monty-saas/frontend/`) : Next.js 15.5+ / React 19, i18n FR/PT/EN, espace pro + portail public. **Présent sur main.**
- **Flutter multiplateforme** : **Absent de main**. Uniquement sur branches/PR dédiées (PR #4 et empilements #27/#51). Socle de migration avec tests unitaires, pas encore parité métier complète.

**Statut global :** Partiellement opérationnel. Code existant riche, mais nombreuses PR draft ouvertes, isolation multi-agences à renforcer en continu, tests E2E en cours d'intégration, Flutter non fusionné volontairement.

## 2. Fonctionnalités vérifiées / inventaire (basé sur code + CI existante)

| Domaine | Statut | Notes |
|---------|--------|-------|
| Auth email/password + JWT + RLS | Partiellement fonctionnelle | Tests backend existants ; échange Firebase présent. |
| CRM contacts / acquéreurs / vendeurs | Partiellement fonctionnelle | Persisté PostgreSQL ; critères en cours de durcissement (PR #64). |
| Matching biens/acquéreurs | Partiellement fonctionnelle | Moteurs présents ; tests unitaires. |
| Estimation DVF / Price Index | Partiellement fonctionnelle | Services Android + backend. |
| DPE ADEME | Partiellement fonctionnelle | Connecteur présent. |
| Cadastre / urbanisme | Partiellement fonctionnelle | Service Android. |
| Billing Stripe + webhooks | Partiellement fonctionnelle | Routes présentes ; à auditer isolation. |
| Multi-agences RLS | Partiellement fonctionnelle | Migrations 0020–0026 ; audits ouverts. |
| Android Kotlin Compose + Room | Fonctionnelle (code) | CI compile + unit tests. |
| Web Next.js | Partiellement fonctionnelle | Typecheck/lint/build en CI ; E2E Playwright en PR. |
| Flutter Android/iOS/Web | Simulée / partielle | Socle + tests sur branches dédiées uniquement. |
| IA multi-fournisseurs | Partiellement fonctionnelle | Monty AI Core présent. |
| Notifications / relances | Partiellement fonctionnelle | À vérifier persistance. |

**Légende :** Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

## 3. Fonctionnalités manquantes ou prioritaires

- Parité métier Flutter complète (biens, visites, offres, documents, DPE, carte).
- Tests E2E Playwright systématiques sur main.
- Isolation multi-agences démontrée sous rôle BYPASSRLS / SUPERUSER.
- Audit complet Stripe webhooks + idempotence.
- Tests Android Release signés.
- Kanban commercial avancé, relances automatiques, historique échanges complets.
- Espace vendeur/acquéreur documents + copropriété.
- Stratégie de tests de charge et restauration sauvegardes.

## 4. Bugs ouverts / risques

- Nombreuses PR draft ouvertes (38+), risque de divergence de branches.
- Lint frontend : historique `|| true` (corrigé dans certaines PR).
- Migrations PostgreSQL : ordre et dépendances à vérifier sur base vierge.
- Firebase rules : tests présents mais déploiement séparé.
- Isolation tenant : plusieurs correctifs en PR non fusionnées (#63, #64, etc.).
- Flutter : pas de parité démontrée ; ne pas fusionner sans preuves.

## 5. Correctifs réalisés (ce cycle)

- Aucun correctif métier dans ce cycle (audit + documentation).
- Création / mise à jour de ce registre.

## 6. Tests exécutés

- Non exécutés localement dans cet environnement (pas de clone runtime complet).
- CI main (`monty-ci.yml`) : backend + Postgres, frontend typecheck/lint/build, Android unit tests, Firestore rules. Statut à confirmer sur derniers runs.
- PR #64 : 423 tests backend OK + Playwright E2E 7 OK (rapporté).

## 7. Résultats CI

- Workflow principal : `.github/workflows/monty-ci.yml` (push/PR sur main/develop).
- Workflows additionnels en branches (Flutter, web-crm-validation, etc.).
- PR #4 : CI Flutter dédiée rapportée verte sur certains runs.

## 8. PR et branches

- **PR #4** : open, draft, head `migration/flutter-multiplatform-2026-11`. **À conserver en l'état.**
- Autres PRs ouvertes majeures : #64 (CRM web), #63 (isolation), #75 (Coolify), #76 (docs progress), #2 (identité), etc. Toutes draft recommandées.
- Branches agents : `agent/*`, `fix/*`, `integration/*`, `docs/*`.

## 9. Risques de sécurité

- RLS PostgreSQL : dépendance aux politiques ; audits en cours.
- Firebase custom claims (staff/advisor) : à maintenir cohérents.
- Secrets : `.env.example` présent ; aucun secret en clair détecté dans l'audit rapide.
- Stripe webhooks : signature à vérifier systématiquement.
- Multi-agences : filtres explicites `agency_id` en plus de RLS recommandés (en cours).

## 10. Prochaines priorités (ordre)

1. Préserver l'existant (Kotlin, Firebase, Room, backend actuel).
2. Sécuriser isolation multi-agences (merge contrôlé des PR sécurité après preuves).
3. Stabiliser CI (ESLint strict, migrations sur base vierge).
4. Finaliser tests Android Release + Playwright sur chemin d'intégration.
5. Audit Stripe + webhooks.
6. Améliorer CRM (critères, Kanban, relances) sans régression.
7. Recherche open-source ciblée (CRM immo, cartographie, signatures) avec évaluation licence/maintenance.
8. Progresser Flutter uniquement sur branches dédiées avec preuves de parité.

## 11. Historique des notes

- 2026-12-04 : Audit initial Grok. Inventaire structure, PR #4 intacte, registre créé/mis à jour. Comparaison : précédent registre (PR #76) daté 2026-12-03 ; évolution = confirmation statut Flutter + volume de PR draft.
- Cycles précédents : multiples audits agents (OpenHands, etc.) documentés dans `docs/agent-reports/`.

**Ne déclarer jamais 100 % sans preuves reproductibles.**

---
*Document maintenu de façon autonome. Toute correction métier doit être accompagnée de tests et d'une PR distincte.*
