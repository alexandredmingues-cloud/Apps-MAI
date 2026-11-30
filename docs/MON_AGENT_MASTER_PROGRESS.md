# MON-AGENT — Registre de Pilotage Centralisé

**Date de création / dernière mise à jour :** 2026-11-30  
**Commit de référence (main) :** `341a4816e8fde1bc9e481758b6adf59f0b288ddd`  
**Branche de travail :** `docs/master-progress-init-2026-11-30`  
**Statut global :** En audit initial — non commercialisable, non déployable en production sans corrections P0/P1.

> Ce document est le registre unique de pilotage. Chaque audit doit être comparé au précédent.  
> Aucune fonctionnalité n'est déclarée opérationnelle sans preuve d'exécution de tests.

---

## 1. État réel du projet (synthèse)

| Domaine | Statut | Commentaire |
|---------|--------|-------------|
| Backend FastAPI + PostgreSQL/RLS | Partiellement fonctionnel | Migrations 0001–0012 présentes ; échecs CI récurrents ; isolation multi-agences à renforcer |
| Frontend Next.js | Partiellement fonctionnel | Typecheck OK dans certains runs ; lint masqué par `|| true` dans CI principale |
| Android Kotlin (Jetpack Compose + Room + Firebase) | Présent et conservé | Compilation unit tests en CI ; tests instrumentés en échec récent |
| Flutter multiplateforme | En migration (PR #4 ouverte, draft) | CI Flutter verte sur branches d'audit ; parité métier limitée |
| Firebase / Firestore rules | Présent + tests | Rules strictes sur seller packs et claims ; audits en cours |
| Stripe webhooks | Partiellement vérifié | Idempotence et sécurité signalées dans audits |
| CI/CD | Instable | Monty CI en échec sur plusieurs PR récentes |
| Sécurité multi-agences | À renforcer | RLS + filtres explicites recommandés |

**PR #4 Flutter** : reste ouverte, en brouillon, non fusionnée (conforme aux règles).

---

## 2. Inventaire des fonctionnalités (statut à la date)

### Backend / SaaS
- Authentification Firebase exchange : Non vérifiée end-to-end en prod-like.
- CRM contacts / acquéreurs / vendeurs : Code présent ; persistance PostgreSQL + isolation à confirmer.
- Marketplace / listings : Présent.
- DVF / estimation / Price Index : Présent (tables + services).
- DPE ADEME : Connecteur présent (audit en cours).
- Notaires / RNIC : Migrations et endpoints présents.
- Billing Stripe (abonnements, Pack Vendeur, Pass RNIC) : Code + webhooks ; idempotence à vérifier.
- AI Orchestrator multi-fournisseurs : Architecture documentée ; statut partiel selon audits.
- Multi-pays (FR prioritaire, PT isolé) : Socle présent.

### Android Kotlin
- Auth Google Sign-In + Firebase : Présent.
- Room offline : Présent.
- CRM / Acquéreurs / Portfolio : UI Compose présente.
- Cartographie / Urbanisme / Cadastre : Services présents.
- IA (MontyAiService) : Présent.
- Sécurité / RGPD : Managers présents.

### Flutter (branches d'audit / PR #4)
- Squelette + auth de base : Présent.
- Parité CRM : Partielle.
- Autres domaines métier : Absents ou non portés.

### Web Next.js
- Espace pro + portail public : Présent.
- i18n (fr/pt/en) : Présent.

**Légende statut :** Fonctionnelle et testée | Partiellement fonctionnelle | Simulée | Absente | Défectueuse | Non vérifiée.

---

## 3. API et routes

Backend FastAPI sous `monty-saas/backend/app/api/`.  
Principaux domaines identifiés via structure : auth, CRM, marketplace, billing, AI, notaries, etc.  
**Statut :** Non vérifié exhaustivement en exécution dans cet audit initial. Voir docs ARCHITECTURE.md.

---

## 4. Modèles de données & migrations

Migrations Alembic PostgreSQL 16 : `0001` à `0012` (SQL + Python).  
- 0001 : multi-tenant RLS initial  
- 0004 : CRM / marketplace sync  
- 0005 : DVF cache  
- 0008 : portfolio pipeline  
- 0009 : notaries / RNIC  
- 0010 : AI conversations / mobile releases  
- 0012 : Price Index + seller pack orders  

Firestore : rules strictes + tests unitaires (`firestore.test.js`).

**Statut migrations :** Code présent ; échecs signalés sur base vierge dans audits récents (PRs #50 et suivantes).

---

## 5. Interfaces & modules

- Android : Jetpack Compose (advisor, buyer, auth, components).
- Web : Next.js 15 + React 19.
- Flutter : en cours de migration (PR #4).

---

## 6. Workflows GitHub Actions

1. Monty CI — Tri-Platform Verification (backend unit tests, frontend typecheck/lint/build, Android unit tests)
2. MON-AGENT Flutter Multiplatform
3. Android Instrumented Tests — Emulator
4. Android Beta APK
5. Monty Audit — RLS, garde-fous et dépendances
6. Grok Code Audit

**Résultats récents (30 nov. 2026) :**
- Plusieurs runs Monty CI en **failure** sur PRs d'audit et de fix.
- Flutter CI en **success** sur branches d'audit.
- Jobs Android instrumentés en failure récent (JDK / Robolectric).

---

## 7. Dépendances

- Backend : FastAPI, SQLAlchemy, Alembic, Redis/ARQ, Stripe, etc. (voir `requirements.txt`).
- Frontend : Next.js 15.5+, React 19.
- Android : Compose, Room, Firebase, etc.
- **Vulnérabilités :** Non scannées exhaustivement dans cet audit initial. À prioriser.

---

## 8. Branches et PR actives (extrait)

**Branches actives récentes :**
- `docs/master-progress-update-grok-2026-11-30`
- `agent/qa-performance-audit-2026-11-30`
- `agent/flutter-audit-2026-11-30`
- `agent/backend-audit-2026-11-30`
- `agent/crm-real-estate-audit-2026-11-30`
- `fix/p0-p1-backend-firebase-android-hardening`
- `migration/flutter-multiplatform-2026-11` (PR #4)

**PR ouvertes notables (draft / non fusionnées) :**
- #4 : Flutter multiplatform (draft, à conserver ouverte)
- #48–#52 : Audits sécurité, CRM, backend, Flutter, QA (draft)
- #56 : Durcissement P0/P1 (en cours)

**Règle :** Aucune fusion, aucun déploiement production.

---

## 9. Tests et résultats

- Backend : `python -m unittest discover` (CI).
- Frontend : typecheck + lint + build.
- Android : unit tests JVM + instrumentés émulateur.
- Firestore : `firestore.test.js` avec émulateur.
- Flutter : analyze + tests + builds multi-cibles.

**Preuves récentes :** Nombreux échecs CI ; quelques succès Flutter. Aucune suite end-to-end multi-agences complète démontrée sur main.

---

## 10. Bugs ouverts / risques prioritaires (P0/P1)

1. Échecs CI Monty (backend migrations, Android JDK/Robolectric, lint masqué).
2. Isolation multi-agences : RLS seule insuffisante si rôle BYPASSRLS ; filtres explicites requis.
3. Migrations sur base vierge (signalées).
4. Webhooks Stripe : idempotence à confirmer.
5. Firebase claims / fail-closed.
6. Tests Android release / instrumentés.
7. Dépendances vulnérables (non scannées).
8. Configuration production (fail-fast DB, secrets, etc.).

---

## 11. Correctifs réalisés (cette session)

- Création de ce registre de pilotage.
- Inventaire initial basé sur arborescence main @ 341a481.

---

## 12. Tests exécutés (cette session)

Aucun test exécuté localement dans cet environnement (sandbox sans secrets / DB).  
Analyse statique et via API GitHub uniquement.

---

## 13. Résultats CI (snapshot 2026-11-30)

Voir section Workflows. Majorité des runs Monty CI récents : **failure**. Flutter : **success** sur branches d'audit.

---

## 14. Risques de sécurité

- Isolation tenant (RLS + application).
- Firebase rules / claims.
- Stripe webhooks.
- Secrets (google-services.json ignoré, mais clés à restreindre).
- Rate limiting / anti-SSRF documentés.

---

## 15. Prochaines priorités

1. Analyser les logs des derniers échecs CI Monty et corriger (migrations, JDK Android, lint).
2. Renforcer isolation multi-agences avec tests de non-régression.
3. Finaliser et documenter tests Android instrumentés / release.
4. Audit Stripe webhooks + tests idempotence.
5. Scan dépendances (safety / npm audit / gradle).
6. Maintenir ce document à jour après chaque correction.

---

## 16. Historique des notes

- **2026-11-30** : Initialisation du registre par audit autonome. Comparaison future requise. PR #4 Flutter conservée ouverte et draft. Aucune fusion ni déploiement.

---

*Document maintenu par l'agent technique autonome. Toute mise à jour doit inclure commit testé, commandes, résultats et preuves.*
