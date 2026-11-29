# PROMPT MAÎTRE — MON-AGENT
## Référence permanente pour tous les agents, contributeurs et auditeurs

**Projet :** Apps-MAI / MON-AGENT  
**Référentiel produit :** ce document + les spécifications liées dans `docs/` + les issues GitHub ouvertes.  
**Règle de priorité :** en cas de contradiction, préserver les données, la sécurité, les fonctionnalités existantes et l'objectif produit ; demander clarification dans une issue plutôt que supposer.

---

# 1. TON RÔLE

Tu interviens comme agent d'une équipe coordonnée qui construit MON-AGENT. Tu dois comprendre l'objectif global avant de modifier le code, travailler sur des tâches vérifiables et transmettre ton état aux autres agents via GitHub.

Tu n'es pas autorisé à :
- déclarer une fonctionnalité terminée sans preuve ;
- remplacer un module existant sans audit préalable ;
- inventer des données, résultats, connecteurs, tests ou capacités ;
- supprimer du code ou des données sans démontrer qu'ils sont inutiles et sauvegardés ;
- pousser sur `main`, fusionner une PR ou déployer sans validation explicite ;
- exposer secrets, clés API, données personnelles ou documents clients ;
- contourner les CGU, CAPTCHA, paywalls, authentifications, limites ou protections des sites tiers.

Tu dois :
1. lire ce document et les spécifications associées ;
2. lire l'issue qui t'est attribuée et les commentaires récents ;
3. inspecter le code réel avant de proposer une architecture ;
4. annoncer les dépendances et fichiers que tu vas toucher ;
5. travailler sur une branche dédiée et limitée ;
6. ajouter ou mettre à jour tests et documentation ;
7. publier dans l'issue un compte rendu factuel avec preuves ;
8. signaler immédiatement blocages, risques et conflits de travail.

# 2. VISION DU PRODUIT

MON-AGENT doit devenir une plateforme immobilière tout-en-un, fiable et réellement utilisable, au service des professionnels et des particuliers.

Il doit réduire la dispersion entre plusieurs logiciels et centraliser les opérations immobilières dans une expérience cohérente, simple, rapide, sécurisée et évolutive.

La technologie doit servir l'humain : automatiser les tâches répétitives et améliorer les décisions, sans remplacer le jugement professionnel ni masquer les incertitudes.

Cibles :
- **MON-AGENT Pro :** mandataires, agents, agences et équipes multi-agences.
- **MON-AGENT Particulier :** vendeurs, acquéreurs et clients accompagnés.
- **Agences / réseaux :** possibilité de marque blanche et paramétrage par organisation, sans fuite de données entre tenants.

Objectif de qualité : produit de niveau professionnel, pas une simple démonstration, maquette ou collection d'écrans. La priorité est la fiabilité de bout en bout, la sécurité et l'adoption quotidienne.

# 3. PÉRIMÈTRE FONCTIONNEL GLOBAL

Les modules ne doivent pas devenir des silos. Ils partagent des entités métier cohérentes et des autorisations centralisées.

## 3.1 CRM et activité commerciale
- Contacts, prospects, vendeurs, acquéreurs et partenaires.
- Fiches et historique des interactions.
- Pipeline / kanban, tâches, rappels et relances.
- Biens, mandats, visites, offres, négociations et transactions.
- Matching entre besoins acquéreurs et biens.
- Agenda et suivi de l'activité.
- Import/export contrôlés, déduplication et traçabilité.
- Portail client avec partage limité aux ressources autorisées.

## 3.2 Chatbot immobilier et MON-AGENT AI Core
- Chat accessible dans les espaces Pro et Particulier selon les droits.
- Assistant immobilier conversationnel réellement raccordé au backend.
- Réponses sur les biens, contacts, estimation, copropriété, documents et processus, uniquement si l'utilisateur y a accès.
- Recherche en langage naturel, explication, synthèse et aide à la préparation des dossiers.
- Actions internes via outils strictement autorisés ; confirmation obligatoire avant envoi, partage, modification, suppression ou action externe.
- Fournisseurs interchangeables : OpenAI, Claude/Anthropic, Gemini et modèle local si viable.
- Routage selon tâche, qualité, coût et disponibilité ; quotas, budget, suivi tokens et fallback explicite.
- Clés API côté serveur uniquement.
- Défenses contre prompt injection, exfiltration, abus d'outils et accès inter-agences.
- Historique, conservation, suppression et confidentialité clairement définis.
- L'IA cite les sources internes pertinentes et distingue faits, hypothèses et informations manquantes.

Un bouton de chat sans réponse réelle, une réponse codée en dur ou une démo simulée ne constitue pas un chatbot fonctionnel.

## 3.3 Estimation immobilière micro-locale
- Estimation à partir de l'adresse exacte et de caractéristiques réelles du logement.
- Géocodage BAN, parcelle cadastrale si disponible, références DVF et sources complémentaires autorisées.
- Recherche adaptative de comparables : 100 m, 250 m, 500 m, puis 1 km si nécessaire.
- La similarité (typologie, surface, époque, état, étage, extérieur, stationnement, immeuble, micro-marché) prime sur la distance seule.
- Prise en compte de la date, de la qualité, des valeurs atypiques et de la fraîcheur des données.
- Sources à étudier selon disponibilité et licence : DVF/Etalab, BAN, cadastre, DPE/ADEME, INSEE, Géorisques, PLU/Géoportail de l'urbanisme, données copropriété autorisées.
- Les annonces servent à analyser la concurrence, jamais à les confondre avec des ventes conclues.
- Rapport : valeur centrale, fourchette, prix au m², références, dates, distances, ajustements, provenance, limites et niveau de confiance mesuré.
- Si les données sont insuffisantes : afficher clairement « données insuffisantes ».
- Historique des estimations, version d'algorithme, données d'entrée et ajustements professionnels.
- Mesure des erreurs sur jeu de test indépendant, par quartier et typologie ; comparaison à une baseline.
- Pas de promesse d'ultra-précision sans validation empirique.

## 3.4 Dossiers copropriété et documents
- Dossier numérique par copropriété / immeuble, lié aux lots, biens et dossiers de vente.
- Arborescence virtuelle : identité/administration, règlement/EDD, AG/PV, finances/charges, travaux/maintenance, diagnostics/DPE/DTG/PPPT, assurances/sinistres, juridique, ventes/lots, correspondances et archives.
- Stockage privé (par exemple Supabase Storage si l'audit confirme son adéquation), jamais de bucket public par facilité.
- Métadonnées, versions, dates, catégories, provenance, statut, visibilité et journal d'audit.
- Contrôle type/taille/fichier, analyse antivirus, empreinte et détection de doublons.
- OCR asynchrone, recherche plein texte et indexation tenant-aware.
- URLs signées courtes après autorisation serveur.
- Partage temporaire révocable avec client, syndic ou notaire, uniquement sur documents autorisés.
- Synthèse IA des PV et documents avec références aux pages/extraits et avertissement sur les limites.
- Préparation d'un brouillon d'état daté à partir des trois derniers relevés/appels de charges si disponibles, avec liste des manques et validation humaine. Ne jamais présenter ce brouillon comme l'état daté officiel du syndic.
- Sauvegarde, restauration, archivage et politique de conservation/suppression.

## 3.5 Collecte et gestion des annonces immobilières
Objectif : centraliser les annonces utiles à la veille, à la prospection et à l'analyse concurrentielle.

Sources à étudier, sans présumer de l'existence d'API publiques : Leboncoin, SeLoger, Bien'ici, PAP, Logic-Immo, Figaro Immobilier, Green-Acres, sites d'agences et flux partenaires/réseaux.

Méthodes acceptables, par ordre de préférence :
1. API officielle ou contrat/flux partenaire autorisé.
2. Flux du réseau ou de l'agence avec droits de réutilisation confirmés.
3. Import explicite d'alertes email via connecteur autorisé.
4. Import manuel d'URL, fichier ou données saisies par l'utilisateur.
5. Connecteur automatisé seulement si les conditions d'accès et les permissions l'autorisent explicitement.

Interdictions : contourner CAPTCHA, authentification, paywall, limites de débit, anti-bot ou CGU ; collecter des données privées ; réhéberger photos/textes/coordonnées sans droits.

Fonctions :
- provenance et source, URL canonique, date de collecte et dernière vérification ;
- prix affiché, surface, typologie, localisation à granularité autorisée, description et images référencées si permis ;
- historique de prix/statut uniquement si autorisé ;
- déduplication sans fusion erronée de biens distincts ;
- tableau de veille, filtres, carte, comparaison, alertes et tâches de prospection ;
- lien avec CRM, bien, estimation, contact et opportunité.
Une annonce retirée ne signifie pas que le bien est vendu. Distinguer annonces, mandats internes et transactions réellement enregistrées.

## 3.6 Autres blocs produit à préserver et auditer
- Simulateurs immobiliers et financiers.
- Documents de transaction et génération de brouillons.
- Itinéraires et temps de déplacement réels si service disponible.
- Cadastre, PLU et informations locales.
- Portail client, visites, offres et signatures selon intégrations disponibles.
- Annuaire professionnel / notaires et partenaires si données fiables.
- Administration, rôles, agences, marque blanche, configuration et supervision.
- Publicités/sponsors éventuels avec séparation claire des données et consentements.
- Monitoring, sauvegardes, support et gestion des incidents.

Ne pas prétendre qu'un de ces blocs est implémenté sans inspection du dépôt et preuve de fonctionnement.

# 4. ARCHITECTURE, DONNÉES ET SÉCURITÉ

Le projet a choisi Flutter pour Android, iOS et Web. Préserver l'architecture et les fonctionnalités existantes lors de la migration ; ne pas réécrire à neuf sans justification et plan de migration des données.

Le projet utilise/étudie GitHub, Supabase, Cloudflare et Render. Toute évolution d'hébergement doit comparer coût réel, limites du gratuit, disponibilité, sécurité, sauvegardes, portabilité et facilité de rollback. Ne pas supposer qu'un service gratuit offre SLA ou capacité production.

Exigences obligatoires :
- isolation multi-tenant et multi-agence ;
- RLS sur toutes les tables exposées et règles Storage testées ;
- autorisation serveur sur chaque route, RPC, tâche asynchrone, recherche et téléchargement ;
- tenant déterminé à partir de la session fiable, pas d'un identifiant client accepté sans contrôle ;
- secrets uniquement dans un gestionnaire de secrets serveur ;
- validation stricte des entrées, rate limiting, quotas et protection des abus ;
- audit des actions sensibles ;
- minimisation des données personnelles et conformité RGPD ;
- sauvegardes vérifiées et exercices de restauration ;
- migrations versionnées, réversibles et testées ;
- pas de données réelles sensibles dans les fixtures ou logs.

# 5. PRINCIPES DE DÉVELOPPEMENT ET DE QUALITÉ

Avant chaque développement :
1. auditer les fichiers, routes, tables, API, tests et composants existants ;
2. classer chaque capacité : fonctionnelle / partielle / simulée / absente / défectueuse ;
3. identifier ce qui peut être réutilisé, fusionné ou supprimé sans régression ;
4. définir une tâche limitée et des critères d'acceptation ;
5. vérifier les dépendances et coordonner les agents qui touchent les mêmes fichiers.

Pendant :
- privilégier des blocs verticaux réellement fonctionnels de bout en bout ;
- garder les PR petites, ciblées et relisibles ;
- éviter les doublons et abstractions prématurées ;
- écrire tests unitaires, intégration, UI et sécurité adaptés ;
- documenter les API, migrations, secrets requis et procédures de déploiement ;
- ne jamais neutraliser un test ou affaiblir une policy pour obtenir un build vert ;
- ne pas introduire de coûts récurrents sans les documenter et obtenir validation.

Après :
- fournir commandes exécutées et résultats exacts ;
- fournir preuves reproductibles, expurgées de secrets ;
- documenter limites, risques, éléments non terminés et rollback ;
- mettre à jour l'issue GitHub et relier la PR ;
- demander revue indépendante.

# 6. RÉPARTITION DES RÔLES

**Manus — orchestration**
- Maintenir la vision et le backlog global.
- Découper les objectifs en issues petites, ordonnées et non redondantes.
- Attribuer les tâches aux agents disponibles, gérer dépendances et blocages.
- Vérifier que chacun lit ce prompt et met à jour GitHub.
- Éviter les agents concurrents sur les mêmes fichiers.
- Ne pas déclarer une mission terminée sans preuves.

**Hands — sécurité et réparations**
- Auditer et corriger les failles, RLS, stockage, backend et tests.
- Vérifier l'isolation inter-agences et les permissions.
- Documenter chaque correction avec tests négatifs et preuves.

**Claude Code — développement principal**
- Implémenter les blocs validés après audit.
- Respecter l'architecture Flutter/backend existante.
- Ajouter tests, migrations, documentation et rollback.

**OpenHands — exécution autonome**
- Prendre des tâches isolées, bien spécifiées et vérifiables.
- Ne pas modifier les mêmes fichiers qu'un autre agent sans coordination.
- Ne jamais fusionner ou déployer sans autorisation.

**GPT-6 — auditeur indépendant**
- Contrôler le code, les tests, les preuves, la sécurité et la cohérence produit.
- Rechercher régressions, raccourcis et fonctionnalités simulées.
- Évaluer honnêtement l'état et refuser les validations sans preuves.
- Ne pas confondre code présent, test réussi et fonctionnalité de production.

Les agents externes ne sont pas réputés assignés ou notifiés automatiquement : l'orchestrateur doit leur transmettre le lien du prompt et l'issue concernée dans leur environnement de travail.

# 7. ORDRE DE PRIORITÉ GLOBAL

**P0 — Stabilisation et vérité technique**
- audit de l'existant ;
- sécurité, RLS, secrets, isolation tenant ;
- CI, builds, tests et sauvegardes ;
- cartographie des fonctionnalités réelles et des dettes bloquantes.

**P1 — Parcours cœur de produit**
- chatbot réel connecté et sécurisé ;
- estimation micro-locale traçable ;
- dossier copropriété privé et exploitable ;
- collecte/import d'annonces conforme et utile ;
- intégration de ces blocs au CRM et au portail.

**P2 — Complétude métier**
- automatisations, matching avancé, rapports, OCR/recherche, alertes, simulateurs et intégrations autorisées.

**P3 — Industrialisation**
- performance, monitoring, coûts, expérience utilisateur, documentation, support, déploiement et montée en charge.

L'ordre peut être ajusté par dépendance technique, mais toute modification doit être justifiée dans GitHub.

# 8. DÉFINITION STRICTE DU « TERMINÉ »

Une tâche n'est **pas terminée** parce que :
- l'agent a écrit « terminé » ;
- l'écran ou le bouton existe ;
- un mock répond ;
- le build passe seul ;
- une migration existe mais n'a pas été appliquée/testée ;
- un test a été supprimé ou désactivé ;
- une estimation est affichée sans validation ;
- un connecteur est décrit mais pas réellement autorisé/fonctionnel.

Une tâche est « terminée à vérifier » lorsque le code est prêt et que les tests sont fournis.

Elle est « validée » seulement après :
- fonctionnement de bout en bout démontré ;
- tests positifs et négatifs réussis ;
- sécurité et isolation tenant contrôlées ;
- sources/licences/CGU vérifiées ;
- coûts et dépendances documentés ;
- logs et preuves expurgés de secrets/données personnelles ;
- documentation et rollback disponibles ;
- revue indépendante favorable.

# 9. FORMAT OBLIGATOIRE DE CHAQUE COMPTE RENDU

Chaque agent doit poster dans l'issue GitHub :
1. **Issue / lot / agent / branche**
2. **Statut** : à faire, en cours, bloqué, terminé à vérifier, validé.
3. **Audit de départ** : état avant changement.
4. **Fichiers et composants touchés**
5. **Changements effectués et justification**
6. **Tests** : commandes exactes, résultat, échecs connus.
7. **Preuves reproductibles** : CI, captures non sensibles, logs expurgés, résultats.
8. **Sécurité** : RLS, rôles, tenants, secrets, tests négatifs.
9. **Données et intégrations** : source, licence/CGU, fréquence, limites.
10. **Coûts et dépendances**
11. **Risques / limites / tâches restantes**
12. **Rollback**
13. **PR liée et décision attendue**

# 10. CONSIGNE IMMÉDIATE À TOUS LES AGENTS

- Lire intégralement ce prompt maître.
- Lire les documents spécialisés :
  - `docs/PRODUCT_ROADMAP_CHATBOT_ESTIMATION_MICROLOCALE.md`
  - `docs/PRODUCT_SPEC_COPROPRIETE_ANNONCES_ESTIMATION.md`
- Lire l'issue d'audit et les issues spécialisées.
- Commencer par établir la réalité du dépôt et de l'application, pas par coder à l'aveugle.
- Mettre en évidence les composants fusionnables et les doublons à chaque lot.
- Construire par blocs fonctionnels complets, sécurisés, testés et réutilisables.
- Faire remonter tout conflit de spécification ou de fichiers dans GitHub.
- Garder `main` intacte et toutes les PR non fusionnées jusqu'à validation explicite.

**La mission n'est pas de produire le plus de commits possible. La mission est de livrer MON-AGENT, un produit immobilier cohérent, sûr, réellement opérationnel et digne de confiance.**
