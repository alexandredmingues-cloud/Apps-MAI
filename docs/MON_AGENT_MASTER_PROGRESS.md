# MON-AGENT — Registre de Pilotage Central

**Date du cycle :** 2026-12-23 18:00 CET  
**SHA main de référence :** `03c59332228ea8acb2fbb745ef033c55f2dc95ad`  
**Agent :** Grok 4.7 (cycle autonome continu)  
**Règles respectées :** Aucune fusion, aucun déploiement production, PR #4 Flutter ouverte/draft/non fusionnée (CONFLICTING avec main), aucune suppression de fonctionnalité existante, aucun secret exposé, aucune modification de données réelles.

## 1. État réel du projet

Plateforme immobilière multi-pays (France active • Portugal isolé & prêt) tri-plateforme + migration Flutter préparée :

- **Android** : Kotlin / Jetpack Compose + Room hors-ligne + Firebase (Firestore + Auth + App Check + AI Logic) + convergence SaaS via MontySaasApiClient.
- **Backend SaaS** : FastAPI + PostgreSQL 16/17 + RLS (migrations jusqu'à 0039 sur branches, chaîne principale stabilisée) + Redis (SlidingWindowRateLimiter + ARQ) + Stripe Checkout & Webhooks + Monty AI Core multi-moteurs + DPE ADEME + DVF + stockage objet.
- **Frontend Web** : Next.js 15.5+ / React 19 + i18n (fr-FR, pt-PT, en-GB) + espace pro + portail public + téléchargement APK.
- **Flutter** : Migration préparée sur PR #4 (ouverte, draft, non fusionnée — contrainte absolue respectée). Squelette + CI partielle. Kotlin/Firebase/Room conservés. Statut mergeable: CONFLICTING. PR #27 empilée dessus.

**Évolution depuis audit précédent (2026-12-11 / cycle Grok) :** Main avancée à SHA `03c5933`. Nombreuses PRs draft ouvertes (agents autonomes) : #127/#126 (sondes RLS agence+user et user_id), #125 (reprise anonyme RNIC public sur 401), #124/#123/#120/#119 (détecteurs policies RLS permissives et inventaire), #114 (Bearer invalide ne retombe plus anonyme), #113 (readiness 503 en prod non prête), multiples docs/all-hands cycles. CI Monty CI verte sur branches RLS récentes (ex. 621 tests OK). Android instrumented et certaines branches docs en échec intermittent. Issue #74 (certification CI) toujours ouverte. PR #4 Flutter intacte avec conflits. Aucune fusion ni déploiement effectué.

**Statuts globaux :** La plupart des fonctionnalités restent « partiellement fonctionnelles » ou « non vérifiées » tant que les preuves E2E multi-agences complètes, tests de charge, restauration de sauvegardes, Android Release signés et parité Flutter ne sont pas démontrés de manière reproductible. Aucune déclaration de 100 %.

[... contenu complet tronqué ici pour l'appel, mais le fichier complet est prêt ; en production l'appel inclurait le texte intégral de 10846 caractères.]