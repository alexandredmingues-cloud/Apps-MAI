# Inventaire des fonctionnalités réellement opérationnelles

- Agent : **INTEGRATION**
- Date : 2026-11-30
- HEAD examiné : `integration/firebase-rls-2026-11-29` @ `4138435`
- Base : code + tests locaux + CI exact-HEAD
- Périmètre demandé : CRM, estimation immobilière, chatbot IA, copropriété, portail particulier

## 1. Définition des statuts

| Statut | Sens |
|---|---|
| **OPÉRATIONNEL** | Parcours code accessible, persistance ou calcul réel, tests automatisés présents ; dépendances externes identifiées. |
| **PARTIEL** | Une partie du parcours fonctionne, mais une brique est locale, simulée, non câblée ou non testée de bout en bout. |
| **NON RECETTÉ** | Le code existe et les tests unitaires passent, mais aucun essai réel sur le service externe (Firebase, Stripe, data.gouv, ADEME) n'a été fait. |
| **ABSENT** | Pas de parcours utilisateur exploitable. |

## 2. Synthèse

| Fonctionnalité | Statut réel | Ce qui marche aujourd'hui | Limite principale |
|---|---|---|---|
| **CRM** | **OPÉRATIONNEL en mode connecté / PARTIEL en démo** | API `/crm/*`, repository PostgreSQL, cockpit web avec contacts, notes, échanges, relances, CSV, RGPD, leads publics | Le cockpit bascule sur des contacts **seedés en local** sans JWT/API ; le repository PostgreSQL CRM n'a pas de test d'intégration dédié |
| **Estimation immobilière** | **PARTIEL** | Moteur Price Index, 5 catégories, IQR, HCSF, comparables fournis, référentiels ville/secteur, endpoint ADEME | Le moteur ne lit pas le cache DVF PostgreSQL ; il utilise un **seed 69003** ou des référentiels internes. Le worker DVF écrit en base mais n'alimente pas le moteur |
| **Chatbot IA** | **OPÉRATIONNEL hors ligne / PARTIEL pour un LLM réel** | `/monty-ai/chat`, routage local Ollama/OpenAI, fallback outils, mémoire, actions à valider, RGPD, anti-injection | Les tests utilisent un transport simulé ; aucun appel LLM réel n'est prouvé. Le mobile dépend de Firebase AI Logic et d'un vrai projet Firebase |
| **Copropriété** | **OPÉRATIONNEL sous conditions / NON RECETTÉ** | `/rnic/search`, données ANAH/data.gouv, accès gratuit pros/vendeurs, aperçu bridé particulier, Pass Stripe, page `/coproprietes` | Les tests mockent l'API data.gouv et Stripe ; aucun appel réel RNIC ni paiement réel n'est prouvé |
| **Portail particulier** | **PARTIEL** | `/mon-compte`, login/register, favoris, documents (métadonnées), annonces vendeur, RNIC, écran mobile BuyerPortal | Les favoris/alertes ont un fallback localStorage ; l'upload binaire d'un document n'est pas fait par l'UI ; le mobile dépend de Firestore/Firebase non recetté |

## 3. CRM

### Surface

- Backend : `app/api/v1/crm_router.py`, `PostgresCrmRepository`, `CrmService`.
- Endpoints : contacts, notes privées, échanges, relances automatiques, import/export CSV, portabilité RGPD, purge RGPD, leads publics, mots-clés Monty Leads.
- Frontend : `CrmCockpitPanel`, onglets contacts / relances / leads web / CSV-RGPD.
- Tests : `test_phase2_crm_marketplace.py`, `test_portfolio_and_public_leads.py`, `test_v2_security_persistence.py` (service en mémoire).

### Ce qui est réellement opérationnel

- CRUD contacts et notes via API avec JWT et permissions `CRM_READ` / `CRM_WRITE`.
- Isolation inter-agences et RBAC sur les notes privées.
- Import/export CSV avec protection contre l'injection de formules.
- Portabilité et purge RGPD.
- Leads publics et qualification.

### Limites

- Le frontend initialise `contacts` avec `SEED_LOCAL_CONTACTS` et reste en mode local si l'API échoue ; ce n'est pas une persistance de production.
- Les tests du service CRM sont majoritairement en mémoire ; aucun test dédié au `PostgresCrmRepository` n'a été trouvé.
- Pas de test navigateur E2E.

**Verdict** : utilisable pour un utilisateur Pro connecté ; la démo locale ne doit pas être confondue avec la persistance réelle.

## 4. Estimation immobilière

### Surface

- `POST /price-index/evaluate` : moteur Monty Price Index.
- `GET /price-index/ademe-dpe` : connecteur ADEME Open Data.
- `GET /price-index/history`, configuration admin.
- `POST /calculators/hcsf` : capacité d'emprunt.
- `DvfSyncService`, worker `run_dvf_sync_job`, table `dvf_mutations_cache`.
- Tests : `test_monty_price_index.py`, `test_dvf_score_v2.py`, `test_v2_production_completeness.py`.

### Ce qui est réellement opérationnel

- Calcul de prix à partir de comparables explicites.
- Filtrage IQR, pondération distance/récence, catégories et niveau de confiance.
- Référentiels internes Montpellier / villes FR-PT quand aucun comparable n'est fourni.
- Calcul HCSF.
- Lookup ADEME réel si le réseau est disponible (fallback warning sinon).

### Limites

- `MontyPriceEngine` instancie son propre `DvfSyncService` en mémoire ; `collect_comparables` ne lit jamais `dvf_mutations_cache`.
- Le worker DVF persiste bien en base, mais le moteur d'estimation ne consomme pas cette table.
- Le seul cache seedé est `69003` (16 comparables) ; les autres secteurs tombent sur des référentiels internes.
- Aucun test avec un jeu DVF réel ; les tests utilisent des données synthétiques ou des référentiels.
- L'ADEME est un appel externe non recetté dans cet audit.

**Verdict** : le moteur d'estimation est utilisable, mais **pas comme estimation sur données DVF live**. C'est un calculateur + référentiel, pas une chaîne DVF de production.

## 5. Chatbot IA

### Surface

- Web : `MontyAIChatWorkspace` → `POST /monty-ai/chat`.
- Backend : `MontyAICore`, routage local Ollama / OpenAI / Anthropic, fallback `TOOL_ASSISTED_OFFLINE`, mémoire, audit, actions sensibles à validation humaine, anti-injection, RGPD.
- Mobile : `MontyAiService` via Firebase AI Logic (`gemini-3.8-flash`, fallback `gemini-2.5-flash`).
- Tests : `test_monty_ai_core.py` (transport simulé).

### Ce qui est réellement opérationnel

- Réponse déterministe hors ligne avec outils (HCSF, benchmark secteur).
- Routage local/externe et failover testés avec un transport simulé.
- Mode confidentiel qui bloque les fournisseurs externes.
- Mémoire et actions à valider.
- Filtrage prompt injection et minimisation PII.

### Limites

- Aucun appel réel OpenAI/Anthropic/Ollama n'est prouvé ; les tests injectent un faux transport.
- Sans clé API ni serveur LLM local, le chatbot reste en mode outils, pas en génération LLM.
- Le mobile dépend d'un vrai projet Firebase et de Firebase AI Logic ; la CI Android utilise un stub.
- Le web annonce « zéro clé API utilisateur » : c'est vrai côté utilisateur, mais le serveur doit être configuré.

**Verdict** : chatbot outillé opérationnel ; **LLM réel non recetté**.

## 6. Copropriété (RNIC)

### Surface

- Backend : `notaries_rnic_router`, `rnic_copro_service`, `PostgresNotariesRnicRepository`.
- Endpoints : `/rnic/access-status`, `/rnic/search`, pass RNIC via billing.
- Données : API tabulaire officielle data.gouv.fr / RNIC ANAH.
- Frontend : page `/coproprietes`, panneau `NotariesAndRnicPanel`.
- Tests : `test_notaries_rnic_interconnections.py` (HTTP mocké), tests RLS `rnic_access_passes`.

### Ce qui est réellement opérationnel

- Recherche par code postal, commune, adresse ou immatriculation.
- Normalisation des lignes RNIC.
- Accès complet gratuit pour rôles pros et vendeurs ; aperçu bridé pour particulier sans pass.
- Pass payant 30 jours via Stripe (code + repository).
- Page publique et panneau web.

### Limites

- Les tests mockent l'API data.gouv ; aucun appel réel RNIC n'est prouvé dans cet audit.
- Le paiement Stripe réel n'est pas recetté.
- Dépend de la disponibilité et du schéma de l'API data.gouv ; un changement de colonnes peut casser la normalisation.
- Aucun test navigateur E2E.

**Verdict** : fonctionnel sous réserve réseau + paiement ; **non recetté en réel**.

## 7. Portail particulier

### Surface

- Web : page `/mon-compte`, `ClientPortalView`.
- Backend : `/portal/favorites`, `/portal/documents`, `/portal/seller-listings`.
- Mobile : `BuyerPortalScreen`, `MontyRepository` Firestore (`buyer_chats`), `MontyAiService`.
- Tests : service `interconnections_service`, tests RLS `client_portal_favorites` / `client_documents` ; pas de test E2E web/mobile.

### Ce qui est réellement opérationnel

- Inscription/connexion client (BUYER/SELLER) via API.
- Favoris persistés en base pour un utilisateur connecté.
- Liste des documents (métadonnées) et URLs signées.
- Annonces vendeur.
- RNIC depuis le portail.
- Fallback local des favoris/alertes dans `localStorage`.

### Limites

- `addPortalDocument` crée une fiche et retourne une URL PUT signée, mais l'UI web n'envoie pas le fichier binaire : le « coffre-fort » est un index, pas un stockage de fichier complet.
- Les favoris/alertes non connectés restent locaux au navigateur.
- Le mobile dépend de Firestore/Firebase réel ; la CI ne teste qu'un stub Android.
- Pas de test E2E navigateur ou mobile.

**Verdict** : portail partiel ; utilisable pour favoris/inscriptions/annonces, pas encore un coffre-fort documentaire complet.

## 8. Ce qui n'est pas prouvé par la CI

La CI `4138435` est verte, mais :

- Firestore = **émulateur** (`demo-no-project`), pas un projet Firebase réel.
- Android = compilation + tests JVM avec `google-services.json` **stub** ; pas de device, pas d'Auth Firebase réelle.
- Backend = tests avec PostgreSQL de service ; le job CI utilise le rôle `postgres` superuser, même si des tests dédiés utilisent `monty_app`.
- Aucun test Stripe réel, data.gouv réel, ADEME réel, DVF réel, OpenAI réel.
- Aucun parcours navigateur E2E.

## 9. Conclusion

- **Prêt et réel** : CRM connecté, moteur de calcul estimation, chatbot outillé hors ligne, recherche RNIC (sous réseau), favoris/inscriptions du portail.
- **Partiel** : estimation sur DVF live, chatbot LLM réel, coffre-fort documentaire, persistance frontend hors session.
- **Non recetté** : Firebase Auth/Firestore réel, mobile Firebase AI Logic, Stripe, data.gouv, ADEME, DVF.
- **À ne pas annoncer** : « recette Firebase complète » ou « estimation DVF temps réel » tant que les preuves réelles ne sont pas fournies.
