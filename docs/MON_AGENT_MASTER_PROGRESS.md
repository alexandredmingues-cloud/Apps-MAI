# MON-AGENT Master Progress Register

**Date de création :** 2026-11-29
**Commit baseline main :** 341a4816e8fde1bc9e481758b6adf59f0b288ddd
**Agent :** Grok (xAI) — mission autonome permanente

## État réel du projet (audit initial)

### Architecture
- **Android Kotlin** : app/ Jetpack Compose, Room, Firebase/Firestore, services DVF, IA, CRM, etc. Présent et fonctionnel selon audits existants (non vérifié end-to-end ici).
- **Backend FastAPI** : monty-saas/backend/ PostgreSQL + RLS (migrations 0001-0012 sur main), multi-agence, Stripe, AI Core.
- **Frontend Next.js** : monty-saas/frontend/
- **Flutter** : migration en cours sur branches/PR dédiées (#4 draft ouverte, #27 empilée). Pas sur main. PR #4 doit rester ouverte, brouillon, non fusionnée.

### Fonctionnalités (statut initial — à affiner)
- CRM (contacts, matching, pipeline) : partiellement fonctionnel (PRs #25 améliorations)
- Estimation / DVF / DPE : services présents (Kotlin + backend)
- IA / Chatbot : Monty AI Core backend fonctionnel, mobile contourne via Firebase AI, Web B2C absent (audit PR #36)
- Multi-agences / RLS : en durcissement (PRs #23, #24)
- Stripe / Billing : présent, webhooks à auditer
- Flutter multiplateforme : socle + consolidations en PR, parité métier non atteinte

### CI et tests
- Workflow monty-ci.yml : backend, frontend, android
- Échecs récents sur PRs : Android (google-services.json manquant / default_web_client_id), backend (tests APK, erreurs préexistantes)
- Lint frontend : `npm run lint || true` dans CI — **violation des règles** (masquage d'erreur). Priorité de correction.
- PR #4 Flutter : draft, ouverte, base migration/flutter-multiplatform-2026-11

### PRs ouvertes principales (non fusionnées)
- #4 : Flutter migration (draft)
- #22 : Integration orchestration (draft)
- #23 : Security RLS
- #24 : Backend migrations/RLS
- #25 : CRM matching
- #26 : QA/tests
- #27 : Flutter consolidation (empilée sur #4)
- #30 : Docs roadmap
- #36 : Chatbot audit (draft)

### Risques de sécurité
- Isolation multi-agences en cours de durcissement
- Mobile IA hors gouvernance backend
- google-services.json absent du dépôt (attendu)
- Lint masqué

### Prochaines priorités
1. Corriger le masquage lint (`|| true`) dans monty-ci.yml + configurer ESLint non-interactif.
2. Documenter et résoudre échecs CI Android (stub google-services).
3. Audit complet des règles Firebase, Stripe webhooks, vulnérabilités dépendances.
4. Maintenir ce registre à jour après chaque correction.
5. Continuer audits sans fusionner de PR.

## Historique
- 2026-11-29 : Création du registre. Audit initial basé sur arborescence main, PRs ouvertes, CI récentes. Aucune modification de main ou PR #4.

**Note :** Ce document sera mis à jour régulièrement. Aucune fonctionnalité n'est déclarée 100% sans preuves de tests reproductibles.
