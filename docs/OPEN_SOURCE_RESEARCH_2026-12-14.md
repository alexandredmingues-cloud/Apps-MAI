# Recherche Open Source — Cycle 2026-12-14

**Date :** 2026-12-14  
**SHA main de référence :** `f623fbc492695126d31f04723c5c4bef33f515d2`  
**Agent :** Grok 4.7 (cycle autonome)  
**Règles :** Aucune dépendance ajoutée, aucune fusion, aucun secret exposé. Évaluation uniquement. Intégration proposée seulement si bénéfice réel démontrable + licence compatible + maintenance active.

## Critères d'évaluation (appliqués à chaque projet)

1. Licence (permissive de préférence : MIT, Apache-2.0, BSD ; AGPL accepté avec vigilance).
2. Activité et maintenance (commits récents, issues, releases).
3. Sécurité (pas de secrets hardcodés, bonnes pratiques multi-tenant si applicable).
4. Intérêt vs code existant MON-AGENT (FastAPI + PostgreSQL RLS + Next.js + Android Kotlin).
5. Coût d'intégration estimé.
6. Décision : intégrer / surveiller / rejeter.

## Projets évalués

### 1. CRM Immobilier / Générique

| Projet | Licence | Activité | Intérêt | Décision |
|--------|---------|----------|---------|----------|
| **EspoCRM** | AGPLv3 | Active (~3k stars, releases récentes) | CRM complet (leads, pipeline, email). Stack PHP. | Surveiller. AGPL incompatible avec SaaS commercial fermé sans ouverture du code. Coût de portage élevé. |
| **Warpdrive** | MIT | Active (v2.30.0 déc. 2026) | Alternative Pipedrive self-hosted. | Surveiller. MIT intéressant, mais stack à vérifier. Pas de besoin immédiat (CRM déjà en place). |
| **InsulaCRM** | MIT | À confirmer | CRM immobilier wholesale. | Surveiller. MIT. |
| **BottleCRM / Django-CRM** | MIT / AGPL | Active | Multi-tenant avec RLS PostgreSQL. | Intéressant pour patterns RLS. Stack Django, coût d'intégration élevé. Extraire patterns seulement. |
| **Open Mercato** | MIT | Très active (7k+ commits/an) | Framework TypeScript/Next.js multi-tenant pour CRM/ERP. | Surveiller. Proche stack frontend. Pas d'intégration directe (code métier spécifique immobilier). |

**Conclusion CRM :** Aucune intégration recommandée. Le CRM existant (critères persistés, matching, Kanban partiel) est déjà avancé. Priorité : finir les tests E2E et la persistance démontrée plutôt que remplacer.

### 2. Cadastre / Urbanisme / Géolocalisation

| Projet / Source | Licence | Activité | Intérêt | Décision |
|-----------------|---------|----------|---------|----------|
| **API Carto IGN** (apicarto.ign.fr) | Etalab 2.0 / Licence Ouverte | Officielle, maintenue | Cadastre (parcelles GeoJSON), Urbanisme (PLU, zonages). Sans clé. | **Déjà utilisé / à renforcer.** Aligné avec services existants. Pas de dépendance code, juste appels HTTP. |
| **Géoplateforme WFS** (data.geopf.fr) | Etalab 2.0 | Officielle | Même référentiel PARCELLAIRE EXPRESS. | Surveiller / utiliser en complément. |
| **OpenGeoData-France** (QGIS extension) | À vérifier | Active | Catalogue de 1200+ API géo FR. | Utile comme référence, pas d'intégration directe. |
| **etalab/api-scpc** | À vérifier | Faible | Extrait plan cadastral. | Faible priorité. |

**Conclusion Géo :** Continuer à consommer les API officielles IGN/API Carto (déjà présentes dans le code Android et potentiellement backend). Aucune librairie tierce nécessaire. Bénéfice réel déjà capté.

### 3. Multi-tenant / Sécurité / RLS

| Projet | Licence | Activité | Intérêt | Décision |
|--------|---------|----------|---------|----------|
| **fastapi-rls** (kdpisda) | BSD-3-Clause | Active (2026) | Patterns RLS pour FastAPI/SQLAlchemy (SET LOCAL, policies). | Surveiller. Patterns déjà implémentés manuellement dans MON-AGENT (monty_app role, NOBYPASSRLS). Extraire si amélioration démontrée. |
| **fastapi-tenancy** | À vérifier | Faible (5 stars) | Multi-stratégies isolation. | Rejeter pour l'instant (peu mature). |
| **governed-ai-starter** | Apache-2.0 | Récent | FORCE RLS + AI governance. | Surveiller pour patterns AI + isolation. |

**Conclusion Sécurité :** L'isolation multi-agences existante (RLS + Firebase rules) est le socle. Continuer à durcir (PRs #100/#101/#103) plutôt qu'adopter une lib externe.

### 4. Autres domaines

- **Documents / Signatures :** Documenso (open source e-signature, à évaluer licence). Priorité basse tant que flux Stripe/webhooks non certifiés.
- **IA :** LiteLLM, LangGraph patterns déjà référencés dans la littérature. Monty AI Core multi-moteurs existe. Pas d'ajout sans preuve de bénéfice coût/qualité.
- **Cartographie :** Continuer avec services IGN officiels.

## Recommandations pour le cycle suivant

1. **Aucune nouvelle dépendance** à introduire dans ce cycle.
2. Documenter dans le code les appels API Carto / DVF / ADEME avec source + date + confiance (déjà partiellement fait).
3. Priorité absolue reste le déblocage CI (secret Firebase) puis certification RLS/ARQ (issue #74).
4. Réévaluer EspoCRM / BottleCRM uniquement si une feature CRM majeure manque et que le portage est moins coûteux que le développement interne.

## Historique

- 2026-12-14 : Premier rapport structuré de recherche open source du cycle autonome. Aucune intégration proposée.

*Comparaison aux audits précédents : cette recherche n'existait pas encore dans le registre. Elle sera référencée dans le prochain update de MON_AGENT_MASTER_PROGRESS.md.*
