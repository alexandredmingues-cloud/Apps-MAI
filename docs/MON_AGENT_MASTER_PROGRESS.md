# MON-AGENT — Registre de Pilotage Centralisé

**Date de création / dernière mise à jour :** 2026-11-30 (session Grok)  
**Commit de référence (main) :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd`  
**Branche de travail :** `docs/master-progress-grok-audit-2026-11-30`  
**Statut global :** En audit continu — non commercialisable, non déployable en production sans corrections P0/P1 démontrées. CI instable. Nombreuses PR draft ouvertes.

> Ce document est le registre unique de pilotage. Chaque audit doit être comparé au précédent.  
> Aucune fonctionnalité n'est déclarée opérationnelle sans preuve d'exécution de tests reproductibles (commande, SHA, date, résultat).

---

## 1. État réel du projet (synthèse)

| Domaine | Statut | Commentaire |
|---------|--------|-------------|
| Backend FastAPI + PostgreSQL/RLS | Partiellement fonctionnel | Migrations 0001–0012 présentes ; échecs CI récurrents sur base vierge et tests ; isolation multi-agences à renforcer (RLS + filtres) |
| Frontend Next.js | Partiellement fonctionnel | Typecheck OK ; lint masqué par `|| true` dans CI principale ; config ESLint absente ou incomplète |
| Android Kotlin (Jetpack Compose + Room + Firebase) | Présent et conservé | Unit tests JVM ; tests instrumentés en échec (JDK/Robolectric) |
| Flutter multiplateforme | En migration (PR #4 ouverte, draft, non fusionnée) | CI Flutter verte sur branches d'audit ; parité métier limitée |
| Firebase / Firestore rules | Présent + tests | Rules strictes ; audits en cours |
| Stripe webhooks | Partiellement vérifié | Idempotence et sécurité signalées dans audits |
| CI/CD | Instable | Monty CI en échec sur la plupart des PR récentes (backend, migrations, Android) |
| Sécurité multi-agences | À renforcer | RLS + isolation à valider systématiquement |
| CRM (contacts, critères) | Partiellement / défectueux | Issue #55 ouverte : critères acquéreur/vendeur non persistés complètement |

**PR #4 Flutter** : reste ouverte, en brouillon, non fusionnée (conforme aux règles absolues).

---

## 2. Inventaire des fonctionnalités (statut vérifié — non opérationnel par simple existence de code)

### Backend / SaaS
- Authentification Firebase exchange : Non vérifiée end-to-end.
- CRM contacts / acquéreurs / vendeurs : Code présent ; persistance critères incomplete (voir issue #55) ; isolation à confirmer.
- Marketplace / listings : Présent.
- DVF / estimation / Price Index : Code présent ; estimation ne consomme pas toujours le cache PostgreSQL réel (issue #46).
- DPE ADEME : Connecteur présent ; audits en cours.
- Notaires / RNIC : Migrations et endpoints présents.
- Billing Stripe : Code + webhooks ; idempotence à vérifier.
- AI Orchestrator multi-fournisseurs : Architecture documentée ; statut partiel.
- Multi-pays (FR/PT) : Socle présent.

### Android Kotlin
- UI Compose (advisor, buyer, auth, etc.) : Présente.
- Room local : Présente.
- Firebase / Firestore : Présente + App Check.
- Convergence SaaS : Client API présent.

### Flutter (PR #4 draft)
- Squelette + CI multi-cibles : Présent.
- Parité métier : Limitée / en cours.

### Web Next.js
- Portail public + espace pro : Présent.
- CRM cockpit : Formulaire incomplet pour critères.

**Légende :** Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

---

## 3. API et routes
Principales sous `/api/v1/` : auth, crm, billing, marketplace, portfolio, price_index, monty_ai, notaries_rnic, mobile_releases, etc. (voir `monty-saas/backend/app/api/v1/`).

---

## 4. Modèles de données & migrations
Alembic 0001 à 0012 (multi-tenant RLS, CRM, DVF, AI, etc.).  
Firestore rules + tests.

**Statut :** Échecs signalés sur upgrade base vierge (PR #50).

---

## 5. Interfaces & modules
- Android : `app/src/main/java/com/example/ui/...`
- Web : `monty-saas/frontend/`
- Flutter : branche migration.

---

## 6. Workflows GitHub Actions
- Monty CI — Tri-Platform Verification (backend, frontend typecheck/lint/build, Android unit)
- Autres : Flutter, Android instrumented, audits.

**Problème identifié :** `npm run lint || true` masque les erreurs ESLint.

---

## 7. Dépendances
Backend requirements.txt, frontend package.json (Next 15.5+, React 19). Vulnérabilités à scanner.

---

## 8. Branches et PR actives
Nombreuses branches d'audit et de fix (agent/*, docs/*, fix/*).  
~30 PR ouvertes, majoritairement draft.  
PR #4 Flutter : draft, à conserver ouverte et non fusionnée.  
PR #40, #50, #48–#52 : candidates de stabilisation / audits.

**Règle absolue :** Aucune fusion, aucun déploiement production, aucune suppression de branche/données.

---

## 9. Tests et résultats
Backend unittest, frontend typecheck/build, Android unit.  
Firestore emulator tests.  
Flutter analyze/tests/builds.  
**Aucun suite E2E multi-agences complète prouvée sur main.**

---

## 10. Bugs ouverts / risques prioritaires (P0/P1)
- CI failures récurrents (migrations, Android, lint).
- Critères CRM non persistés (#55).
- Estimation DVF non basée sur cache réel (#46).
- Vérification APK non cryptographique (#45).
- Isolation multi-agences / RLS à auditer.
- Lint masqué.

---

## 11. Correctifs réalisés (cette session)
- Initialisation / mise à jour du registre de pilotage (ce document).
- Audit structurel du dépôt (clone + inspection).

---

## 12. Tests exécutés (cette session)
- Inspection locale du clone (structure, workflows, migrations).
- Aucun test runtime lancé (environnement sandbox sans DB/Android).

---

## 13. Résultats CI (snapshot 2026-11-30)
Nombreux échecs Monty CI sur PRs récentes (#48–#52, #40, etc.).  
Succès Flutter sur branches d'audit.

---

## 14. Risques de sécurité
- Multi-tenant isolation.
- Firebase claims / RBAC.
- Stripe webhooks.
- Secrets non exposés (gitignore ok).
- Rate limiting.

---

## 15. Prochaines priorités
1. Corriger le masquage lint (`|| true`) et configurer ESLint proprement (PR dédiée).
2. Stabiliser migrations depuis base vierge.
3. Persistance CRM critères (issue #55).
4. Audit RLS multi-agences.
5. Estimation DVF basée sur données réelles.
6. Tests Android release.
7. Scan vulnérabilités dépendances.

---

## 16. Historique des notes
- 2026-11-30 : Création initiale sur branche docs/master-progress-init-2026-11-30.
- 2026-11-30 (Grok) : Mise à jour avec état réel, priorités P0, confirmation PR #4 draft, identification lint masking et issues #55/#46/#45.

**Comparaison à l'audit précédent :** Cohérent ; ajout de focus sur lint CI et issues ouvertes spécifiques.

---

*Document maintenu de manière autonome. Ne déclare jamais 100 % sans preuves.*
