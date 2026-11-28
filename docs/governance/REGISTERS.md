# Registres centraux — MON-AGENT

Dernière mise à jour : 2026-11-29.

## 1. Registre des anomalies

| ID | Gravité | Statut | Description | Preuve / test | Correctif |
|---|---:|---|---|---|---|
| AUD-001 | P1 | Corrigé, PR #12 | Pack Vendeur Stripe bloqué par RLS après 0021 (GUC `app.payment_processor` ignoré). | `INSERT seller_pack_orders` sous `mon_agent_app` : violation RLS. | `_open_system_session(scope="payment_processor")`. |
| AUD-002 | P1 | Corrigé, PR #12 | Routes `/ads/admin/*` aveugles : GUC `app.current_role` ignoré. | Campagne `PENDING_REVIEW` : 0 ligne via GUC, 1 via jeton signé. | `set_rls_context` avec le rôle authentifié. |
| AUD-003 | P1 | Corrigé, PR #12 | `alembic upgrade head` échoue avec une URL `postgresql://` brute (psycopg2 absent). | `ModuleNotFoundError: psycopg2`. | `normalize_sync_pg_url()`. |
| AUD-004 | P1 | Corrigé, PR #12 | `render.yaml` ne déclare pas `RLS_CONTEXT_SECRET`. | `config.py` lève en production. | Variable ajoutée au manifeste. |
| AUD-005 | P2 | Corrigé, PR #12 | `/price-index/evaluate` faisait confiance à l'`agency_id` du corps et utilisait une identité non-UUID. | Insertion d'historique refusée en RLS. | `get_optional_tenant`, base réservée aux tenants revalidés. |
| AUD-006 | P2 | Corrigé, PR #12 | `list_module_flags()` utilisait `public-reader`, identité non-UUID. | Rejet du payload signé. | Identité UUID système. |
| AUD-007 | P2 | Ouvert | Les chemins anonymes des routes checkout RNIC/Pack Vendeur et Price Index n'attachent pas de limiteur. | Revue de `billing_router.py` (pas de dépendance limiter) et `price_index_router.py`; le limiteur existant est uniquement appelé par `get_current_tenant`/AI, pas par ces chemins anonymes. | À traiter : limiteur partagé distribué, clé IP fiable derrière proxy; ne pas activer avant validation de la source IP de Render. |
| AUD-008 | P3 | Ouvert | `GET /billing/seller-pack/verify` retourne statut et `dossier_id` sur le seul `order_id`; l'ID peut aussi être fourni au checkout. | Lecture de `billing_router.py:265-280, 372-421` : données retournées avant comparaison de `session_id` ou identité propriétaire. Reproduction d'impact à ajouter. | À traiter : preuve de possession (session Stripe liée ou jeton aléatoire dédié), sans casser le retour checkout. |
| AUD-009 | P3 | Ouvert | `POST /auth/dev-session` dépend de `ENABLE_DEV_AUTH`, désactivé par défaut et en production. | Revue de `config.py`. | Test de démarrage production à ajouter. |
| AUD-010 | P2 | En cours de confirmation | Les routes RNIC calculent le niveau gratuit depuis le rôle du JWT via `_resolve_optional_tenant`, sans revalidation de session/adhésion en base. | Revue statique de `notaries_rnic_router.py:27-38, 255-314` et `is_rnic_free_for_role` : `SELLER`/rôles agence obtiennent l'accès gratuit; aucun appel à `monty_auth_validate_session` sur ces routes. Test avec adhésion révoquée non exécuté. | Priorité suivante : utiliser la dépendance tenant revalidée ou un résolveur partagé, puis test de révocation et accès RNIC. |

## 2. Registre des vulnérabilités

| ID | Gravité | Statut | Vulnérabilité | Impact | Référence |
|---|---:|---|---|---|---|
| VULN-001 | P0 | Corrigé, PR #11 en attente de fusion | Usurpation des GUC PostgreSQL `app.current_agency_id`, `app.current_user_id`, `app.current_role`, `app.payment_processor`, `app.messaging_processor`, `app.rnic_pass_token`. | Contournement de l'isolation multi-agences et des entitlements paiement. | `0021_signed_rls_context.sql`, tests `test_rls_cross_agency_bypass.py`. |
| VULN-002 | P1 | Corrigé, PR #12 | Identités système non-UUID (`price-index-eval`, `public-reader`) rejetées par le vérificateur signé. | Échec fermé : fonctionnalités silencieusement dégradées. | Rapport `docs/audits/2026-11-29-signed-rls-context-regressions.md`. |
| VULN-003 | P1 | Corrigé, PR #12 | Confiance dans l'`agency_id` client sur l'évaluation publique du Price Index. | Risque de lecture/écriture inter-agences si l'identité avait été corrigée naïvement. | Même rapport. |
| VULN-004 | P2 | Ouvert | Absence de limitation de débit sur plusieurs endpoints publics. | Abus de création de sessions Stripe, scraping, déni de service applicatif. | AUD-007. |
| VULN-005 | P3 | Ouvert | Vérification publique d'une commande à partir d'un `order_id`. | Fuite limitée de statut et de `dossier_id` si l'identifiant est deviné. | AUD-008. |
| VULN-006 | P2 | À reproduire | Entitlement RNIC potentiellement fondé sur un rôle JWT périmé plutôt que sur l'adhésion actuellement active. | Accès gratuit aux rôles éligibles jusqu'à expiration du jeton après révocation possible; pas encore prouvé en E2E. | AUD-010, `notaries_rnic_router.py`. |

## 3. Registre des fonctionnalités

Le statut « opérationnel » exige un parcours API, une persistance et un test. « Partiel » signifie qu'une interface et/ou une API existe sans validation de bout en bout.

| Module | Statut constaté | Preuve disponible | Prochaine vérification |
|---|---|---|---|
| CRM contacts et tâches | Partiel | Modèles et routes présents, tests domaine. | Parcours HTTP complet sous rôle runtime. |
| Vendeurs, mandats, dossiers | Partiel | Tables et routes présentes. | Test E2E mandat → dossier → document. |
| Biens et annonces | Partiel | Marketplace et RLS présents. | Test création/publication/recherche. |
| Visites et offres | Partiel | Tables et services présents. | Test cycle visite → offre. |
| Documents et espace client | Partiel | Stockage S3/Supabase, routes présentes. | Test téléversement et isolation. |
| Matching acquéreurs/biens | Partiel | Moteur et endpoints présents. | Test de pertinence et performance. |
| Simulateurs immobiliers | Partiel | Tests calculs présents. | Validation des taux et arrondis. |
| DVF, DPE, cadastre, PLU | Partiel | Services et tests domaine. | Test avec données réelles et quotas API. |
| Géolocalisation et itinéraires | Partiel | Services présents. | Test de limites et cache. |
| Copropriété et RNIC | Partiel | Pass payant et contrôle d'accès présents. | Test paiement → pass → recherche. |
| Espace administrateur | Partiel | Console et routes présentes. | Test des rôles SUPER_ADMIN. |
| Paiements Stripe | Partiel, P1 corrigé | Webhooks signés, idempotence. | Test bout en bout en mode test Stripe. |
| Assistant IA | Partiel | Orchestrateur et budgets présents. | Test de coûts et de fuite de données. |
| Multi-agences et RLS | Opérationnel côté base | 13 tests RLS réels, 0 policy GUC. | Validation sous rôle runtime en staging. |
| Marque blanche | Non vérifié | Composants de thème présents. | Audit dédié. |
| Flutter multiplateforme | Non validé | PR #4 brouillon, CI verte. | Validation fonctionnelle Android/iOS/Web. |

## 4. Historique des corrections

| Date | PR | Branche | Contenu | Validation |
|---|---|---|---|---|
| 2026-11-28 | #10 | `audit/p0-guc-capability-spoofing` | Documentation du P0 GUC. | Fusionnée. |
| 2026-11-28 | #11 | `fix/p0-signed-rls-context` | Contexte RLS signé, migration 0021, tests RLS. | 13 tests RLS réels, CI verte hors Vercel. |
| 2026-11-29 | #12 | `fix/signed-rls-context-regressions` | Réparation des flux Stripe, publicité, Price Index, Alembic et Render. | 189 tests, migration vierge, validation sous `mon_agent_app`. |
| 2026-11-29 | #13 | `chore/audit-governance` | Registres, grille qualité, workflow d'audit en lecture seule, dont le contrôle des tables `agency_id` sans policy (ajouté après revue de cohérence). | YAML analysé ; grep GUC local vide ; invariant `agency_id` = 0 sur PostgreSQL 16. Run Monty Audit vert sur `93052eb`; CI tri-plateforme en cours; preview Vercel rejetée pour limite de builds 24 h. |
