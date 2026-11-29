# MON-AGENT — Cahier des charges prioritaire : Chatbot IA & estimation micro-locale

> Statut : exigences produit à auditer et implémenter.  
> Priorité : P0 pour l'audit d'existant, puis P1 pour la mise en production.  
> Protection : aucune modification de `main`, aucune fusion automatique, aucune clé secrète dans le client.

## 0. Règles communes obligatoires

1. Commencer par un audit du code, des routes, des composants Flutter/Web, du backend, des migrations, des politiques RLS et des tests existants.
2. Pour chaque élément, indiquer explicitement : **fonctionnel / partiel / simulé / absent / défectueux**, avec chemins de fichiers, preuves et tests.
3. Réutiliser et améliorer l'existant. Ne pas créer un deuxième chatbot, un deuxième moteur d'estimation ou des services redondants.
4. Travailler sur des branches dédiées. Ne pas pousser sur `main` et ne pas fusionner de PR sans validation explicite.
5. Ne jamais exposer de secrets, clés fournisseur ou données personnelles dans le frontend, les logs ou les rapports.
6. Toute fonctionnalité déclarée terminée doit être démontrée par tests reproductibles, captures/logs non sensibles et critères d'acceptation.
7. Si une source de données ou API est indisponible, le signaler clairement : pas de données inventées, pas de résultat simulé présenté comme réel.
8. Documenter les coûts, limites, licences, conditions d'utilisation, fréquence de mise à jour et provenance de chaque source externe.

## 1. Chatbot immobilier MON-AGENT

### 1.1 Audit préalable

- Rechercher les interfaces de chat existantes, boutons flottants, routes, pages, composants et services.
- Rechercher l'implémentation de MON-AGENT AI Core, les adaptateurs fournisseurs, le routage des modèles et la gestion des conversations.
- Vérifier les connexions backend, authentification, autorisations, stockage de l'historique, streaming éventuel et gestion des erreurs.
- Identifier ce qui est réellement connecté, ce qui est seulement maquetté et ce qui manque.
- Vérifier l'expérience sur Flutter mobile, Web et les espaces Particulier / Professionnel.

### 1.2 Expérience attendue

- Accès visible et cohérent au chatbot dans les espaces où l'utilisateur est autorisé.
- Interface conversationnelle responsive, états de chargement, erreurs explicites, reprise et historique.
- Assistant immobilier capable de comprendre les demandes en langage naturel.
- Recherche de biens dans les seules données auxquelles l'utilisateur a droit.
- Assistance vendeur/acquéreur : préparation de projet, explication des étapes, questions immobilières et aide à la lecture de documents autorisés.
- Capacité à orienter vers les fonctions internes (biens, contacts, visites, estimation, documents) sans prétendre avoir effectué une action non exécutée.
- Confirmation explicite avant toute action ayant un effet réel (envoi, modification, suppression, partage, prise de rendez-vous).
- Réponses qui distinguent les données vérifiées, les hypothèses et les informations manquantes.

### 1.3 MON-AGENT AI Core

- Architecture fournisseur indépendante : OpenAI, Anthropic/Claude, Google/Gemini et modèle local si réellement déployable.
- Configuration des fournisseurs et modèles côté serveur ; aucune clé API dans l'application mobile ou Web.
- Sélection/routage du modèle selon tâche, qualité, disponibilité et coût.
- Gestion des quotas, budgets, tokens, délais, erreurs, retries maîtrisés et fallback documenté.
- Journalisation minimale et non sensible ; ne jamais enregistrer les secrets ni le contenu confidentiel sans base légale et politique claire.
- Contrôles d'accès par utilisateur, rôle, agence et tenant.
- Protection contre prompt injection, exfiltration de données, appels d'outils non autorisés et accès inter-agences.
- Vérifier les règles de conservation, suppression, consentement et confidentialité des conversations.

### 1.4 Critères d'acceptation chatbot

- Un utilisateur autorisé peut ouvrir le chat et recevoir une réponse réelle via un fournisseur configuré.
- Une panne fournisseur donne un état d'erreur/fallback honnête, sans faux message de succès.
- Les données d'une agence ou d'un utilisateur ne sont jamais accessibles à un autre tenant non autorisé.
- Les clés restent exclusivement côté serveur.
- Les tests couvrent authentification, autorisations, isolation multi-tenant, historique, erreurs fournisseur, quotas et actions sensibles.
- Les tests UI couvrent au minimum Web et les parcours Flutter pris en charge.

## 2. Moteur d'estimation immobilière micro-locale

### 2.1 Principe

L'objectif est une estimation argumentée à l'échelle de l'adresse, de l'immeuble et du voisinage immédiat, et non une simple moyenne communale au m². La proximité géographique est importante, mais la similarité du bien, la fiabilité et la fraîcheur des références doivent primer sur la distance seule.

Ne jamais promettre une précision absolue ni afficher une confiance artificielle. Le système doit pouvoir répondre « données insuffisantes ».

### 2.2 Audit préalable

- Identifier le moteur, formules, tables, API, sources, interfaces et éventuels résultats simulés existants.
- Cartographier les flux d'ingestion, normalisation, stockage, calcul, cache et affichage.
- Vérifier la provenance, la fraîcheur, les droits de réutilisation et la couverture réelle des données.
- Établir l'état fonctionnel / partiel / simulé / absent / défectueux avec preuves.

### 2.3 Sources à étudier et intégrer selon disponibilité et conditions d'utilisation

- DVF / Etalab : transactions enregistrées, dates, montants, surfaces et caractéristiques disponibles.
- Base Adresse Nationale (BAN) : normalisation et géocodage.
- Cadastre : parcelles et géométrie, dans les limites des données et licences disponibles.
- DPE / ADEME : diagnostics énergétiques accessibles.
- INSEE : contexte statistique local.
- Géorisques : risques et contraintes.
- Géoportail de l'urbanisme / PLU : zonage et règles applicables.
- Données copropriété disponibles légalement et techniquement.
- Annonces : uniquement comme indicateur de concurrence et de prix affichés, jamais assimilées à des ventes conclues.

Pour chaque source : propriétaire, endpoint/fichier, licence/CGU, attribution requise, fréquence de mise à jour, champs, couverture, limites, coût et stratégie de cache.

### 2.4 Localisation et sélection des comparables

- Normaliser l'adresse et géocoder précisément le bien.
- Identifier la parcelle cadastrale lorsque possible.
- Chercher d'abord dans un rayon de 100 m, puis élargir à 250 m, 500 m et 1 km si le volume ou la qualité des comparables est insuffisant.
- Afficher la distance réelle de chaque référence.
- Privilégier les références proches et réellement comparables : typologie, surface, époque, état, étage, extérieur, stationnement, immeuble et micro-marché.
- Tenir compte de la date de transaction et de l'évolution temporelle du marché.
- Détecter les valeurs aberrantes, doublons, ventes atypiques et données incomplètes ; expliquer leur exclusion ou leur pondération.
- Ne pas mélanger mécaniquement des rues ou micro-quartiers présentant des marchés différents.

### 2.5 Variables du bien

Prendre en compte, lorsque connues et vérifiables :
- type de bien, nombre de pièces, surface Carrez/habitable et annexes ;
- année de construction, époque et qualité de construction ;
- état intérieur, travaux et rénovation ;
- étage, ascenseur, luminosité, exposition, vue et vis-à-vis ;
- balcon, terrasse, jardin, cave, garage et stationnement ;
- DPE et travaux énergétiques ;
- charges, état des parties communes et caractéristiques de copropriété ;
- nuisances, environnement, risques et contraintes d'urbanisme.

Les champs inconnus doivent rester inconnus : ne pas leur attribuer une valeur par défaut silencieuse.

### 2.6 Méthode et transparence

- Construire une méthode de comparaison multicritère explicable et versionnée.
- Pondérer les références par similarité, distance, récence et qualité des données.
- Justifier les ajustements et afficher les facteurs ayant le plus d'influence.
- Fournir une valeur centrale et une fourchette basse/haute, calibrées sur l'erreur observée.
- Afficher le nombre de comparables, leur âge, leur distance et les données manquantes.
- Afficher un niveau de confiance statistique fondé sur la couverture et les performances mesurées, pas sur une appréciation arbitraire.
- Si l'échantillon est trop faible ou trop hétérogène, élargir la recherche avec avertissement ou afficher « données insuffisantes ».
- Séparer clairement prix de vente réellement enregistré et prix d'annonce.

### 2.7 Rapport et interface

Le rapport doit présenter :
- adresse et caractéristiques utilisées ;
- valeur centrale et fourchette ;
- prix au m² et surfaces retenues ;
- carte interactive des références ;
- pour chaque vente : prix, date, surface, typologie et distance, uniquement si ces champs sont disponibles et légalement affichables ;
- explication des ajustements et facteurs déterminants ;
- sources, dates de mise à jour et limites ;
- niveau de confiance et raisons de ce niveau ;
- données manquantes et avertissements ;
- possibilité pour le professionnel de corriger les caractéristiques et de documenter son avis, sans écraser l'estimation automatique initiale.

### 2.8 Validation scientifique et amélioration continue

- Constituer un jeu de validation à partir de transactions réellement enregistrées et suffisamment documentées.
- Séparer les données d'entraînement et de test dans le temps afin d'éviter les fuites de données.
- Mesurer l'erreur absolue médiane, les erreurs par quartier, typologie, gamme de prix et niveau de couverture.
- Comparer à une baseline simple (prix médian local) pour démontrer la valeur ajoutée du moteur.
- Suivre les dérives et la qualité des données.
- N'apprendre des écarts entre estimations et prix de vente qu'avec des données fiables, autorisées, contrôlées et historisées.
- Conserver les versions d'algorithme, données d'entrée, résultats et corrections professionnelles pour audit.
- Ne jamais prétendre qu'un modèle est « ultra précis » sans résultats mesurés.

### 2.9 Critères d'acceptation estimation

- Une adresse est normalisée et géolocalisée avec indication de la qualité du géocodage.
- Les références affichées proviennent d'une source traçable et leur distance est calculée.
- Les ventes et annonces sont séparées.
- Les facteurs de comparaison et ajustements sont explicables.
- Les résultats se dégradent honnêtement lorsque les données sont insuffisantes.
- Les performances sont mesurées sur un jeu de test indépendant et publiées par segment.
- Les tests couvrent plusieurs quartiers, types de biens et niveaux de densité de transactions.
- Le professionnel peut contrôler et annoter son estimation sans falsifier les données sources.

## 3. Sécurité, données et conformité transversales

- Vérifier les politiques RLS Supabase et l'isolation multi-agence/tenant sur toutes les tables et fonctions utilisées.
- Vérifier les autorisations côté serveur ; ne jamais se fier uniquement au masquage UI.
- Protéger les documents, conversations, données propriétaires et informations personnelles.
- Contrôler les permissions des outils du chatbot et les accès aux données d'estimation.
- Respecter RGPD, minimisation, durée de conservation, droits des personnes, licences et CGU des sources.
- Ajouter tests négatifs : utilisateur non autorisé, agence différente, ressource inexistante, identifiants falsifiés, prompt injection et tentative d'exfiltration.
- Ne pas inclure de données personnelles réelles dans les fixtures ou rapports de test.

## 4. Répartition et méthode de travail des agents

### Hands — réparation et intégration
- Auditer les composants existants du chatbot et du moteur d'estimation.
- Réparer les défauts de sécurité et d'intégration identifiés.
- Développer sur branches dédiées, avec tests et preuves.
- Ne pas dupliquer les systèmes existants.

### Manus — orchestration
- Découper ce cahier des charges en tâches petites, ordonnées et non redondantes.
- Identifier dépendances, responsables, blocages et critères de sortie.
- Coordonner les agents et tenir à jour l'avancement dans les issues/PR GitHub.
- Ne pas déclarer une tâche terminée sur la seule base d'une déclaration d'agent.

### Claude Code / agent de développement disponible
- Prendre en charge les développements principaux après audit.
- Respecter l'architecture Flutter, backend et multi-tenant existante.
- Ajouter tests, documentation et migrations réversibles.

### GPT-6 — contrôle indépendant
- Auditer les preuves, le code et les tests.
- Vérifier la sécurité, l'isolation multi-tenant, la justesse des données et l'absence de simulation trompeuse.
- Signaler les régressions et refuser les validations sans preuves.
- Ne pas approuver une fusion sur la seule base du statut « terminé ».

## 5. Ordre d'exécution recommandé

1. **Inventaire/audit** : chatbot, AI Core, estimation, sources, routes, RLS et tests.
2. **Sécurisation** : corriger d'abord les accès, secrets, isolation multi-tenant et protections backend.
3. **Chatbot vertical slice** : une conversation réelle de bout en bout, sécurisée, puis extension des capacités.
4. **Estimation vertical slice** : géocodage + DVF/comparables + rapport traçable, puis enrichissement des sources.
5. **Évaluation** : tests fonctionnels, sécurité, qualité des estimations et coûts.
6. **Stabilisation** : documentation, monitoring, sauvegardes, rollback et validation indépendante.
7. **Mise en production** : uniquement après validation explicite et vérification des critères d'acceptation.

## 6. Format obligatoire des comptes rendus

Pour chaque tâche ou PR, fournir :
- identifiant de tâche et agent ;
- statut : à faire / en cours / bloqué / terminé à vérifier / validé ;
- fichiers modifiés et branche ;
- résumé du changement ;
- commandes et résultats des tests ;
- preuves reproductibles ;
- risques connus et éléments non traités ;
- coûts/API/dépendances ajoutés ;
- procédure de rollback ;
- décision demandée à l'auditeur.

**Définition de terminé :** code présent + tests réussis + sécurité contrôlée + preuves fournies + revue indépendante. Une maquette, un bouton sans backend, une réponse simulée ou une estimation non validée ne constitue pas une fonctionnalité terminée.
